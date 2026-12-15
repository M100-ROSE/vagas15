from __future__ import annotations

import re
from urllib.parse import urljoin

from ..filters import Config, classify, is_apprentice
from ..models import Job, clean_text
from .base import Source

BASE = "https://www.nube.com.br"
SEARCH = f"{BASE}/estudantes/vagas/busca"


class NubeSource(Source):
    name = "nube"
    label = "Nube"
    kind = "api"
    link = f"{BASE}/estudantes/vagas/"
    description = "Busca pública do Nube (aprendiz e estágio)."

    def fetch(self, session, cfg: Config):
        term = (cfg.keywords or ["jovem aprendiz"])[0]
        try:
            response = session.post(SEARCH, data={"texto": term}, timeout=cfg.timeout)
            response.raise_for_status()
            data = response.json()
        except Exception as exc:  # noqa: BLE001
            return self.result([], status="error", detail=f"Falha na busca do Nube: {exc}")

        resultados = data.get("resultados") or []
        jobs: list[Job] = []
        for item in resultados:
            view = (item.get("data") or {}).get("view") or {}
            tipo = clean_text(view.get("tipo_vaga") or "")
            title = clean_text(view.get("titulo") or "")
            if not is_apprentice(f"{title} {tipo}"):
                continue

            local = clean_text(view.get("local") or "")
            city = clean_text(view.get("cidade") or "")
            uf = clean_text(view.get("uf") or "")
            desc = " ".join(x for x in (tipo, local, view.get("subtitulo") or "") if x)
            job = Job(
                source=self.name,
                title=title or tipo or "Jovem Aprendiz",
                company="Nube",
                city=city,
                state=uf,
                remote=bool(re.search(r"home\s*office|remoto", f"{local} {tipo}", re.I)),
                url=urljoin(BASE, view.get("url") or ""),
                description=clean_text(desc)[:1200],
                salary=clean_text(view.get("bolsa_valor") or ""),
                raw={"id": view.get("id_vaga")},
            )
            jobs.append(classify(job, cfg))

        detail = f"{len(resultados)} resultados para '{term}'"
        return self.result(jobs, detail=detail, raw_count=len(resultados))
