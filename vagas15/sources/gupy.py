from __future__ import annotations

import re
from urllib.parse import urlparse

from ..filters import Config, classify, is_apprentice
from ..http import get
from ..models import Job, clean_text, parse_iso_date
from .base import Source

API = "https://portal.gupy.io/api/job-search/jobs"


def _company_name(row: dict) -> str:
    name = (row.get("careerPageName") or "").strip()
    if len(name) <= 70 and "!" not in name and not re.search(r"[\U0001F300-\U0001FAFF]", name):
        return name
    # Algumas páginas usam um slogan no lugar do nome da empresa
    m = re.search(r"\b(?:na|no)\s+([^!.]+)[!.]", name)
    if m:
        return m.group(1).strip()
    host = urlparse(row.get("jobUrl") or "").hostname or ""
    label = (host.split(".")[0] if host else "").strip("-")
    return label or "Gupy"


class GupySource(Source):
    name = "gupy"
    label = "Gupy"
    kind = "api"
    link = "https://portal.gupy.io/job-search/term=jovem%20aprendiz"
    description = "Portal de vagas da Gupy (inclui páginas de carreira de empresas)."

    TERMS = ["jovem aprendiz", "aprendiz"]

    def fetch(self, session, cfg: Config):
        jobs: list[Job] = []
        raw_total = 0
        seen = set()
        terms = list(dict.fromkeys(cfg.keywords or self.TERMS))

        for term in terms:
            for remote in ([False, True] if cfg.include_remote else [False]):
                params = {
                    "jobName": term,
                    "limit": 100,
                    "offset": 0,
                }
                if remote:
                    params["workplaceType"] = "remote"
                else:
                    params["city"] = cfg.city
                    params["state"] = "Paraná"

                try:
                    data = get(session, API, params=params, timeout=cfg.timeout, expect_json=True)
                except Exception as exc:  # noqa: BLE001
                    if not jobs:
                        return self.result(
                            [], status="error",
                            detail=f"Falha na API da Gupy: {exc}",
                        )
                    continue

                rows = data.get("data") or []
                raw_total += int((data.get("pagination") or {}).get("total") or len(rows))

                for row in rows:
                    title = row.get("name") or ""
                    desc = clean_text(row.get("description") or "")
                    if not is_apprentice(f"{title} {desc}"):
                        continue
                    key = row.get("id") or row.get("jobUrl") or title
                    if key in seen:
                        continue
                    seen.add(key)

                    workplace = (row.get("workplaceType") or "").lower()
                    job = Job(
                        source=self.name,
                        title=title,
                        company=_company_name(row),
                        city=row.get("city") or "",
                        state=row.get("state") or "",
                        remote=workplace == "remote",
                        url=row.get("jobUrl") or self.link,
                        description=desc[:1200],
                        published=parse_iso_date(row.get("publishedDate")),
                        raw={k: row.get(k) for k in ("id", "type", "workplaceType", "city", "state")},
                    )
                    jobs.append(classify(job, cfg))

        scope = "Ponta Grossa + home office" if cfg.include_remote else "Ponta Grossa"
        detail = f"{raw_total} anúncios analisados ({scope})"
        return self.result(jobs, detail=detail, raw_count=raw_total)
