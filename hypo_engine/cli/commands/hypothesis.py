from typing import Optional

import typer

from ...core import HypothesisNode, HypothesisStatus
from ...branch import BranchManager
from ...hypothesis import HypothesisCombiner
from ..context import ctx
from ..display import console, print_hypothesis_table, print_hypothesis_detail

app = typer.Typer(help="Управление гипотезами")


@app.command("add")
def add(
    title: str = typer.Argument(..., help="Название гипотезы"),
    stage_ref: str = typer.Option(..., "--stage", "-s", help="Номер или ID этапа"),
    description: str = typer.Option("", "--description", "-d", help="Описание гипотезы"),
    plan: str = typer.Option("", "--plan", "-p", help="План верификации"),
    parent: Optional[str] = typer.Option(None, "--parent", help="ID родительской гипотезы"),
    upstream: Optional[str] = typer.Option(None, "--upstream", help="ID upstream-гипотезы из предыдущего этапа"),
):
    """Вручную добавить гипотезу."""
    stage = ctx.require_stage(stage_ref)
    node = HypothesisNode(
        stage_id=stage.id,
        parent_id=parent,
        upstream_hypothesis_id=upstream,
        title=title,
        description=description,
        verification_plan=plan,
        status=HypothesisStatus.DRAFT,
    )
    ctx.db.save_hypothesis(node)
    console.print(f"[green]✓ Гипотеза добавлена:[/] [bold]{node.title}[/]")
    console.print(f"  [dim]ID:[/] {node.id[:8]}")


@app.command("list")
def list_hypotheses(
    stage_ref: str = typer.Option(..., "--stage", "-s", help="Номер или ID этапа"),
    status: Optional[str] = typer.Option(None, "--status", help="Фильтр по статусу"),
):
    """Показать гипотезы этапа."""
    stage = ctx.require_stage(stage_ref)
    hyps = ctx.db.list_hypotheses(stage.id)
    if status:
        hyps = [h for h in hyps if h.status.value == status]
    print_hypothesis_table(hyps, title=f"Гипотезы: {stage.title}")


@app.command("show")
def show(hyp_id: str = typer.Argument(..., help="ID гипотезы (полный или 8 символов)")):
    """Показать детальную информацию о гипотезе."""
    hyp = _find_hypothesis(hyp_id)
    print_hypothesis_detail(hyp)


@app.command("edit")
def edit(
    hyp_id: str = typer.Argument(..., help="ID гипотезы"),
    title: Optional[str] = typer.Option(None, "--title", "-t"),
    description: Optional[str] = typer.Option(None, "--description", "-d"),
    plan: Optional[str] = typer.Option(None, "--plan", "-p"),
    tags: Optional[str] = typer.Option(None, "--tags", help="Теги через запятую"),
):
    """Изменить поля гипотезы."""
    from datetime import datetime
    hyp = _find_hypothesis(hyp_id)
    if title:
        hyp.title = title
    if description:
        hyp.description = description
    if plan:
        hyp.verification_plan = plan
    if tags:
        hyp.tags = [t.strip() for t in tags.split(",")]
    hyp.updated_at = datetime.utcnow()
    ctx.db.save_hypothesis(hyp)
    console.print(f"[green]✓ Обновлена:[/] {hyp.title}")


@app.command("status")
def set_status(
    hyp_id: str = typer.Argument(..., help="ID гипотезы"),
    status: HypothesisStatus = typer.Argument(..., help="Новый статус"),
):
    """Изменить статус гипотезы."""
    hyp = _find_hypothesis(hyp_id)
    manager = BranchManager(ctx.db, ctx.ws)
    manager.set_status(hyp, status)
    console.print(f"[green]✓ Статус обновлён:[/] {hyp.title} → {status.value}")


@app.command("freeze")
def freeze(hyp_id: str = typer.Argument(..., help="ID гипотезы")):
    """Заморозить ветку (тупиковая)."""
    hyp = _find_hypothesis(hyp_id)
    manager = BranchManager(ctx.db, ctx.ws)
    manager.freeze(hyp)
    console.print(f"[blue]❄ Заморожена:[/] {hyp.title}")


@app.command("unfreeze")
def unfreeze(hyp_id: str = typer.Argument(..., help="ID гипотезы")):
    """Разморозить ветку."""
    hyp = _find_hypothesis(hyp_id)
    manager = BranchManager(ctx.db, ctx.ws)
    manager.unfreeze(hyp)
    console.print(f"[cyan]● Разморожена:[/] {hyp.title}")


@app.command("delete")
def delete(
    hyp_id: str = typer.Argument(..., help="ID гипотезы"),
    stage_ref: str = typer.Option(..., "--stage", "-s", help="Номер или ID этапа"),
    recursive: bool = typer.Option(True, "--recursive/--no-recursive"),
    force: bool = typer.Option(False, "--force", "-f"),
):
    """Удалить гипотезу (и дочерние)."""
    stage = ctx.require_stage(stage_ref)
    hyp = _find_hypothesis(hyp_id)
    if not force:
        typer.confirm(f"Удалить '{hyp.title}'?", abort=True)
    manager = BranchManager(ctx.db, ctx.ws)
    deleted = manager.delete_branch(stage, hyp, recursive=recursive)
    console.print(f"[green]✓ Удалено гипотез:[/] {len(deleted)}")


@app.command("merge")
def merge(
    hyp_id1: str = typer.Argument(..., help="ID первой гипотезы"),
    hyp_id2: str = typer.Argument(..., help="ID второй гипотезы"),
    stage_ref: str = typer.Option(..., "--stage", "-s", help="Номер или ID этапа"),
    title: str = typer.Option("", "--title", "-t", help="Название новой объединённой гипотезы"),
):
    """Слить две гипотезы в одну."""
    from ...llm import get_router
    stage = ctx.require_stage(stage_ref)
    hyp1 = _find_hypothesis(hyp_id1)
    hyp2 = _find_hypothesis(hyp_id2)
    llm = get_router().get(ctx.project.llm_config.default_provider)
    combiner = HypothesisCombiner(ctx.db, ctx.ws, llm)
    merged = combiner.merge(stage, hyp1, hyp2, title)
    console.print(f"[green]✓ Гипотезы слиты:[/] [bold]{merged.title}[/]")
    console.print(f"  [dim]ID:[/] {merged.id[:8]}")


@app.command("analyze")
def analyze(
    hyp_id: str = typer.Argument(..., help="ID гипотезы"),
    stage_ref: str = typer.Option(..., "--stage", "-s", help="Номер или ID этапа"),
):
    """Глубокий LLM-анализ ветки гипотезы."""
    from ...hypothesis import HypothesisAnalyzer
    from ...llm import get_router
    from ...pipeline import PipelineManager

    stage = ctx.require_stage(stage_ref)
    hyp = _find_hypothesis(hyp_id)
    llm = get_router().get(ctx.project.llm_config.default_provider)
    pm = PipelineManager(ctx.project, ctx.db, ctx.ws)
    analyzer = HypothesisAnalyzer(ctx.db, ctx.ws, llm)

    context = pm.get_context_for_stage(stage)
    with console.status("Анализирую..."):
        analysis = analyzer.analyze_branch(stage, hyp)

    console.print()
    console.print(f"[bold]Анализ: {hyp.title}[/]")
    console.print(analysis)


@app.command("suggest")
def suggest(stage_ref: str = typer.Option(..., "--stage", "-s", help="Номер или ID этапа")):
    """Предложить направления для новых гипотез на основе текущих результатов."""
    from ...hypothesis import HypothesisAnalyzer
    from ...llm import get_router
    from ...pipeline import PipelineManager

    stage = ctx.require_stage(stage_ref)
    llm = get_router().get(ctx.project.llm_config.default_provider)
    pm = PipelineManager(ctx.project, ctx.db, ctx.ws)
    analyzer = HypothesisAnalyzer(ctx.db, ctx.ws, llm)
    context = pm.get_context_for_stage(stage)

    with console.status("Генерирую предложения..."):
        suggestions = analyzer.suggest_next_hypotheses(stage, context)

    console.print()
    console.print(f"[bold]Предложения для этапа '{stage.title}':[/]")
    console.print(suggestions)


def _find_hypothesis(hyp_id: str) -> HypothesisNode:
    """Ищет гипотезу по полному ID или 8-символьному префиксу."""
    from ...core import HypothesisStatus
    stages = ctx.db.list_stages(ctx.project.id)
    for stage in stages:
        hyps = ctx.db.list_hypotheses(stage.id)
        for h in hyps:
            if h.id == hyp_id or h.id.startswith(hyp_id):
                return h
    typer.echo(f"Гипотеза не найдена: {hyp_id}", err=True)
    raise typer.Exit(1)
