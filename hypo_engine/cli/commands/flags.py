from typing import Optional

import typer

from ...branch import FeatureFlags
from ...config import settings
from ..context import ctx
from ..display import console

app = typer.Typer(help="Управление feature flags для параллельных гипотез")


def _flags() -> FeatureFlags:
    project_dir = settings.get_project_dir(ctx.project.name)
    return FeatureFlags(project_dir)


@app.command("list")
def list_flags():
    """Показать все feature flags."""
    flags = _flags()
    all_flags = flags.all()
    if not all_flags:
        console.print("[dim]Нет флагов. Добавьте: hypo flags set <key> <value>[/]")
        return

    from rich.table import Table
    table = Table(title="Feature Flags")
    table.add_column("Ключ", style="bold")
    table.add_column("Значение", width=12)

    for key, value in sorted(all_flags.items()):
        style = "green" if value else "dim"
        table.add_row(key, f"[{style}]{value}[/]")
    console.print(table)


@app.command("set")
def set_flag(
    key: str = typer.Argument(..., help="Ключ флага"),
    value: str = typer.Argument(..., help="Значение (true/false/любое строковое значение)"),
):
    """Установить значение флага."""
    flags = _flags()
    # Парсим булевые значения
    parsed = value
    if value.lower() == "true":
        parsed = True
    elif value.lower() == "false":
        parsed = False

    flags.set(key, parsed)
    console.print(f"[green]✓[/] {key} = {parsed}")


@app.command("toggle")
def toggle(key: str = typer.Argument(..., help="Ключ флага")):
    """Переключить булевый флаг."""
    flags = _flags()
    new_val = flags.toggle(key)
    color = "green" if new_val else "dim"
    console.print(f"[{color}]✓ {key} = {new_val}[/]")


@app.command("delete")
def delete(key: str = typer.Argument(..., help="Ключ флага")):
    """Удалить флаг."""
    flags = _flags()
    flags.delete(key)
    console.print(f"[green]✓ Флаг удалён:[/] {key}")
