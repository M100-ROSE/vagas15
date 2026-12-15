from __future__ import annotations

import argparse
import os
import sys
import webbrowser

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from . import __version__
from .filters import DEFAULT_KEYWORDS, Config
from .models import br_date
from .report import STATUS_LABEL, save_all
from .runner import RunResult, run
from .sources import ALL, BY_NAME, source_names

console = Console()

STATUS_STYLE = {
    "ok": "green",
    "empty": "dim",
    "manual": "cyan",
    "blocked": "yellow",
    "error": "red",
}


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="vagas15",
        description="Busca vagas de Jovem Aprendiz para 15 anos em Ponta Grossa/PR e home office.",
    )
    p.add_argument("--cidade", default="Ponta Grossa", help="Cidade (padrão: Ponta Grossa)")
    p.add_argument("--uf", default="PR", help="UF (padrão: PR)")
    p.add_argument("--fontes", default="", help="Fontes separadas por vírgula (padrão: todas). Veja --listar-fontes")
    p.add_argument(
        "--palavras",
        default=",".join(DEFAULT_KEYWORDS),
        help="Palavras-chave separadas por vírgula (padrão: as seis buscas de aprendiz/primeiro emprego)",
    )
    p.add_argument("--sem-home-office", action="store_true", help="Não incluir vagas remotas/home office")
    p.add_argument("--proximas", action="store_true", help="Incluir cidades num raio de ~100 km de Ponta Grossa")
    p.add_argument("--incluir-restritas", action="store_true", help="Mostrar também vagas que pedem 16/17/18+ anos")
    p.add_argument("--sem-navegador", action="store_true", help="Não usar Playwright (desliga a fonte Daju)")
    p.add_argument("--saida", default="saida", help="Pasta de saída (padrão: saida)")
    p.add_argument("--max", type=int, default=300, help="Máximo de vagas no relatório")
    p.add_argument("--timeout", type=int, default=40, help="Timeout por requisição em segundos")
    p.add_argument("--abrir", action="store_true", help="Abrir o relatório HTML no navegador ao final")
    p.add_argument("--listar-fontes", action="store_true", help="Listar as fontes disponíveis e sair")
    p.add_argument("--version", action="version", version=f"vagas15 {__version__}")
    return p


def print_sources() -> None:
    table = Table(title="Fontes disponíveis", show_lines=False)
    table.add_column("nome", style="cyan")
    table.add_column("rótulo")
    table.add_column("grupo")
    table.add_column("tipo")
    table.add_column("descrição", overflow="fold")
    for group, src in ALL:
        table.add_row(src.name, src.label, group, src.kind, src.description)
    console.print(table)


def on_source(group: str, res) -> None:
    style = STATUS_STYLE.get(res.status, "white")
    n = len(res.jobs)
    extra = f" [green]({n} vaga{'s' if n != 1 else ''})[/green]" if res.status == "ok" else ""
    console.print(
        f"  [{style}]•[/{style}] [bold]{res.label:<18}[/bold] "
        f"[{style}]{STATUS_LABEL.get(res.status, res.status):<16}[/{style}]{extra} "
        f"[dim]{res.detail}[/dim]"
    )


def render_summary(run: RunResult) -> None:
    jobs = run.jobs
    remote = sum(1 for j in jobs if j.remote)
    console.print()
    console.print(
        Panel.fit(
            f"[bold green]{len(jobs)} vaga(s)[/bold green] para 15 anos em "
            f"[bold]{run.cfg.city}/{run.cfg.uf}[/bold] + home office "
            f"([cyan]{remote} home office[/cyan])\n"
            f"[yellow]{len(run.excluded_age)} removida(s)[/yellow] por exigirem 16/17/18+ anos "
            f"· gerado em {run.generated_at.strftime('%d/%m/%Y %H:%M')}",
            border_style="green" if jobs else "yellow",
        )
    )

    if not jobs:
        return

    table = Table(show_lines=False, header_style="bold cyan", expand=False)
    table.add_column("#", justify="right", style="dim")
    table.add_column("Fonte", style="cyan")
    table.add_column("Vaga", overflow="fold", max_width=46)
    table.add_column("Empresa", overflow="fold", max_width=24)
    table.add_column("Local")
    table.add_column("Publicada", style="dim")
    for i, job in enumerate(jobs[:25], 1):
        loc = "Home office" if job.remote and not job.city else job.location
        table.add_row(
            str(i),
            job.source,
            job.title,
            job.company or "—",
            loc,
            br_date(job.published) or "—",
        )
    console.print(table)
    if len(jobs) > 25:
        console.print(f"[dim]… e mais {len(jobs) - 25} vagas no relatório HTML.[/dim]")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.listar_fontes:
        print_sources()
        return 0

    sources = [s.strip() for s in args.fontes.split(",") if s.strip()]
    for s in sources:
        if s not in BY_NAME:
            console.print(f"[red]Fonte desconhecida:[/red] {s}. Use --listar-fontes")
            return 2

    keywords = [k.strip() for k in args.palavras.split(",") if k.strip()]
    if not keywords:
        keywords = list(DEFAULT_KEYWORDS)

    cfg = Config(
        city=args.cidade,
        uf=args.uf.upper(),
        include_remote=not args.sem_home_office,
        nearby=args.proximas,
        sources=sources,
        keywords=keywords,
        include_blocked_age=args.incluir_restritas,
        max_items=args.max,
        timeout=args.timeout,
        browser=not args.sem_navegador,
        output_dir=args.saida,
    )

    console.rule("[bold]Vagas 15[/bold] · Jovem Aprendiz · Ponta Grossa + home office")
    console.print(
        f"Cidade: [bold]{cfg.city}/{cfg.uf}[/bold] · home office: "
        f"{'sim' if cfg.include_remote else 'não'} · próximas: {'sim' if cfg.nearby else 'não'} · "
        f"fontes: {', '.join(sources) if sources else 'todas'}\n"
        f"Palavras: [dim]{', '.join(keywords)}[/dim]\n"
    )

    run_result = run(cfg, on_source=on_source)

    from .update import detectar_novas

    run_result.new_uids, novas = detectar_novas(args.saida, run_result.jobs)

    paths = save_all(run_result, args.saida)
    render_summary(run_result)

    if novas:
        from .notify import avisar_novas_vagas

        console.print(
            f"[green]{len(novas)} vaga(s) nova(s)[/green] desde a última atualização · "
            f"{avisar_novas_vagas(novas)} · se candidatar: [bold]python candidatar.py --indice N[/bold]"
        )

    console.print()
    console.print(f"[green]Relatório HTML:[/green] {os.path.abspath(paths['html'])}")
    console.print(f"[green]Planilha CSV:[/green]   {os.path.abspath(paths['csv'])}")
    console.print(f"[green]JSON:[/green]           {os.path.abspath(paths['json'])}")

    if args.abrir:
        try:
            webbrowser.open("file://" + os.path.abspath(paths["html"]))
        except Exception:  # noqa: BLE001
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
