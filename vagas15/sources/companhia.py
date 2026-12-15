from __future__ import annotations

import re

from bs4 import BeautifulSoup

from ..filters import Config, classify, is_apprentice
from ..http import get
from ..models import Job, clean_text
from .base import Source

URL = "https://www.ciadeestagios.com.br/vagas-de-jovem-aprendiz/"
UF_RE = re.compile(r"^[A-Z]{2}$")


class CompanhiaDeEstagiosSource(Source):
    name = "companhia"
    label = "Companhia de Estágios"
    kind = "html"
    link = URL
    description = "Vitrine de vagas de Jovem Aprendiz da Companhia de Estágios."

    def fetch(self, session, cfg: Config):
        try:
            html = get(session, URL, timeout=cfg.timeout)
        except Exception as exc:  # noqa: BLE001
            return self.result([], status="error", detail=f"Falha ao abrir a Companhia de Estágios: {exc}")

        soup = BeautifulSoup(html, "lxml")
        cards = soup.select("article.vagas__card")
        jobs: list[Job] = []

        for card in cards:
            title_el = card.select_one(".vagas__card__title h2")
            title = clean_text(title_el.get_text(" ", strip=True)) if title_el else ""
            if not is_apprentice(title):
                continue

            link = card.get("data-permalink") or ""
            if not link:
                a = card.select_one("a[href*='app.ciadeestagios.com.br']")
                link = a.get("href") if a else self.link

            regions = [clean_text(x.get_text(" ", strip=True)) for x in card.select(".region")]
            city, uf = "", ""
            for region in regions:
                if UF_RE.fullmatch(region):
                    uf = region
                elif region:
                    city = region

            company = ""
            m = re.match(r"Jovem Aprendiz\s+(.+)", title, re.I)
            if m:
                company = m.group(1).strip()

            job = Job(
                source=self.name,
                title=title or "Jovem Aprendiz",
                company=company,
                city=city,
                state=uf,
                url=link,
                description=clean_text(card.get_text(" ", strip=True))[:900],
                raw={"regions": regions},
            )
            jobs.append(classify(job, cfg))

        detail = f"{len(cards)} anúncios (a página informa somente a UF de algumas vagas)"
        return self.result(jobs, detail=detail, raw_count=len(cards))
