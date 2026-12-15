from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

from .models import Job, norm

# Cidades num raio de ~100 km de Ponta Grossa (opcional, --proximas)
NEARBY_CITIES = [
    "Carambeí",
    "Castro",
    "Palmeira",
    "Ipiranga",
    "Tibagi",
    "Ortigueira",
    "Reserva",
    "Imbaú",
    "Telêmaco Borba",
    "Prudentópolis",
    "Piraí do Sul",
    "Jaguariaíva",
    "Ventania",
    "Curiúva",
]

DEFAULT_KEYWORDS = [
    "Jovem Aprendiz",
    "Aprendiz Administrativo",
    "Aprendiz de Comércio",
    "Aprendiz Industrial",
    "Adolescente Aprendiz",
    "Primeiro Emprego",
]


@dataclass
class Config:
    city: str = "Ponta Grossa"
    uf: str = "PR"
    include_remote: bool = True
    nearby: bool = False
    sources: list[str] = field(default_factory=list)  # vazio = todas
    keywords: list[str] = field(default_factory=lambda: list(DEFAULT_KEYWORDS))
    include_blocked_age: bool = False
    max_items: int = 300
    timeout: int = 40
    browser: bool = True  # tenta Playwright (Daju)
    output_dir: str = "saida"


APPRENTICE_RE = re.compile(
    r"\b(?:jovem\s+)?aprendiz\b|\baprendizagem\b|\bmenor\s+aprendiz\b|\bprograma\s+aprendiz\b",
    re.I,
)
REMOTE_RE = re.compile(
    r"home\s*office|trabalho\s+remoto|\bremoto\b|\bremote\b|teletrabalho|100%\s+remoto",
    re.I,
)
TALENT_POOL_RE = re.compile(r"banco\s+de\s+talentos|cadastro\s+reserva|talent\s+pool", re.I)

AGE_RANGE_RE = re.compile(
    r"(?:entre|de)\s+(\d{2})\s*(?:e|a|até|-)\s*(\d{2})\s*anos"
    r"|(\d{2})\s*(?:a|até|-)\s*(\d{2})\s*anos",
    re.I,
)
AGE_MIN_RE = re.compile(
    r"a\s+partir\s+de\s+(\d{2})\s*anos"
    r"|(?:maior(?:es)?|acima)\s+de\s+(\d{2})\s*anos"
    r"|(\d{2})\s*anos\s+ou\s+mais"
    r"|(?:ter|com)\s+(\d{2})\s+anos(?!\s+de\s+(?!idade\b))"
    r"|idade\s*(?:mínima|minima)?\s*:?\s*(\d{2})"
    r"|(\d{2})\s*\+",
    re.I,
)
NO_AGE_LIMIT_RE = re.compile(r"(?:não|nao)\s+h[aá]\s+limite\s+de\s+idade|sem\s+limite\s+de\s+idade", re.I)
SCHOOL_FULL_RE = re.compile(r"ensino\s+m[eé]dio\s+completo|m[eé]dio\s+completo", re.I)
SCHOOL_STUDYING_RE = re.compile(r"cursando|incompleto|em\s+curso|matriculad", re.I)


def is_apprentice(text: str) -> bool:
    return bool(APPRENTICE_RE.search(text or ""))


def parse_age_min(text: str) -> Optional[int]:
    """Idade mínima citada na vaga (None = não dá para saber)."""
    if not text:
        return None
    if NO_AGE_LIMIT_RE.search(text):
        return 14
    m = AGE_RANGE_RE.search(text)
    if m:
        vals = [int(x) for x in m.groups() if x]
        return min(vals) if vals else None
    m = AGE_MIN_RE.search(text)
    if m:
        vals = [int(x) for x in m.groups() if x]
        return min(vals) if vals else None
    return None


def classify(job: Job, cfg: Config) -> Job:
    """Preenche campos derivados e anota restrições."""
    text = f"{job.title} {job.description}"

    if not job.remote:
        job.remote = bool(REMOTE_RE.search(text))
    if TALENT_POOL_RE.search(text):
        job.kind = "banco-talento"

    if job.age_min is None:
        job.age_min = parse_age_min(text)
    if job.age_min is not None:
        job.age_ok = job.age_min <= 15

    if SCHOOL_FULL_RE.search(text) and not SCHOOL_STUDYING_RE.search(text):
        job.school_note = "Pede ensino médio completo"

    if job.age_ok is False:
        job.notes.append(f"Idade mínima {job.age_min} anos")
    elif job.age_min is None:
        job.notes.append("Confirmar idade no anúncio")
    return job


def _city_matches(value: str, cfg: Config) -> bool:
    v = norm(value)
    if not v:
        return False
    targets = [norm(cfg.city)]
    if cfg.nearby:
        targets += [norm(c) for c in NEARBY_CITIES]
    return any(t and t in v for t in targets)


def location_ok(job: Job, cfg: Config) -> bool:
    if _city_matches(f"{job.city} {job.state}", cfg):
        return True
    if job.remote and cfg.include_remote:
        return True
    # Alguns sites não preenchem cidade, mas escrevem no texto/local
    if _city_matches(job.location, cfg):
        return True
    return False


def eligible(job: Job, cfg: Config) -> bool:
    if not is_apprentice(f"{job.title} {job.description}"):
        return False
    if not location_ok(job, cfg):
        return False
    if job.age_ok is False and not cfg.include_blocked_age:
        return False
    return True
