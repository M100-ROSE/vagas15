from __future__ import annotations

import re
from urllib.parse import quote_plus

from bs4 import BeautifulSoup

from ..filters import Config, classify
from ..http import get
from ..models import Job, clean_text, parse_iso_date
from .base import Source

BASE = "https://www.empregare.com"
URL = f"{BASE}/pt-br/vagas?query={quote_plus('jovem aprendiz')}&localidade={quote_plus('Ponta Grossa')}"
LOC_RE = re.compile(r"([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ.\s]+?)\s*[–—-]\s*([A-Z]{2})\b")


class EmpregareSource(Source):
    name = "empregare"
    label = "Empregare"
    kind = "html"
    link = URL
    description = "Busca de jovem aprendiz no Empregare."

    def fetch(self, session, cfg: Config):
        jobs: list[Job] = []
        raw = 0
        errors = []

        for page in (1,):  # a paginação da busca responde 404; vale a primeira página
            url = URL
            try:
                html = get(session, url, timeout=cfg.timeout)
            except Exception as exc:  # noqa: BLE001
                errors.append(str(exc))
                continue

            soup = BeautifulSoup(html, "lxml")
            cards = soup.select("li.card")
            raw += len(cards)
            if not cards:
                break

            for card in cards:
                a = card.select_one(".card__t a[href]")
                if not a:
                    continue
                title = clean_text(a.get_text(" ", strip=True))
                company = clean_text((card.select_one(".card__e") or card).get_text(" ", strip=True))
                loc = clean_text((card.select_one(".card__l") or card).get_text(" ", strip=True))
                full = clean_text(card.get_text(" ", strip=True))
                m = LOC_RE.search(loc)
                city = m.group(1).strip() if m else ""
                uf = m.group(2).strip() if m else ""
                time_el = card.select_one("time[datetime]")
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
                    published=parse_iso_date(time_el.get("datetime")) if time_el else "",
                    raw={"href": href},
                )
                jobs.append(classify(job, cfg))

        if not jobs and errors:
            return self.result([], status="error", detail="; ".join(errors))
        detail = f"{raw} anúncios na primeira página da busca"
        if errors:
            detail += " · " + "; ".join(errors)
        return self.result(jobs, detail=detail, raw_count=raw)
