from typing import Optional

import typer

from ...core import StageMode
from ...pipeline import PipelineManager
from ...storage import WorkspaceManager
from ..context import ctx
from ..display import console, print_stage_table

app = typer.Typer(help="Управление этапами пайплайна")


def _pipeline() -> PipelineManager:
    return PipelineManager(ctx.project, ctx.db, ctx.ws)


@app.command("add")
def add(
    title: str = typer.Argument(..., help="Название этапа"),
    mode: StageMode = typer.Option(StageMode.TREE, "--mode", "-m", help="single — один workspace, tree — дерево гипотез"),
    description: str = typer.Option("", "--description", "-d", help="Описание этапа"),
):
    """Добавить новый этап в пайплайн."""
    pm = _pipeline()
    stage = pm.add_stage(title=title, description=description, mode=mode)
    console.print(f"[green]✓ Этап добавлен:[/] [bold]{stage.order}. {stage.title}[/] ({stage.mode.value})")
    console.print(f"  [dim]ID:[/] {stage.id[:8]}")


@app.command("list")
def list_stages():
    """Показать все этапы текущего проекта."""
    stages = ctx.db.list_stages(ctx.project.id)
    print_stage_table(stages)


@app.command("show")
def show(stage_ref: str = typer.Argument(..., help="Номер или ID этапа")):
    """Показать детали этапа и его дерево гипотез."""
    from ...reporting.tree_view import render_hypothesis_tree
    stage = ctx.require_stage(stage_ref)
    hypotheses = ctx.db.list_hypotheses(stage.id)
    rich_tree = render_hypothesis_tree(stage, hypotheses, console)

    console.print(f"[bold]Этап {stage.order}: {stage.title}[/]")
    console.print(f"  Режим: {stage.mode.value} | Статус: {stage.status.value}")
    if stage.description:
        console.print(f"  {stage.description}")
    console.print()
    console.print(rich_tree)


@app.command("reorder")
def reorder(
    stage_ref: str = typer.Argument(..., help="ID или текущий номер этапа"),
    position: int = typer.Option(..., "--position", "-p", help="Новая позиция (0-based)"),
):
    """Изменить порядок этапа в пайплайне."""
    stage = ctx.require_stage(stage_ref)
    pm = _pipeline()
    updated = pm.reorder_stage(stage.id, position)
    console.print(f"[green]✓ Порядок обновлён.[/]")
    print_stage_table(updated)


@app.command("remove")
def remove(
    stage_ref: str = typer.Argument(..., help="ID или номер этапа"),
    force: bool = typer.Option(False, "--force", "-f", help="Не запрашивать подтверждение"),
):
    """Удалить этап (и все его гипотезы)."""
    stage = ctx.require_stage(stage_ref)
    hyps = ctx.db.list_hypotheses(stage.id)
    if hyps and not force:
        typer.confirm(
            f"Этап '{stage.title}' содержит {len(hyps)} гипотез. Удалить всё?",
            abort=True,
        )
    pm = _pipeline()
    pm.remove_stage(stage.id)
    console.print(f"[green]✓ Этап удалён:[/] {stage.title}")
