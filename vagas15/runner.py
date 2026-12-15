from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable, Optional

from .filters import Config, eligible, is_apprentice, location_ok
from .http import make_session
from .models import Job
from .sources import BY_NAME, SourceResult, select_sources


@dataclass
class RunResult:
    cfg: Config
    generated_at: datetime
    results: list[tuple[str, SourceResult]] = field(default_factory=list)
    jobs: list[Job] = field(default_factory=list)
    excluded_age: list[Job] = field(default_factory=list)
    excluded_other: int = 0
    new_uids: set[str] = field(default_factory=set)  # vagas que não estavam na geração anterior


def run(
    cfg: Config,
    on_source: Optional[Callable[[str, SourceResult], None]] = None,
) -> RunResult:
    session = make_session()
    selected = select_sources(cfg.sources or None)
    out = RunResult(cfg=cfg, generated_at=datetime.now())
    eligible_jobs: list[Job] = []

    for group, src in selected:
        if src.kind == "browser" and not cfg.browser:
            res = SourceResult(
                name=src.name,
                label=src.label or src.name,
                status="manual",
                detail="Coleta com navegador desativada (--sem-navegador). Abra o link.",
                link=src.link,
            )
            out.results.append((group, res))
            if on_source:
                on_source(group, res)
            continue
        try:
            res = src.fetch(session, cfg)
        except Exception as exc:  # noqa: BLE001
            res = SourceResult(
                name=src.name,
                label=src.label or src.name,
                status="error",
                detail=f"Erro inesperado: {exc}",
                link=src.link,
            )

        # Descarta o que não é aprendiz/não é da região e aplica o filtro de idade
        relevant: list[Job] = []
        for job in res.jobs:
            if not is_apprentice(f"{job.title} {job.description}"):
                out.excluded_other += 1
                continue
            if not location_ok(job, cfg):
                out.excluded_other += 1
                continue
            relevant.append(job)
        res.jobs = relevant
        if res.status == "ok" and not relevant:
            res.status = "empty"
            res.detail = (res.detail + " · nenhuma para a região").strip(" ·")

        kept: list[Job] = []
        removed_age = 0
        for job in relevant:
            if job.age_ok is False and not cfg.include_blocked_age:
                out.excluded_age.append(job)
                removed_age += 1
                continue
            if not eligible(job, cfg):
                out.excluded_other += 1
                continue
            kept.append(job)
            eligible_jobs.append(job)
        res.jobs = kept

        if res.status == "ok":
            notes = []
            if relevant and len(relevant) != res.raw_count:
                notes.append(f"{len(relevant)} para a região")
            if removed_age:
                notes.append(f"{removed_age} removida(s) por idade")
            if notes:
                res.detail = (res.detail + " · " + " · ".join(notes)).strip(" ·")
            if not kept:
                res.status = "empty"
                res.detail = (res.detail + " · nenhuma elegível").strip(" ·")

        out.results.append((group, res))
        if on_source:
            on_source(group, res)

    # Deduplicação por (título, empresa, cidade)
    labels = {s.name: (s.label or s.name) for _, s in BY_NAME.items()}
    unique: dict[str, Job] = {}
    for job in eligible_jobs:
        key = job.uid
        if key in unique:
            other = labels.get(job.source, job.source)
            note = f"Também publicado em: {other}"
            if note not in unique[key].notes:
                unique[key].notes.append(note)
            # mantém a descrição mais rica
            if len(job.description) > len(unique[key].description):
                unique[key].description = job.description
            if job.url and not unique[key].url:
                unique[key].url = job.url
            continue
        unique[key] = job

    jobs = list(unique.values())
    # Presenciais em Ponta Grossa primeiro, home office depois; dentro do grupo, mais recentes
    jobs.sort(key=lambda j: (j.remote, j.published == "", -_ordinal(j.published), j.title.lower()))

    out.jobs = jobs[: cfg.max_items]
    return out


def _ordinal(iso: str) -> int:
    if not iso:
        return 0
    try:
        from datetime import date

        return date.fromisoformat(iso).toordinal()
    except ValueError:
        return 0
