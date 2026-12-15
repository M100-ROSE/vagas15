"""Candidatura assistida: abre a vaga no Chrome com o formulário preenchido.

Uso (no seu PC, com o navegador aberto para você revisar):

    python candidatar.py --indice 3          # 3ª vaga da lista atual
    python candidatar.py --titulo "Panvel"   # busca por trecho do título/empresa
    python candidatar.py --link "https://..." # endereço direto de uma vaga

O que ele faz:
- abre a vaga em uma janela do Chrome (perfil próprio em navegador_perfil/,
  então seus logins na Gupy/Catho/etc. ficam salvos ali);
- tenta preencher nome, e-mail, telefone e cidade com os dados de privado.json
  e anexa seu currículo (PDF) no primeiro campo de arquivo;
- NUNCA clica em Enviar: você confere tudo e envia no site.

Dados do candidato: privado.json (veja privado.exemplo.json). Esse arquivo e o
currículo ficam só no seu PC — estão no .gitignore e nunca vão para o GitHub.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from vagas15.notify import carregar_privado  # noqa: E402

PROFILE_DIR = ROOT / "navegador_perfil"


def _norm(texto: str) -> str:
    import unicodedata

    s = unicodedata.normalize("NFKD", texto or "")
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def carregar_vaga(args) -> dict:
    if args.link:
        return {"title": "Vaga (link informado)", "url": args.link, "company": ""}
    dados = json.loads((ROOT / "saida" / "vagas.json").read_text(encoding="utf-8"))
    vagas = dados.get("vagas") or []
    if not vagas:
        raise SystemExit("Nenhuma vaga em saida/vagas.json. Rode antes: python main.py")
    if args.titulo:
        termo = _norm(args.titulo)
        for v in vagas:
            if termo in _norm(f"{v.get('title')} {v.get('company')}"):
                return v
        raise SystemExit(f"Nenhuma vaga com '{args.titulo}'. Use --indice (1 a {len(vagas)}).")
    idx = (args.indice or 1) - 1
    if not 0 <= idx < len(vagas):
        raise SystemExit(f"--indice fora do intervalo (1 a {len(vagas)}).")
    return vagas[idx]


def caminho_curriculo(privado: dict) -> Path | None:
    for cand in (privado.get("curriculo_pdf") or "", "curriculo.pdf", "currículo.pdf"):
        if not cand:
            continue
        p = Path(cand)
        if not p.is_absolute():
            p = ROOT / p
        if p.exists():
            return p
    return None


KEYWORDS: list[tuple[tuple[str, ...], str]] = [
    (("e-mail", "email", "mail"), "email"),
    (("telefone", "celular", "whatsapp", "phone", "fone"), "telefone"),
    (("nome completo", "nome/name", "full name", "nome"), "nome"),
    (("cidade", "city"), "cidade"),
]


def valor_para(rotulo: str, privado: dict) -> str:
    r = _norm(rotulo)
    for termos, chave in KEYWORDS:
        if any(t in r for t in termos):
            return str(privado.get(chave) or "")
    return ""


def preencher(page, privado: dict, curriculo: Path | None) -> int:
    """Preenche campos simples por rótulo/atributo. Nunca envia o formulário."""
    campos = page.locator("input, textarea, select")
    total = campos.count()
    preenchidos = 0
    arquivo_ok = False

    for i in range(total):
        el = campos.nth(i)
        try:
            if not el.is_visible():
                continue
            tipo = (el.get_attribute("type") or "text").lower()
            if tipo in ("password", "hidden", "search", "checkbox", "radio", "submit", "button", "date"):
                continue
            if tipo == "file":
                if curriculo and not arquivo_ok:
                    el.set_input_files(str(curriculo))
                    arquivo_ok = True
                    preenchidos += 1
                continue
            rotulo = " ".join(
                el.get_attribute(a) or ""
                for a in ("name", "id", "placeholder", "aria-label")
            )
            valor = valor_para(rotulo, privado)
            if valor and not el.input_value():
                el.fill(valor)
                preenchidos += 1
        except Exception:  # noqa: BLE001 - site com estrutura estranha não pode travar
            continue
    return preenchidos


def main() -> int:
    ap = argparse.ArgumentParser(description="Abre a vaga no Chrome com o formulário preenchido para você revisar e enviar.")
    ap.add_argument("--indice", type=int, help="Número da vaga na lista atual (como no relatório)")
    ap.add_argument("--titulo", help="Trecho do título ou da empresa")
    ap.add_argument("--link", help="Endereço direto da vaga")
    args = ap.parse_args()

    vaga = carregar_vaga(args)
    privado = carregar_privado()
    curriculo = caminho_curriculo(privado)
    if not privado and not curriculo:
        print("Aviso: privado.json não encontrado — vou abrir a vaga, mas sem preencher seus dados.")
        print("Copie privado.exemplo.json para privado.json e preencha nome/e-mail/telefone.")
    if not curriculo:
        print("Aviso: currículo PDF não encontrado (configure curriculo_pdf em privado.json).")

    from playwright.sync_api import sync_playwright

    print(f"Vaga: {vaga.get('title')} — {vaga.get('company') or ''}")
    print(f"Abrindo: {vaga.get('url')}")
    with sync_playwright() as p:
        try:
            ctx = p.chromium.launch_persistent_context(
                str(PROFILE_DIR), channel="chrome", headless=False
            )
        except Exception:  # noqa: BLE001
            ctx = p.chromium.launch_persistent_context(
                str(PROFILE_DIR), headless=False
            )
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        try:
            page.goto(vaga.get("url") or "", wait_until="domcontentloaded", timeout=60000)
        except Exception as exc:  # noqa: BLE001
            print(f"Não consegui abrir a página ({exc}). Confira o link no navegador.")
        try:
            page.wait_for_load_state("networkidle", timeout=15000)
        except Exception:  # noqa: BLE001
            pass

        while True:
            n = preencher(page, privado, curriculo)
            print(f"\n{n} campo(s) preenchido(s). Confira a página:")
            print("  [Enter] tentar preencher de novo (útil depois de fazer login)")
            print("  [sair] fechar sem enviar")
            print("  Envie a candidatura pelo botão do próprio site, quando estiver tudo certo.")
            try:
                comando = input("> ").strip().lower()
            except EOFError:
                break
            if comando.startswith("s"):
                break
        ctx.close()
    print("Nada foi enviado automaticamente. Boa sorte na vaga!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
