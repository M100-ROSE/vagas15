from __future__ import annotations

from ..filters import NEARBY_CITIES, Config, classify
from ..http import get
from ..models import Job, clean_text, norm
from .base import Source

API = "https://api.ciee.org.br/vagas/vitrine-vaga/publicadas"


def _money(value) -> str:
    try:
        return f"R$ {float(value):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except (TypeError, ValueError):
        return ""


class CieeSource(Source):
    name = "ciee"
    label = "CIEE/PR"
    kind = "api"
    link = "https://portal.ciee.org.br/quero-uma-vaga/"
    description = "Vitrine de vagas de aprendiz do CIEE (base nacional)."

    def fetch(self, session, cfg: Config):
        params = {
            "page": 0,
            "size": 1000,
            "sort": "codigoVaga,desc",
            "tipoVaga": "APRENDIZ",
        }
        try:
            data = get(
                session,
                API,
                params=params,
                headers={"Accept": "application/json"},
                timeout=cfg.timeout,
                expect_json=True,
            )
        except Exception as exc:  # noqa: BLE001
            return self.result([], status="error", detail=f"Falha na API do CIEE: {exc}")

        total = int(data.get("totalElements") or 0)
        uf_count = sum(
            1 for row in (data.get("content") or [])
            if ((row.get("local") or {}).get("uf") or "").strip().upper() == cfg.uf.upper()
        )
        jobs: list[Job] = []
        for row in data.get("content") or []:
            local = row.get("local") or {}
            city = local.get("cidade") or ""
            uf = local.get("uf") or ""
            if norm(city) != norm(cfg.city) and not (
                cfg.nearby and any(norm(city) == norm(c) for c in NEARBY_CITIES)
            ):
                continue

            area = row.get("areaAtuacao") or row.get("descricao") or "Aprendiz"
            title = f"Jovem Aprendiz — {area}"
            atividades = " ".join(row.get("atividades") or []) if isinstance(row.get("atividades"), list) else (row.get("atividades") or "")
            horario = ""
            if row.get("horarioEntrada") and row.get("horarioSaida"):
                horario = f"Horário: {row['horarioEntrada'][:5]} às {row['horarioSaida'][:5]}."
            salary = _money(row.get("salario")) or _money(row.get("bolsaAuxilio"))
            desc = clean_text(
                f"{row.get('descricao') or ''} {atividades} {horario} "
                f"Bairro: {local.get('bairro') or ''}."
            )
            notes = []
            if uf and uf != cfg.uf:
                notes.append(f"{city}/{uf}")
            notes.append("Cadastro/encaminhamento pelo portal do CIEE")

            job = Job(
                source=self.name,
                title=title,
                company=row.get("nomeEmpresa") or "",
                city=city,
                state=uf,
                url=f"https://portal.ciee.org.br/quero-uma-vaga/?codigoVaga={row.get('codigoVaga')}",
                description=desc,
                salary=salary,
                notes=notes,
                raw={"codigoVaga": row.get("codigoVaga"), "area": area},
            )
            jobs.append(classify(job, cfg))

        scope = f"{cfg.city} + cidades próximas" if cfg.nearby else cfg.city
        detail = f"{total} vagas de aprendiz no Brasil; {uf_count} no {cfg.uf}; {len(jobs)} em {scope}"
        if not jobs and total:
            detail += " (nenhuma publicada para a cidade agora)"
        return self.result(jobs, detail=detail, raw_count=total)
