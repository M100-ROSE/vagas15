from __future__ import annotations

import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from ..filters import Config, classify, is_apprentice
from ..http import get
from ..models import Job, clean_text
from .base import Source

URL = "https://www.pandape.com.br/Microsite/Redirect/DetailCompany/430781"
LOC_RE = re.compile(r"([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ.\s]+?)\s*-\s*([A-Z]{2})\b")
SALARY_RE = re.compile(r"R\$\s?[\d.]+(?:,\d{2})?(?:\s*-\s*R\$\s?[\d.]+(?:,\d{2})?)?")


class RenapsiSource(Source):
    name = "renapsi"
    label = "Renapsi"
    kind = "html"
    link = URL
    description = "Vagas de aprendiz da Renapsi no portal Pandapé."

    def fetch(self, session, cfg: Config):
        try:
            html = get(session, URL, timeout=cfg.timeout)
        except Exception as exc:  # noqa: BLE001
            return self.result([], status="error", detail=f"Falha ao abrir a Renapsi: {exc}")

        soup = BeautifulSoup(html, "lxml")
        cards = soup.select("a.card-vacancy")
        jobs: list[Job] = []

        for card in cards:
            title_el = card.select_one("h3")
            title = clean_text(title_el.get_text(" ", strip=True)) if title_el else ""
            full = clean_text(card.get_text(" ", strip=True))
            if not is_apprentice(f"{title} {full[:400]}"):
                continue

            loc_m = LOC_RE.search(full)
            city = loc_m.group(1).strip() if loc_m else ""
            uf = loc_m.group(2).strip() if loc_m else ""
            salary = SALARY_RE.search(full)
            href = card.get("href") or ""

            job = Job(
                source=self.name,
                title=title or "Jovem Aprendiz",
                company="Renapsi",
                city=city,
                state=uf,
                remote=bool(re.search(r"home\s*office|remoto", full, re.I)),
                url=urljoin(URL, href),
                description=full[:1000],
                salary=salary.group(0) if salary else "",
                raw={"href": href},
            )
            jobs.append(classify(job, cfg))

        detail = f"{len(cards)} anúncios mais recentes (use o link para buscar por cidade)"
        return self.result(jobs, detail=detail, raw_count=len(cards))
