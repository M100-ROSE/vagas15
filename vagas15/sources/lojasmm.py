from __future__ import annotations

import html as htmlmod
import json
import re

from bs4 import BeautifulSoup

from ..filters import Config, classify, is_apprentice
from ..http import get
from ..models import Job
from .base import Source

BASE = "https://trabalhe-conosco.lojasmm.com.br"


def _parse_page(html: str) -> dict:
    soup = BeautifulSoup(html, "lxml")
    app = soup.find(id="app")
    if not app or not app.get("data-page"):
        return {}
    return json.loads(htmlmod.unescape(app["data-page"]))


class LojasMmSource(Source):
    name = "lojasmm"
    label = "Lojas MM"
    kind = "html"
    link = f"{BASE}/vagas"
    description = "Portal de carreiras das Lojas MM (Inertia/JSON embutido)."

    def fetch(self, session, cfg: Config):
        jobs: list[Job] = []
        seen = set()
        raw = 0
        try:
            html = get(session, f"{BASE}/vagas", timeout=cfg.timeout)
        except Exception as exc:  # noqa: BLE001
            return self.result([], status="error", detail=f"Falha ao abrir Lojas MM: {exc}")

        props = (_parse_page(html) or {}).get("props") or {}

        rows = []
        featured = props.get("featuredVacancies") or []
        if isinstance(featured, dict):
            featured = featured.get("data") or []
        rows.extend(featured)
        vac = props.get("vacancies") or {}
        if isinstance(vac, dict):
            rows.extend(vac.get("data") or [])

        for row in rows:
            if not isinstance(row, dict):
                continue
            title = row.get("title") or ""
            area = (row.get("area") or {}).get("label") or ""
            branch = row.get("branch_name") or ""
            location = row.get("location") or ""
            text_for_match = f"{title} {area}"
            if not is_apprentice(text_for_match):
                continue
            slug = row.get("slug") or ""
            if slug in seen:
                continue
            seen.add(slug)
            raw += 1

            m = re.match(r"(.+?)\s*-\s*([A-Z]{2})\s*$", location)
            city = m.group(1).strip() if m else location
            uf = m.group(2) if m else ""

            desc = f"{title}. Área: {area}. Unidade: {branch}. {location}."
            notes = []
            if re.search(r"banco\s+de\s+talentos", title, re.I):
                notes.append("Banco de talentos (cadastro para vagas futuras)")

            job = Job(
                source=self.name,
                title=title.title() if title.isupper() else title,
                company="Lojas MM",
                city=city,
                state=uf,
                url=f"{BASE}/vagas/{slug}",
                description=desc,
                notes=notes,
                raw={"id": row.get("id"), "area": area, "branch": branch},
            )
            jobs.append(classify(job, cfg))

        total_general = (vac or {}).get("total") if isinstance(vac, dict) else None
        detail = f"{len(rows)} vagas na página; {raw} de aprendiz/banco de talentos"
        if total_general:
            detail = f"{total_general} vagas na página; {raw} de aprendiz/banco de talentos"
        return self.result(jobs, detail=detail, raw_count=len(rows))
