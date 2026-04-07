from datetime import datetime

from ..core import HypothesisNode, HypothesisStatus, Stage
from ..storage import Database, WorkspaceManager


class BranchManager:
    """Управление ветками гипотез: заморозка, разморозка, удаление, перемещение."""

    def __init__(self, db: Database, ws: WorkspaceManager):
        self.db = db
        self.ws = ws

    def freeze(self, hypothesis: HypothesisNode) -> HypothesisNode:
        """Заморозить ветку (тупиковая, но не удалять)."""
        hypothesis.status = HypothesisStatus.FROZEN
        hypothesis.updated_at = datetime.utcnow()
        self.db.save_hypothesis(hypothesis)
        # Рекурсивно замораживаем дочерние (только DRAFT/ACTIVE)
        children = [h for h in self.db.list_hypotheses(hypothesis.stage_id) if h.parent_id == hypothesis.id]
        for child in children:
            if child.status in (HypothesisStatus.DRAFT, HypothesisStatus.ACTIVE):
                self.freeze(child)
        return hypothesis

    def unfreeze(self, hypothesis: HypothesisNode) -> HypothesisNode:
        """Разморозить ветку."""
        hypothesis.status = HypothesisStatus.ACTIVE
        hypothesis.updated_at = datetime.utcnow()
        self.db.save_hypothesis(hypothesis)
        return hypothesis

    def delete_branch(self, stage: Stage, hypothesis: HypothesisNode, recursive: bool = True) -> list[str]:
        """Удаляет гипотезу и опционально все дочерние. Возвращает список удалённых id."""
        deleted = []
        if recursive:
            children = [h for h in self.db.list_hypotheses(hypothesis.stage_id) if h.parent_id == hypothesis.id]
            for child in children:
                deleted.extend(self.delete_branch(stage, child, recursive=True))
        # Удаляем workspace
        ws_path = self.ws.hypothesis_workspace(stage, hypothesis)
        if ws_path.exists():
            import shutil
            shutil.rmtree(ws_path)
        self.db.delete_hypothesis(hypothesis.id)
        deleted.append(hypothesis.id)
        return deleted

    def set_status(self, hypothesis: HypothesisNode, status: HypothesisStatus) -> HypothesisNode:
        hypothesis.status = status
        hypothesis.updated_at = datetime.utcnow()
        self.db.save_hypothesis(hypothesis)
        return hypothesis
