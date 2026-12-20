from __future__ import annotations

import hashlib
import re
import unicodedata
from dataclasses import dataclass, field, asdict
from datetime import date
from typing import Any, Optional


def norm(text: Any) -> str:
    """Minúsculas, sem acentos e com espaços normalizados."""
    if text is None:
        return ""
    s = str(text)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.lower()
    s = re.sub(r"\s+", " ", s)
    return s.strip()


_EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\uFE0F\u200D\u20E3]+")


def limpar_emojis(text: Any) -> str:
    """Remove emojis do conteúdo mantendo símbolos tipográficos (setas, ✓, ★ etc.)."""
    s = _EMOJI_RE.sub(" ", str(text))
    return re.sub(r"\s+", " ", s).strip()


def clean_text(html_or_text: Optional[str]) -> str:
    """Remove tags HTML, entidades, emojis e espaços repetidos de um trecho."""
    if not html_or_text:
        return ""
    s = str(html_or_text)
    s = re.sub(r"(?is)<(script|style).*?</\1>", " ", s)
    s = re.sub(r"(?s)<[^>]+>", " ", s)
    s = (
        s.replace("&nbsp;", " ")
        .replace("&amp;", "&")
        .replace("&quot;", '"')
        .replace("&#39;", "'")
        .replace("&lt;", "<")
        .replace("&gt;", ">")
    )
    s = _EMOJI_RE.sub(" ", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip()


def parse_iso_date(value: Any) -> str:
    """Devolve AAAA-MM-DD a partir de formatos comuns, ou ''."""
    if not value:
        return ""
    s = str(value).strip()
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    # dd/mm/aaaa
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})", s)
    if m:
        return f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
    return ""


def br_date(iso: str) -> str:
    if not iso:
        return ""
    try:
        y, m, d = iso.split("-")
        return f"{d}/{m}/{y}"
    except ValueError:
        return iso


def days_ago(iso: str) -> Optional[int]:
    if not iso:
        return None
    try:
        y, m, d = (int(x) for x in iso.split("-"))
        return (date.today() - date(y, m, d)).days
    except (ValueError, TypeError):
        return None


@dataclass
class Job:
    source: str
    title: str
    company: str = ""
    city: str = ""
    state: str = ""
    remote: bool = False
    url: str = ""
    description: str = ""
    salary: str = ""
    published: str = ""  # ISO (AAAA-MM-DD), quando disponível
    kind: str = "aprendiz"  # aprendiz | banco-talento
    age_min: Optional[int] = None
    age_ok: Optional[bool] = None
    school_note: str = ""
    notes: list[str] = field(default_factory=list)
    raw: dict = field(default_factory=dict, repr=False, compare=False)

    @property
    def location(self) -> str:
        if self.remote and not self.city:
            return "Home office"
        if self.city and self.state:
            return f"{self.city} - {self.state}"
        return self.city or self.state or ("Home office" if self.remote else "Não informado")

    @property
    def uid(self) -> str:
        base = "|".join([norm(self.title), norm(self.company), norm(self.city), norm(self.state)])
        return hashlib.sha1(base.encode("utf-8")).hexdigest()[:12]

    def to_dict(self) -> dict:
        d = asdict(self)
        d.pop("raw", None)
        d["location"] = self.location
        d["published_br"] = br_date(self.published)
        for key, value in d.items():
            if isinstance(value, str):
                d[key] = limpar_emojis(value)
            elif isinstance(value, list):
                d[key] = [limpar_emojis(v) if isinstance(v, str) else v for v in value]
        return d
