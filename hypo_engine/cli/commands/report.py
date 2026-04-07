from typing import Optional

import typer

from ...reporting import Reporter, HypothesisComparator
from ..context import ctx
from ..display import console
from .hypothesis import _find_hypothesis

app = typer.Typer(help="Отчёты и визуализация результатов")


@app.command("show")
def show(
    hyp_id: str = typer.Argument(..., help="ID гипотезы"),
    stage_ref: str = typer.Option(..., "--stage", "-s"),
    save: bool = typer.Option(True, "--save/--no-save", help="Сохранить отчёт в файл"),
):
    """Показать отчёт по гипотезе."""
    stage = ctx.require_stage(stage_ref)
    hyp = _find_hypothesis(hyp_id)
    reporter = Reporter(ctx.db, ctx.ws)
    report_text = reporter.hypothesis_report(stage, hyp)
    console.print(report_text)
    if save:
        workspace = ctx.ws.hypothesis_workspace(stage, hyp)
        report_path = workspace / "reports" / "report.md"
        console.print(f"\n[dim]Сохранено:[/] {report_path}")


@app.command("stage")
def stage_report(stage_ref: str = typer.Argument(..., help="Номер или ID этапа")):
    """Сводный отчёт по этапу."""
    stage = ctx.require_stage(stage_ref)
    reporter = Reporter(ctx.db, ctx.ws)
    report_text = reporter.stage_report(stage)
    console.print(report_text)


@app.command("compare")
def compare(
    stage_ref: str = typer.Option(..., "--stage", "-s"),
    hyp_ids: str = typer.Argument(..., help="ID гипотез через запятую"),
    chart: bool = typer.Option(True, "--chart/--no-chart", help="Создать сравнительный график"),
):
    """Сравнить результаты нескольких гипотез."""
    stage = ctx.require_stage(stage_ref)
    ids = [hid.strip() for hid in hyp_ids.split(",")]

    reporter = Reporter(ctx.db, ctx.ws)
    report_text = reporter.compare_report(stage, ids)
    console.print(report_text)

    if chart:
        import tempfile
        from pathlib import Path
        comparator = HypothesisComparator(ctx.db, ctx.ws)
        out_dir = Path(tempfile.mkdtemp())
        chart_path = comparator.render_comparison_chart(stage, ids, out_dir)
        if chart_path:
            console.print(f"\n[dim]График:[/] {chart_path}")
        else:
            console.print("[dim](нет числовых метрик для графика)[/]")


@app.command("best")
def best(
    stage_ref: str = typer.Option(..., "--stage", "-s"),
    metric: str = typer.Option(..., "--metric", "-m", help="Ключ метрики для сравнения"),
    minimize: bool = typer.Option(False, "--minimize", help="Минимизировать метрику (по умолчанию максимизируем)"),
):
    """Найти лучшую гипотезу по заданной метрике."""
    stage = ctx.require_stage(stage_ref)
    comparator = HypothesisComparator(ctx.db, ctx.ws)
    best_hyp = comparator.best_hypothesis(stage, metric, maximize=not minimize)
    if not best_hyp:
        console.print(f"[dim]Нет гипотез с метрикой '{metric}'.[/]")
        return
    console.print(f"[green]Лучшая по '{metric}':[/] [bold]{best_hyp.title}[/]")
    console.print(f"  Значение: {best_hyp.metrics.get(metric)}")
    console.print(f"  ID: {best_hyp.id[:8]}")
