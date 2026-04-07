from typing import Optional
from pathlib import Path

import typer

from ...config import settings
from ...core import LLMConfig, ResearchProject
from ...storage import Database, WorkspaceManager
from ..display import console, print_project_info, print_stage_table

app = typer.Typer(help="Управление проектами исследования")


@app.command("create")
def create(
    research_question: str = typer.Argument(..., help="Исследовательский вопрос"),
    name: Optional[str] = typer.Option(None, "--name", "-n", help="Имя проекта (по умолчанию из вопроса)"),
    context: str = typer.Option("", "--context", "-c", help="Дополнительный контекст"),
    provider: str = typer.Option("anthropic", "--provider", "-p", help="LLM-провайдер: anthropic/openai/ollama"),
):
    """Создать новый проект исследования."""
    import re
    if not name:
        name = re.sub(r"[^\w\s-]", "", research_question.lower())[:40].strip().replace(" ", "_")

    project_dir = settings.get_project_dir(name)
    if project_dir.exists():
        typer.echo(f"Проект '{name}' уже существует. Откройте его: hypo project open {name}", err=True)
        raise typer.Exit(1)

    project_dir.mkdir(parents=True, exist_ok=True)
    db = Database(project_dir / "hypo.db")

    project = ResearchProject(
        name=name,
        research_question=research_question,
        context=context,
        llm_config=LLMConfig(default_provider=provider),
    )
    db.save_project(project)
    settings.set_current_project(name)

    console.print(f"[green]✓ Создан проект:[/] [bold]{name}[/]")
    console.print(f"  [dim]Вопрос:[/] {research_question}")
    console.print(f"  [dim]Директория:[/] {project_dir}")
    console.print()
    console.print("Следующий шаг:")
    console.print(f"  [cyan]hypo stage add 'Название этапа' --mode tree[/]")


@app.command("open")
def open_project(name: str = typer.Argument(..., help="Имя проекта")):
    """Открыть (переключиться на) существующий проект."""
    project_dir = settings.get_project_dir(name)
    if not (project_dir / "hypo.db").exists():
        typer.echo(f"Проект '{name}' не найден.", err=True)
        raise typer.Exit(1)
    settings.set_current_project(name)
    console.print(f"[green]✓ Активный проект:[/] [bold]{name}[/]")


@app.command("list")
def list_projects():
    """Показать все проекты."""
    projects_dir = settings.projects_dir
    if not projects_dir.exists():
        console.print("[dim]Нет проектов.[/]")
        return

    current = settings.get_current_project()
    from rich.table import Table
    table = Table(title="Проекты")
    table.add_column("*", width=3)
    table.add_column("Имя")
    table.add_column("Вопрос")
    table.add_column("Создан", width=12)

    for d in sorted(projects_dir.iterdir()):
        if not d.is_dir() or not (d / "hypo.db").exists():
            continue
        db = Database(d / "hypo.db")
        proj = db.get_project_by_name(d.name)
        if not proj:
            continue
        marker = "[green]●[/]" if proj.name == current else " "
        table.add_row(marker, proj.name, proj.research_question[:60], proj.created_at.strftime("%Y-%m-%d"))

    console.print(table)


@app.command("info")
def info():
    """Информация о текущем проекте."""
    from ..context import ctx
    stages = ctx.db.list_stages(ctx.project.id)
    print_project_info(ctx.project, stages)
    print_stage_table(stages)
