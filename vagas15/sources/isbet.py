from __future__ import annotations

import re

from ..filters import Config, classify
from ..http import get
from ..models import Job, clean_text, parse_iso_date
from .base import Source

API = "https://isbet.org.br/wp-admin/admin-ajax.php"
DETAIL = "https://isbet.org.br/vaga-estagio-e-jovem-aprendiz/?vaga={code}"


class IsbetSource(Source):
    name = "isbet"
    label = "ISBET"
    kind = "api"
    link = "https://isbet.org.br/quero-uma-vaga/"
    description = "Vagas públicas do ISBET no Paraná."

    def fetch(self, session, cfg: Config):
        params = {"action": "buscar_vagas_destaque_localidade_api", "uf": "PR"}
        try:
            data = get(session, API, params=params, timeout=cfg.timeout, expect_json=True)
        except Exception as exc:  # noqa: BLE001
            return self.result([], status="error", detail=f"Falha na API do ISBET: {exc}")

        rows = (data.get("data") or {}).get("lista_vagas") or []
        jobs: list[Job] = []
        for item in rows:
            city = clean_text(item.get("localidade") or "")
            uf = "PR"
            area = clean_text((item.get("objeto_area_vaga") or {}).get("nm_area_vaga") or "")
            perfis = " ".join(
                clean_text(p.get("perfil_formatado") or "") for p in (item.get("lista_perfil") or [])
            )
            desc = " ".join(
                x for x in (area, item.get("atividades"), item.get("beneficios"), perfis) if x
            )
            code = item.get("cd_vaga") or ""
            job = Job(
                source=self.name,
                title=f"Jovem Aprendiz - {area}" if area else "Jovem Aprendiz",
                company="ISBET",
                city=city,
                state=uf,
                remote=bool(re.search(r"home\s*office|remoto", desc, re.I)),
                url=DETAIL.format(code=code) if code else self.link,
                description=clean_text(desc)[:1400],
                salary=clean_text(item.get("salario_descricao") or ""),
                published=parse_iso_date(item.get("data_cadastro")),
                raw={"id": item.get("id_vaga"), "code": code},
            )
            jobs.append(classify(job, cfg))

        detail = f"{len(rows)} vagas no Paraná (filtro de cidade e idade no relatório)"
        return self.result(jobs, detail=detail, raw_count=len(rows))
