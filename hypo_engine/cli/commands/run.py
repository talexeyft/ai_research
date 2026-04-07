from typing import Optional

import typer

from ...hypothesis import HypothesisVerifier
from ...llm import get_router
from ...pipeline import PipelineManager, WorkspaceInheritance
from ..context import ctx
from ..display import console
from .hypothesis import _find_hypothesis

app = typer.Typer(help="Запуск верификации гипотез")


@app.command("verify")
def verify(
    hyp_id: str = typer.Argument(..., help="ID гипотезы"),
    stage_ref: str = typer.Option(..., "--stage", "-s", help="Номер или ID этапа"),
    max_iter: int = typer.Option(20, "--max-iter", "-i", help="Максимум итераций агента"),
    provider: Optional[str] = typer.Option(None, "--provider", "-p", help="LLM-провайдер"),
    model: Optional[str] = typer.Option(None, "--model", "-m", help="Модель"),
    force_rebuild: bool = typer.Option(False, "--rebuild", help="Пересобрать workspace заново"),
):
    """Запустить верификацию гипотезы через CodeAgent."""
    stage = ctx.require_stage(stage_ref)
    hyp = _find_hypothesis(hyp_id)

    effective_provider = provider or ctx.project.llm_config.default_provider
    llm = get_router().get(effective_provider, model)

    inheritance = WorkspaceInheritance(ctx.db, ctx.ws)
    verifier = HypothesisVerifier(
        db=ctx.db,
        inheritance=inheritance,
        llm=llm,
        max_iterations=max_iter,
        timeout=300,
    )

    console.print(f"[bold]Верификация:[/] {hyp.title}")
    console.print(f"  Этап: {stage.title} | Провайдер: {effective_provider}")
    console.print()

    def progress_callback(msg: str):
        console.print(f"  [dim]{msg}[/]")

    updated_hyp = verifier.verify(
        stage=stage,
        hypothesis=hyp,
        research_question=ctx.project.research_question,
        on_progress=progress_callback,
    )

    console.print()
    status_color = "green" if updated_hyp.status.value == "verified" else "red"
    console.print(f"[{status_color}]Статус:[/{status_color}] {updated_hyp.status.value}")
    if updated_hyp.metrics:
        console.print(f"  Метрики: {updated_hyp.metrics}")
    if updated_hyp.results_summary:
        console.print(f"\n  {updated_hyp.results_summary[:400]}")


@app.command("stage")
def run_stage(
    stage_ref: str = typer.Argument(..., help="Номер или ID этапа"),
    status_filter: str = typer.Option("draft", "--status", help="Запускать только гипотезы с этим статусом"),
    max_iter: int = typer.Option(20, "--max-iter", "-i"),
    provider: Optional[str] = typer.Option(None, "--provider", "-p"),
):
    """Запустить верификацию всех гипотез этапа (по статусу)."""
    stage = ctx.require_stage(stage_ref)
    hyps = ctx.db.list_hypotheses(stage.id)
    candidates = [h for h in hyps if h.status.value == status_filter]

    if not candidates:
        console.print(f"[dim]Нет гипотез со статусом '{status_filter}' в этапе '{stage.title}'.[/]")
        return

    console.print(f"[bold]Запуск {len(candidates)} гипотез...[/]")

    effective_provider = provider or ctx.project.llm_config.default_provider
    llm = get_router().get(effective_provider)
    inheritance = WorkspaceInheritance(ctx.db, ctx.ws)
    verifier = HypothesisVerifier(
        db=ctx.db, inheritance=inheritance, llm=llm, max_iterations=max_iter,
    )

    for i, hyp in enumerate(candidates, 1):
        console.print(f"\n[bold][{i}/{len(candidates)}][/] {hyp.title}")
        try:
            updated = verifier.verify(
                stage=stage, hypothesis=hyp,
                research_question=ctx.project.research_question,
                on_progress=lambda msg: console.print(f"  [dim]{msg}[/]"),
            )
            color = "green" if updated.status.value == "verified" else "red"
            console.print(f"  [{color}]{updated.status.value}[/]")
        except Exception as e:
            console.print(f"  [red]Ошибка:[/] {e}")
