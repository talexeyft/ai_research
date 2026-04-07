from rich.console import Console
from rich.panel import Panel
from rich.columns import Columns
from rich.text import Text
from rich.tree import Tree

from ..core import HypothesisNode, ResearchProject, Stage
from ..storage import Database
from .tree_view import render_hypothesis_tree


def render_pipeline(
    project: ResearchProject,
    stages: list[Stage],
    db: Database,
    console: Console | None = None,
) -> None:
    """Отображает полный пайплайн проекта: все этапы с их деревьями гипотез."""
    if console is None:
        console = Console()

    console.rule(f"[bold blue]{project.name}[/bold blue]")
    console.print(f"[dim]{project.research_question}[/]")
    console.print()

    if not stages:
        console.print("[dim]Нет этапов. Добавьте: hypo stage add 'Название' --mode tree[/]")
        return

    for stage in stages:
        hypotheses = db.list_hypotheses(stage.id)
        tree = render_hypothesis_tree(stage, hypotheses, console)
        console.print(tree)
        console.print()


def render_pipeline_summary(
    project: ResearchProject,
    stages: list[Stage],
    db: Database,
    console: Console | None = None,
) -> None:
    """Компактный обзор пайплайна в виде таблицы."""
    from rich.table import Table

    if console is None:
        console = Console()

    table = Table(title=f"Пайплайн: {project.name}", show_lines=True)
    table.add_column("#", style="dim", width=3)
    table.add_column("Этап", style="bold")
    table.add_column("Режим", width=8)
    table.add_column("Статус", width=12)
    table.add_column("Гипотезы", width=10)
    table.add_column("Выполнено", width=10)

    for stage in stages:
        hyps = db.list_hypotheses(stage.id)
        verified = sum(1 for h in hyps if h.status.value in ("verified",))
        status_style = {"draft": "dim", "active": "cyan", "completed": "green"}.get(stage.status.value, "")
        table.add_row(
            str(stage.order),
            stage.title,
            stage.mode.value,
            f"[{status_style}]{stage.status.value}[/]" if status_style else stage.status.value,
            str(len(hyps)),
            f"{verified}/{len(hyps)}" if hyps else "—",
        )

    console.print(table)
