from __future__ import annotations

import re
from urllib.parse import quote_plus

from bs4 import BeautifulSoup

from ..filters import Config, classify, is_apprentice
from ..http import get
from ..models import Job, clean_text, norm, parse_iso_date
from .base import Source

BASE = "https://gerar.org.br/vagas-e-oportunidades/"
FIELD_RE = r"{label}:\s*(.*?)(?=(?:[A-ZÀ-Ý][A-Za-zÀ-ÿ ]+):|$)"
SLUG_RE = re.compile(r"[^a-z0-9]+")


def _slug(text: str) -> str:
    return SLUG_RE.sub("-", norm(text)).strip("-")


def _field(text: str, label: str) -> str:
    m = re.search(FIELD_RE.format(label=re.escape(label)), text, re.I)
    return clean_text(m.group(1)) if m else ""


class GerarSource(Source):
    name = "gerar"
    label = "GERAR"
    kind = "html"
    link = f"{BASE}?tipo_de_vaga=Aprendiz&regiao={_slug('Ponta Grossa')}&cidade={quote_plus('Ponta Grossa')}"
    description = "Vagas de aprendiz do GERAR (subsede Ponta Grossa)."

    def fetch(self, session, cfg: Config):
        url = (
            f"{BASE}?tipo_de_vaga=Aprendiz&regiao={_slug(cfg.city)}"
            f"&cidade={quote_plus(cfg.city)}"
        )
        try:
            html = get(session, url, timeout=cfg.timeout)
        except Exception as exc:  # noqa: BLE001
            return self.result([], status="error", detail=f"Falha ao abrir o GERAR: {exc}")

        soup = BeautifulSoup(html, "lxml")
        cards = soup.select("div.vaga")
        jobs: list[Job] = []

        for card in cards:
            heading = card.select_one("h1, h2, h3")
            title = clean_text(heading.get_text(" ", strip=True)) if heading else ""
            full = clean_text(card.get_text(" ", strip=True))
            kind = _field(full, "Tipo de Vaga")
            if not is_apprentice(f"{title} {kind} {full[:500]}"):
                continue

            city = _field(full, "Cidade")
            bairro = _field(full, "Bairro")
            salary = _field(full, "Bolsa Auxílio") or _field(full, "Salário")
            age = _field(full, "Idade")
            escolaridade = _field(full, "Escolaridade")
            atividades = _field(full, "Atividades")
            beneficios = _field(full, "Benefícios")
            horario = _field(full, "Horário")

            desc = " ".join(x for x in (kind, age, escolaridade, atividades, beneficios, horario) if x)
            if age and not re.search(r"idade", desc, re.I):
                desc = f"Idade: {age} {desc}"

            share = card.select_one("[data-settings*='share_url']")
            job_url = ""
            if share:
                m = re.search(r'"url":"(https:[^"]+)"', share.get("data-settings") or "")
                if m:
                    job_url = m.group(1).replace("\\/", "/")

            published = ""
            time_el = card.select_one("time")
            if time_el:
                published = parse_iso_date(clean_text(time_el.get_text(" ", strip=True)))

            loc = city or ""
            if bairro:
                loc = f"{bairro}, {loc}" if loc else bairro

            job = Job(
                source=self.name,
                title=title or "Jovem Aprendiz",
                company="GERAR",
                city=city,
                state="PR" if city else "",
                remote=bool(re.search(r"home\s*office|remoto", full, re.I)),
                url=job_url or self.link,
                description=desc[:1400] or full[:1400],
                salary=salary,
                published=published,
                raw={"local": loc},
            )
            jobs.append(classify(job, cfg))

        detail = f"{len(cards)} anúncios na página do GERAR"
        return self.result(jobs, detail=detail, raw_count=len(cards))
