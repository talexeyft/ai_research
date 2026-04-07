from typing import Optional

import typer

from ...core import StageMode
from ...hypothesis import HypothesisGenerator
from ...llm import get_router
from ...pipeline import PipelineManager
from ...reporting.pipeline_view import render_pipeline, render_pipeline_summary
from ...reporting.tree_view import render_hypothesis_tree
from ..context import ctx
from ..display import console

app = typer.Typer(help="Дерево гипотез")


@app.command("show")
def show(
    stage_ref: Optional[str] = typer.Option(None, "--stage", "-s", help="Номер или ID этапа (без аргумента — весь пайплайн)"),
    summary: bool = typer.Option(False, "--summary", help="Компактный вид вместо дерева"),
):
    """Показать дерево гипотез (или весь пайплайн)."""
    stages = ctx.db.list_stages(ctx.project.id)

    if summary:
        render_pipeline_summary(ctx.project, stages, ctx.db, console)
        return

    if stage_ref:
        stage = ctx.require_stage(stage_ref)
        hyps = ctx.db.list_hypotheses(stage.id)
        rich_tree = render_hypothesis_tree(stage, hyps, console)
        console.print(rich_tree)
    else:
        render_pipeline(ctx.project, stages, ctx.db, console)


@app.command("generate")
def generate(
    stage_ref: str = typer.Option(..., "--stage", "-s", help="Номер или ID этапа"),
    num: int = typer.Option(4, "--num", "-n", help="Количество гипотез для tree-режима"),
    upstream: Optional[str] = typer.Option(None, "--upstream", "-u", help="ID upstream-гипотезы из предыдущего этапа"),
    add_to_parent: Optional[str] = typer.Option(None, "--parent", "-p", help="Генерировать как дочерние для этой гипотезы"),
):
    """Сгенерировать дерево гипотез для этапа через LLM."""
    stage = ctx.require_stage(stage_ref)
    llm = get_router().get(ctx.project.llm_config.default_provider)
    pm = PipelineManager(ctx.project, ctx.db, ctx.ws)
    generator = HypothesisGenerator(llm, ctx.db)
    context = pm.get_context_for_stage(stage)

    upstream_hyp = None
    if upstream:
        from .hypothesis import _find_hypothesis
        upstream_hyp = _find_hypothesis(upstream)

    if add_to_parent:
        from .hypothesis import _find_hypothesis
        parent_hyp = _find_hypothesis(add_to_parent)
        with console.status(f"Генерирую дочерние гипотезы для '{parent_hyp.title}'..."):
            nodes = generator.generate_subtree(stage, parent_hyp, context, num_children=num)
    else:
        with console.status(f"Генерирую гипотезы для этапа '{stage.title}'..."):
            nodes = generator.generate_for_stage(stage, context, upstream_hyp, num_hypotheses=num)

    console.print(f"[green]✓ Создано гипотез:[/] {len(nodes)}")
    for n in nodes:
        console.print(f"  [dim]{n.id[:8]}[/] {n.title}")

    console.print()
    hyps = ctx.db.list_hypotheses(stage.id)
    rich_tree = render_hypothesis_tree(stage, hyps, console)
    console.print(rich_tree)


@app.command("export")
def export(
    output: str = typer.Option("pipeline.md", "--output", "-o", help="Файл для экспорта"),
):
    """Экспорт пайплайна в markdown."""
    from ...reporting import Reporter
    stages = ctx.db.list_stages(ctx.project.id)

    lines = [f"# {ctx.project.name}", f"**Вопрос:** {ctx.project.research_question}", ""]
    reporter = Reporter(ctx.db, ctx.ws)
    for stage in stages:
        lines.append(reporter.stage_report(stage))
        lines.append("")

    Path(output).write_text("\n".join(lines), encoding="utf-8")
    console.print(f"[green]✓ Экспортировано:[/] {output}")
