from __future__ import annotations

import re

from bs4 import BeautifulSoup

from ..filters import Config, classify, is_apprentice
from ..http import get
from ..models import Job, clean_text, parse_iso_date
from .base import Source

BASE = "https://www.vagas.com.br"
URLS = [f"{BASE}/vagas-de-jovem-aprendiz", f"{BASE}/vagas-de-aprendiz"]
LOC_RE = re.compile(r"([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ.\s]*?)\s*[/-]\s*([A-Z]{2})\b")


def _slug(text: str) -> str:
    from ..models import norm

    return re.sub(r"[^a-z0-9]+", "-", norm(text)).strip("-")


class VagasComSource(Source):
    name = "vagas"
    label = "Vagas.com"
    kind = "html"
    link = f"{BASE}/vagas-de-jovem-aprendiz-em-ponta-grossa"
    description = "Busca nacional de jovem aprendiz, filtrada para Ponta Grossa/home office."

    def fetch(self, session, cfg: Config):
        jobs: list[Job] = []
        raw = 0
        errors = []
        urls = list(dict.fromkeys(
            URLS + [f"{BASE}/vagas-de-{_slug(term)}" for term in (cfg.keywords or [])]
        ))

        for url in urls:
            try:
                html = get(session, url, timeout=cfg.timeout)
            except Exception as exc:  # noqa: BLE001
                errors.append(str(exc))
                continue

            soup = BeautifulSoup(html, "lxml")
            cards = soup.select("li.vaga")
            raw += len(cards)

            for card in cards:
                a = card.select_one(".cargo a")
                if not a:
                    continue
                title = a.get("title") or a.get_text(" ", strip=True)
                href = a.get("href") or ""
                company_el = card.select_one(".emprVaga")
                company = company_el.get_text(" ", strip=True) if company_el else ""
                desc_el = card.select_one(".detalhes p")
                desc = clean_text(desc_el.get_text(" ", strip=True)) if desc_el else ""
                if not is_apprentice(f"{title} {desc} {company}"):
                    continue

                loc_el = card.select_one(".vaga-local")
                loc = " ".join(loc_el.get_text(" ", strip=True).split()) if loc_el else ""
                m = LOC_RE.search(loc)
                city = m.group(1).strip() if m else ""
                uf = m.group(2).strip() if m else ""

                date_el = card.select_one(".data-publicacao")
                published = ""
                if date_el:
                    dm = re.search(r"(\d{2})/(\d{2})/(\d{4})", date_el.get_text(" ", strip=True))
                    if dm:
                        published = f"{dm.group(3)}-{dm.group(2)}-{dm.group(1)}"

                remote = bool(re.search(r"home\s*office|remoto", loc + " " + desc, re.I))
                job = Job(
                    source=self.name,
                    title=title,
                    company=company,
                    city=city,
                    state=uf,
                    remote=remote,
                    url=f"{BASE}{href}" if href.startswith("/") else href,
                    description=desc[:900],
                    published=published,
                    raw={"href": href},
                )
                jobs.append(classify(job, cfg))

        if not jobs and errors:
            return self.result([], status="error", detail="; ".join(errors))
        detail = f"{raw} anúncios lidos nas buscas nacionais"
        return self.result(jobs, detail=detail, raw_count=raw)
