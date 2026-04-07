import subprocess
from pathlib import Path

from .base import CodeResult, ExternalCodeTool


class AiderAdapter(ExternalCodeTool):
    """
    Адаптер для aider — AI coding assistant.
    https://aider.chat/

    Запускает aider в non-interactive режиме с заданной задачей.
    Требует: pip install aider-chat
    """

    def __init__(self, model: str = "claude-opus-4-5", extra_args: list[str] | None = None):
        self.model = model
        self.extra_args = extra_args or []

    def run(self, task: str, workspace: Path, context: str = "") -> CodeResult:
        code_dir = workspace / "code"
        code_dir.mkdir(parents=True, exist_ok=True)

        full_task = task
        if context:
            full_task = f"{context}\n\n{task}"

        cmd = [
            "aider",
            "--model", self.model,
            "--message", full_task,
            "--yes",          # auto-confirm
            "--no-git",       # не создаём отдельный git
            *self.extra_args,
        ]

        try:
            result = subprocess.run(
                cmd,
                cwd=code_dir,
                capture_output=True,
                text=True,
                timeout=600,
            )
            success = result.returncode == 0
            summary = result.stdout[-3000:] if result.stdout else result.stderr[-1000:]
            return CodeResult(success=success, summary=summary, metrics={})
        except FileNotFoundError:
            return CodeResult(
                success=False,
                summary="aider не установлен. Установите: pip install aider-chat",
                metrics={},
            )
        except subprocess.TimeoutExpired:
            return CodeResult(success=False, summary="Aider: превышен таймаут (600s)", metrics={})
