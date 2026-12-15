from __future__ import annotations

import json
import os
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from .filters import Config
from .models import Job
from .notify import avisar_novas_vagas
from .report import save_all
from .runner import RunResult, run


def _uid_de_dict(item: dict) -> str:
    return Job(
        source=item.get("source") or "",
        title=item.get("title") or "",
        company=item.get("company") or "",
        city=item.get("city") or "",
        state=item.get("state") or "",
        url=item.get("url") or "",
    ).uid


def detectar_novas(out_dir: str | Path, jobs: list[Job]) -> tuple[set[str], list[Job]]:
    """Compara com o vagas.json anterior: quem não estava lá é vaga nova.

    Sem arquivo anterior, trata a geração atual como linha de base (nada novo),
    para não disparar aviso com todas as vagas na primeira vez.
    """
    anterior = Path(out_dir) / "vagas.json"
    uids_anteriores: set[str] = set()
    if anterior.exists():
        try:
            data = json.loads(anterior.read_text(encoding="utf-8"))
            uids_anteriores = {_uid_de_dict(v) for v in (data.get("vagas") or [])}
        except Exception:  # noqa: BLE001
            uids_anteriores = set()
    if not uids_anteriores and not anterior.exists():
        return set(), []

    novas = [j for j in jobs if j.uid not in uids_anteriores]
    return {j.uid for j in novas}, novas


class UpdateBusy(Exception):
    """Já existe outra atualização em andamento."""


@contextmanager
def update_lock(out_dir: str | Path) -> Iterator[Path]:
    """Evita que o agendador e o site atualizem ao mesmo tempo."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    lock = out / ".atualizando.lock"

    def acquire() -> None:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        try:
            os.write(fd, str(os.getpid()).encode("ascii", "ignore"))
        finally:
            os.close(fd)

    try:
        acquire()
    except FileExistsError:
        try:
            stale = time.time() - lock.stat().st_mtime > 20 * 60
        except FileNotFoundError:
            stale = True
        if not stale:
            raise UpdateBusy("Já existe uma atualização em andamento.")
        lock.unlink(missing_ok=True)
        try:
            acquire()
        except FileExistsError as exc:
            raise UpdateBusy("Já existe uma atualização em andamento.") from exc

    try:
        yield lock
    finally:
        lock.unlink(missing_ok=True)


def atualizar(cfg: Config, out_dir: str | Path | None = None) -> RunResult:
    """Executa a busca completa e grava HTML/CSV/JSON com trava de concorrência."""
    target = Path(out_dir or cfg.output_dir)
    with update_lock(target):
        result = run(cfg)
        result.new_uids, novas = detectar_novas(target, result.jobs)
        save_all(result, str(target))
        if novas:
            detalhe = avisar_novas_vagas(novas)
            if detalhe:
                print(f"[vagas15] {len(novas)} vaga(s) nova(s) — {detalhe}", flush=True)
        return result
