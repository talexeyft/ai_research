from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path


@dataclass
class CodeResult:
    success: bool
    summary: str
    metrics: dict


class ExternalCodeTool(ABC):
    """Базовый класс для внешних инструментов генерации кода (aider, Claude Code и др.)."""

    @abstractmethod
    def run(self, task: str, workspace: Path, context: str = "") -> CodeResult:
        """Выполнить задачу с помощью внешнего инструмента."""
