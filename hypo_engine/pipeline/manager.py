from pathlib import Path
from typing import Optional

from ..core import HypothesisNode, ResearchProject, Stage, StageMode, StageStatus
from ..storage import Database, WorkspaceManager


class PipelineManager:
    """
    Управление пайплайном этапов проекта:
    создание, переупорядочивание, статусы, связи между этапами.
    """

    def __init__(self, project: ResearchProject, db: Database, workspace_manager: WorkspaceManager):
        self.project = project
        self.db = db
        self.ws = workspace_manager

    def add_stage(self, title: str, description: str = "", mode: StageMode = StageMode.TREE) -> Stage:
        existing = self.db.list_stages(self.project.id)
        order = max((s.order for s in existing), default=-1) + 1
        stage = Stage(
            project_id=self.project.id,
            order=order,
            title=title,
            description=description,
            mode=mode,
            status=StageStatus.DRAFT,
        )
        self.db.save_stage(stage)
        # Обновляем список stage_ids в проекте
        self.project.stage_ids.append(stage.id)
        self.db.save_project(self.project)
        return stage

    def remove_stage(self, stage_id: str) -> None:
        self.db.delete_stage(stage_id)
        if stage_id in self.project.stage_ids:
            self.project.stage_ids.remove(stage_id)
            self.db.save_project(self.project)
        self._renumber_stages()

    def reorder_stage(self, stage_id: str, new_position: int) -> list[Stage]:
        """Перемещает этап на указанную позицию (0-based). Перенумеровывает остальные."""
        stages = self.list_stages()
        stage = next((s for s in stages if s.id == stage_id), None)
        if not stage:
            raise ValueError(f"Этап не найден: {stage_id}")

        stages = [s for s in stages if s.id != stage_id]
        new_position = max(0, min(new_position, len(stages)))
        stages.insert(new_position, stage)

        for i, s in enumerate(stages):
            s.order = i
            self.db.save_stage(s)
        self.project.stage_ids = [s.id for s in stages]
        self.db.save_project(self.project)
        return stages

    def list_stages(self) -> list[Stage]:
        return self.db.list_stages(self.project.id)

    def get_stage(self, stage_id: str) -> Optional[Stage]:
        return self.db.get_stage(stage_id)

    def get_stage_by_order(self, order: int) -> Optional[Stage]:
        stages = self.list_stages()
        return next((s for s in stages if s.order == order), None)

    def mark_stage_completed(self, stage_id: str) -> None:
        stage = self.db.get_stage(stage_id)
        if stage:
            stage.status = StageStatus.COMPLETED
            self.db.save_stage(stage)

    def mark_stage_active(self, stage_id: str) -> None:
        stage = self.db.get_stage(stage_id)
        if stage:
            stage.status = StageStatus.ACTIVE
            self.db.save_stage(stage)

    def get_previous_stage(self, stage_id: str) -> Optional[Stage]:
        stage = self.db.get_stage(stage_id)
        if not stage or stage.order == 0:
            return None
        return self.get_stage_by_order(stage.order - 1)

    def get_upstream_hypotheses(self, hypothesis: HypothesisNode) -> list[HypothesisNode]:
        """
        Возвращает цепочку upstream-гипотез от предыдущих этапов.
        Проходит по upstream_hypothesis_id вверх по дереву этапов.
        """
        chain = []
        current = hypothesis
        while current.upstream_hypothesis_id:
            upstream = self.db.get_hypothesis(current.upstream_hypothesis_id)
            if not upstream:
                break
            chain.insert(0, upstream)
            current = upstream
        return chain

    def _renumber_stages(self) -> None:
        stages = self.list_stages()
        for i, s in enumerate(stages):
            if s.order != i:
                s.order = i
                self.db.save_stage(s)

    def get_context_for_stage(self, stage: Stage) -> str:
        """Собирает контекст из предыдущих этапов для генерации гипотез."""
        parts = [f"Исследовательский вопрос: {self.project.research_question}"]
        if self.project.context:
            parts.append(f"Контекст проекта: {self.project.context}")

        prev_stages = [s for s in self.list_stages() if s.order < stage.order]
        for prev in prev_stages:
            hyps = self.db.list_hypotheses(prev.id)
            verified = [h for h in hyps if h.status.value in ("verified", "completed")]
            if not verified and hyps:
                verified = hyps  # используем все если нет подтверждённых

            parts.append(f"\nЭтап {prev.order}: {prev.title}")
            for h in verified[:3]:
                parts.append(f"  Гипотеза: {h.title}")
                if h.results_summary:
                    parts.append(f"  Результат: {h.results_summary[:500]}")
                if h.metrics:
                    parts.append(f"  Метрики: {h.metrics}")

        return "\n".join(parts)
