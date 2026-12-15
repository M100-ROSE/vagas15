from __future__ import annotations

from .base import Source, SourceResult
from .bne import BneSource
from .catho import CathoSource
from .ciee import CieeSource
from .companhia import CompanhiaDeEstagiosSource
from .condor import CondorSource
from .daju import DajuSource
from .empregare import EmpregareSource
from .espro import EsproSource
from .gerar import GerarSource
from .gupy import GupySource
from .iel import IelSource
from .infojobs import InfoJobsSource
from .isbet import IsbetSource
from .lojasmm import LojasMmSource
from .manual import (
    AgenciaTrabalhadorSource,
    EmpregaBrasilSource,
    FundacaoMudesSource,
    GlassdoorSource,
    IndeedSource,
    InstitutoJoaoBittarSource,
    InstitutoTibagiSource,
    JoobleSource,
    LinkedinSource,
    PanvelSource,
    SenacSource,
    SenaiSource,
    SineSource,
    VarejoPontaGrossaSource,
)
from .muffato import MuffatoSource
from .nube import NubeSource
from .renapsi import RenapsiSource
from .trabalhabrasil import TrabalhaBrasilSource
from .vagascom import VagasComSource

GROUPS = [
    "Entidades de Aprendizagem",
    "Sites de Emprego",
    "Portais de Empresas",
]

# Ordem de exibição no relatório (entidades, plataformas e empresas pedidas)
ALL: list[tuple[str, Source]] = [
    ("Entidades de Aprendizagem", CieeSource()),
    ("Entidades de Aprendizagem", EsproSource()),
    ("Entidades de Aprendizagem", IelSource()),
    ("Entidades de Aprendizagem", NubeSource()),
    ("Entidades de Aprendizagem", IsbetSource()),
    ("Entidades de Aprendizagem", RenapsiSource()),
    ("Entidades de Aprendizagem", GerarSource()),
    ("Entidades de Aprendizagem", CompanhiaDeEstagiosSource()),
    ("Entidades de Aprendizagem", SenacSource()),
    ("Entidades de Aprendizagem", SenaiSource()),
    ("Entidades de Aprendizagem", InstitutoTibagiSource()),
    ("Entidades de Aprendizagem", FundacaoMudesSource()),
    ("Entidades de Aprendizagem", InstitutoJoaoBittarSource()),
    ("Entidades de Aprendizagem", AgenciaTrabalhadorSource()),
    ("Entidades de Aprendizagem", SineSource()),
    ("Sites de Emprego", GupySource()),
    ("Sites de Emprego", IndeedSource()),
    ("Sites de Emprego", InfoJobsSource()),
    ("Sites de Emprego", VagasComSource()),
    ("Sites de Emprego", LinkedinSource()),
    ("Sites de Emprego", CathoSource()),
    ("Sites de Emprego", TrabalhaBrasilSource()),
    ("Sites de Emprego", EmpregareSource()),
    ("Sites de Emprego", BneSource()),
    ("Sites de Emprego", JoobleSource()),
    ("Sites de Emprego", GlassdoorSource()),
    ("Sites de Emprego", EmpregaBrasilSource()),
    ("Portais de Empresas", MuffatoSource()),
    ("Portais de Empresas", CondorSource()),
    ("Portais de Empresas", LojasMmSource()),
    ("Portais de Empresas", DajuSource()),
    ("Portais de Empresas", PanvelSource()),
    ("Portais de Empresas", VarejoPontaGrossaSource()),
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
