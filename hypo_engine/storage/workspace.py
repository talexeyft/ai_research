import re
import shutil
from pathlib import Path

from ..core import HypothesisNode, Stage, StageMode


def _slugify(text: str, max_len: int = 30) -> str:
    slug = re.sub(r"[^\w\s-]", "", text.lower())
    slug = re.sub(r"[\s_-]+", "_", slug).strip("_")
    return slug[:max_len]


class WorkspaceManager:
    """Управление файловой структурой проекта и наследованием workspace."""

    def __init__(self, project_dir: Path):
        self.project_dir = project_dir
        self.stages_dir = project_dir / "stages"

    def stage_dir(self, stage: Stage) -> Path:
        slug = _slugify(stage.title)
        return self.stages_dir / f"{stage.order}_{slug}"

    def hypothesis_workspace(self, stage: Stage, hypothesis: HypothesisNode) -> Path:
        """Возвращает путь к workspace гипотезы."""
        sdir = self.stage_dir(stage)
        if stage.mode == StageMode.SINGLE:
            return sdir / "shared"
        slug = _slugify(hypothesis.title)
        return sdir / f"{hypothesis.id[:8]}_{slug}"

    def init_workspace(self, workspace: Path) -> None:
        """Создаёт структуру директорий в workspace."""
        for sub in ("code", "results", "reports"):
            (workspace / sub).mkdir(parents=True, exist_ok=True)

    def code_dir(self, workspace: Path) -> Path:
        return workspace / "code"

    def results_dir(self, workspace: Path) -> Path:
        return workspace / "results"

    def reports_dir(self, workspace: Path) -> Path:
        return workspace / "reports"

    def list_code_files(self, workspace: Path) -> list[Path]:
        code = self.code_dir(workspace)
        if not code.exists():
            return []
        return sorted(code.rglob("*") if code.exists() else [])

    def read_code_file(self, workspace: Path, rel_path: str) -> str:
        return (self.code_dir(workspace) / rel_path).read_text()

    def write_code_file(self, workspace: Path, rel_path: str, content: str) -> None:
        target = self.code_dir(workspace) / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)

    def copy_workspace_contents(self, src: Path, dst: Path) -> None:
        """Копирует содержимое src/code в dst/code (наследование)."""
        src_code = self.code_dir(src)
        dst_code = self.code_dir(dst)
        if src_code.exists():
            shutil.copytree(src_code, dst_code, dirs_exist_ok=True)

    def get_workspace_summary(self, workspace: Path) -> str:
        """Возвращает краткое описание содержимого workspace."""
        code = self.code_dir(workspace)
        if not code.exists():
            return "(пустой workspace)"
        files = [p for p in code.rglob("*") if p.is_file()]
        if not files:
            return "(нет файлов)"
        lines = [f"Файлы в workspace ({len(files)} шт.):"]
        for f in sorted(files)[:20]:
            lines.append(f"  {f.relative_to(code)}")
        if len(files) > 20:
            lines.append(f"  ... и ещё {len(files) - 20}")
        return "\n".join(lines)
