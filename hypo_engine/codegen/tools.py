import json
from pathlib import Path

from ..llm.base import ToolDefinition
from .executor import Executor, ExecutionResult


class AgentTools:
    """Инструменты для CodeAgent: файловые операции + выполнение команд."""

    def __init__(self, workspace: Path, timeout: int = 300):
        self.workspace = workspace
        self.executor = Executor(workspace / "code", timeout)
        self._results: dict = {}

    def definitions(self) -> list[ToolDefinition]:
        return [
            ToolDefinition(
                name="write_file",
                description="Записать содержимое в файл внутри workspace. Создаёт промежуточные директории автоматически.",
                parameters={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "Относительный путь файла внутри workspace/code/"},
                        "content": {"type": "string", "description": "Содержимое файла"},
                    },
                    "required": ["path", "content"],
                },
            ),
            ToolDefinition(
                name="read_file",
                description="Прочитать содержимое файла из workspace.",
                parameters={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "Относительный путь внутри workspace/code/"},
                    },
                    "required": ["path"],
                },
            ),
            ToolDefinition(
                name="list_files",
                description="Получить список файлов в директории workspace.",
                parameters={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "Директория для листинга (по умолчанию '.')"},
                    },
                    "required": [],
                },
            ),
            ToolDefinition(
                name="execute",
                description="Выполнить shell-команду в рабочей директории workspace/code/. Возвращает stdout, stderr и exit code.",
                parameters={
                    "type": "object",
                    "properties": {
                        "command": {"type": "string", "description": "Shell-команда для выполнения"},
                    },
                    "required": ["command"],
                },
            ),
            ToolDefinition(
                name="install_package",
                description="Установить Python-пакет через pip.",
                parameters={
                    "type": "object",
                    "properties": {
                        "package": {"type": "string", "description": "Имя пакета (можно с версией: numpy>=1.24)"},
                    },
                    "required": ["package"],
                },
            ),
            ToolDefinition(
                name="save_result",
                description="Сохранить ключевую метрику или результат исследования.",
                parameters={
                    "type": "object",
                    "properties": {
                        "key": {"type": "string", "description": "Название метрики"},
                        "value": {"description": "Значение метрики (число, строка, список)"},
                        "description": {"type": "string", "description": "Описание метрики"},
                    },
                    "required": ["key", "value"],
                },
            ),
        ]

    def execute(self, name: str, args: dict) -> str:
        match name:
            case "write_file":
                return self._write_file(args["path"], args["content"])
            case "read_file":
                return self._read_file(args["path"])
            case "list_files":
                return self._list_files(args.get("path", "."))
            case "execute":
                return self._execute(args["command"])
            case "install_package":
                return self._install(args["package"])
            case "save_result":
                return self._save_result(args["key"], args["value"], args.get("description", ""))
            case _:
                return f"Неизвестный инструмент: {name}"

    def get_saved_results(self) -> dict:
        return self._results.copy()

    # ── Private ───────────────────────────────────────────────────────────────

    def _write_file(self, path: str, content: str) -> str:
        target = self.workspace / "code" / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return f"Файл записан: {path} ({len(content)} символов)"

    def _read_file(self, path: str) -> str:
        target = self.workspace / "code" / path
        if not target.exists():
            return f"Файл не найден: {path}"
        content = target.read_text(encoding="utf-8")
        if len(content) > 30_000:
            content = content[:30_000] + "\n...(обрезано)"
        return content

    def _list_files(self, path: str = ".") -> str:
        base = self.workspace / "code" / path
        if not base.exists():
            return f"Директория не найдена: {path}"
        files = sorted(p for p in base.rglob("*") if p.is_file())
        if not files:
            return "(нет файлов)"
        return "\n".join(str(f.relative_to(self.workspace / "code")) for f in files[:100])

    def _execute(self, command: str) -> str:
        result: ExecutionResult = self.executor.run(command)
        return result.as_text()

    def _install(self, package: str) -> str:
        result: ExecutionResult = self.executor.install_package(package)
        if result.success:
            return f"Пакет установлен: {package}"
        return f"Ошибка установки {package}:\n{result.stderr}"

    def _save_result(self, key: str, value, description: str = "") -> str:
        self._results[key] = {"value": value, "description": description}
        # Сохраняем в файл для персистенции
        results_file = self.workspace / "results" / "metrics.json"
        results_file.parent.mkdir(parents=True, exist_ok=True)
        existing = {}
        if results_file.exists():
            try:
                existing = json.loads(results_file.read_text())
            except Exception:
                pass
        existing[key] = {"value": value, "description": description}
        results_file.write_text(json.dumps(existing, ensure_ascii=False, indent=2))
        return f"Результат сохранён: {key} = {value}"
