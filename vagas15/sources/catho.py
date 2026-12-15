from __future__ import annotations

import re

from bs4 import BeautifulSoup

from ..filters import Config, classify, is_apprentice
from ..http import get
from ..models import Job, clean_text
from .base import Source

BASE = "https://www.catho.com.br"
URL = f"{BASE}/vagas/jovem-aprendiz/ponta-grossa-pr/"
DATE_RE = re.compile(r"Publicada em\s+(\d{2})/(\d{2})")
LOC_RE = re.compile(r"-\s*([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ.\s]+?)\s*$")
SALARY_RE = re.compile(r"R\$\s?[\d.]+(?:,\d{2})?(?:\s*a\s*R\$\s?[\d.]+(?:,\d{2})?)?")


class CathoSource(Source):
    name = "catho"
    label = "Catho"
    kind = "html"
    link = URL
    description = "Busca de Jovem Aprendiz em Ponta Grossa no Catho."

    def fetch(self, session, cfg: Config):
        try:
            html = get(session, URL, timeout=cfg.timeout)
        except Exception as exc:  # noqa: BLE001
            return self.result([], status="error", detail=f"Falha ao abrir o Catho: {exc}")

        soup = BeautifulSoup(html, "lxml")
        seen: set[str] = set()
        jobs: list[Job] = []
        raw = 0

        for card in soup.select("article.offer, li.mb-5"):
            a = card.select_one("h2.title_offer a[href*='/vagas/']")
            if not a:
                continue
            raw += 1
            title = clean_text(a.get_text(" ", strip=True))
            href = a.get("href") or ""
            if not is_apprentice(title):
                continue
            if href in seen:
                continue
            seen.add(href)

            full = clean_text(card.get_text(" ", strip=True))
            company_el = card.select_one("p.mb-2 span")
            company = clean_text(company_el.get_text(" ", strip=True)) if company_el else ""

            city, uf = "", cfg.uf
            for p in card.select("p"):
                txt = clean_text(p.get_text(" ", strip=True))
                m = LOC_RE.search(txt)
                if m:
                    city = m.group(1).strip()
                    break

            salary = SALARY_RE.search(full)
            published = ""
            date_el = card.select_one(".tag")
            if date_el:
                m = DATE_RE.search(date_el.get_text(" ", strip=True))
                if m:
                    from datetime import date
                    published = f"{date.today().year}-{m.group(2)}-{m.group(1)}"

            job = Job(
                source=self.name,
                title=title,
                company=company,
                city=city,
                state=uf,
                remote=bool(re.search(r"home\s*office|remoto", full, re.I)),
                url=f"{BASE}{href}" if href.startswith("/") else href,
                description=full[:1000],
                salary=salary.group(0) if salary else "",
                published=published,
                raw={"href": href},
            )
            jobs.append(classify(job, cfg))

        detail = f"{raw} anúncios na busca de Ponta Grossa"
        return self.result(jobs, detail=detail, raw_count=raw)
