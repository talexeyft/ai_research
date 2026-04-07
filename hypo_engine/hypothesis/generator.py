import json
from typing import Optional

from ..core import HypothesisNode, HypothesisStatus, Stage, StageMode
from ..llm.base import LLMProvider, Message
from ..storage import Database


GENERATE_TREE_SYSTEM = """Ты — эксперт-исследователь. Твоя задача — генерировать дерево гипотез для исследования.

Ответ должен быть ТОЛЬКО валидным JSON в формате:
{
  "hypotheses": [
    {
      "title": "Краткое название гипотезы (до 80 символов)",
      "description": "Подробное описание гипотезы (3-5 предложений)",
      "verification_plan": "Как проверить эту гипотезу (методы, метрики, подходы)",
      "parent_index": null,
      "tags": ["тег1", "тег2"]
    }
  ]
}

parent_index — индекс родительской гипотезы в массиве (null для корневых узлов).
Для single-режима генерируй 1 гипотезу (корневую).
Для tree-режима генерируй дерево с разумной глубиной.
"""


class HypothesisGenerator:
    """Генерация дерева гипотез для этапа через LLM."""

    def __init__(self, llm: LLMProvider, db: Database):
        self.llm = llm
        self.db = db

    def generate_for_stage(
        self,
        stage: Stage,
        context: str,
        upstream_hypothesis: Optional[HypothesisNode] = None,
        num_hypotheses: int = 4,
    ) -> list[HypothesisNode]:
        """
        Генерирует гипотезы для этапа.
        Для SINGLE-режима — одна гипотеза.
        Для TREE-режима — дерево из num_hypotheses узлов.
        """
        prompt = self._build_prompt(stage, context, upstream_hypothesis, num_hypotheses)
        messages = [
            Message(role="system", content=GENERATE_TREE_SYSTEM),
            Message(role="user", content=prompt),
        ]
        response = self.llm.chat(messages, temperature=0.8, max_tokens=4096)
        nodes = self._parse_response(response.content, stage, upstream_hypothesis)
        for node in nodes:
            self.db.save_hypothesis(node)
        return nodes

    def generate_subtree(
        self,
        stage: Stage,
        parent_hypothesis: HypothesisNode,
        context: str,
        num_children: int = 3,
    ) -> list[HypothesisNode]:
        """Генерирует дочерние гипотезы для существующего узла."""
        prompt = self._build_subtree_prompt(stage, parent_hypothesis, context, num_children)
        messages = [
            Message(role="system", content=GENERATE_TREE_SYSTEM),
            Message(role="user", content=prompt),
        ]
        response = self.llm.chat(messages, temperature=0.8, max_tokens=4096)
        nodes = self._parse_response(response.content, stage, parent_hypothesis=None, force_parent_id=parent_hypothesis.id)
        for node in nodes:
            self.db.save_hypothesis(node)
        return nodes

    # ── Private ───────────────────────────────────────────────────────────────

    def _build_prompt(
        self,
        stage: Stage,
        context: str,
        upstream_hypothesis: Optional[HypothesisNode],
        num_hypotheses: int,
    ) -> str:
        parts = [context]
        parts.append(f"\n# Этап: {stage.title}")
        if stage.description:
            parts.append(f"Описание этапа: {stage.description}")

        if upstream_hypothesis:
            parts.append(f"\n# Upstream-гипотеза (из предыдущего этапа)\n"
                         f"Название: {upstream_hypothesis.title}\n"
                         f"Результат: {upstream_hypothesis.results_summary or 'не верифицирована'}\n"
                         f"Метрики: {upstream_hypothesis.metrics}")

        if stage.mode == StageMode.SINGLE:
            parts.append("\n# Задача\nСгенерируй ОДНУ гипотезу (корневой узел) для этого этапа.")
        else:
            parts.append(
                f"\n# Задача\nСгенерируй дерево из {num_hypotheses} гипотез для исследования этого этапа. "
                "Гипотезы должны быть разнообразными и проверяемыми через код."
            )
        return "\n".join(parts)

    def _build_subtree_prompt(
        self,
        stage: Stage,
        parent: HypothesisNode,
        context: str,
        num_children: int,
    ) -> str:
        return (
            f"{context}\n\n"
            f"# Этап: {stage.title}\n"
            f"# Родительская гипотеза: {parent.title}\n"
            f"Описание: {parent.description}\n"
            f"Результат: {parent.results_summary or 'не верифицирована'}\n\n"
            f"# Задача\nСгенерируй {num_children} дочерних гипотез, развивающих родительскую. "
            "Все гипотезы — корневые (parent_index: null), они будут привязаны к родителю автоматически."
        )

    def _parse_response(
        self,
        content: str,
        stage: Stage,
        upstream_hypothesis: Optional[HypothesisNode],
        force_parent_id: Optional[str] = None,
    ) -> list[HypothesisNode]:
        # Извлекаем JSON из ответа (LLM может добавить текст вокруг)
        raw = content
        if "```json" in raw:
            raw = raw.split("```json")[1].split("```")[0]
        elif "```" in raw:
            raw = raw.split("```")[1].split("```")[0]

        try:
            data = json.loads(raw.strip())
            items = data.get("hypotheses", [])
        except json.JSONDecodeError:
            # Fallback: создаём одну гипотезу из текста
            items = [{"title": "Гипотеза", "description": content[:500], "verification_plan": "", "parent_index": None, "tags": []}]

        nodes = []
        id_map = {}  # index -> node.id

        for i, item in enumerate(items):
            parent_id = force_parent_id
            if parent_id is None and item.get("parent_index") is not None:
                parent_id = id_map.get(item["parent_index"])

            node = HypothesisNode(
                stage_id=stage.id,
                parent_id=parent_id,
                upstream_hypothesis_id=upstream_hypothesis.id if (upstream_hypothesis and parent_id is None) else None,
                title=item.get("title", f"Гипотеза {i+1}"),
                description=item.get("description", ""),
                verification_plan=item.get("verification_plan", ""),
                tags=item.get("tags", []),
                status=HypothesisStatus.DRAFT,
            )
            id_map[i] = node.id
            nodes.append(node)

        return nodes
