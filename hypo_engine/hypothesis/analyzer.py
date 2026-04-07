from ..core import HypothesisNode, HypothesisTree, Stage
from ..llm.base import LLMProvider, Message
from ..storage import Database, WorkspaceManager


class HypothesisAnalyzer:
    """Глубокий анализ отдельной ветки или всего дерева."""

    def __init__(self, db: Database, ws: WorkspaceManager, llm: LLMProvider):
        self.db = db
        self.ws = ws
        self.llm = llm

    def analyze_branch(self, stage: Stage, hypothesis: HypothesisNode) -> str:
        """
        Детальный анализ ветки: гипотеза + все предки + результаты.
        Возвращает LLM-сгенерированный текстовый анализ.
        """
        all_hyps = self.db.list_hypotheses(stage.id)
        tree = HypothesisTree(all_hyps)
        ancestors = tree.get_ancestors(hypothesis.id)
        subtree = tree.get_subtree(hypothesis.id)

        context = self._build_branch_context(ancestors, hypothesis, subtree)
        prompt = (
            f"{context}\n\n"
            "# Задача анализа\n"
            "Проведи детальный анализ этой ветки исследования:\n"
            "1. Что показывают результаты?\n"
            "2. Какие паттерны прослеживаются?\n"
            "3. Какие гипотезы стоит проверить дальше?\n"
            "4. Что можно улучшить в текущем подходе?\n"
            "5. Рекомендации для следующих шагов."
        )
        messages = [Message(role="user", content=prompt)]
        return self.llm.chat(messages, temperature=0.7, max_tokens=3000).content

    def compare_hypotheses(self, stage: Stage, hyp_ids: list[str]) -> str:
        """Сравнительный анализ нескольких гипотез."""
        hyps = [self.db.get_hypothesis(hid) for hid in hyp_ids]
        hyps = [h for h in hyps if h is not None]
        if not hyps:
            return "Гипотезы не найдены."

        sections = []
        for h in hyps:
            ws = self.ws.hypothesis_workspace(stage, h)
            sections.append(
                f"### {h.title}\n"
                f"Статус: {h.status.value}\n"
                f"Метрики: {h.metrics}\n"
                f"Результат: {h.results_summary or 'не верифицирована'}"
            )

        prompt = (
            "Сравни следующие гипотезы:\n\n" + "\n\n".join(sections) +
            "\n\n# Задача\nПроведи сравнительный анализ:\n"
            "1. Какая гипотеза показала лучшие результаты и почему?\n"
            "2. Ключевые различия между подходами.\n"
            "3. Что стоит развивать дальше?"
        )
        return self.llm.simple_chat(prompt)

    def suggest_next_hypotheses(self, stage: Stage, context: str) -> str:
        """Предлагает направления для новых гипотез на основе текущих результатов."""
        hyps = self.db.list_hypotheses(stage.id)
        completed = [h for h in hyps if h.status.value in ("verified", "failed", "frozen")]
        if not completed:
            return "Нет верифицированных гипотез для анализа."

        summaries = []
        for h in completed[-10:]:  # последние 10
            summaries.append(f"- {h.title} [{h.status.value}]: {h.results_summary or 'нет резюме'}")

        prompt = (
            f"{context}\n\n"
            f"Результаты исследования на этапе '{stage.title}':\n" +
            "\n".join(summaries) +
            "\n\n# Задача\nПредложи 3-5 новых направлений для гипотез, которые стоит исследовать."
        )
        return self.llm.simple_chat(prompt)

    def _build_branch_context(
        self,
        ancestors: list[HypothesisNode],
        current: HypothesisNode,
        subtree: list[HypothesisNode],
    ) -> str:
        parts = ["# Контекст ветки"]
        if ancestors:
            parts.append("## Предки")
            for a in ancestors:
                parts.append(f"- {a.title}: {a.results_summary or 'нет результатов'}")

        parts.append(f"\n## Текущая гипотеза: {current.title}")
        parts.append(f"Описание: {current.description}")
        parts.append(f"Статус: {current.status.value}")
        parts.append(f"Метрики: {current.metrics}")
        if current.results_summary:
            parts.append(f"Результат: {current.results_summary}")

        children = [h for h in subtree if h.id != current.id]
        if children:
            parts.append("\n## Дочерние гипотезы")
            for c in children:
                parts.append(f"- {c.title} [{c.status.value}]: {c.results_summary or 'нет результатов'}")

        return "\n".join(parts)
