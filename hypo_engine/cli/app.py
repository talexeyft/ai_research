import typer

from .commands import project, stage, hypothesis, tree, run, branch, flags, report

app = typer.Typer(
    name="hypo",
    help="HypoEngine — исследование через пайплайн этапов и дерево гипотез",
    no_args_is_help=True,
)

app.add_typer(project.app, name="project", help="Управление проектами")
app.add_typer(stage.app, name="stage", help="Управление этапами пайплайна")
app.add_typer(hypothesis.app, name="hyp", help="Управление гипотезами")
app.add_typer(tree.app, name="tree", help="Дерево гипотез")
app.add_typer(run.app, name="run", help="Верификация гипотез")
app.add_typer(branch.app, name="branch", help="Синхронизация кода между ветками")
app.add_typer(flags.app, name="flags", help="Feature flags")
app.add_typer(report.app, name="report", help="Отчёты")


@app.command("status")
def status():
    """Показать статус текущего проекта и пайплайн."""
    from ..config import settings
    from .display import console
    from ..storage import Database, WorkspaceManager
    from ..reporting.pipeline_view import render_pipeline_summary

    current = settings.get_current_project()
    if not current:
        console.print("[dim]Нет активного проекта. Создайте: hypo project create 'Вопрос'[/]")
        return

    project_dir = settings.get_project_dir(current)
    db = Database(project_dir / "hypo.db")
    proj = db.get_project_by_name(current)
    if not proj:
        console.print(f"[red]Проект '{current}' не найден.[/]")
        return

    stages = db.list_stages(proj.id)
    ws = WorkspaceManager(project_dir)
    render_pipeline_summary(proj, stages, db, console)


def main():
    app()


if __name__ == "__main__":
    main()
