import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from ..llm.base import LLMProvider, Message
from .tools import AgentTools
from .prompts.generate import SYSTEM_PROMPT, build_verification_prompt


@dataclass
class AgentResult:
    success: bool
    summary: str
    metrics: dict = field(default_factory=dict)
    iterations: int = 0
    log: list[str] = field(default_factory=list)

    def full_log(self) -> str:
        return "\n".join(self.log)


class CodeAgent:
    """
    Агент генерации и верификации кода через LLM tool-use цикл.

    Алгоритм:
    1. Получает задачу (описание гипотезы)
    2. LLM вызывает инструменты: write_file, execute, save_result, ...
    3. Результаты инструментов возвращаются LLM
    4. Цикл до завершения (нет tool_calls) или лимита итераций
    """

    def __init__(
        self,
        llm: LLMProvider,
        workspace: Path,
        max_iterations: int = 20,
        timeout: int = 300,
        on_progress: Optional[callable] = None,
    ):
        self.llm = llm
        self.workspace = workspace
        self.max_iterations = max_iterations
        self.tools = AgentTools(workspace, timeout)
        self.on_progress = on_progress or (lambda msg: None)

    def run(
        self,
        hypothesis_title: str,
        hypothesis_description: str,
        verification_plan: str = "",
        inherited_workspace_summary: str = "",
        stage_context: str = "",
        research_question: str = "",
    ) -> AgentResult:
        task = build_verification_prompt(
            hypothesis_title=hypothesis_title,
            hypothesis_description=hypothesis_description,
            verification_plan=verification_plan,
            inherited_workspace_summary=inherited_workspace_summary,
            stage_context=stage_context,
            research_question=research_question,
        )

        messages = [
            Message(role="system", content=SYSTEM_PROMPT),
            Message(role="user", content=task),
        ]
        log = [f"[Задача]\n{task}"]
        tool_defs = self.tools.definitions()

        for iteration in range(self.max_iterations):
            self.on_progress(f"Итерация {iteration + 1}/{self.max_iterations}...")

            response = self.llm.chat(messages, tools=tool_defs, temperature=0.2, max_tokens=8192)

            if response.content:
                log.append(f"[LLM]\n{response.content}")

            if not response.tool_calls:
                # Агент завершил работу — нет вызовов инструментов
                metrics = self.tools.get_saved_results()
                return AgentResult(
                    success=True,
                    summary=response.content,
                    metrics=metrics,
                    iterations=iteration + 1,
                    log=log,
                )

            # Добавляем ответ ассистента с tool_calls в историю
            messages.append(Message(
                role="assistant",
                content=response.content,
                tool_calls=response.tool_calls,
            ))

            # Выполняем каждый tool_call и возвращаем результат
            for tc in response.tool_calls:
                self.on_progress(f"  → {tc.name}({self._args_preview(tc.arguments)})")
                result_text = self.tools.execute(tc.name, tc.arguments)
                log.append(f"[Tool: {tc.name}]\nArgs: {json.dumps(tc.arguments, ensure_ascii=False)[:200]}\nResult: {result_text[:500]}")
                messages.append(Message(
                    role="tool",
                    content=result_text,
                    tool_call_id=tc.id,
                ))

        # Превышен лимит итераций
        metrics = self.tools.get_saved_results()
        return AgentResult(
            success=False,
            summary=f"Превышен лимит итераций ({self.max_iterations}). Частичные результаты могут быть доступны.",
            metrics=metrics,
            iterations=self.max_iterations,
            log=log,
        )

    @staticmethod
    def _args_preview(args: dict, max_len: int = 60) -> str:
        s = json.dumps(args, ensure_ascii=False)
        return s[:max_len] + "..." if len(s) > max_len else s
