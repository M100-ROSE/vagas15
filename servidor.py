from __future__ import annotations

import argparse
import json
import logging
import re
import socket
import threading
from datetime import datetime, timedelta
from logging.handlers import RotatingFileHandler
from pathlib import Path

from flask import Flask, Response, jsonify, request, send_file

from vagas15.filters import Config
from vagas15.update import UpdateBusy, atualizar

ROOT = Path(__file__).resolve().parent
SAIDA = ROOT / "saida"
DATA = SAIDA / "vagas.json"
HTML = SAIDA / "vagas.html"
CSV = SAIDA / "vagas.csv"
LOG_DIR = ROOT / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

SCHEDULE = ((1, 0), (12, 0), (18, 0))

logging.basicConfig(
    handlers=[
        RotatingFileHandler(
            LOG_DIR / "servidor.log",
            maxBytes=2_000_000,
            backupCount=2,
            encoding="utf-8",
        )
    ],
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    force=True,
)
log = logging.getLogger("vagas15.site")

app = Flask(__name__)
app.json.ensure_ascii = False

_state_lock = threading.Lock()
_updating = False
_last_error = ""


def _read_data() -> dict:
    try:
        return json.loads(DATA.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {}


def _next_run(now: datetime | None = None) -> str:
    now = now or datetime.now()
    candidates = []
    for hour, minute in SCHEDULE:
        target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if target <= now:
            target += timedelta(days=1)
        candidates.append(target)
    return min(candidates).strftime("%d/%m/%Y %H:%M")


def _status_payload() -> dict:
    data = _read_data()
    jobs = data.get("vagas") or []
    generated = data.get("gerado_em") or ""
    generated_br = ""
    if generated:
        try:
            generated_br = datetime.fromisoformat(generated).strftime("%d/%m/%Y %H:%M")
        except ValueError:
            generated_br = generated
    return {
        # dados existem mesmo com 0 vagas (ex.: busca de hoje sem resultados)
        "existe": bool(data),
        "total": int(data.get("total") or len(jobs)),
        "home_office": sum(1 for job in jobs if job.get("remote")),
        "gerado_em": generated,
        "gerado_em_br": generated_br,
        "proxima": _next_run(),
        "atualizando": _updating,
        "erro": _last_error,
        "fontes": data.get("fontes") or [],
        "horarios": ["01:00", "12:00", "18:00"],
    }


def _run_update() -> None:
    global _updating, _last_error
    try:
        cfg = Config(
            city="Ponta Grossa",
            uf="PR",
            include_remote=True,
            nearby=False,
            include_blocked_age=False,
            max_items=300,
            timeout=40,
            browser=True,
            output_dir=str(SAIDA),
        )
        result = atualizar(cfg, SAIDA)
        _last_error = ""
        log.info("Atualização concluída: %s vagas", len(result.jobs))
    except UpdateBusy as exc:
        log.info("Atualização ignorada: %s", exc)
    except Exception as exc:  # noqa: BLE001
        _last_error = str(exc)[:240]
        log.exception("Falha na atualização")
    finally:
        with _state_lock:
            _updating = False


def _start_update() -> bool:
    global _updating
    with _state_lock:
        if _updating:
            return False
        _updating = True
    threading.Thread(target=_run_update, daemon=True, name="vagas15-update").start()
    return True


def _allowed_update() -> bool:
    ip = request.remote_addr or ""
    return bool(
        ip in ("127.0.0.1", "::1")
        or ip.startswith("192.168.")
        or ip.startswith("10.")
        or re.match(r"172\.(1[6-9]|2\d|3[01])\.", ip)
    )


def _bootstrap() -> None:
    """Se o site subir sem dados (ou com dados velhos), busca uma vez."""
    if not DATA.exists():
        _start_update()
        return
    try:
        data = json.loads(DATA.read_text(encoding="utf-8"))
        generated = datetime.fromisoformat(data.get("gerado_em") or "")
        if datetime.now() - generated > timedelta(hours=6):
            _start_update()
    except Exception:  # noqa: BLE001
        _start_update()


def _waiting_page() -> str:
    return """<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Vagas 15 — preparando o site</title>
<style>
body{margin:0;min-height:100vh;display:grid;place-items:center;color:#eef3fb;
font-family:"Segoe UI",system-ui,-apple-system,sans-serif;padding:24px;
background:radial-gradient(1000px 600px at 15% -10%,rgba(36,86,230,.45),transparent 60%),
radial-gradient(900px 600px at 90% 0%,rgba(255,107,87,.22),transparent 55%),#101f57}
.box{max-width:560px;width:100%;background:linear-gradient(180deg,#1d3d9d,#16286b);
border:1px solid rgba(255,255,255,.18);border-radius:22px;padding:38px 36px;
box-shadow:0 24px 60px rgba(4,8,32,.55)}
.brand{display:flex;align-items:center;gap:13px;margin-bottom:22px}
.mark{width:48px;height:48px;border-radius:14px;display:grid;place-items:center;transform:rotate(-3deg);
background:linear-gradient(92deg,#ff6b57,#ff8f5e);color:#fff;font-weight:900;font-size:20px;
box-shadow:0 8px 22px rgba(255,107,87,.42)}
h1{margin:0;font-size:27px;letter-spacing:-.02em}em{color:#ffb59d;font-style:normal}
small{display:block;font-size:10.5px;font-weight:600;letter-spacing:.13em;text-transform:uppercase;color:#a5b8ee;margin-top:2px}
.status-line{display:flex;align-items:center;gap:12px;color:#dbe6ff;font-size:15px;margin:0 0 14px}
.spinner{width:20px;height:20px;flex:0 0 auto;border-radius:50%;
border:3px solid rgba(255,255,255,.25);border-top-color:#ff8f5e;animation:spin .8s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
p.hint{color:#a5b8ee;line-height:1.65;margin:0;font-size:14px}
code{background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.2);padding:2px 7px;border-radius:7px;color:#ffb59d}
</style></head><body><div class="box">
<div class="brand"><span class="mark">15</span>
<div><h1>Vagas <em>15</em></h1><small>Jovem Aprendiz · PG + home office</small></div></div>
<p class="status-line"><span class="spinner" aria-hidden="true"></span><span id="st">Preparando a primeira atualização…</span></p>
<p class="hint">O site carrega sozinho assim que a busca terminar. Se demorar, rode
<code>atualizar_agora.bat</code> no computador.</p>
</div>
<script>
async function tick(){
  try{
    const r=await fetch('/api/status',{cache:'no-store'});
    const s=await r.json();
    if(s.existe){location.reload();return;}
    const el=document.getElementById('st');
    if(s.atualizando) el.textContent='Buscando vagas agora…';
    else if(s.erro) el.textContent='Erro: '+s.erro;
    else el.textContent='Aguardando dados. Você pode rodar atualizar_agora.bat.';
  }catch(e){}
  setTimeout(tick,4000);
}
tick();
</script></body></html>"""


INJECT = """
<style>
#livebar{position:sticky;top:0;z-index:999;display:flex;align-items:center;gap:10px;flex-wrap:wrap;
padding:10px 18px;background:rgba(18,32,86,.94);border-bottom:1px solid rgba(140,165,255,.22);
color:#a5b8ee;font:500 13px "Inter","Segoe UI",system-ui,sans-serif;backdrop-filter:blur(14px);
box-shadow:0 8px 24px rgba(10,18,60,.35)}
#livebar::before{content:"15";font-weight:900;font-size:11px;color:#fff;flex:0 0 auto;
width:26px;height:26px;border-radius:8px;display:grid;place-items:center;transform:rotate(-3deg);
background:linear-gradient(92deg,#ff6b57,#ff8f5e)}
#livebar .pulse{width:8px;height:8px;border-radius:50%;background:#3fe0a0;
box-shadow:0 0 10px rgba(63,224,160,.85);flex:0 0 auto;animation:lp 2.4s infinite}
#livebar.updating .pulse{background:#ffc84a;box-shadow:0 0 10px rgba(255,200,74,.9);
animation:lp 1.1s infinite}
@keyframes lp{50%{opacity:.3}}
#livebar b{color:#eef3fb}
#livebar .sp{flex:1}
#livebar a{color:#ffb59d;text-decoration:none;font-size:12.5px;font-weight:600;
border:1px solid rgba(255,255,255,.25);border-radius:999px;padding:6px 12px}
#livebar a:hover{border-color:#ff6b57}
#livebar button{cursor:pointer;background:linear-gradient(92deg,#ff6b57,#ff8f5e);
border:0;color:#fff;font-weight:750;border-radius:999px;padding:8px 16px;font-size:12.5px;
box-shadow:0 6px 16px rgba(255,107,87,.35);transition:.18s}
#livebar button:hover{filter:brightness(1.1);transform:translateY(-1px)}
#livebar button:disabled{opacity:.55;cursor:wait;transform:none}
@media(max-width:560px){#livebar{font-size:12px;padding:8px 12px;gap:8px}}
@media(prefers-reduced-motion:reduce){#livebar .pulse{animation:none}}
</style>
<div id="livebar">
  <span class="pulse"></span>
  <span id="livebar-text">Carregando status…</span>
  <span class="sp"></span>
  <a href="/vagas.csv">baixar CSV</a>
  <button id="livebar-update" type="button">Atualizar agora</button>
</div>
<script>
(function () {
  var stamp = __STAMP__;
  var bar = document.getElementById('livebar');
  var txt = document.getElementById('livebar-text');
  var btn = document.getElementById('livebar-update');
  var timer = null;

  function esc(value) {
    return String(value == null ? '' : value).replace(/[&<>"]/g, function (c) {
      return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];
    });
  }
  function schedule(ms) { clearTimeout(timer); timer = setTimeout(poll, ms); }

  async function poll() {
    try {
      var r = await fetch('/api/status', {cache: 'no-store'});
      var s = await r.json();
      if (s.gerado_em && s.gerado_em !== stamp) { location.reload(); return; }
      var parts = [];
      if (s.existe) {
        parts.push('<b>' + s.total + '</b> vaga' + (s.total === 1 ? '' : 's'));
        parts.push(s.home_office + ' home office');
        parts.push('atualizado em <b>' + esc(s.gerado_em_br || '—') + '</b>');
        parts.push('próxima: ' + esc(s.proxima));
      } else {
        parts.push('Sem dados ainda');
      }
      if (s.atualizando) {
        bar.classList.add('updating');
        parts.unshift('Atualizando agora…');
        btn.disabled = true;
        btn.textContent = 'Atualizando…';
      } else {
        bar.classList.remove('updating');
        btn.disabled = false;
        btn.textContent = 'Atualizar agora';
      }
      if (s.erro) parts.push('<span style="color:#ff8a94">erro: ' + esc(s.erro) + '</span>');
      txt.innerHTML = parts.join(' · ');
      schedule(s.atualizando ? 3000 : 60000);
    } catch (e) {
      txt.textContent = 'Status indisponível';
      schedule(15000);
    }
  }

  btn.addEventListener('click', async function () {
    btn.disabled = true;
    btn.textContent = 'Iniciando…';
    try {
      var r = await fetch('/atualizar', {method: 'POST'});
      var j = await r.json();
      if (!r.ok) {
        alert(j.message || 'Não foi possível atualizar.');
        btn.disabled = false;
        btn.textContent = 'Atualizar agora';
        return;
      }
      schedule(2000);
    } catch (e) {
      alert('Falha ao contatar o servidor.');
      btn.disabled = false;
      btn.textContent = 'Atualizar agora';
    }
  });
  poll();
})();
</script>
"""


@app.after_request
def _headers(resp):
    if request.path == "/" or request.path.startswith("/api"):
        resp.headers["Cache-Control"] = "no-store"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["Referrer-Policy"] = "same-origin"
    return resp


@app.get("/")
def index():
    if not HTML.exists():
        return Response(_waiting_page(), mimetype="text/html")
    html = HTML.read_text(encoding="utf-8")
    stamp = _read_data().get("gerado_em") or ""
    script = INJECT.replace("__STAMP__", json.dumps(stamp))
    body_at = html.lower().find("<body")
    body_end = html.find(">", body_at) if body_at >= 0 else -1
    if body_end >= 0:
        # logo após <body>: a barra sticky fica fixa no topo desde o início
        html = html[: body_end + 1] + "\n" + script + html[body_end + 1 :]
    elif "</body>" in html:
        html = html.replace("</body>", script + "\n</body>", 1)
    else:
        html += script
    return Response(html, mimetype="text/html")


@app.get("/api/status")
def api_status():
    return jsonify(_status_payload())


@app.get("/api/vagas")
def api_vagas():
    data = _read_data()
    if not data:
        return jsonify({"erro": "Ainda não há dados. Aguarde a primeira atualização."}), 503
    return jsonify(data)


@app.post("/atualizar")
def api_atualizar():
    if not _allowed_update():
        return jsonify({"ok": False, "message": "Atualização permitida apenas na rede local."}), 403
    if not _start_update():
        return jsonify({"ok": False, "message": "Já existe uma atualização em andamento."}), 409
    return jsonify({"ok": True, "message": "Atualização iniciada."})


@app.get("/vagas.csv")
def baixar_csv():
    if not CSV.exists():
        return jsonify({"erro": "CSV ainda não gerado."}), 404
    return send_file(CSV, as_attachment=True, download_name="vagas15.csv")


@app.get("/vagas.json")
def baixar_json():
    if not DATA.exists():
        return jsonify({"erro": "JSON ainda não gerado."}), 404
    return send_file(DATA, as_attachment=True, download_name="vagas15.json")


@app.get("/saude")
def saude():
    return jsonify({"ok": True, "atualizando": _updating})


def _lan_ip() -> str:
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
        sock.close()
        return ip
    except OSError:
        return "127.0.0.1"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Site local das vagas 15.")
    parser.add_argument("--host", default="0.0.0.0", help="Endereço (padrão: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=8787, help="Porta (padrão: 8787)")
    parser.add_argument("--sem-bootstrap", action="store_true", help="Não buscar ao iniciar")
    args = parser.parse_args(argv)

    if not args.sem_bootstrap:
        threading.Thread(target=_bootstrap, daemon=True, name="vagas15-bootstrap").start()

    ip = _lan_ip()
    log.info("Site em http://127.0.0.1:%s e http://%s:%s", args.port, ip, args.port)
    print(f"Vagas 15 no ar:")
    print(f"  http://localhost:{args.port}")
    if ip not in ("127.0.0.1", "0.0.0.0"):
        print(f"  http://{ip}:{args.port}  (mesma rede Wi-Fi)")
    print(f"Atualizações agendadas: 01:00, 12:00 e 18:00")
    print("Pare com Ctrl+C.")
    app.run(host=args.host, port=args.port, debug=False, use_reloader=False, threaded=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
