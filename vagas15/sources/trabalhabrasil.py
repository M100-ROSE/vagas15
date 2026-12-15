from __future__ import annotations

import re

from bs4 import BeautifulSoup

from ..filters import Config, classify
from ..http import get
from ..models import Job, clean_text
from .base import Source

BASE = "https://www.trabalhabrasil.com.br"
URL = f"{BASE}/vagas-de-emprego-em-ponta-grossa-pr/jovem-aprendiz"
LOC_RE = re.compile(r"([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ.\s]+?)\s*/\s*([A-Z]{2})\b")
SALARY_RE = re.compile(r"R\$\s?[\d.]+(?:,\d{2})?")


class TrabalhaBrasilSource(Source):
    name = "trabalhabrasil"
    label = "Trabalha Brasil"
    kind = "html"
    link = URL
    description = "Vagas de Jovem Aprendiz em Ponta Grossa no Trabalha Brasil."

    def fetch(self, session, cfg: Config):
        jobs: list[Job] = []
        raw = 0
        errors = []

        for page in range(1, 3):
            url = URL if page == 1 else f"{URL}?Pagina={page}"
            try:
                html = get(session, url, timeout=cfg.timeout)
            except Exception as exc:  # noqa: BLE001
                errors.append(str(exc))
                continue

            soup = BeautifulSoup(html, "lxml")
            cards = soup.select("article.job-card")
            raw += len(cards)
            if not cards:
                break

            for card in cards:
                a = card.select_one("a.job-link[href]")
                if not a:
                    continue
                title = clean_text((card.select_one("h2.job-title") or card).get_text(" ", strip=True))
                company = clean_text((card.select_one("p.job-company") or card).get_text(" ", strip=True))
                loc = clean_text((card.select_one("p.job-location") or card).get_text(" ", strip=True))
                full = clean_text(card.get_text(" ", strip=True))

                m = LOC_RE.search(loc) or LOC_RE.search(full)
                city = m.group(1).strip() if m else ""
                uf = m.group(2).strip() if m else ""

                salary = SALARY_RE.search(full)
                href = a.get("href") or ""

                job = Job(
                    source=self.name,
                    title=title or "Jovem Aprendiz",
                    company=company,
                    city=city,
                    state=uf,
                    remote=bool(re.search(r"home\s*office|remoto", full, re.I)),
                    url=f"{BASE}{href}" if href.startswith("/") else href,
                    description=full[:1000],
                    salary=salary.group(0) if salary else "",
                    raw={"href": href},
                )
                jobs.append(classify(job, cfg))

        if not jobs and errors:
            return self.result([], status="error", detail="; ".join(errors))
        detail = f"{raw} anúncios nas duas primeiras páginas"
        if errors:
            detail += " · " + "; ".join(errors)
        return self.result(jobs, detail=detail, raw_count=raw)
