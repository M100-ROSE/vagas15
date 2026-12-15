from __future__ import annotations

import csv
import html
import json
import os
from datetime import datetime
from typing import Iterable

from .filters import Config
from .models import Job, br_date, days_ago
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


def _render_job(job: Job, run: RunResult) -> str:
    src = _source_label(run, job.source)
    date = br_date(job.published)
    days = days_ago(job.published)
    when = ""
    if date:
        when = date
        if days is not None:
            when += " (hoje)" if days == 0 else f" (há {days} dia{'s' if days != 1 else ''})"

    tags = []
    if job.uid in getattr(run, "new_uids", set()):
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

    return f"""
    <article class="job" data-source="{esc(job.source)}" data-remote="{1 if job.remote else 0}"
             data-text="{esc((job.title + ' ' + job.company + ' ' + job.location + ' ' + job.description).lower())}">
      <div class="job-top">
        <span class="src">{esc(src)}</span>
        <span class="loc">📍 {esc(job.location)}</span>
      </div>
      <h3>{esc(job.title)}</h3>
      <p class="company">{esc(job.company)}</p>
      <div class="tags">{''.join(tags)}{notes}</div>
      {f'<p class="desc">{esc(desc)}</p>' if desc else ''}
      <div class="actions">
        <a class="btn" href="{esc(job.url)}" target="_blank" rel="noopener">Ver vaga e candidatar-se →</a>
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
                    f'<div class="source-group"><h3>{esc(current_group)}</h3>{"".join(rows)}</div>'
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
            <span class="status">{esc(label)}</span>
            {count}
          </div>
          <p>{esc(res.detail)}</p>
          <a href="{esc(res.link)}" target="_blank" rel="noopener">abrir {esc(res.label)} →</a>
        </div>""")
    if rows:
        blocks.append(f'<div class="source-group"><h3>{esc(current_group)}</h3>{"".join(rows)}</div>')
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
      <summary>🚫 {len(run.excluded_age)} vaga(s) de aprendiz removida(s) pelo filtro de idade
        (pedem 16, 17 ou 18+ anos) — clique para ver</summary>
      <ul>{items}</ul>
      <p class="muted">Use <code>--incluir-restritas</code> para mostrá-las mesmo assim.</p>
    </details>
    """


def render_html(run: RunResult) -> str:
    cfg = run.cfg
    jobs = run.jobs
    remote_count = sum(1 for j in jobs if j.remote)
    ok_sources = sum(1 for _, r in run.results if r.status == "ok")
    generated = run.generated_at.strftime("%d/%m/%Y %H:%M")

    chips = []
    seen = set()
    for j in jobs:
        if j.source in seen:
            continue
        seen.add(j.source)
        chips.append(
            f'<button class="chip" data-filter="{esc(j.source)}">{esc(_source_label(run, j.source))}</button>'
        )

    cards = "".join(_render_job(j, run) for j in jobs)
    empty = "" if jobs else """
      <div class="empty">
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
<title>Vagas 15 · Ponta Grossa e home office</title>
<style>
:root {{
  --bg:#141518; --panel:#1b1c20; --panel2:#212228; --line:rgba(200,195,185,.16);
  --ink:#e8e6e1; --muted:#a3a5ab; --orange:#b77955; --cyan:#7e93ad;
  --green:#8aa88f; --amber:#c2a15c; --red:#bd7373; --radius:18px;
}}
* {{ box-sizing:border-box; }}
html,body {{ margin:0; }}
body {{
  color:var(--ink); background:
    radial-gradient(1100px 650px at 15% -10%, rgba(126,147,173,.05), transparent 60%),
    radial-gradient(1000px 650px at 90% 0%, rgba(183,121,85,.05), transparent 55%),
    var(--bg);
  font-family:"Segoe UI", system-ui, -apple-system, sans-serif; line-height:1.5;
}}
a {{ color:var(--cyan); }}
.hero {{ max-width:1180px; margin:0 auto; padding:56px 24px 20px; }}
.badge {{
  display:inline-block; font-size:12px; letter-spacing:.14em; text-transform:uppercase;
  color:var(--amber); border:1px solid rgba(194,161,92,.35); background:rgba(194,161,92,.08);
  padding:6px 12px; border-radius:999px;
}}
h1 {{ font-size:clamp(30px,4vw,52px); line-height:1.05; margin:22px 0 12px; letter-spacing:-.02em; }}
h1 em {{ color:var(--orange); font-style:normal; }}
.hero p.lead {{ color:var(--muted); max-width:70ch; margin:0 0 22px; }}
.stats {{ display:flex; flex-wrap:wrap; gap:12px; }}
.stat {{ background:var(--panel); border:1px solid var(--line); border-radius:14px; padding:12px 18px; min-width:130px; }}
.stat b {{ display:block; font-size:26px; }}
.stat span {{ font-size:12px; color:var(--muted); }}
main {{ max-width:1180px; margin:0 auto; padding:6px 24px 70px; }}
.notice {{
  border:1px solid rgba(194,161,92,.28); background:rgba(194,161,92,.07);
  padding:16px 18px; border-radius:var(--radius); color:#e6ddc6; font-size:14px; margin:26px 0 20px;
}}
.notice strong {{ color:var(--amber); }}
.toolbar {{ display:flex; flex-wrap:wrap; gap:10px; align-items:center; margin:24px 0 18px; }}
input[type=search] {{
  flex:1 1 260px; min-width:220px; background:var(--panel); border:1px solid var(--line);
  color:var(--ink); border-radius:12px; padding:12px 14px; font-size:15px; outline:none;
}}
input[type=search]:focus {{ border-color:rgba(126,147,173,.55); }}
.chip, .toggle {{
  background:var(--panel); color:var(--ink); border:1px solid var(--line); border-radius:999px;
  padding:9px 14px; font-size:13px; cursor:pointer;
}}
.chip:hover, .toggle:hover {{ border-color:rgba(126,147,173,.45); }}
.chip.active, .toggle.active {{ background:rgba(126,147,173,.14); border-color:var(--cyan); color:var(--cyan); }}
.toggle.active {{ background:rgba(183,121,85,.14); border-color:var(--orange); color:var(--orange); }}
.grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(330px,1fr)); gap:16px; }}
.job {{
  background:linear-gradient(180deg, var(--panel2), var(--panel));
  border:1px solid var(--line); border-radius:var(--radius); padding:18px;
  display:flex; flex-direction:column; gap:8px;
}}
.job-top {{ display:flex; justify-content:space-between; gap:10px; align-items:center; font-size:12px; }}
.src {{ color:var(--cyan); text-transform:uppercase; letter-spacing:.08em; }}
.loc {{ color:var(--muted); }}
.job h3 {{ margin:2px 0 0; font-size:19px; line-height:1.25; }}
.company {{ margin:0; color:var(--muted); font-size:14px; }}
.tags {{ display:flex; flex-wrap:wrap; gap:6px; margin:4px 0; }}
.tag {{ font-size:11px; padding:3px 8px; border-radius:999px; border:1px solid var(--line); color:var(--muted); }}
.tag.ok {{ color:var(--green); border-color:rgba(138,168,143,.35); }}
.tag.new {{ color:#141518; background:linear-gradient(90deg, var(--cyan), var(--green)); border-color:transparent; font-weight:700; }}
.tag.warn {{ color:var(--amber); border-color:rgba(194,161,92,.35); }}
.tag.bad {{ color:var(--red); border-color:rgba(189,115,115,.35); }}
.tag.remote {{ color:var(--orange); border-color:rgba(183,121,85,.4); }}
.tag.pool {{ color:var(--cyan); border-color:rgba(126,147,173,.35); }}
.tag.sal {{ color:var(--green); }}
.tag.note {{ color:var(--muted); font-style:italic; }}
.desc {{ color:var(--muted); font-size:13px; margin:4px 0 0; }}
.actions {{ margin-top:auto; padding-top:10px; }}
.btn {{
  display:inline-block; text-decoration:none; font-weight:600; font-size:14px;
  color:#141518; background:linear-gradient(90deg, var(--cyan), var(--green));
  padding:10px 14px; border-radius:12px;
}}
.empty {{ border:1px dashed var(--line); border-radius:var(--radius); padding:30px; text-align:center; color:var(--muted); }}
.excluded {{ margin:30px 0; border:1px solid rgba(189,115,115,.25); border-radius:16px; padding:14px 16px; background:rgba(189,115,115,.05); }}
.excluded summary {{ cursor:pointer; color:#d69a9a; }}
.excluded ul {{ margin:12px 0 0; padding-left:20px; color:var(--muted); font-size:14px; }}
.sources {{ margin-top:44px; }}
.sources > h2, .howto h2 {{ font-size:26px; margin:0 0 16px; }}
.source-group {{ margin-bottom:22px; }}
.source-group h3 {{ font-size:14px; color:var(--amber); text-transform:uppercase; letter-spacing:.1em; margin:18px 0 8px; }}
.source {{ border:1px solid var(--line); border-radius:14px; padding:14px 16px; margin-bottom:10px; background:var(--panel); }}
.source-main {{ display:flex; align-items:center; gap:10px; flex-wrap:wrap; }}
.source .dot {{ width:9px; height:9px; border-radius:50%; background:var(--muted); }}
.source.st-ok .dot {{ background:var(--green); box-shadow:0 0 8px rgba(138,168,143,.7); }}
.source.st-empty .dot {{ background:var(--muted); }}
.source.st-manual .dot {{ background:var(--cyan); }}
.source.st-warn .dot {{ background:var(--amber); }}
.source.st-err .dot {{ background:var(--red); }}
.status {{ font-size:11px; color:var(--muted); border:1px solid var(--line); padding:2px 8px; border-radius:999px; }}
.count {{ font-size:12px; color:var(--green); }}
.source p {{ color:var(--muted); font-size:13px; margin:8px 0; }}
.source a {{ font-size:13px; }}
.howto {{ margin-top:44px; display:grid; grid-template-columns:repeat(auto-fit,minmax(280px,1fr)); gap:16px; }}
.howto .box {{ background:var(--panel); border:1px solid var(--line); border-radius:var(--radius); padding:20px; }}
.howto h3 {{ margin:0 0 6px; font-size:18px; }}
.howto p, .howto li {{ color:var(--muted); font-size:14px; }}
footer {{ max-width:1180px; margin:0 auto; padding:26px 24px 60px; color:var(--muted); font-size:12px; border-top:1px solid var(--line); }}
.muted {{ color:var(--muted); }}
code {{ background:var(--panel2); padding:2px 6px; border-radius:6px; color:var(--cyan); }}
@media (max-width:560px) {{ .hero {{ padding-top:34px; }} h1 {{ font-size:34px; }} }}
</style>
</head>
<body>
<header class="hero">
  <span class="badge">Jovem Aprendiz · 15 anos</span>
  <h1>Vagas para <em>15 anos</em> em Ponta Grossa<br>e home office</h1>
  <p class="lead">Varredura de {esc(cfg.city)}/{esc(cfg.uf)} e vagas remotas nas entidades de aprendizagem,
  sites de emprego e portais das empresas. Só entram vagas de <strong>aprendiz</strong>, com filtro de
  idade para 15 anos.</p>
  <div class="stats">
    <div class="stat"><b>{len(jobs)}</b><span>vagas encontradas</span></div>
    <div class="stat"><b>{remote_count}</b><span>home office</span></div>
    <div class="stat"><b>{len(run.results)}</b><span>fontes consultadas</span></div>
    <div class="stat"><b>{ok_sources}</b><span>com vagas agora</span></div>
    <div class="stat"><b>{len(run.excluded_age)}</b><span>removidas por idade</span></div>
  </div>
</header>
<main>
  <div class="notice">
    <strong>Aos 15 anos, a contratação só pode ser como Jovem Aprendiz</strong> (Lei 10.097/2000):
    contrato de aprendizagem, 14 a 24 anos, com escola e curso de formação. Estágio exige 16 anos e
    trabalho comum exige 16+ (e não pode ser insalubre/noturno). Confirme idade, escolaridade e
    horário no anúncio antes de se candidatar. Os links levam ao site original.
  </div>

  <div class="toolbar">
    <input id="q" type="search" placeholder="Buscar cargo, empresa ou palavra-chave…">
    <button class="toggle" id="only-remote" type="button">Só home office</button>
    {''.join(chips)}
    <button class="chip" id="clear" type="button">Todas</button>
  </div>

  <section id="jobs" class="grid">
    {cards}
  </section>
  {empty}
  {_render_excluded(run)}

  <section class="sources">
    <h2>Fontes consultadas</h2>
    {_render_sources(run)}
  </section>

  <section class="howto">
    <div class="box">
      <h3>Entidades de aprendizagem</h3>
      <ul>
        <li><a href="https://portal.ciee.org.br/quero-uma-vaga/" target="_blank" rel="noopener">CIEE/PR</a> — vitrine + cadastro</li>
        <li><a href="https://www.pr.senac.br/aprendizagem/quero-ser-aprendiz" target="_blank" rel="noopener">Senac PR</a> — “Quero ser Aprendiz”</li>
        <li><a href="https://app.hunterhero.io/ats/site/espro/candidates/registration" target="_blank" rel="noopener">ESPRO</a> — banco de talentos</li>
        <li><a href="https://empregabrasil.mte.gov.br/" target="_blank" rel="noopener">Emprega Brasil</a> — Agência do Trabalhador</li>
      </ul>
    </div>
    <div class="box">
      <h3>Como aumentar as chances</h3>
      <ul>
        <li>Tenha RG/CPF, comprovante de matrícula e currículo de 1 página.</li>
        <li>Cadastre-se em <strong>todas</strong> as entidades: cada uma tem empresas parceiras diferentes.</li>
        <li>Procure a Agência do Trabalhador de Ponta Grossa com a Carteira de Trabalho Digital.</li>
        <li>Refaça a busca toda semana: as vagas de aprendiz abrem e fecham rápido.</li>
        <li>Vagas com selo <strong>vaga nova</strong> apareceram na última atualização — aplique nelas primeiro.</li>
        <li>No seu PC: <code>python candidatar.py --indice N</code> abre a vaga no Chrome com o
        formulário preenchido (nome, contatos e currículo) para você conferir e enviar.</li>
      </ul>
    </div>
    <div class="box">
      <h3>Sobre este relatório</h3>
      <p>Gerado em {esc(generated)} por <code>vagas15</code>. Fontes com “bloqueado” ou
      “acesso direto” não puderam ser raspadas (login, Cloudflare ou página sem vitrine) —
      o link direto está disponível acima.</p>
      <p>Arquivos: <code>vagas.csv</code> e <code>vagas.json</code> na pasta de saída.</p>
    </div>
  </section>
</main>
<footer>
  Dados públicos dos sites de vagas, coletados em {esc(generated)}. Confira sempre a página original.
  Projeto independente, sem vínculo com as empresas citadas.
</footer>
<script>
(function () {{
  var cards = Array.prototype.slice.call(document.querySelectorAll('.job'));
  var q = document.getElementById('q');
  var onlyRemote = document.getElementById('only-remote');
  var chips = Array.prototype.slice.call(document.querySelectorAll('.chip[data-filter]'));
  var clear = document.getElementById('clear');
  var activeSource = null;

  function apply() {{
    var term = (q.value || '').toLowerCase().trim();
    var remote = onlyRemote.classList.contains('active');
    var visible = 0;
    cards.forEach(function (card) {{
      var ok = true;
      if (term && card.dataset.text.indexOf(term) === -1) ok = false;
      if (remote && card.dataset.remote !== '1') ok = false;
      if (activeSource && card.dataset.source !== activeSource) ok = false;
      card.style.display = ok ? '' : 'none';
      if (ok) visible++;
    }});
    var empty = document.querySelector('.empty');
    if (empty) empty.style.display = visible ? 'none' : '';
  }}

  q.addEventListener('input', apply);
  onlyRemote.addEventListener('click', function () {{
    onlyRemote.classList.toggle('active');
    apply();
  }});
  chips.forEach(function (chip) {{
    chip.addEventListener('click', function () {{
      activeSource = activeSource === chip.dataset.filter ? null : chip.dataset.filter;
      chips.forEach(function (c) {{ c.classList.toggle('active', c.dataset.filter === activeSource); }});
      apply();
    }});
  }});
  clear.addEventListener('click', function () {{
    activeSource = null;
    chips.forEach(function (c) {{ c.classList.remove('active'); }});
    q.value = '';
    onlyRemote.classList.remove('active');
    apply();
  }});
}})();
</script>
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
