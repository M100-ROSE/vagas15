from __future__ import annotations

from .base import Source, SourceResult
from .ciee import CieeSource
from .daju import DajuSource
from .gupy import GupySource
from .infojobs import InfoJobsSource
from .lojasmm import LojasMmSource
from .manual import (
    EmpregaBrasilSource,
    EsproSource,
    IndeedSource,
    LinkedinSource,
    SenacSource,
)
from .muffato import MuffatoSource
from .vagascom import VagasComSource

GROUPS = [
    "Entidades de Aprendizagem",
    "Sites de Emprego",
    "Portais de Empresas",
]

# Ordem de exibição no relatório (mesma ordem pedida)
ALL: list[tuple[str, Source]] = [
    ("Entidades de Aprendizagem", CieeSource()),
    ("Entidades de Aprendizagem", SenacSource()),
    ("Entidades de Aprendizagem", EsproSource()),
    ("Entidades de Aprendizagem", EmpregaBrasilSource()),
    ("Sites de Emprego", GupySource()),
    ("Sites de Emprego", IndeedSource()),
    ("Sites de Emprego", LinkedinSource()),
    ("Sites de Emprego", InfoJobsSource()),
    ("Sites de Emprego", VagasComSource()),
    ("Portais de Empresas", MuffatoSource()),
    ("Portais de Empresas", LojasMmSource()),
    ("Portais de Empresas", DajuSource()),
]

BY_NAME: dict[str, Source] = {src.name: src for _, src in ALL}


def select_sources(names: list[str] | None) -> list[tuple[str, Source]]:
    if not names:
        return list(ALL)
    wanted = {n.strip().lower() for n in names if n.strip()}
    chosen = [(g, s) for g, s in ALL if s.name in wanted]
    unknown = wanted - set(BY_NAME)
    if unknown:
        raise SystemExit(
            "Fonte desconhecida: " + ", ".join(sorted(unknown))
            + ". Disponíveis: " + ", ".join(BY_NAME)
        )
    return chosen


def source_names() -> list[str]:
    return [s.name for _, s in ALL]
