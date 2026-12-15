from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Optional

from .models import Job

# Arquivo privado do usuário (NUNCA versionar): telefone do WhatsApp, chave do
# CallMeBot e dados do currículo. Fica na raiz do projeto ou onde a variável
# VAGAS15_PRIVADO apontar. Veja privado.exemplo.json.
ROOT = Path(__file__).resolve().parent.parent
CALLMEBOT = "https://api.callmebot.com/whatsapp.php"


def caminho_privado() -> Path:
    env = os.environ.get("VAGAS15_PRIVADO")
    return Path(env) if env else ROOT / "privado.json"


def carregar_privado() -> dict:
    path = caminho_privado()
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001 - sem arquivo = sem notificações/dados
        return {}


def _telefone(valor: str) -> str:
    digitos = re.sub(r"\D", "", valor or "")
    if digitos.startswith("55"):
        return digitos
    if len(digitos) in (10, 11):  # DDD + número (Brasil)
        return "55" + digitos
    return digitos


def montar_mensagem(jobs: list[Job]) -> str:
    linhas = [f"🆕 {len(jobs)} vaga(s) nova(s) de Jovem Aprendiz para 15 anos:"]
    for job in jobs[:15]:
        linhas.append(f"• {job.title} — {job.company or 'empresa no link'}")
        linhas.append(f"  {job.location} · {job.url}")
    if len(jobs) > 15:
        linhas.append(f"… e mais {len(jobs) - 15}. Veja o site: https://m100-rose.github.io/vagas15/")
    else:
        linhas.append("Site: https://m100-rose.github.io/vagas15/")
    return "\n".join(linhas)[:4000]


def avisar_whatsapp(jobs: list[Job], privado: Optional[dict] = None) -> tuple[bool, str]:
    """Envia o aviso pelo CallMeBot. Retorna (enviado, detalhe); nunca levanta."""
    if not jobs:
        return False, "sem vagas novas"
    cfg = privado if privado is not None else carregar_privado()
    phone = _telefone(cfg.get("whatsapp_telefone") or "")
    apikey = (cfg.get("whatsapp_apikey") or "").strip()
    if not phone or not apikey:
        return False, "WhatsApp não configurado em privado.json (veja privado.exemplo.json)"

    try:
        import requests

        r = requests.get(
            CALLMEBOT,
            params={"phone": phone, "text": montar_mensagem(jobs), "apikey": apikey},
            timeout=30,
        )
        return r.status_code == 200, f"WhatsApp: HTTP {r.status_code}"
    except Exception as exc:  # noqa: BLE001
        return False, f"WhatsApp falhou: {exc}"


def avisar_novas_vagas(jobs: list[Job]) -> str:
    """Atalho seguro para update/cli: avisa e devolve um detalhe legível."""
    if not jobs:
        return ""
    enviado, detalhe = avisar_whatsapp(jobs)
    return detalhe if enviado else f"aviso não enviado ({detalhe})"
