from __future__ import annotations

import sys
import traceback
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOG_DIR = ROOT / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = LOG_DIR / "atualizacao.log"

# Evita que o log cresça para sempre (3 execuções por dia)
try:
    if LOG_FILE.exists() and LOG_FILE.stat().st_size > 2_000_000:
        LOG_FILE.replace(LOG_DIR / "atualizacao.old.log")
except OSError:
    pass


def main() -> int:
    with open(LOG_FILE, "a", encoding="utf-8") as log:
        sys.stdout = log
        sys.stderr = log
        print(f"\n[{datetime.now():%d/%m/%Y %H:%M:%S}] Atualização agendada iniciada", flush=True)
        try:
            sys.path.insert(0, str(ROOT))
            from vagas15.filters import Config
            from vagas15.update import UpdateBusy, atualizar

            cfg = Config(
                city="Ponta Grossa",
                uf="PR",
                include_remote=True,
                nearby=False,
                include_blocked_age=False,
                max_items=300,
                timeout=40,
                browser=True,
                output_dir=str(ROOT / "saida"),
            )
            result = atualizar(cfg, ROOT / "saida")
            print(
                f"[{datetime.now():%d/%m/%Y %H:%M:%S}] OK: "
                f"{len(result.jobs)} vagas, {len(result.excluded_age)} removidas por idade"
            )
            try:
                from publicar_site import publicar

                publicar(ROOT)
                print(f"[{datetime.now():%d/%m/%Y %H:%M:%S}] Site público atualizado no GitHub Pages")
            except Exception as exc:  # noqa: BLE001
                print(f"[{datetime.now():%d/%m/%Y %H:%M:%S}] AVISO: site público não atualizado: {exc}")
            return 0
        except UpdateBusy as exc:
            print(f"[{datetime.now():%d/%m/%Y %H:%M:%S}] Ignorada: {exc}")
            return 0
        except Exception as exc:  # noqa: BLE001
            print(f"[{datetime.now():%d/%m/%Y %H:%M:%S}] ERRO: {exc}")
            traceback.print_exc()
            return 1
        finally:
            sys.stdout.flush()
            sys.stderr.flush()


if __name__ == "__main__":
    raise SystemExit(main())
