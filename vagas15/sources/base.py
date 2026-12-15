from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Optional

from ..models import Job

if TYPE_CHECKING:
    import requests
    from ..filters import Config


@dataclass
class SourceResult:
    name: str
    label: str
    status: str  # ok | empty | manual | blocked | error
    detail: str = ""
    link: str = ""
    jobs: list[Job] = field(default_factory=list)
    raw_count: int = 0
    note: str = ""


class Source:
    name = "base"
    label = ""
    kind = "html"  # html | api | browser | manual
    link = ""
    description = ""

    def fetch(self, session: "requests.Session", cfg: "Config") -> SourceResult:
        raise NotImplementedError

    def result(self, jobs: list[Job], *, status: str = "ok", detail: str = "",
               raw_count: Optional[int] = None) -> SourceResult:
        if not jobs and status == "ok":
            status = "empty"
        return SourceResult(
            name=self.name,
            label=self.label or self.name,
            status=status,
            detail=detail,
            link=self.link,
            jobs=jobs,
            raw_count=len(jobs) if raw_count is None else raw_count,
        )
