from __future__ import annotations

import re

from ..filters import Config, classify, is_apprentice
from ..models import Job, clean_text, parse_iso_date
from .base import Source

API = (
    "https://platform.senior.com.br/t/senior.com.br/bridge/1.0/anonymous/rest/"
    "hcm/careersmanagercandidate/queries/searchVacancies"
)
PORTAL = "https://grupozonta.portaldetalentos.senior.com.br"
COMPANY_ID = "f3ed72d4-d8af-4290-be33-bb7273a0df69"


class CondorSource(Source):
    name = "condor"
    label = "Condor / Grupo Zonta"
    kind = "api"
    link = f"{PORTAL}/jobs"
    description = "Portal de talentos do Condor Supermercados (Grupo Zonta)."

    def fetch(self, session, cfg: Config):
        jobs: list[Job] = []
        raw = 0
        errors = []
        seen: set[str] = set()

        for term in (cfg.keywords or ["jovem aprendiz"]):
            payload = {
                "page": 0,
                "filter": term,
                "size": 100,
                "match": {"localizations": [], "companies": [{"id": COMPANY_ID}]},
            }
            try:
                response = session.post(
                    API,
                    json=payload,
                    timeout=cfg.timeout,
                    headers={
                        "Accept": "application/json, text/plain, */*",
                        "Content-Type": "application/json",
                        "Referer": f"{PORTAL}/",
                    },
                )
                response.raise_for_status()
                data = response.json()
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{term}: {exc}")
                continue

            rows = data.get("contents") or []
            raw += len(rows)
            for row in rows:
                vacancy = row.get("vacancy") or {}
                title = clean_text(vacancy.get("title") or "")
                if not is_apprentice(title):
                    continue
                vid = vacancy.get("id") or ""
                if vid in seen:
                    continue
                seen.add(vid)
                loc = vacancy.get("localization") or {}
                pub = vacancy.get("publication") or {}
                models = vacancy.get("jobModel") or []
                remote = any("HOME" in str(x).upper() or "REMOTE" in str(x).upper() for x in models)
                job = Job(
                    source=self.name,
                    title=title,
                    company="Condor / Grupo Zonta",
                    city=clean_text(loc.get("city") or ""),
                    state=clean_text(loc.get("province") or ""),
                    remote=remote,
                    url=f"{PORTAL}/jobs/{vid}" if vid else self.link,
                    description=" ".join(
                        x for x in (title, vacancy.get("hiringRegime"), " ".join(models)) if x
                    )[:900],
                    published=parse_iso_date(pub.get("startDate")),
                    raw={"id": vid, "code": vacancy.get("code")},
                )
                jobs.append(classify(job, cfg))

        if not jobs and errors and not raw:
            return self.result([], status="error", detail="; ".join(errors))
        detail = f"{raw} anúncios analisados nas buscas por palavra-chave (filtro de aprendiz local)"
        if errors:
            detail += " · " + "; ".join(errors[:2])
        return self.result(jobs, detail=detail, raw_count=raw)
