"""Rich-хелперы для вывода в CLI."""
from datetime import datetime
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from ..core import HypothesisNode, HypothesisStatus, ResearchProject, Stage

console = Console()

STATUS_STYLE = {
    "draft": "dim white",
    "active": "bold cyan",
    "verifying": "bold yellow",
    "verified": "bold green",
    "failed": "bold red",
    "frozen": "dim blue",
    "merged": "dim magenta",
    "completed": "bold green",
}

STATUS_ICON = {
    "draft": "○",
    "active": "●",
    "verifying": "⟳",
    "verified": "✓",
    "failed": "✗",
    "frozen": "❄",
    "merged": "⋈",
    "completed": "✓",
}


def styled_status(status: str) -> Text:
    style = STATUS_STYLE.get(status, "white")
    icon = STATUS_ICON.get(status, "?")
    return Text(f"{icon} {status}", style=style)


def print_hypothesis_table(hypotheses: list[HypothesisNode], title: str = "Гипотезы") -> None:
    if not hypotheses:
        console.print("[dim]Нет гипотез.[/]")
        return
    table = Table(title=title, show_lines=False)
    table.add_column("ID", style="dim", width=10)
    table.add_column("Статус", width=12)
    table.add_column("Название")
    table.add_column("Метрики", width=30)

    for h in hypotheses:
        metrics_str = ", ".join(f"{k}={v}" for k, v in list(h.metrics.items())[:3])
        table.add_row(
            h.id[:8],
            styled_status(h.status.value),
            h.title,
            metrics_str or "—",
        )
    console.print(table)


def print_stage_table(stages: list[Stage]) -> None:
    if not stages:
        console.print("[dim]Нет этапов.[/]")
        return
    table = Table(title="Этапы пайплайна", show_lines=False)
    table.add_column("#", style="dim", width=4)
    table.add_column("ID", style="dim", width=10)
    table.add_column("Название")
    table.add_column("Режим", width=8)
    table.add_column("Статус", width=12)

    for s in stages:
        table.add_row(
            str(s.order),
            s.id[:8],
            s.title,
            s.mode.value,
            styled_status(s.status.value),
        )
    console.print(table)


def print_project_info(project: ResearchProject, stages: list[Stage]) -> None:
    info = (
        f"[bold]{project.name}[/]\n"
        f"[dim]ID:[/] {project.id[:8]}\n"
        f"[dim]Вопрос:[/] {project.research_question}\n"
        f"[dim]Этапов:[/] {len(stages)}\n"
        f"[dim]Создан:[/] {project.created_at.strftime('%Y-%m-%d %H:%M')}"
    )
    console.print(Panel(info, title="Проект", expand=False))


def print_hypothesis_detail(hyp: HypothesisNode) -> None:
    lines = [
        f"[bold]{hyp.title}[/]",
        f"[dim]ID:[/] {hyp.id[:8]}",
        f"[dim]Статус:[/] {styled_status(hyp.status.value).markup}",
        f"[dim]Этап:[/] {hyp.stage_id[:8]}",
        "",
        f"[dim]Описание:[/]\n{hyp.description}",
    ]
    if hyp.verification_plan:
        lines += ["", f"[dim]План:[/]\n{hyp.verification_plan}"]
    if hyp.metrics:
        lines += ["", f"[dim]Метрики:[/] {hyp.metrics}"]
    if hyp.results_summary:
        lines += ["", f"[dim]Результат:[/]\n{hyp.results_summary[:600]}"]
    console.print(Panel("\n".join(lines), title="Гипотеза", expand=False))
