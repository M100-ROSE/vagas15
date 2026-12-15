from __future__ import annotations

import re

from bs4 import BeautifulSoup

from ..filters import Config, classify, is_apprentice
from ..http import get
from ..models import Job, clean_text, parse_iso_date
from .base import Source

CITY_URL = "https://www.infojobs.com.br/vagas-de-emprego-em-ponta-grossa-pr.aspx"
REMOTE_URL = "https://www.infojobs.com.br/vagas-de-emprego-jovem+aprendiz-trabalho-home-office.aspx"

LOC_RE = re.compile(r"([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ.\s]{1,40}?)\s*-\s*([A-Z]{2})\s*,")
SALARY_RE = re.compile(r"R\$\s?[\d.]+,\d{2}(?:\s*a\s*R\$\s?[\d.]+,\d{2})?")


class InfoJobsSource(Source):
    name = "infojobs"
    label = "InfoJobs"
    kind = "html"
    link = CITY_URL
    description = "Página de vagas de Ponta Grossa e filtro home office."

    def _parse(self, html: str, cfg: Config, force_remote: bool = False) -> list[Job]:
        soup = BeautifulSoup(html, "lxml")
        jobs: list[Job] = []
        for card in soup.select("div.js_cardLink[data-id]"):
            title_el = card.select_one(".js_vacancyTitle")
            if not title_el:
                continue
            title = title_el.get_text(" ", strip=True)
            href = card.get("data-href") or ""
            if not href:
                a = card.select_one("a[href*='__']")
                href = a["href"] if a else ""

            full = " ".join(card.get_text(" ", strip=True).split())
            if not is_apprentice(f"{title} {full}"):
                continue

            company_el = card.select_one("a.text-body.text-decoration-none[href^='https://www.infojobs.com.br/']")
            company = company_el.get_text(" ", strip=True) if company_el else ""

            m = LOC_RE.search(full)
            city = (m.group(1).strip() if m else "")
            uf = (m.group(2).strip() if m else "")
            if city.lower().startswith(("nova ", "hoje ")):
                city = city.split(" ", 1)[-1]

            date_el = card.select_one(".js_date[data-value]")
            published = ""
            if date_el:
                published = parse_iso_date(date_el.get("data-value", "").replace("/", "-"))

            salary_el = SALARY_RE.search(full)
            remote = force_remote or bool(re.search(r"home\s*office", full, re.I))

            job = Job(
                source=self.name,
                title=title,
                company=company,
                city="" if remote and force_remote else city,
                state="" if remote and force_remote else uf,
                remote=remote,
                url=f"https://www.infojobs.com.br{href}" if href.startswith("/") else href,
                description=clean_text(full)[:900],
                salary=salary_el.group(0) if salary_el else "",
                published=published,
                raw={"id": card.get("data-id")},
            )
            jobs.append(classify(job, cfg))
        return jobs

    def fetch(self, session, cfg: Config):
        jobs: list[Job] = []
        raw = 0
        errors = []

        try:
            html = get(session, CITY_URL, timeout=cfg.timeout)
            raw += html.count('js_cardLink')
            jobs.extend(self._parse(html, cfg))
        except Exception as exc:  # noqa: BLE001
            errors.append(f"cidade: {exc}")

        if cfg.include_remote:
            try:
                html = get(session, REMOTE_URL, timeout=cfg.timeout)
                raw += html.count('js_cardLink')
                jobs.extend(self._parse(html, cfg, force_remote=True))
            except Exception as exc:  # noqa: BLE001
                errors.append(f"home office: {exc}")

        if not jobs and errors:
            return self.result([], status="error", detail="; ".join(errors))
        detail = f"{raw} anúncios lidos (Ponta Grossa + home office)"
        if errors:
            detail += " · " + "; ".join(errors)
        return self.result(jobs, detail=detail, raw_count=raw)
