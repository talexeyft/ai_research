from pathlib import Path
from typing import Optional

from ..core import HypothesisNode, Stage, StageMode
from ..storage import Database, WorkspaceManager


class WorkspaceInheritance:
    """
    Управляет наследованием файлов между workspace гипотез разных этапов.

    Стратегия: copy-on-create.
    При создании workspace для гипотезы на этапе N — копируем код из
    цепочки предыдущих этапов (N-1, N-2, ..., 0).

    Это обеспечивает независимое развитие ветки после копирования,
    а команда resync позволяет обновить из upstream при необходимости.
    """

    def __init__(self, db: Database, ws_manager: WorkspaceManager):
        self.db = db
        self.ws = ws_manager

    def build_workspace(
        self,
        stage: Stage,
        hypothesis: HypothesisNode,
        force_rebuild: bool = False,
    ) -> Path:
        """
        Создаёт workspace для гипотезы с унаследованными файлами из upstream.
        Возвращает путь к workspace.
        """
        workspace = self.ws.hypothesis_workspace(stage, hypothesis)

        if workspace.exists() and not force_rebuild:
            return workspace

        self.ws.init_workspace(workspace)

        # Получаем цепочку upstream workspace для копирования
        chain = self.get_inheritance_chain(stage, hypothesis)
        for upstream_ws in chain:
            if upstream_ws.exists():
                self.ws.copy_workspace_contents(upstream_ws, workspace)

        return workspace

    def get_inheritance_chain(
        self,
        stage: Stage,
        hypothesis: HypothesisNode,
    ) -> list[Path]:
        """
        Возвращает упорядоченный список upstream workspace:
        [Stage 0 shared, Stage 1 hyp_1a, ...] — без текущей гипотезы.
        """
        chain = []
        current_hyp = hypothesis
        current_stage = stage

        # Идём по upstream_hypothesis_id вверх по цепочке этапов
        while current_hyp.upstream_hypothesis_id:
            upstream_hyp = self.db.get_hypothesis(current_hyp.upstream_hypothesis_id)
            if not upstream_hyp:
                break
            upstream_stage = self.db.get_stage(upstream_hyp.stage_id)
            if not upstream_stage:
                break
            upstream_ws = self.ws.hypothesis_workspace(upstream_stage, upstream_hyp)
            chain.insert(0, upstream_ws)
            current_hyp = upstream_hyp
            current_stage = upstream_stage

        # Если нет явных upstream-ссылок, проверяем предыдущий этап в single-режиме
        if not chain:
            chain = self._collect_single_stage_workspaces(stage)

        return chain

    def _collect_single_stage_workspaces(self, target_stage: Stage) -> list[Path]:
        """
        Для этапа без явных upstream_hypothesis_id — собираем shared-workspace
        из предыдущих SINGLE-этапов и первые гипотезы TREE-этапов.
        """
        chain = []
        all_stages = self.db.list_stages(target_stage.project_id)
        prev_stages = sorted([s for s in all_stages if s.order < target_stage.order], key=lambda s: s.order)

        for prev in prev_stages:
            hyps = self.db.list_hypotheses(prev.id)
            if prev.mode == StageMode.SINGLE and hyps:
                ws = self.ws.hypothesis_workspace(prev, hyps[0])
                chain.append(ws)
            # Для TREE-этапов без upstream-ссылки — не наследуем автоматически

        return chain

    def resync_from_upstream(self, stage: Stage, hypothesis: HypothesisNode) -> list[str]:
        """
        Подтягивает новые/обновлённые файлы из upstream workspace.
        Возвращает список синхронизированных файлов.
        """
        workspace = self.ws.hypothesis_workspace(stage, hypothesis)
        chain = self.get_inheritance_chain(stage, hypothesis)
        synced = []
        for upstream_ws in chain:
            if not upstream_ws.exists():
                continue
            upstream_code = self.ws.code_dir(upstream_ws)
            local_code = self.ws.code_dir(workspace)
            local_code.mkdir(parents=True, exist_ok=True)
            for src_file in upstream_code.rglob("*"):
                if src_file.is_file():
                    rel = src_file.relative_to(upstream_code)
                    dst_file = local_code / rel
                    dst_file.parent.mkdir(parents=True, exist_ok=True)
                    dst_file.write_bytes(src_file.read_bytes())
                    synced.append(str(rel))
        return synced

    def get_workspace_summary(self, stage: Stage, hypothesis: HypothesisNode) -> str:
        """Краткое описание содержимого workspace (для передачи агенту)."""
        workspace = self.ws.hypothesis_workspace(stage, hypothesis)
        chain = self.get_inheritance_chain(stage, hypothesis)

        parts = []
        for ws_path in chain:
            summary = self.ws.get_workspace_summary(ws_path)
            parts.append(f"[Унаследовано из {ws_path.parent.name}/{ws_path.name}]\n{summary}")

        if workspace.exists():
            own_summary = self.ws.get_workspace_summary(workspace)
            if own_summary != "(пустой workspace)":
                parts.append(f"[Собственные файлы]\n{own_summary}")

        return "\n\n".join(parts) if parts else ""
