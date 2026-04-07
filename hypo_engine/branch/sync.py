import difflib
from pathlib import Path
from typing import Optional

from ..core import HypothesisNode, Stage
from ..llm.base import LLMProvider
from ..storage import Database, WorkspaceManager


class FileDiff:
    def __init__(self, path: str, only_in: Optional[str] = None, diff: Optional[str] = None):
        self.path = path
        self.only_in = only_in   # "source" | "target" | None (если в обоих)
        self.diff = diff         # unified diff если файл в обоих, но разный


class BranchSync:
    """Синхронизация кода между workspace двух гипотез."""

    def __init__(self, db: Database, ws: WorkspaceManager, llm: Optional[LLMProvider] = None):
        self.db = db
        self.ws = ws
        self.llm = llm

    def diff(self, stage: Stage, hyp1: HypothesisNode, hyp2: HypothesisNode) -> list[FileDiff]:
        """Сравнивает файлы кода двух гипотез."""
        ws1 = self.ws.hypothesis_workspace(stage, hyp1)
        ws2 = self.ws.hypothesis_workspace(stage, hyp2)
        return self._diff_workspaces(ws1, ws2)

    def diff_between_stages(
        self,
        stage1: Stage, hyp1: HypothesisNode,
        stage2: Stage, hyp2: HypothesisNode,
    ) -> list[FileDiff]:
        ws1 = self.ws.hypothesis_workspace(stage1, hyp1)
        ws2 = self.ws.hypothesis_workspace(stage2, hyp2)
        return self._diff_workspaces(ws1, ws2)

    def sync_files(
        self,
        source_stage: Stage,
        source_hyp: HypothesisNode,
        target_stage: Stage,
        target_hyp: HypothesisNode,
        files: Optional[list[str]] = None,
    ) -> list[str]:
        """
        Копирует файлы из source в target workspace.
        Если files=None — копирует все файлы source.
        Возвращает список скопированных файлов.
        """
        src_code = self.ws.code_dir(self.ws.hypothesis_workspace(source_stage, source_hyp))
        dst_code = self.ws.code_dir(self.ws.hypothesis_workspace(target_stage, target_hyp))
        dst_code.mkdir(parents=True, exist_ok=True)

        if files is None:
            all_files = [p.relative_to(src_code) for p in src_code.rglob("*") if p.is_file()]
        else:
            all_files = [Path(f) for f in files]

        copied = []
        for rel in all_files:
            src = src_code / rel
            dst = dst_code / rel
            if src.exists():
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(src.read_bytes())
                copied.append(str(rel))
        return copied

    def format_diff(self, diffs: list[FileDiff]) -> str:
        """Форматирует diff для вывода в CLI."""
        if not diffs:
            return "Различий нет."
        lines = []
        for d in diffs:
            if d.only_in == "source":
                lines.append(f"+ только в источнике: {d.path}")
            elif d.only_in == "target":
                lines.append(f"- только в цели: {d.path}")
            elif d.diff:
                lines.append(f"~ изменён: {d.path}")
                lines.append(d.diff[:500])
        return "\n".join(lines)

    def _diff_workspaces(self, ws1: Path, ws2: Path) -> list[FileDiff]:
        code1 = self.ws.code_dir(ws1)
        code2 = self.ws.code_dir(ws2)

        files1 = {str(p.relative_to(code1)): p for p in code1.rglob("*") if p.is_file()} if code1.exists() else {}
        files2 = {str(p.relative_to(code2)): p for p in code2.rglob("*") if p.is_file()} if code2.exists() else {}

        all_paths = set(files1) | set(files2)
        diffs = []
        for path in sorted(all_paths):
            if path not in files2:
                diffs.append(FileDiff(path, only_in="source"))
            elif path not in files1:
                diffs.append(FileDiff(path, only_in="target"))
            else:
                text1 = files1[path].read_text(errors="replace").splitlines(keepends=True)
                text2 = files2[path].read_text(errors="replace").splitlines(keepends=True)
                if text1 != text2:
                    unified = "".join(difflib.unified_diff(text1, text2, fromfile=f"a/{path}", tofile=f"b/{path}", n=3))
                    diffs.append(FileDiff(path, diff=unified))
        return diffs
