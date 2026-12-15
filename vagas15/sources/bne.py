from __future__ import annotations

import re

from bs4 import BeautifulSoup

from ..filters import Config, classify
from ..http import get
from ..models import Job, clean_text
from .base import Source

BASE = "https://www.bne.com.br"
URL = f"{BASE}/vagas-de-emprego-para-jovem-aprendiz-em-ponta-grossa-pr"
LOC_RE = re.compile(r"(?:([^,]+),\s*)?([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ.\s]+?)\s*/\s*([A-Z]{2})\b")


class BneSource(Source):
    name = "bne"
    label = "BNE"
    kind = "html"
    link = URL
    description = "Vagas de Jovem Aprendiz em Ponta Grossa no Banco Nacional de Empregos."

    def fetch(self, session, cfg: Config):
        jobs: list[Job] = []
        raw = 0
        errors = []

        for page in range(1, 5):
            url = URL if page == 1 else f"{URL}?Page={page}"
            try:
                html = get(session, url, timeout=cfg.timeout)
            except Exception as exc:  # noqa: BLE001
                errors.append(str(exc))
                continue

            soup = BeautifulSoup(html, "lxml")
            cards = soup.select("div.card--list--vagas")
            raw += len(cards)
            if not cards:
                break

            for card in cards:
                a = card.select_one("a.card__link[href]")
                if not a:
                    continue
                title = clean_text(a.get_text(" ", strip=True))
                full = clean_text(card.get_text(" ", strip=True))
                infos = [clean_text(x.get_text(" ", strip=True)) for x in card.select(".info__vaga-item")]
                company = infos[1] if len(infos) > 1 and not re.search(r"presencial|remoto|híbrido", infos[1], re.I) else ""
                loc = next((x for x in infos if re.search(r"/\s*[A-Z]{2}\b", x)), "")
                m = LOC_RE.search(loc)
                city = (m.group(2).strip() if m else "") or (m.group(1).strip() if m else "")
                uf = m.group(3).strip() if m else ""

                href = a.get("href") or ""
                job = Job(
                    source=self.name,
                    title=title or "Jovem Aprendiz",
                    company=company,
                    city=city,
                    state=uf,
                    remote=bool(re.search(r"home\s*office|remoto", full, re.I)),
                    url=href if href.startswith("http") else f"{BASE}{href}",
                    description=full[:1200],
                    raw={"href": href},
                )
                jobs.append(classify(job, cfg))

        if not jobs and errors:
            return self.result([], status="error", detail="; ".join(errors))
        detail = f"{raw} anúncios nas primeiras páginas de Ponta Grossa"
        if errors:
            detail += " · " + "; ".join(errors)
        return self.result(jobs, detail=detail, raw_count=raw)
