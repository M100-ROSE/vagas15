from __future__ import annotations

import re

from bs4 import BeautifulSoup

from ..filters import Config, classify
from ..http import get
from ..models import Job, clean_text
from .base import Source

BASE = "https://app.hunterhero.io"
JOBS_URL = f"{BASE}/ats/site/espro"
SALARY_RE = re.compile(r"Remunera[cç][aã]o:\s*(R\$\s?[\d.,]+)", re.I)
ADDRESS_RE = re.compile(r"Local:\s*(.*?)\s*Modelo", re.I)
MODEL_RE = re.compile(r"Modelo de Trabalho:\s*([^\n]+)", re.I)


class EsproSource(Source):
    name = "espro"
    label = "ESPRO"
    kind = "html"
    link = JOBS_URL
    description = "Vitrine pública de vagas do ESPRO (ATS HunterHero)."

    def fetch(self, session, cfg: Config):
        try:
            html = get(session, JOBS_URL, timeout=cfg.timeout)
        except Exception as exc:  # noqa: BLE001
            return self.result([], status="error", detail=f"Falha ao abrir o ESPRO: {exc}")

        soup = BeautifulSoup(html, "lxml")
        cards = soup.select("div.card.w-100")
        jobs: list[Job] = []

        for card in cards:
            a = card.select_one("a[href*='/ats/site/espro/jobs/']")
            if not a:
                continue
            heading = card.select_one("h3")
            head = clean_text(heading.get_text(" ", strip=True)) if heading else ""
            full = clean_text(card.get_text(" ", strip=True))

            title, company, city, uf = head, "ESPRO", "", ""
            m = re.match(r"^\d+-(.+?)-(.+)-([^-]+)-([A-Z]{2})$", head)
            if m:
                title, company, city, uf = (m.group(1).strip(), m.group(2).strip(),
                                            m.group(3).strip(), m.group(4).strip())
            else:
                # O endereço do card costuma terminar em "CIDADE, UF, CEP".
                am = ADDRESS_RE.search(full)
                if am:
                    parts = [p.strip() for p in am.group(1).split(",") if p.strip()]
                    if len(parts) >= 2 and re.fullmatch(r"[A-Z]{2}", parts[-2]):
                        uf = parts[-2]
                        city = parts[-3] if len(parts) >= 3 else ""

            model = MODEL_RE.search(full)
            remote = bool(model and re.search(r"remoto|home\s*office", model.group(1), re.I))
            salary = SALARY_RE.search(full)
            href = a.get("href") or ""

            job = Job(
                source=self.name,
                title=title or "Jovem Aprendiz",
                company=company,
                city=city,
                state=uf,
                remote=remote,
                url=f"{BASE}{href}" if href.startswith("/") else href,
                description=full[:1200],
                salary=salary.group(1) if salary else "",
                raw={"href": href},
            )
            jobs.append(classify(job, cfg))

        detail = f"{len(cards)} anúncios na vitrine nacional do ESPRO"
        return self.result(jobs, detail=detail, raw_count=len(cards))
