import json
from datetime import datetime
from pathlib import Path

from ..core import HypothesisNode, HypothesisTree, Stage
from ..storage import Database, WorkspaceManager


class Reporter:
    """Генерация markdown-отчётов для гипотез и этапов."""

    def __init__(self, db: Database, ws: WorkspaceManager):
        self.db = db
        self.ws = ws

    def hypothesis_report(self, stage: Stage, hypothesis: HypothesisNode) -> str:
        """Генерирует markdown-отчёт для одной гипотезы."""
        workspace = self.ws.hypothesis_workspace(stage, hypothesis)
        metrics = self._load_metrics(workspace)
        all_hyps = self.db.list_hypotheses(stage.id)
        tree = HypothesisTree(all_hyps)
        ancestors = tree.get_ancestors(hypothesis.id)
        children = tree.get_children(hypothesis.id)

        lines = [
            f"# Отчёт: {hypothesis.title}",
            f"**Статус:** {hypothesis.status.value}",
            f"**Этап:** {stage.title} (#{stage.order})",
            f"**Дата:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M')}",
            "",
        ]

        if ancestors:
            lines.append("## Родительские гипотезы")
            for a in ancestors:
                lines.append(f"- {a.title} [{a.status.value}]")
            lines.append("")

        lines += [
            "## Описание",
            hypothesis.description,
            "",
        ]

        if hypothesis.verification_plan:
            lines += ["## План верификации", hypothesis.verification_plan, ""]

        if metrics:
            lines.append("## Метрики")
            lines.append("| Метрика | Значение | Описание |")
            lines.append("|---------|----------|----------|")
            for key, info in metrics.items():
                val = info.get("value", info) if isinstance(info, dict) else info
                desc = info.get("description", "") if isinstance(info, dict) else ""
                lines.append(f"| {key} | {val} | {desc} |")
            lines.append("")

        if hypothesis.results_summary:
            lines += ["## Результаты и выводы", hypothesis.results_summary, ""]

        # Список графиков
        plots_dir = workspace / "code" / "plots"
        if plots_dir.exists():
            plots = list(plots_dir.glob("*.png")) + list(plots_dir.glob("*.html"))
            if plots:
                lines.append("## Графики")
                for p in sorted(plots):
                    lines.append(f"- `{p.name}`")
                lines.append("")

        if children:
            lines.append("## Дочерние гипотезы")
            for c in children:
                lines.append(f"- [{c.status.value}] {c.title}")
            lines.append("")

        report_text = "\n".join(lines)
        # Сохраняем отчёт
        report_path = self.ws.reports_dir(workspace) / "report.md"
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(report_text, encoding="utf-8")
        return report_text

    def stage_report(self, stage: Stage) -> str:
        """Сводный отчёт по всему этапу."""
        hyps = self.db.list_hypotheses(stage.id)
        tree = HypothesisTree(hyps)

        status_counts = {}
        for h in hyps:
            status_counts[h.status.value] = status_counts.get(h.status.value, 0) + 1

        lines = [
            f"# Сводный отчёт: Этап {stage.order} — {stage.title}",
            f"**Режим:** {stage.mode.value}",
            f"**Статус:** {stage.status.value}",
            f"**Всего гипотез:** {len(hyps)}",
            "",
            "## Распределение по статусам",
        ]
        for status, count in sorted(status_counts.items()):
            lines.append(f"- {status}: {count}")
        lines.append("")

        verified = [h for h in hyps if h.status.value == "verified"]
        if verified:
            lines.append("## Подтверждённые гипотезы")
            for h in verified:
                lines.append(f"### {h.title}")
                if h.metrics:
                    lines.append(f"Метрики: {h.metrics}")
                if h.results_summary:
                    lines.append(h.results_summary[:500])
                lines.append("")

        failed = [h for h in hyps if h.status.value == "failed"]
        if failed:
            lines.append("## Опровергнутые гипотезы")
            for h in failed:
                lines.append(f"- {h.title}: {h.results_summary[:200] if h.results_summary else ''}")
            lines.append("")

        return "\n".join(lines)

    def compare_report(self, stage: Stage, hyp_ids: list[str]) -> str:
        """Сравнительный отчёт по нескольким гипотезам."""
        hyps = [self.db.get_hypothesis(hid) for hid in hyp_ids]
        hyps = [h for h in hyps if h]

        lines = [
            "# Сравнительный отчёт",
            f"**Этап:** {stage.title}",
            "",
            "## Сравнение гипотез",
            "",
            "| Гипотеза | Статус | Ключевые метрики |",
            "|----------|--------|-----------------|",
        ]
        for h in hyps:
            metrics_str = ", ".join(f"{k}={v}" for k, v in list(h.metrics.items())[:3])
            lines.append(f"| {h.title} | {h.status.value} | {metrics_str} |")
        lines.append("")

        for h in hyps:
            lines.append(f"### {h.title}")
            if h.results_summary:
                lines.append(h.results_summary[:500])
            lines.append("")

        return "\n".join(lines)

    def _load_metrics(self, workspace: Path) -> dict:
        metrics_file = self.ws.results_dir(workspace) / "metrics.json"
        if metrics_file.exists():
            try:
                return json.loads(metrics_file.read_text())
            except Exception:
                pass
        return {}
