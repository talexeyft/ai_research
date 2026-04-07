import json
from datetime import datetime
from pathlib import Path
from typing import Optional, Callable

from ..core import HypothesisNode, HypothesisStatus, Stage
from ..codegen import CodeAgent, AgentResult
from ..codegen.prompts.analyze import build_analysis_prompt
from ..llm.base import LLMProvider
from ..pipeline.inheritance import WorkspaceInheritance
from ..storage import Database


class HypothesisVerifier:
    """Оркестрирует верификацию гипотезы через CodeAgent."""

    def __init__(
        self,
        db: Database,
        inheritance: WorkspaceInheritance,
        llm: LLMProvider,
        max_iterations: int = 20,
        timeout: int = 300,
    ):
        self.db = db
        self.inheritance = inheritance
        self.llm = llm
        self.max_iterations = max_iterations
        self.timeout = timeout

    def verify(
        self,
        stage: Stage,
        hypothesis: HypothesisNode,
        research_question: str = "",
        on_progress: Optional[Callable[[str], None]] = None,
    ) -> HypothesisNode:
        """
        Запускает верификацию гипотезы:
        1. Строит workspace с унаследованными файлами
        2. Запускает CodeAgent
        3. Сохраняет результаты в гипотезу
        """
        on_progress = on_progress or print

        # Обновляем статус
        hypothesis.status = HypothesisStatus.VERIFYING
        hypothesis.updated_at = datetime.utcnow()
        self.db.save_hypothesis(hypothesis)

        # Строим workspace
        workspace = self.inheritance.build_workspace(stage, hypothesis)
        inherited_summary = self.inheritance.get_workspace_summary(stage, hypothesis)

        on_progress(f"Workspace: {workspace}")
        on_progress(f"Запуск CodeAgent...")

        agent = CodeAgent(
            llm=self.llm,
            workspace=workspace,
            max_iterations=self.max_iterations,
            timeout=self.timeout,
            on_progress=on_progress,
        )

        result: AgentResult = agent.run(
            hypothesis_title=hypothesis.title,
            hypothesis_description=hypothesis.description,
            verification_plan=hypothesis.verification_plan,
            inherited_workspace_summary=inherited_summary,
            stage_context=f"Этап: {stage.title}\n{stage.description}",
            research_question=research_question,
        )

        # Сохраняем агентский лог
        log_file = workspace / "results" / "agent_log.txt"
        log_file.parent.mkdir(parents=True, exist_ok=True)
        log_file.write_text(result.full_log(), encoding="utf-8")

        # Анализируем результат через LLM
        analysis_prompt = build_analysis_prompt(
            hypothesis_title=hypothesis.title,
            execution_log=result.full_log(),
            metrics=result.metrics,
        )
        analysis = self.llm.simple_chat(analysis_prompt)

        # Обновляем гипотезу
        hypothesis.status = HypothesisStatus.VERIFIED if result.success else HypothesisStatus.FAILED
        hypothesis.results_summary = (result.summary + "\n\n" + analysis)[:2000]
        hypothesis.metrics = {k: v["value"] for k, v in result.metrics.items()}
        hypothesis.updated_at = datetime.utcnow()
        self.db.save_hypothesis(hypothesis)

        # Сохраняем метрики в JSON
        metrics_file = workspace / "results" / "metrics.json"
        metrics_file.write_text(json.dumps(result.metrics, ensure_ascii=False, indent=2))

        on_progress(f"Верификация завершена: {hypothesis.status.value}")
        return hypothesis
