from __future__ import annotations

import re

from ..filters import Config, classify
from ..http import get
from ..models import Job, clean_text, parse_iso_date
from .base import Source

API = "https://back-empregaindustria.azurewebsites.net"
OPPS = f"{API}/api/public/empregabilidade/v1/oportunidades"
CITIES = f"{API}/api/public/geo/v1/cidades"


class IelSource(Source):
    name = "iel"
    label = "IEL / Emprega Indústria"
    kind = "api"
    link = "https://novo.ielpr.org.br/pt/emprega-industria/oportunidades"
    description = "API pública do IEL Paraná (Empregabilidade da Indústria)."

    def _city_id(self, session, cfg: Config) -> str:
        try:
            data = get(
                session, f"{CITIES}/16", timeout=cfg.timeout, expect_json=True,
                headers={"Accept": "application/json"},
            )
            for city in data or []:
                if cfg.city.lower() in (city.get("nome") or "").lower():
                    return str(city.get("id") or "")
        except Exception:  # noqa: BLE001
            pass
        return ""

    def fetch(self, session, cfg: Config):
        city_id = self._city_id(session, cfg)
        jobs: list[Job] = []
        raw = 0
        page = 1
        last_page = 1

        while page <= last_page and page <= 10:
            params = {
                "tipos_vaga[]": "jovem_aprendiz",
                "estado_id": "16",
                "per_page": "50",
                "page": str(page),
                "ordenacao": "desc",
            }
            if city_id:
                params["cidade_ids[]"] = city_id

            try:
                data = get(
                    session, OPPS, params=params, timeout=cfg.timeout, expect_json=True,
                    headers={"Accept": "application/json"},
                )
            except Exception as exc:  # noqa: BLE001
                if not jobs:
                    return self.result([], status="error", detail=f"Falha na API do IEL: {exc}")
                break

            rows = data.get("data") or []
            meta = data.get("meta") or {}
            last_page = int(meta.get("last_page") or 1)
            raw += len(rows)

            for item in rows:
                title = clean_text(item.get("titulo") or "")
                city = clean_text(item.get("cidade") or "")
                uf = item.get("uf") or "PR"
                modalidade = item.get("modalidade") or ""
                desc = " ".join(
                    clean_text(x) for x in (
                        item.get("titulo"),
                        (item.get("tipo_vaga") or {}).get("name") if isinstance(item.get("tipo_vaga"), dict) else item.get("tipo_vaga"),
                        item.get("subtitulo"),
                        item.get("atividades"),
                        item.get("beneficios"),
                        item.get("horario"),
                        modalidade,
                    ) if x
                )
                job = Job(
                    source=self.name,
                    title=title or "Jovem Aprendiz",
                    company="IEL Paraná",
                    city=city,
                    state=uf,
                    remote=bool(re.search(r"remoto|home\s*office", modalidade, re.I)),
                    url=item.get("url_candidatura") or self.link,
                    description=desc[:1500],
                    salary=clean_text(item.get("valor_bolsa") or ""),
                    published=parse_iso_date(item.get("data_publicacao")),
                    raw={"id": item.get("id"), "uuid": item.get("public_uuid")},
                )
                jobs.append(classify(job, cfg))

            if not rows:
                break
            page += 1

        detail = f"{raw} oportunidades de aprendiz no PR"
        if city_id:
            detail += f" (cidade {cfg.city} filtrada na API)"
        return self.result(jobs, detail=detail, raw_count=raw)
