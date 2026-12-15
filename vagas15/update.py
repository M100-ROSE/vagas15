from __future__ import annotations

import os
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from .filters import Config
from .report import save_all
from .runner import RunResult, run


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
        save_all(result, str(target))
        return result
