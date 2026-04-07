"""Контекст CLI-сессии: текущий проект, DB, WS-менеджер."""
from pathlib import Path
from typing import Optional

import typer

from ..config import settings
from ..core import ResearchProject, Stage
from ..storage import Database, WorkspaceManager


class ProjectContext:
    """Загружает текущий проект и инициализирует зависимости."""

    def __init__(self):
        self._project: Optional[ResearchProject] = None
        self._db: Optional[Database] = None
        self._ws: Optional[WorkspaceManager] = None

    @property
    def project(self) -> ResearchProject:
        if self._project is None:
            name = settings.get_current_project()
            if not name:
                typer.echo("Нет активного проекта. Создайте или откройте: hypo project create / open", err=True)
                raise typer.Exit(1)
            db = self._get_db_for(settings.get_project_dir(name))
            proj = db.get_project_by_name(name)
            if not proj:
                typer.echo(f"Проект '{name}' не найден в базе.", err=True)
                raise typer.Exit(1)
            self._project = proj
            self._db = db
            self._ws = WorkspaceManager(settings.get_project_dir(name))
        return self._project

    @property
    def db(self) -> Database:
        _ = self.project  # trigger lazy init
        return self._db

    @property
    def ws(self) -> WorkspaceManager:
        _ = self.project
        return self._ws

    def _get_db_for(self, project_dir: Path) -> Database:
        return Database(project_dir / "hypo.db")

    def require_stage(self, stage_id_or_order: str) -> Stage:
        """Получает этап по id или порядковому номеру."""
        stages = self.db.list_stages(self.project.id)
        # Пробуем по числовому номеру
        try:
            order = int(stage_id_or_order)
            stage = next((s for s in stages if s.order == order), None)
        except ValueError:
            stage = next((s for s in stages if s.id == stage_id_or_order or s.id.startswith(stage_id_or_order)), None)
        if not stage:
            typer.echo(f"Этап не найден: {stage_id_or_order}", err=True)
            raise typer.Exit(1)
        return stage


ctx = ProjectContext()
