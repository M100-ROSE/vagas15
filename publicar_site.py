from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SAIDA = ROOT / "saida"
ARQUIVOS = ("vagas.html", "vagas.csv", "vagas.json")


def _git(args: list[str], cwd: Path, check: bool = True) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env.setdefault("GIT_TERMINAL_PROMPT", "0")
    result = subprocess.run(
        ["git", *args],
        cwd=cwd,
        text=True,
        capture_output=True,
        env=env,
    )
    if check and result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip()
        raise RuntimeError(f"git {' '.join(args)} falhou: {detail}")
    return result


def _remote_origin() -> str:
    result = _git(["remote", "get-url", "origin"], ROOT, check=False)
    return result.stdout.strip() if result.returncode == 0 else ""


def publicar(root: Path | str = ROOT, remote: str | None = None) -> str:
    """Publica a última geração na branch gh-pages do GitHub Pages."""
    root = Path(root)
    saida = root / "saida"
    if not (saida / "vagas.html").exists():
        raise FileNotFoundError("Ainda não existe saida/vagas.html. Rode a busca primeiro.")

    remote = remote or os.environ.get("VAGAS_GIT_REMOTE") or _remote_origin()
    if not remote:
        raise RuntimeError("Repositório sem remote 'origin'. Configure o GitHub antes de publicar.")

    with tempfile.TemporaryDirectory(prefix="vagas15-publicar-") as tmp:
        temp = Path(tmp)
        for name in ARQUIVOS:
            origem = saida / name
            if not origem.exists():
                continue
            destino = temp / ("index.html" if name == "vagas.html" else name)
            shutil.copy2(origem, destino)
        # /vagas.html também funciona para quem já tem o link antigo
        shutil.copy2(saida / "vagas.html", temp / "vagas.html")
        (temp / ".nojekyll").write_text("", encoding="utf-8")

        _git(["init", "-b", "gh-pages"], temp)
        _git(["config", "user.name", "Vagas 15"], temp)
        _git(["config", "user.email", "vagas15@users.noreply.github.com"], temp)
        _git(["add", "."], temp)
        _git(
            ["commit", "-m", f"site: atualização {datetime.now():%d/%m/%Y %H:%M}"],
            temp,
        )
        _git(["remote", "add", "origin", remote], temp)
        _git(["push", "--force", "origin", "gh-pages"], temp)

    return remote


def main() -> int:
    try:
        remote = publicar()
        print("Site público atualizado.")
        print(f"Repositório: {remote}")
        return 0
    except Exception as exc:  # noqa: BLE001
        print(f"Falha ao publicar: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
