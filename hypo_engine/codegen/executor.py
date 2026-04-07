import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass
class ExecutionResult:
    command: str
    exit_code: int
    stdout: str
    stderr: str

    @property
    def success(self) -> bool:
        return self.exit_code == 0

    def as_text(self) -> str:
        parts = [f"$ {self.command}", f"exit_code: {self.exit_code}"]
        if self.stdout:
            parts.append(f"stdout:\n{self.stdout}")
        if self.stderr:
            parts.append(f"stderr:\n{self.stderr}")
        return "\n".join(parts)


class Executor:
    """Запуск команд в изолированном рабочем каталоге."""

    def __init__(self, workdir: Path, timeout: int = 300):
        self.workdir = workdir
        self.timeout = timeout

    def run(self, command: str) -> ExecutionResult:
        try:
            proc = subprocess.run(
                command,
                shell=True,
                cwd=self.workdir,
                capture_output=True,
                text=True,
                timeout=self.timeout,
            )
            return ExecutionResult(
                command=command,
                exit_code=proc.returncode,
                stdout=proc.stdout[:50_000],   # обрезаем очень длинный вывод
                stderr=proc.stderr[:10_000],
            )
        except subprocess.TimeoutExpired:
            return ExecutionResult(
                command=command,
                exit_code=-1,
                stdout="",
                stderr=f"Timeout exceeded ({self.timeout}s)",
            )
        except Exception as e:
            return ExecutionResult(
                command=command,
                exit_code=-1,
                stdout="",
                stderr=str(e),
            )

    def install_package(self, package: str) -> ExecutionResult:
        return self.run(f"pip install {package} -q")
