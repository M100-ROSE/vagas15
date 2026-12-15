from __future__ import annotations

import re

from bs4 import BeautifulSoup

from ..filters import Config, classify, is_apprentice
from ..http import get
from ..models import Job, clean_text
from .base import Source

BASE = "https://muffato.jobs.recrut.ai"
API = f"{BASE}/company/public-jobs/*/*/*/*/?search="
LOC_RE = re.compile(r"^(.+?)\s*/\s*([A-Z]{2})\b")


class MuffatoSource(Source):
    name = "muffato"
    label = "Grupo Muffato"
    kind = "api"
    link = f"{BASE}/#openings"
    description = "Vagas operadas pelo recrutamento digital do Grupo Muffato."

    def fetch(self, session, cfg: Config):
        try:
            data = get(
                session,
                API,
                headers={"Accept": "application/json", "Referer": BASE + "/"},
                timeout=cfg.timeout,
                expect_json=True,
            )
            html = data.get("html") or ""
        except Exception as exc:  # noqa: BLE001
            return self.result([], status="error", detail=f"Falha no portal do Muffato: {exc}")

        soup = BeautifulSoup(html, "lxml")
        anchors = soup.select("a[href^='job/']")
        jobs: list[Job] = []

        for a in anchors:
            card = a.find_parent(class_="card") or a.parent
            h5 = card.select_one("h5") if card else None
            if not h5:
                continue

            code = (a.get("href") or "").split("/")[-1]
            title = " ".join(h5.get_text(" ", strip=True).split())
            title = re.sub(r"^" + re.escape(code) + r"\s*", "", title).strip()
            title = re.sub(r"\s*Nesse processo.*$", "", title, flags=re.I).strip()
            if not title:
                continue

            h4 = card.find_previous("h4")
            loc_text = " ".join(h4.get_text(" ", strip=True).split()) if h4 else ""
            m = LOC_RE.search(loc_text)
            city = m.group(1).strip() if m else ""
            uf = m.group(2) if m else ""

            card_text = clean_text(card.get_text(" ", strip=True)) if card else ""
            if not is_apprentice(f"{title} {card_text}"):
                continue

            job = Job(
                source=self.name,
                title=title.title() if title.isupper() else title,
                company="Grupo Muffato",
                city=city,
                state=uf,
                url=f"{BASE}/{a.get('href')}",
                description=card_text[:500],
                raw={"code": code},
            )
            jobs.append(classify(job, cfg))

        detail = f"{len(anchors)} vagas no portal do Muffato"
        return self.result(jobs, detail=detail, raw_count=len(anchors))
