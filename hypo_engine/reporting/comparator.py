from ..core import HypothesisNode, Stage
from ..storage import Database, WorkspaceManager
from .charts import ChartBuilder


class HypothesisComparator:
    """Сравнительный анализ метрик нескольких гипотез."""

    def __init__(self, db: Database, ws: WorkspaceManager):
        self.db = db
        self.ws = ws

    def compare(self, stage: Stage, hyp_ids: list[str]) -> dict:
        """
        Сравнивает гипотезы по метрикам.
        Возвращает словарь: {hyp_title: metrics_dict}
        """
        result = {}
        for hid in hyp_ids:
            hyp = self.db.get_hypothesis(hid)
            if hyp:
                result[hyp.title] = hyp.metrics
        return result

    def render_comparison_chart(
        self,
        stage: Stage,
        hyp_ids: list[str],
        output_dir,
    ):
        """Создаёт grouped bar chart для сравнения."""
        data = self.compare(stage, hyp_ids)
        if not data:
            return None
        builder = ChartBuilder(output_dir)
        return builder.compare_bar(data, title=f"Сравнение гипотез — {stage.title}")

    def best_hypothesis(
        self,
        stage: Stage,
        metric_key: str,
        maximize: bool = True,
    ) -> HypothesisNode | None:
        """Находит лучшую гипотезу по заданной метрике."""
        hyps = self.db.list_hypotheses(stage.id)
        candidates = [h for h in hyps if metric_key in h.metrics]
        if not candidates:
            return None
        return max(candidates, key=lambda h: float(h.metrics[metric_key])) if maximize \
            else min(candidates, key=lambda h: float(h.metrics[metric_key]))
