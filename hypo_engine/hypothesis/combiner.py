import shutil
from datetime import datetime

from ..core import HypothesisNode, HypothesisStatus, Stage
from ..llm.base import LLMProvider, Message
from ..storage import Database, WorkspaceManager


class HypothesisCombiner:
    """Слияние и комбинирование гипотез."""

    def __init__(self, db: Database, ws: WorkspaceManager, llm: LLMProvider):
        self.db = db
        self.ws = ws
        self.llm = llm

    def merge(
        self,
        stage: Stage,
        hyp1: HypothesisNode,
        hyp2: HypothesisNode,
        title: str = "",
    ) -> HypothesisNode:
        """
        Объединяет две гипотезы в одну новую.
        Новая гипотеза наследует родителя первой и содержит объединённое описание.
        """
        merged_title = title or f"{hyp1.title} + {hyp2.title}"
        merged_description = self._generate_merged_description(hyp1, hyp2)

        merged = HypothesisNode(
            stage_id=stage.id,
            parent_id=hyp1.parent_id,
            upstream_hypothesis_id=hyp1.upstream_hypothesis_id,
            title=merged_title,
            description=merged_description,
            verification_plan=self._merge_plans(hyp1, hyp2),
            tags=list(set(hyp1.tags + hyp2.tags)),
            status=HypothesisStatus.DRAFT,
        )
        self.db.save_hypothesis(merged)

        # Помечаем исходные как merged
        hyp1.status = HypothesisStatus.MERGED
        hyp1.results_summary = (hyp1.results_summary or "") + f"\n[Слита в: {merged.id[:8]}]"
        hyp2.status = HypothesisStatus.MERGED
        hyp2.results_summary = (hyp2.results_summary or "") + f"\n[Слита в: {merged.id[:8]}]"
        hyp1.updated_at = datetime.utcnow()
        hyp2.updated_at = datetime.utcnow()
        self.db.save_hypothesis(hyp1)
        self.db.save_hypothesis(hyp2)

        # Копируем файлы из обоих workspace
        merged_ws = self.ws.hypothesis_workspace(stage, merged)
        self.ws.init_workspace(merged_ws)
        for source_hyp in (hyp1, hyp2):
            src_ws = self.ws.hypothesis_workspace(stage, source_hyp)
            if src_ws.exists():
                self.ws.copy_workspace_contents(src_ws, merged_ws)

        return merged

    def fork(self, stage: Stage, hypothesis: HypothesisNode, new_title: str = "") -> HypothesisNode:
        """Создаёт копию гипотезы с тем же родителем."""
        forked = HypothesisNode(
            stage_id=stage.id,
            parent_id=hypothesis.parent_id,
            upstream_hypothesis_id=hypothesis.upstream_hypothesis_id,
            title=new_title or f"{hypothesis.title} (fork)",
            description=hypothesis.description,
            verification_plan=hypothesis.verification_plan,
            tags=hypothesis.tags.copy(),
            status=HypothesisStatus.DRAFT,
        )
        self.db.save_hypothesis(forked)

        # Копируем workspace
        src_ws = self.ws.hypothesis_workspace(stage, hypothesis)
        dst_ws = self.ws.hypothesis_workspace(stage, forked)
        if src_ws.exists():
            shutil.copytree(src_ws, dst_ws)
        else:
            self.ws.init_workspace(dst_ws)

        return forked

    def _generate_merged_description(self, hyp1: HypothesisNode, hyp2: HypothesisNode) -> str:
        prompt = (
            f"Объедини две гипотезы в одну, сохранив лучшие идеи каждой:\n\n"
            f"Гипотеза 1: {hyp1.title}\n{hyp1.description}\n"
            f"Результат 1: {hyp1.results_summary or 'нет результатов'}\n\n"
            f"Гипотеза 2: {hyp2.title}\n{hyp2.description}\n"
            f"Результат 2: {hyp2.results_summary or 'нет результатов'}\n\n"
            "Напиши объединённое описание гипотезы (3-5 предложений)."
        )
        return self.llm.simple_chat(prompt)

    def _merge_plans(self, hyp1: HypothesisNode, hyp2: HypothesisNode) -> str:
        plans = []
        if hyp1.verification_plan:
            plans.append(f"Из гипотезы 1: {hyp1.verification_plan}")
        if hyp2.verification_plan:
            plans.append(f"Из гипотезы 2: {hyp2.verification_plan}")
        return "\n\n".join(plans)
