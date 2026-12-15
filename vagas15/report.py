from __future__ import annotations

import csv
import html
import json
import os
from datetime import datetime
from typing import Iterable

from .filters import Config
from .models import Job, br_date, days_ago, norm
from .runner import RunResult

STATUS_LABEL = {
    "ok": "coletado",
    "empty": "sem vagas agora",
    "manual": "acesso direto",
    "blocked": "bloqueado",
    "error": "erro",
}
STATUS_CLASS = {
    "ok": "st-ok",
    "empty": "st-empty",
    "manual": "st-manual",
    "blocked": "st-warn",
    "error": "st-err",
}

# Ícones SVG inline (stroke = currentColor), sizeados pelo CSS via .ic
SVG_PIN = '<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 21s-7-5.4-7-11a7 7 0 1 1 14 0c0 5.6-7 11-7 11z"/><circle cx="12" cy="10" r="2.6"/></svg>'
SVG_STAR = '<svg class="ic" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2.6l2.9 5.9 6.5.9-4.7 4.6 1.1 6.5L12 17.4l-5.8 3.1 1.1-6.5L2.6 9.4l6.5-.9z"/></svg>'
SVG_ARROW = '<svg class="ic ic-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 12h15"/><path d="M14 6l6 6-6 6"/></svg>'
SVG_SEARCH = '<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20.5 20.5L16.7 16.7"/></svg>'
SVG_HOME = '<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 11.5L12 4l9 7.5"/><path d="M5.5 10v9.5h13V10"/><path d="M9.5 19.5v-5h5v5"/></svg>'
SVG_CLOCK = '<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.2 2"/></svg>'
SVG_SUN = '<svg class="ic ic-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M19.1 4.9l-1.4 1.4M6.3 17.7l-1.4 1.4"/></svg>'
SVG_MOON = '<svg class="ic ic-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.5 14.5A8.5 8.5 0 1 1 9.5 3.5a7 7 0 0 0 11 11z"/></svg>'
SVG_SHIELD = '<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l7 2.6V11c0 4.6-3 7.8-7 9.4C8 18.8 5 15.6 5 11V5.6z"/><path d="M9.3 12l2 2 3.6-4.2"/></svg>'
SVG_BRIEF = '<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="7.5" width="18" height="12.5" rx="2"/><path d="M8.5 7.5V6a2 2 0 0 1 2-2h3a2 2 0 0 1 2 2v1.5"/><path d="M3 13h18"/></svg>'
SVG_LAYERS = '<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 4.8-9 4.8-9-4.8z"/><path d="M3.6 12.6L12 17l8.4-4.4"/><path d="M3.6 17.2L12 21.6l8.4-4.4"/></svg>'
SVG_CHECK = '<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M8.5 12.3l2.4 2.4 4.6-5.2"/></svg>'
SVG_FUNNEL = '<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 5h16l-6.2 7.2v5.3L10 19.8v-7.6z"/></svg>'
SVG_BUILDING = '<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 21V5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v16"/><path d="M16 9h3a1 1 0 0 1 1 1v11"/><path d="M2.5 21h19"/><path d="M7.5 7h2M7.5 11h2M7.5 15h2M12 15h1.5"/></svg>'
SVG_SPARK = '<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l1.9 5.3L19.5 10l-5.6 1.9L12 17.5l-1.9-5.6L4.5 10l5.6-1.7z"/><path d="M19 15.5l.8 2.2 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8z"/></svg>'
SVG_INFO = '<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 11v5"/><path d="M12 8h.01"/></svg>'
SVG_CHEV = '<svg class="ic ic-chev" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9.5l6 6 6-6"/></svg>'


def esc(value) -> str:
    return html.escape(str(value or ""), quote=True)


def _source_label(run: RunResult, name: str) -> str:
    for _, res in run.results:
        if res.name == name:
            return res.label
    return name


def _age_tag(job: Job) -> str:
    if job.age_ok is True:
        return '<span class="tag ok">idade ok (15 anos)</span>'
    if job.age_ok is False:
        return f'<span class="tag bad">idade mín. {job.age_min}</span>'
    return '<span class="tag warn">confirmar idade</span>'


def _initials(job: Job) -> str:
    base = (job.company or job.title or "").strip()
    words = [w for w in base.replace("/", " ").split() if w]
    letters = "".join(w[0] for w in words[:2]).upper()
    return letters or "V"


def _hue(job: Job) -> int:
    text = norm(job.company or job.title or "vaga")
    return sum((i + 1) * ord(c) for i, c in enumerate(text)) % 360


def _render_job(job: Job, run: RunResult, idx: int = 0) -> str:
    src = _source_label(run, job.source)
    date = br_date(job.published)
    days = days_ago(job.published)
    when = ""
    if date:
        when = date
        if days is not None:
            when += " (hoje)" if days == 0 else f" (há {days} dia{'s' if days != 1 else ''})"

    is_new = job.uid in getattr(run, "new_uids", set())
    tags = []
    if is_new:
        tags.append('<span class="tag new">vaga nova</span>')
    if job.remote:
        tags.append('<span class="tag remote">home office</span>')
    if job.kind == "banco-talento":
        tags.append('<span class="tag pool">banco de talentos</span>')
    if job.salary:
        tags.append(f'<span class="tag sal">{esc(job.salary)}</span>')
    if when:
        tags.append(f'<span class="tag date">{esc(when)}</span>')
    tags.append(_age_tag(job))
    if job.school_note:
        tags.append(f'<span class="tag warn">{esc(job.school_note)}</span>')

    notes = "".join(f'<span class="tag note">{esc(n)}</span>' for n in job.notes if n)
    desc = (job.description or "").strip()
    if len(desc) > 240:
        desc = desc[:237].rstrip() + "…"

    classes = "job" + (" is-remote" if job.remote else "") + (" is-new" if is_new else "")
    return f"""
    <article class="{classes}" data-source="{esc(job.source)}" data-remote="{1 if job.remote else 0}"
             data-idx="{idx}" data-date="{esc(job.published or '')}" data-key="{esc(job.uid)}"
             data-title="{esc(norm(job.title + ' ' + job.company))}"
             data-text="{esc(norm(job.title + ' ' + job.company + ' ' + job.location + ' ' + job.description))}">
      <div class="job-head">
        <span class="avatar" style="--h:{_hue(job)}" aria-hidden="true">{esc(_initials(job))}</span>
        <div class="job-meta">
          <p class="company">{esc(job.company or 'Empresa não informada')}</p>
          <p class="job-sub">
            <span class="src">{esc(src)}</span>
            <span class="loc">{SVG_PIN}{esc(job.location)}</span>
          </p>
        </div>
        <button class="save-btn" type="button" data-key="{esc(job.uid)}" aria-pressed="false"
                aria-label="Salvar vaga: {esc(job.title)}" title="Salvar vaga">{SVG_STAR}</button>
      </div>
      <h3>{esc(job.title)}</h3>
      <div class="tags">{''.join(tags)}{notes}</div>
      {f'<p class="desc">{esc(desc)}</p>' if desc else ''}
      <div class="actions">
        <a class="btn" href="{esc(job.url)}" target="_blank" rel="noopener">
          <span>Ver vaga e candidatar-se</span>{SVG_ARROW}
        </a>
      </div>
    </article>
    """


def _render_sources(run: RunResult) -> str:
    blocks = []
    current_group = None
    rows = []
    for group, res in run.results:
        if group != current_group:
            if rows:
                blocks.append(
                    f'<div class="source-group"><h3>{esc(current_group)}</h3><div class="source-list">{"".join(rows)}</div></div>'
                )
            current_group = group
            rows = []
        cls = STATUS_CLASS.get(res.status, "st-empty")
        label = STATUS_LABEL.get(res.status, res.status)
        count = ""
        if res.status == "ok":
            count = f'<span class="count">{len(res.jobs)} vaga{"s" if len(res.jobs) != 1 else ""}</span>'
        rows.append(f"""
        <div class="source {cls}">
          <div class="source-main">
            <span class="dot"></span>
            <strong>{esc(res.label)}</strong>
            <span class="status s-{esc(res.status)}">{esc(label)}</span>
            {count}
          </div>
          <p>{esc(res.detail)}</p>
          <a class="source-link" href="{esc(res.link)}" target="_blank" rel="noopener" aria-label="Abrir {esc(res.label)} em nova guia">abrir fonte{SVG_ARROW}</a>
        </div>""")
    if rows:
        blocks.append(f'<div class="source-group"><h3>{esc(current_group)}</h3><div class="source-list">{"".join(rows)}</div></div>')
    return "".join(blocks)


def _render_excluded(run: RunResult) -> str:
    if not run.excluded_age:
        return ""
    items = "".join(
        f'<li><a href="{esc(j.url)}" target="_blank" rel="noopener">{esc(j.title)}</a>'
        f' — {esc(j.company or "empresa não informada")} · {esc(j.location)}'
        f' · <strong>idade mínima {j.age_min}</strong></li>'
        for j in run.excluded_age[:40]
    )
    return f"""
    <details class="excluded">
      <summary><span class="excluded-ic">{SVG_FUNNEL}</span><span>{len(run.excluded_age)} vaga(s) de aprendiz removida(s) pelo filtro de idade (pedem 16, 17 ou 18+ anos)</span>{SVG_CHEV}</summary>
      <ul>{items}</ul>
      <p class="muted">Use <code>--incluir-restritas</code> para mostrá-las mesmo assim.</p>
    </details>
    """


CSS_TEXT = r"""
:root{
  --bg:#e9eef9; --surface:#ffffff; --surface2:#f3f6ff; --surface3:#e2e9fb;
  --line:rgba(27,58,140,.15); --line2:rgba(27,58,140,.32);
  --ink:#15265e; --ink-soft:#33477f; --muted:#5d6f96; --faint:#8a99bd;
  --royal:#2456e6; --royal-dark:#173a9e; --royal-soft:#5b7cff;
  --coral:#ff6b57; --coral2:#ff8f5e;
  --blue:#2456e6; --green:#12805c; --amber-t:#9a6a00; --red:#e23a4b;
  --grad-cta:linear-gradient(92deg,#ff6b57,#ff8f5e);
  --grad-royal:linear-gradient(92deg,#2456e6,#5b7cff);
  --card-shadow:0 6px 20px rgba(23,58,158,.09);
  --card-shadow-hover:0 18px 40px rgba(23,58,158,.17),0 0 0 1px rgba(36,86,230,.22);
  --glow-a:rgba(36,86,230,.13); --glow-b:rgba(255,107,87,.12);
  --side-bg:linear-gradient(180deg,#1d3d9d 0%,#16286b 55%,#101f57 100%);
  --side-ink:#eef2ff; --side-muted:#a5b8ee; --side-line:rgba(255,255,255,.16);
  --side-panel:rgba(255,255,255,.09);
  --radius:20px;
  color-scheme:light;
}
[data-theme="dark"]{
  --bg:#0a1230; --surface:#131f4b; --surface2:#18265c; --surface3:#1e2f6e;
  --line:rgba(140,165,255,.20); --line2:rgba(140,165,255,.38);
  --ink:#eef1ff; --ink-soft:#c9d5fb; --muted:#a5b6e8; --faint:#7e92c9;
  --blue:#8aa6ff; --green:#3fe0a0; --amber-t:#ffc84a; --red:#ff6473;
  --card-shadow:0 10px 28px rgba(2,6,26,.45);
  --card-shadow-hover:0 20px 44px rgba(2,6,26,.6),0 0 0 1px rgba(255,107,87,.35);
  --glow-a:rgba(36,86,230,.28); --glow-b:rgba(255,107,87,.16);
  --side-bg:linear-gradient(180deg,#12215e 0%,#0c1845 60%,#081133 100%);
  color-scheme:dark;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{
  margin:0; color:var(--ink); line-height:1.55;
  background:
    radial-gradient(1000px 560px at 85% -5%, var(--glow-b), transparent 60%),
    radial-gradient(900px 560px at 30% -10%, var(--glow-a), transparent 60%),
    var(--bg);
  background-attachment:fixed;
  font-family:"Inter","Segoe UI",system-ui,-apple-system,sans-serif;
  -webkit-font-smoothing:antialiased;
}
::selection{background:rgba(255,107,87,.35)}
a{color:var(--blue)}
button{font:inherit}
:focus-visible{outline:2px solid var(--coral);outline-offset:2px;border-radius:8px}
.ic{width:16px;height:16px;flex:0 0 auto;vertical-align:-3px}
.skip{position:absolute;left:-9999px;top:0;background:var(--royal);color:#fff;
  padding:10px 16px;border-radius:0 0 12px 0;z-index:99}
.skip:focus{left:0}
h1,h2,h3{letter-spacing:-.02em}
code{background:var(--surface3);border:1px solid var(--line);padding:1px 7px;border-radius:7px;
  color:var(--royal-dark);font-family:ui-monospace,"Cascadia Code",Consolas,monospace;font-size:.86em}
[data-theme="dark"] code{color:var(--blue)}
.muted{color:var(--muted)}
[hidden]{display:none!important}
/* ---------- layout geral: sidebar + conteúdo ---------- */
.layout{display:flex;align-items:flex-start;max-width:1440px;margin:0 auto}
.sidebar{
  position:sticky;top:0;width:312px;flex:0 0 312px;height:100vh;height:100dvh;
  overflow-y:auto;overscroll-behavior:contain;
  background:var(--side-bg);color:var(--side-ink);
  padding:26px 22px 22px;display:flex;flex-direction:column;gap:20px;
  scrollbar-width:thin;scrollbar-color:rgba(255,255,255,.35) transparent;
}
body:has(> #livebar) .sidebar{top:49px;height:calc(100dvh - 49px)}
.sidebar::-webkit-scrollbar{width:6px}
.sidebar::-webkit-scrollbar-thumb{background:rgba(255,255,255,.3);border-radius:99px}
.content{flex:1;min-width:0;padding:34px 34px 60px}
.side-sec-label{font-size:11px;font-weight:800;letter-spacing:.14em;text-transform:uppercase;
  color:var(--side-muted);margin:0 0 9px}
/* marca na sidebar */
.brand{display:flex;align-items:center;gap:12px;text-decoration:none;color:var(--side-ink)}
.brand-mark{
  width:47px;height:47px;border-radius:14px;display:grid;place-items:center;flex:0 0 auto;
  background:var(--grad-cta);color:#fff;font-weight:900;font-size:19px;letter-spacing:-.03em;
  box-shadow:0 10px 24px rgba(255,107,87,.42);transform:rotate(-3deg);
}
.brand-text{display:flex;flex-direction:column;line-height:1.14;font-weight:800;font-size:19px}
.brand-text em{color:#ffb59d;font-style:normal}
.brand-text small{font-size:10px;font-weight:600;letter-spacing:.13em;text-transform:uppercase;color:var(--side-muted)}
/* busca na sidebar */
.search-box{display:flex;align-items:center;gap:10px;background:var(--side-panel);
  border:1px solid var(--side-line);border-radius:14px;padding:0 8px 0 14px;transition:.2s}
.search-box:focus-within{border-color:var(--coral);box-shadow:0 0 0 4px rgba(255,107,87,.25)}
.search-box .ic{color:var(--side-muted);width:19px;height:19px}
.search-box input{flex:1;min-width:0;background:transparent;border:0;color:#fff;
  padding:13px 2px;font-size:15px;outline:none;font-family:inherit;width:100%}
.search-box input::placeholder{color:var(--side-muted)}
kbd{font-family:inherit;font-size:11px;color:var(--side-muted);border:1px solid var(--side-line);
  border-bottom-width:2px;border-radius:6px;padding:2px 7px;background:rgba(255,255,255,.07)}
/* filtros na sidebar */
.toggle{display:flex;align-items:center;gap:9px;width:100%;text-align:left;cursor:pointer;
  background:var(--side-panel);border:1px solid var(--side-line);color:var(--side-ink);
  border-radius:13px;padding:11px 14px;font-size:13.5px;font-weight:650;transition:.18s}
.toggle:hover{border-color:rgba(255,255,255,.4);transform:translateX(2px)}
.toggle .ic{width:17px;height:17px;color:var(--side-muted)}
.toggle.active{background:var(--grad-cta);border-color:transparent;color:#fff;box-shadow:0 8px 20px rgba(255,107,87,.35)}
.toggle.active .ic{color:#fff}
.count-pill{margin-left:auto;font-size:11px;font-weight:800;background:rgba(255,255,255,.14);
  border-radius:999px;padding:2px 9px;color:var(--side-ink)}
.toggle.active .count-pill{background:rgba(255,255,255,.26)}
.side-stack{display:flex;flex-direction:column;gap:8px}
.sort-box{display:flex;flex-direction:column;gap:7px;font-size:13px;font-weight:650;color:var(--side-muted)}
.sort-box select{background:var(--side-panel);color:var(--side-ink);border:1px solid var(--side-line);
  border-radius:12px;padding:11px 12px;font-size:13.5px;font-weight:600;cursor:pointer;outline:none;
  font-family:inherit;width:100%}
.sort-box select:focus{border-color:var(--coral)}
.sort-box option{color:#15265e;background:#fff}
.chip{display:flex;align-items:center;gap:8px;width:100%;text-align:left;cursor:pointer;
  background:transparent;border:1px solid transparent;color:var(--side-muted);
  border-radius:11px;padding:8px 12px;font-size:13.5px;font-weight:600;transition:.16s}
.chip:hover{background:var(--side-panel);color:var(--side-ink)}
.chip.active{background:rgba(255,255,255,.14);border-color:var(--side-line);color:#fff}
.chip-n{margin-left:auto;font-size:11px;font-weight:800;background:rgba(255,255,255,.13);
  border-radius:999px;padding:2px 9px;color:var(--side-ink)}
.chip#clear{color:#ffb59d;border:1px dashed rgba(255,181,157,.45);justify-content:center;margin-top:4px}
.chip#clear:hover{background:rgba(255,107,87,.16)}
.chip#clear .chip-n{display:none}
.result-count{font-size:13px;font-weight:650;color:var(--side-muted)}
.result-count b{color:#ffb59d}
.side-foot{margin-top:auto;display:flex;flex-direction:column;gap:10px;padding-top:16px;
  border-top:1px solid var(--side-line)}
.updated{display:flex;align-items:center;gap:8px;font-size:12.5px;color:var(--side-muted)}
.updated .ic{color:#7ddba8}
.theme-btn{display:flex;align-items:center;gap:9px;cursor:pointer;width:100%;
  background:var(--side-panel);border:1px solid var(--side-line);color:var(--side-ink);
  border-radius:12px;padding:10px 14px;font-size:13px;font-weight:650;transition:.18s}
.theme-btn:hover{border-color:var(--coral)}
.theme-btn .ic{width:17px;height:17px;color:#ffb59d}
.theme-btn .ic-sun{display:none}
[data-theme="dark"] .theme-btn .ic-sun{display:block}
[data-theme="dark"] .theme-btn .ic-moon{display:none}
/* ---------- cabeçalho do conteúdo ---------- */
.badge{display:inline-flex;align-items:center;gap:9px;font-size:11.5px;font-weight:750;
  letter-spacing:.13em;text-transform:uppercase;color:var(--royal-dark);
  border:1px solid rgba(36,86,230,.32);background:rgba(36,86,230,.09);
  padding:7px 14px;border-radius:999px}
[data-theme="dark"] .badge{color:var(--blue)}
.badge-dot{width:8px;height:8px;border-radius:50%;background:var(--coral);
  box-shadow:0 0 10px rgba(255,107,87,.9);animation:pulse 2s infinite}
@keyframes pulse{50%{opacity:.35}}
.content-head h1{font-size:clamp(32px,3.6vw,48px);line-height:1.06;margin:18px 0 12px;
  font-weight:900;max-width:20ch;color:var(--ink)}
.content-head h1 em{font-style:normal;background:var(--grad-cta);
  -webkit-background-clip:text;background-clip:text;color:transparent}
.content-head h1 .h1-sub{background:var(--grad-royal);
  -webkit-background-clip:text;background-clip:text;color:transparent}
.lead{color:var(--muted);max-width:66ch;margin:0 0 24px;font-size:15.5px}
.lead strong{color:var(--ink)}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}
.stat{display:flex;align-items:center;gap:13px;background:var(--surface);
  border:1px solid var(--line);border-radius:16px;padding:15px 17px;box-shadow:var(--card-shadow);
  transition:transform .22s ease,border-color .22s ease}
.stat:hover{transform:translateY(-3px);border-color:var(--line2)}
.stat-ic{width:42px;height:42px;border-radius:12px;display:grid;place-items:center;flex:0 0 auto}
.stat-ic .ic{width:21px;height:21px}
.stat-ic.c1{background:rgba(36,86,230,.13);color:var(--royal)}
.stat-ic.c2{background:rgba(255,107,87,.15);color:var(--coral)}
.stat-ic.c3{background:rgba(91,124,255,.16);color:var(--royal-soft)}
.stat-ic.c4{background:rgba(18,160,110,.14);color:var(--green)}
.stat-ic.c5{background:rgba(255,176,46,.16);color:var(--amber-t)}
.stat b{display:block;font-size:24px;line-height:1.1;letter-spacing:-.02em;color:var(--ink)}
.stat span{font-size:11px;color:var(--muted);font-weight:650;letter-spacing:.05em;text-transform:uppercase}
.content-main{padding-top:22px}
.notice{display:flex;gap:14px;border:1px solid rgba(255,176,46,.45);border-left:5px solid #ffb02e;
  background:linear-gradient(180deg,#fff8e6,#fff3d6);color:#4c3a08;
  padding:16px 19px;border-radius:16px;font-size:14px;margin:0 0 26px;box-shadow:var(--card-shadow)}
[data-theme="dark"] .notice{background:linear-gradient(180deg,rgba(255,176,46,.13),rgba(255,176,46,.07));color:#f4e7c4}
.notice .ic{width:23px;height:23px;color:#d98a00;margin-top:1px}
.notice strong{color:#9a6a00}
[data-theme="dark"] .notice strong{color:var(--amber-t)}
/* ---------- grade e cards ---------- */
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(330px,1fr));gap:16px}
.job{position:relative;display:flex;flex-direction:column;gap:9px;overflow:hidden;
  background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:19px;
  box-shadow:var(--card-shadow);transition:transform .22s ease,border-color .22s ease,box-shadow .22s ease}
.job::before{content:"";position:absolute;inset:0 0 auto 0;height:4px;
  background:linear-gradient(90deg,var(--royal),var(--coral));
  transform:scaleX(0);transform-origin:left;transition:transform .3s ease}
.job:hover{transform:translateY(-4px);border-color:var(--line2);box-shadow:var(--card-shadow-hover)}
.job:hover::before{transform:scaleX(1)}
.job:focus-within{border-color:var(--line2);box-shadow:var(--card-shadow-hover)}
.job-head{display:flex;align-items:center;gap:11px}
.avatar{width:44px;height:44px;border-radius:13px;flex:0 0 auto;display:grid;place-items:center;
  font-weight:800;font-size:15px;letter-spacing:.02em;
  background:hsl(var(--h,225) 80% 92%);color:hsl(var(--h,225) 65% 38%);
  border:1px solid hsl(var(--h,225) 70% 78%)}
[data-theme="dark"] .avatar{background:hsl(var(--h,225) 70% 32% / .55);color:hsl(var(--h,225) 90% 78%);
  border-color:hsl(var(--h,225) 80% 55% / .5)}
.job-meta{min-width:0;flex:1}
.company{margin:0;font-weight:700;font-size:14.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:var(--ink)}
.job-sub{margin:2px 0 0;display:flex;align-items:center;gap:7px;flex-wrap:wrap;font-size:12px;color:var(--muted)}
.src{color:var(--blue);font-weight:750;text-transform:uppercase;letter-spacing:.07em;font-size:11px}
.loc{display:inline-flex;align-items:center;gap:3px}
.loc .ic{width:13px;height:13px;color:var(--faint)}
.save-btn{width:36px;height:36px;flex:0 0 auto;border-radius:11px;display:grid;place-items:center;
  background:var(--surface2);border:1px solid var(--line);color:var(--faint);cursor:pointer;transition:.18s}
.save-btn:hover{color:var(--coral);border-color:rgba(255,107,87,.55);transform:translateY(-1px)}
.save-btn .ic{width:17px;height:17px}
.save-btn.saved{color:var(--coral);border-color:rgba(255,107,87,.65);background:rgba(255,107,87,.13)}
.job h3{margin:3px 0 0;font-size:18.5px;line-height:1.28;font-weight:750;color:var(--ink)}
.tags{display:flex;flex-wrap:wrap;gap:6px;margin:2px 0}
.tag{font-size:11px;font-weight:650;padding:4px 10px;border-radius:999px;
  border:1px solid var(--line);color:var(--muted);background:var(--surface2)}
.tag.new{color:#fff;background:var(--grad-cta);border-color:transparent;font-weight:800;
  animation:newGlow 2.4s infinite}
@keyframes newGlow{50%{box-shadow:0 0 0 5px rgba(255,107,87,.22)}}
.tag.remote{color:var(--coral);border-color:rgba(255,107,87,.5);background:rgba(255,107,87,.11)}
.tag.pool{color:var(--blue);border-color:rgba(36,86,230,.4);background:rgba(36,86,230,.09)}
.tag.ok{color:var(--green);border-color:rgba(18,160,110,.4);background:rgba(18,160,110,.09)}
.tag.warn{color:var(--amber-t);border-color:rgba(255,176,46,.5);background:rgba(255,176,46,.10)}
.tag.bad{color:var(--red);border-color:rgba(226,58,75,.45);background:rgba(226,58,75,.08)}
.tag.sal{color:var(--green);font-weight:750}
.tag.date{color:var(--faint)}
.tag.note{font-style:italic}
.desc{color:var(--muted);font-size:13.5px;margin:2px 0 0;
  display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.actions{margin-top:auto;padding-top:12px}
.btn{display:flex;align-items:center;justify-content:center;gap:9px;text-decoration:none;
  font-weight:750;font-size:14px;color:#fff;background:var(--grad-cta);
  padding:12px 16px;border-radius:13px;box-shadow:0 10px 22px rgba(255,107,87,.32);transition:.2s}
.btn:hover{filter:brightness(1.06);transform:translateY(-1px);box-shadow:0 14px 28px rgba(255,107,87,.4)}
.btn .ic-arrow{transition:transform .2s}
.btn:hover .ic-arrow{transform:translateX(4px)}
/* ---------- estados vazios ---------- */
.empty-state,.no-results{border:1.5px dashed var(--line2);border-radius:var(--radius);
  padding:42px 26px;text-align:center;color:var(--muted);margin-top:6px;background:var(--surface)}
.empty-state h2,.no-results h2{color:var(--ink);margin:14px 0 8px;font-size:23px}
.empty-state p,.no-results p{max-width:56ch;margin:0 auto 10px;font-size:14.5px}
.empty-ic{width:62px;height:62px;margin:0 auto;border-radius:19px;display:grid;place-items:center;
  background:rgba(36,86,230,.11);color:var(--royal);border:1px solid rgba(36,86,230,.3)}
.empty-ic .ic{width:29px;height:29px}
.btn-ghost{display:inline-flex;align-items:center;gap:8px;margin-top:14px;cursor:pointer;
  background:var(--surface2);border:1px solid var(--line2);color:var(--ink);font-weight:700;
  font-size:13.5px;border-radius:999px;padding:10px 18px;transition:.18s}
.btn-ghost:hover{border-color:var(--coral);color:var(--coral);transform:translateY(-1px)}
/* ---------- removidas por idade ---------- */
.excluded{margin:28px 0 0;border:1px solid rgba(226,58,75,.35);border-radius:16px;
  padding:6px 18px;background:rgba(226,58,75,.05)}
.excluded summary{display:flex;align-items:center;gap:11px;cursor:pointer;color:var(--red);
  font-weight:650;font-size:14px;padding:11px 0;list-style:none}
.excluded summary::-webkit-details-marker{display:none}
.excluded summary .ic-chev{margin-left:auto;transition:transform .25s}
.excluded[open] summary .ic-chev{transform:rotate(180deg)}
.excluded-ic{display:grid;place-items:center;width:32px;height:32px;border-radius:10px;flex:0 0 auto;
  background:rgba(226,58,75,.12);color:var(--red)}
.excluded ul{margin:6px 0 4px;padding-left:20px;color:var(--muted);font-size:14px}
.excluded li{margin:5px 0}
.excluded li a{color:var(--ink);font-weight:600}
.excluded p{font-size:13px}
/* ---------- fontes ---------- */
.sec-head{margin:46px 0 18px}
.eyebrow{margin:0 0 5px;font-size:11.5px;font-weight:800;letter-spacing:.15em;
  text-transform:uppercase;color:var(--coral)}
.sec-head h2{font-size:29px;margin:0 0 7px;font-weight:850;color:var(--ink)}
.sec-head .sec-sub{color:var(--muted);margin:0;max-width:70ch;font-size:14.5px}
.source-group{margin-bottom:24px}
.source-group>h3{font-size:12.5px;color:var(--royal-dark);text-transform:uppercase;
  letter-spacing:.12em;margin:20px 0 11px}
[data-theme="dark"] .source-group>h3{color:var(--blue)}
.source-list{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px}
.source{border:1px solid var(--line);border-radius:16px;padding:16px 18px;
  background:var(--surface);box-shadow:var(--card-shadow);transition:transform .2s,border-color .2s}
.source:hover{transform:translateY(-2px);border-color:var(--line2)}
.source-main{display:flex;align-items:center;gap:9px;flex-wrap:wrap}
.source-main strong{font-size:15px;color:var(--ink)}
.source .dot{width:9px;height:9px;border-radius:50%;background:var(--faint);flex:0 0 auto}
.source.st-ok .dot{background:#18a06e;box-shadow:0 0 9px rgba(24,160,110,.7)}
.source.st-manual .dot{background:var(--royal);box-shadow:0 0 9px rgba(36,86,230,.6)}
.source.st-warn .dot{background:#ffb02e}
.source.st-err .dot{background:var(--red)}
.status{font-size:11px;font-weight:700;color:var(--muted);border:1px solid var(--line);
  padding:3px 10px;border-radius:999px;background:var(--surface2)}
.status.s-ok{color:var(--green);border-color:rgba(18,160,110,.45)}
.status.s-manual{color:var(--blue);border-color:rgba(36,86,230,.45)}
.status.s-blocked{color:var(--amber-t);border-color:rgba(255,176,46,.55)}
.status.s-error{color:var(--red);border-color:rgba(226,58,75,.45)}
.count{font-size:12px;font-weight:800;color:var(--green)}
.source p{color:var(--muted);font-size:13px;margin:9px 0 11px}
.source-link{display:inline-flex;align-items:center;gap:6px;font-size:13px;font-weight:700;
  text-decoration:none;border:1px solid var(--line);border-radius:999px;padding:6px 13px;
  color:var(--royal-dark);transition:.18s}
[data-theme="dark"] .source-link{color:var(--blue)}
.source-link:hover{border-color:var(--coral);color:var(--coral);background:rgba(255,107,87,.08)}
.source-link .ic{width:14px;height:14px;transition:transform .18s}
.source-link:hover .ic{transform:translateX(3px)}
/* ---------- como funciona ---------- */
.howto{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:14px;margin-top:8px}
.howto .box{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);
  padding:21px;box-shadow:var(--card-shadow);transition:transform .2s,border-color .2s}
.howto .box:hover{transform:translateY(-3px);border-color:var(--line2)}
.howto .box-head{display:flex;align-items:center;gap:11px;margin-bottom:9px}
.box-ic{width:40px;height:40px;border-radius:12px;display:grid;place-items:center;flex:0 0 auto}
.box-ic .ic{width:20px;height:20px}
.box-ic.b1{background:rgba(36,86,230,.13);color:var(--royal)}
.box-ic.b2{background:rgba(255,107,87,.15);color:var(--coral)}
.box-ic.b3{background:rgba(18,160,110,.14);color:var(--green)}
.howto h3{margin:0;font-size:17.5px;color:var(--ink)}
.howto p{color:var(--muted);font-size:14px;margin:0 0 8px}
.howto ul{margin:0;padding:0;list-style:none}
.howto li{position:relative;color:var(--muted);font-size:14px;padding-left:19px;margin:7px 0}
.howto li::before{content:"›";position:absolute;left:3px;top:0;color:var(--coral);font-weight:800}
.howto li a{color:var(--ink);font-weight:600}
.howto li strong{color:var(--ink)}
.content-footer{border-top:1px solid var(--line);margin-top:44px;padding-top:22px;
  color:var(--muted);font-size:12.5px;display:flex;flex-wrap:wrap;gap:8px 22px;align-items:center}
.content-footer .brand-mini{display:inline-flex;align-items:center;gap:8px;color:var(--ink);font-weight:800}
.content-footer .brand-mark{width:27px;height:27px;border-radius:8px;font-size:11px;box-shadow:none}
/* ---------- responsivo: sidebar vira topo ---------- */
@media (max-width:1023px){
  .layout{flex-direction:column}
  .sidebar{position:static;width:100%;flex:none;height:auto;overflow:visible;
    padding:20px 18px;border-radius:0 0 24px 24px}
  body:has(> #livebar) .sidebar{height:auto}
  .side-row{display:grid;grid-template-columns:1fr 1fr;gap:8px}
  .side-chips{display:flex;gap:6px;overflow-x:auto;padding-bottom:6px;scrollbar-width:thin}
  .side-chips .chip{width:auto;flex:0 0 auto}
  .side-chips .chip-n{margin-left:0}
  .side-foot{flex-direction:row;align-items:center;flex-wrap:wrap}
  .theme-btn{flex:1 1 auto;width:auto}
  .content{width:100%;padding:26px 18px 50px}
  .grid{grid-template-columns:repeat(auto-fill,minmax(300px,1fr))}
}
@media (max-width:560px){
  .grid{grid-template-columns:1fr}
  .source-list{grid-template-columns:1fr}
  .side-row .toggle{justify-content:center}
  .side-row .sort-box{grid-column:1/-1}
  .content-head h1{font-size:33px}
  .badge{font-size:10px;letter-spacing:.09em;padding:7px 11px}
  .notice{flex-direction:column;gap:8px}
}
@media (prefers-reduced-motion:reduce){
  *,*::before,*::after{animation:none!important;transition:none!important;scroll-behavior:auto!important}
}
"""

JS_TEXT = r"""
(function () {
  "use strict";
  var root = document.documentElement;

  /* tema claro/escuro */
  var themeBtn = document.getElementById('theme-toggle');
  function syncThemeBtn() {
    if (!themeBtn) return;
    var dark = root.dataset.theme === 'dark';
    themeBtn.setAttribute('aria-pressed', dark ? 'true' : 'false');
    themeBtn.setAttribute('aria-label', dark ? 'Ativar modo claro' : 'Ativar modo escuro');
    themeBtn.title = dark ? 'Modo claro' : 'Modo escuro';
    var lbl = themeBtn.querySelector('.theme-label');
    if (lbl) lbl.textContent = dark ? 'Modo claro' : 'Modo escuro';
  }
  if (themeBtn) {
    themeBtn.addEventListener('click', function () {
      var next = root.dataset.theme === 'dark' ? 'light' : 'dark';
      root.dataset.theme = next;
      try { localStorage.setItem('vagas15-theme', next); } catch (e) {}
      syncThemeBtn();
    });
  }
  syncThemeBtn();

  var grid = document.getElementById('jobs');
  if (!grid) return;
  var cards = Array.prototype.slice.call(grid.querySelectorAll('.job'));
  var q = document.getElementById('q');
  var onlyRemote = document.getElementById('only-remote');
  var onlySaved = document.getElementById('only-saved');
  var chips = Array.prototype.slice.call(document.querySelectorAll('.chip[data-filter]'));
  var clearBtn = document.getElementById('clear');
  var sortSel = document.getElementById('sort');
  var counter = document.getElementById('result-count');
  var savedCountEl = document.getElementById('saved-n');
  var noResults = document.getElementById('no-results');
  var activeSource = null;

  function normText(s) {
    return String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
  }
  function storageGet(key, fallback) {
    try {
      var v = localStorage.getItem(key);
      return v ? JSON.parse(v) : fallback;
    } catch (e) { return fallback; }
  }
  function storageSet(key, value) {
    try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) {}
  }

  /* vagas salvas (favoritas) */
  var saved = {};
  storageGet('vagas15-salvas', []).forEach(function (k) { saved[k] = true; });
  function refreshSavedUI() {
    var n = 0;
    cards.forEach(function (card) {
      var key = card.dataset.key;
      var isSaved = !!saved[key];
      if (isSaved) n++;
      var btn = card.querySelector('.save-btn');
      if (btn) {
        btn.classList.toggle('saved', isSaved);
        btn.setAttribute('aria-pressed', isSaved ? 'true' : 'false');
        btn.title = isSaved ? 'Remover das salvas' : 'Salvar vaga';
      }
    });
    if (savedCountEl) savedCountEl.textContent = String(n);
    return n;
  }
  cards.forEach(function (card) {
    var btn = card.querySelector('.save-btn');
    if (!btn) return;
    btn.addEventListener('click', function () {
      var key = card.dataset.key;
      if (saved[key]) { delete saved[key]; } else { saved[key] = true; }
      storageSet('vagas15-salvas', Object.keys(saved));
      refreshSavedUI();
      apply();
    });
  });

  function plural(n, label) { return n === 1 ? label : label + 's'; }

  function apply() {
    var term = normText((q.value || '').trim());
    var remote = onlyRemote.classList.contains('active');
    var savedOnly = onlySaved.classList.contains('active');
    var visible = 0;
    cards.forEach(function (card) {
      var ok = true;
      if (term && normText(card.dataset.text).indexOf(term) === -1) ok = false;
      if (remote && card.dataset.remote !== '1') ok = false;
      if (savedOnly && !saved[card.dataset.key]) ok = false;
      if (activeSource && card.dataset.source !== activeSource) ok = false;
      card.style.display = ok ? '' : 'none';
      if (ok) visible++;
    });
    if (counter) {
      if (!cards.length) {
        counter.textContent = 'Nenhuma vaga no momento';
      } else if (visible === cards.length) {
        counter.innerHTML = '<b>' + visible + '</b> ' + plural(visible, 'vaga');
      } else {
        counter.innerHTML = '<b>' + visible + '</b> de ' + cards.length + ' ' + plural(cards.length, 'vaga');
      }
    }
    if (noResults) noResults.hidden = !(cards.length && visible === 0);
    onlyRemote.setAttribute('aria-pressed', remote ? 'true' : 'false');
    onlySaved.setAttribute('aria-pressed', savedOnly ? 'true' : 'false');
    if (clearBtn) clearBtn.classList.toggle('active', !activeSource);
  }

  function clearFilters() {
    activeSource = null;
    chips.forEach(function (c) { c.classList.remove('active'); });
    q.value = '';
    onlyRemote.classList.remove('active');
    onlySaved.classList.remove('active');
    apply();
  }

  function applySort() {
    var mode = sortSel ? sortSel.value : 'padrao';
    var sorted = cards.slice();
    if (mode === 'recentes') {
      sorted.sort(function (a, b) {
        var da = a.dataset.date || '', db = b.dataset.date || '';
        if (!da && !db) return 0;
        if (!da) return 1;
        if (!db) return -1;
        return db.localeCompare(da);
      });
    } else if (mode === 'az') {
      sorted.sort(function (a, b) {
        return (a.dataset.title || '').localeCompare(b.dataset.title || '', 'pt-BR');
      });
    } else {
      sorted.sort(function (a, b) {
        return (parseInt(a.dataset.idx, 10) || 0) - (parseInt(b.dataset.idx, 10) || 0);
      });
    }
    sorted.forEach(function (card) { grid.appendChild(card); });
  }

  q.addEventListener('input', apply);
  onlyRemote.addEventListener('click', function () {
    onlyRemote.classList.toggle('active');
    apply();
  });
  onlySaved.addEventListener('click', function () {
    onlySaved.classList.toggle('active');
    apply();
  });
  chips.forEach(function (chip) {
    chip.addEventListener('click', function () {
      activeSource = activeSource === chip.dataset.filter ? null : chip.dataset.filter;
      chips.forEach(function (c) { c.classList.toggle('active', c.dataset.filter === activeSource); });
      apply();
    });
  });
  if (clearBtn) clearBtn.addEventListener('click', clearFilters);
  document.querySelectorAll('.js-clear').forEach(function (btn) {
    btn.addEventListener('click', clearFilters);
  });
  if (sortSel) sortSel.addEventListener('change', applySort);

  document.addEventListener('keydown', function (e) {
    var tag = (e.target && e.target.tagName) || '';
    if (e.key === '/' && tag !== 'INPUT' && tag !== 'TEXTAREA' && tag !== 'SELECT') {
      e.preventDefault();
      q.focus();
    }
  });

  refreshSavedUI();
  apply();
})();
"""

THEME_INIT = (
    "<script>(function(){try{var t=localStorage.getItem('vagas15-theme');"
    "if(t){document.documentElement.dataset.theme=t;}}catch(e){}})();</script>"
)

FAVICON = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
    "%3Crect width='64' height='64' rx='14' fill='%23ff6b57'/%3E"
    "%3Ctext x='32' y='43' font-family='Arial,sans-serif' font-size='28' font-weight='900' "
    "fill='%23ffffff' text-anchor='middle'%3E15%3C/text%3E%3C/svg%3E"
)


def render_html(run: RunResult) -> str:
    cfg = run.cfg
    jobs = run.jobs
    remote_count = sum(1 for j in jobs if j.remote)
    ok_sources = sum(1 for _, r in run.results if r.status == "ok")
    generated = run.generated_at.strftime("%d/%m/%Y %H:%M")

    source_counts: dict[str, int] = {}
    for j in jobs:
        source_counts[j.source] = source_counts.get(j.source, 0) + 1

    chips = []
    seen = set()
    for j in jobs:
        if j.source in seen:
            continue
        seen.add(j.source)
        chips.append(
            f'<button class="chip" data-filter="{esc(j.source)}" type="button">'
            f'{esc(_source_label(run, j.source))}'
            f'<span class="chip-n">{source_counts[j.source]}</span></button>'
        )

    cards = "".join(_render_job(j, run, i) for i, j in enumerate(jobs))
    empty = "" if jobs else f"""
      <div class="empty-state">
        <div class="empty-ic">{SVG_SEARCH}</div>
        <h2>Nenhuma vaga passou pelos filtros agora</h2>
        <p>Isso pode acontecer: aprendizagem tem poucas vagas por cidade e muitas pedem 18+.
        Abra os links das fontes abaixo e refaça a busca em alguns dias.</p>
        <p>Dica: rode com <code>--proximas</code> para incluir cidades num raio de ~100 km.</p>
      </div>
    """

    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="Vagas de Jovem Aprendiz para 15 anos em Ponta Grossa/PR e home office, com filtro de idade.">
<meta name="theme-color" content="#1d3d9d">
<link rel="icon" href="{FAVICON}">
<title>Vagas 15 · Ponta Grossa e home office</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap" rel="stylesheet">
{THEME_INIT}
<style>{CSS_TEXT}</style>
</head>
<body id="top">
<a class="skip" href="#jobs">Ir para as vagas</a>
<div class="layout">
<aside class="sidebar" aria-label="Buscar e filtrar vagas">
  <a class="brand" href="#top" aria-label="Vagas 15 — voltar ao topo">
    <span class="brand-mark" aria-hidden="true">15</span>
    <span class="brand-text"><span>Vagas <em>15</em></span><small>Jovem Aprendiz · PG + remoto</small></span>
  </a>
  <section aria-label="Buscar vagas">
    <p class="side-sec-label">Buscar</p>
    <label class="search-box">{SVG_SEARCH}
      <input id="q" type="search" placeholder="Buscar vagas…" aria-label="Buscar vagas por cargo, empresa ou palavra-chave" autocomplete="off">
      <kbd aria-hidden="true">/</kbd>
    </label>
  </section>
  <section aria-label="Filtros">
    <p class="side-sec-label">Filtros</p>
    <div class="side-stack side-row">
      <button class="toggle" id="only-remote" type="button" aria-pressed="false">{SVG_HOME}Só home office</button>
      <button class="toggle" id="only-saved" type="button" aria-pressed="false">{SVG_STAR}Salvas<span class="count-pill" id="saved-n">0</span></button>
      <label class="sort-box">Ordenar
        <select id="sort" aria-label="Ordenar vagas">
          <option value="padrao">Padrão</option>
          <option value="recentes">Mais recentes</option>
          <option value="az">A–Z</option>
        </select>
      </label>
    </div>
  </section>
  <section aria-label="Filtrar por fonte">
    <p class="side-sec-label">Fonte</p>
    <div class="side-chips">
      {''.join(chips)}
      <button class="chip active" id="clear" type="button">Todas</button>
    </div>
    <p class="result-count" id="result-count" role="status" aria-live="polite"></p>
  </section>
  <div class="side-foot">
    <span class="updated">{SVG_CLOCK} Atualizado em {esc(generated)}</span>
    <button class="theme-btn" id="theme-toggle" type="button" aria-pressed="false" aria-label="Ativar modo escuro" title="Modo escuro">{SVG_SUN}{SVG_MOON}<span class="theme-label">Modo escuro</span></button>
  </div>
</aside>
<div class="content">
<header class="content-head">
  <span class="badge"><span class="badge-dot"></span>Jovem Aprendiz · 15 anos · Ponta Grossa/PR + home office</span>
  <h1>Vagas para <em>15 anos</em> em Ponta Grossa <span class="h1-sub">e home office</span></h1>
  <p class="lead">Varredura de {esc(cfg.city)}/{esc(cfg.uf)} e vagas remotas nas entidades de aprendizagem,
  sites de emprego e portais das empresas. Só entram vagas de <strong>aprendiz</strong>, com filtro de
  idade para 15 anos — e selo de <strong>vaga nova</strong> no que apareceu na última atualização.</p>
  <div class="stats">
    <div class="stat"><span class="stat-ic c1">{SVG_BRIEF}</span><div><b>{len(jobs)}</b><span>vagas encontradas</span></div></div>
    <div class="stat"><span class="stat-ic c2">{SVG_HOME}</span><div><b>{remote_count}</b><span>home office</span></div></div>
    <div class="stat"><span class="stat-ic c3">{SVG_LAYERS}</span><div><b>{len(run.results)}</b><span>fontes consultadas</span></div></div>
    <div class="stat"><span class="stat-ic c4">{SVG_CHECK}</span><div><b>{ok_sources}</b><span>com vagas agora</span></div></div>
    <div class="stat"><span class="stat-ic c5">{SVG_FUNNEL}</span><div><b>{len(run.excluded_age)}</b><span>removidas por idade</span></div></div>
  </div>
</header>
<main class="content-main">
  <div class="notice">
    {SVG_SHIELD}
    <p style="margin:0"><strong>Aos 15 anos, a contratação só pode ser como Jovem Aprendiz</strong> (Lei 10.097/2000):
    contrato de aprendizagem, 14 a 24 anos, com escola e curso de formação. Estágio exige 16 anos e
    trabalho comum exige 16+ (e não pode ser insalubre/noturno). Confirme idade, escolaridade e
    horário no anúncio antes de se candidatar. Os links levam ao site original.</p>
  </div>


  <section id="jobs" class="grid" aria-label="Lista de vagas">
    {cards}
  </section>
  <div id="no-results" class="no-results" hidden>
    <div class="empty-ic">{SVG_SEARCH}</div>
    <h2>Nada com esses filtros</h2>
    <p>Nenhuma vaga combina com a busca e os filtros atuais. Tente outra palavra-chave ou limpe os filtros.</p>
    <button class="btn-ghost js-clear" type="button">Limpar filtros</button>
  </div>
  {empty}
  {_render_excluded(run)}

  <section class="sources">
    <div class="sec-head">
      <p class="eyebrow">Transparência</p>
      <h2>Fontes consultadas</h2>
      <p class="sec-sub">O que foi coletado em cada fonte, o que está sem vagas agora e o que só pode ser
      acessado pelo navegador — sempre com o link direto para você conferir na origem.</p>
    </div>
    {_render_sources(run)}
  </section>

  <section class="howto" aria-label="Como participar">
    <div class="box">
      <div class="box-head"><span class="box-ic b1">{SVG_BUILDING}</span><h3>Entidades de aprendizagem</h3></div>
      <ul>
        <li><a href="https://portal.ciee.org.br/quero-uma-vaga/" target="_blank" rel="noopener">CIEE/PR</a> — vitrine + cadastro</li>
        <li><a href="https://www.pr.senac.br/aprendizagem/quero-ser-aprendiz" target="_blank" rel="noopener">Senac PR</a> — “Quero ser Aprendiz”</li>
        <li><a href="https://app.hunterhero.io/ats/site/espro/candidates/registration" target="_blank" rel="noopener">ESPRO</a> — banco de talentos</li>
        <li><a href="https://empregabrasil.mte.gov.br/" target="_blank" rel="noopener">Emprega Brasil</a> — Agência do Trabalhador</li>
      </ul>
    </div>
    <div class="box">
      <div class="box-head"><span class="box-ic b2">{SVG_SPARK}</span><h3>Como aumentar as chances</h3></div>
      <ul>
        <li>Tenha RG/CPF, comprovante de matrícula e currículo de 1 página.</li>
        <li>Cadastre-se em <strong>todas</strong> as entidades: cada uma tem empresas parceiras diferentes.</li>
        <li>Procure a Agência do Trabalhador de Ponta Grossa com a Carteira de Trabalho Digital.</li>
        <li>Refaça a busca toda semana: as vagas de aprendiz abrem e fecham rápido.</li>
        <li>Vagas com selo <strong>vaga nova</strong> apareceram na última atualização — aplique nelas primeiro.</li>
        <li>Use a estrela no card para <strong>salvar</strong> as vagas que interessam e filtrar depois.</li>
        <li>No seu PC: <code>python candidatar.py --indice N</code> abre a vaga no Chrome com o
        formulário preenchido (nome, contatos e currículo) para você conferir e enviar.</li>
      </ul>
    </div>
    <div class="box">
      <div class="box-head"><span class="box-ic b3">{SVG_INFO}</span><h3>Sobre este relatório</h3></div>
      <p>Gerado em {esc(generated)} por <code>vagas15</code>. Fontes com “bloqueado” ou
      “acesso direto” não puderam ser raspadas (login, Cloudflare ou página sem vitrine) —
      o link direto está disponível acima.</p>
      <p>Arquivos: <code>vagas.csv</code> e <code>vagas.json</code> na pasta de saída.</p>
    </div>
  </section>
</main>
<footer class="content-footer">
  <span class="brand-mini"><span class="brand-mark" aria-hidden="true">15</span>Vagas 15</span>
  <span>Dados públicos dos sites de vagas, coletados em {esc(generated)}. Confira sempre a página original.</span>
  <span>Projeto independente, sem vínculo com as empresas citadas.</span>
</footer>
</div>
</div>
<script>{JS_TEXT}</script>
</body>
</html>
"""

def _tmp_path(path: str) -> str:
    return f"{path}.tmp-{os.getpid()}"


def write_csv(run: RunResult, path: str) -> None:
    fields = [
        "source", "title", "company", "location", "remote", "salary", "published_br",
        "age_min", "age_ok", "school_note", "kind", "url", "notes", "description",
    ]
    tmp = _tmp_path(path)
    try:
        with open(tmp, "w", encoding="utf-8-sig", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=fields, delimiter=";", extrasaction="ignore")
            writer.writeheader()
            for job in run.jobs:
                row = job.to_dict()
                row["notes"] = " | ".join(job.notes)
                writer.writerow(row)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def write_json(run: RunResult, path: str) -> None:
    payload = {
        "gerado_em": run.generated_at.isoformat(timespec="seconds"),
        "cidade": run.cfg.city,
        "uf": run.cfg.uf,
        "inclui_home_office": run.cfg.include_remote,
        "total": len(run.jobs),
        "removidas_por_idade": len(run.excluded_age),
        "excluidas_por_idade": [j.to_dict() for j in run.excluded_age],
        "vagas": [j.to_dict() for j in run.jobs],
        "fontes": [
            {
                "grupo": group,
                "nome": res.name,
                "rotulo": res.label,
                "status": res.status,
                "detalhe": res.detail,
                "link": res.link,
                "vagas": len(res.jobs),
            }
            for group, res in run.results
        ],
    }
    tmp = _tmp_path(path)
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def save_all(run: RunResult, out_dir: str) -> dict[str, str]:
    os.makedirs(out_dir, exist_ok=True)
    html_path = os.path.join(out_dir, "vagas.html")
    csv_path = os.path.join(out_dir, "vagas.csv")
    json_path = os.path.join(out_dir, "vagas.json")

    html_tmp = _tmp_path(html_path)
    try:
        with open(html_tmp, "w", encoding="utf-8") as fh:
            fh.write(render_html(run))
        os.replace(html_tmp, html_path)
    finally:
        if os.path.exists(html_tmp):
            os.unlink(html_tmp)

    write_csv(run, csv_path)
    write_json(run, json_path)
    return {"html": html_path, "csv": csv_path, "json": json_path}
