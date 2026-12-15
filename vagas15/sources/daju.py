from __future__ import annotations

import re

from ..filters import Config, classify, is_apprentice
from ..models import Job, clean_text, parse_iso_date
from .base import Source

PAGE_URL = "https://ats.abler.com.br/jobs/lojasdaju"
API_PATH = (
    "/api/company/v1/careers_pages/lojasdaju/vacancies"
    "?per_page=100&highlight=false&include=address,company,level_of_interest,area_of_interests"
)


class DajuSource(Source):
    name = "daju"
    label = "Daju"
    kind = "browser"
    link = PAGE_URL
    description = "ATS da Daju (Abler) — a lista só carrega com navegador."

    def fetch(self, session, cfg: Config):
        try:
            from playwright.sync_api import sync_playwright
        except Exception:  # noqa: BLE001
            return self.result(
                [], status="manual",
                detail="Playwright não instalado; abra o link para ver as vagas.",
            )

        token = {"value": None}
        rows = []
        error = ""

        try:
            with sync_playwright() as p:
                try:
                    browser = p.chromium.launch(channel="chrome", headless=True)
                except Exception:  # noqa: BLE001
                    browser = p.chromium.launch(headless=True)

                page = browser.new_page(locale="pt-BR")

                def on_request(req):
                    if "/vacancies" in req.url:
                        t = (req.headers or {}).get("x-proxy-guard-token")
                        if t:
                            token["value"] = t

                page.on("request", on_request)
                page.goto(PAGE_URL, wait_until="networkidle", timeout=90000)
                page.wait_for_timeout(1200)

                payload = None
                if token["value"]:
                    payload = page.evaluate(
                        """async ({path, token}) => {
                            const r = await fetch(path, {
                                headers: {Accept: 'application/json', 'x-proxy-guard-token': token}
                            });
                            if (!r.ok) return null;
                            return await r.json();
                        }""",
                        {"path": API_PATH, "token": token["value"]},
                    )
                browser.close()
        except Exception as exc:  # noqa: BLE001
            return self.result([], status="error", detail=f"Falha no navegador: {exc}")

        if not payload:
            return self.result(
                [], status="manual",
                detail="O site protegeu a lista; use o link para consultar no navegador.",
            )

        for row in payload.get("data") or []:
            attr = row.get("attributes") or {}
            title = attr.get("title") or ""
            desc = clean_text(
                " ".join(
                    str(attr.get(k) or "")
                    for k in (
                        "description",
                        "role_description_without_tags",
                        "mandatory_requirements_without_tags",
                        "additional_info_without_tags",
                    )
                )
            )
            if not is_apprentice(f"{title} {desc}"):
                continue

            remote = bool(attr.get("available_for_homeoffice")) or bool(
                re.search(r"home\s*office|remoto", f"{attr.get('work_type') or ''} {desc}", re.I)
            )
            city = attr.get("city") or ""
            state = attr.get("state") or ""
            url = attr.get("full_url") or attr.get("short_url") or ""
            if not url:
                url = f"{PAGE_URL}?slug={attr.get('slug') or ''}"

            salary = attr.get("salary") or ""
            if not salary:
                lo = attr.get("initial_salary_range")
                hi = attr.get("final_salary_range")
                if lo and hi:
                    salary = f"R$ {lo} a R$ {hi}"

            job = Job(
                source=self.name,
                title=title.strip(),
                company=attr.get("company_name") or attr.get("customer_name") or "Daju",
                city=city,
                state=state,
                remote=remote,
                url=url,
                description=desc[:1200],
                salary=str(salary) if salary else "",
                published=parse_iso_date(attr.get("published_at")),
                raw={"id": row.get("id"), "work_type": attr.get("work_type")},
            )
            rows.append(classify(job, cfg))

        total = int((payload.get("meta") or {}).get("count") or len(payload.get("data") or []))
        detail = f"{total} vagas abertas na Daju"
        return self.result(rows, detail=detail, raw_count=total)
