from pathlib import Path
from typing import Optional


class ChartBuilder:
    """Построение графиков для отчётов."""

    def __init__(self, output_dir: Path):
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def metrics_bar(
        self,
        metrics: dict[str, float],
        title: str = "Метрики",
        filename: str = "metrics.png",
    ) -> Optional[Path]:
        """Столбчатая диаграмма числовых метрик."""
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt

            numeric = {k: float(v) for k, v in metrics.items() if self._is_numeric(v)}
            if not numeric:
                return None

            fig, ax = plt.subplots(figsize=(max(6, len(numeric) * 0.8), 4))
            bars = ax.bar(list(numeric.keys()), list(numeric.values()))
            ax.set_title(title)
            ax.set_ylabel("Значение")
            plt.xticks(rotation=30, ha="right")
            plt.tight_layout()

            output = self.output_dir / filename
            fig.savefig(output, dpi=120)
            plt.close(fig)
            return output
        except ImportError:
            return None

    def compare_bar(
        self,
        data: dict[str, dict[str, float]],
        title: str = "Сравнение гипотез",
        filename: str = "compare.png",
    ) -> Optional[Path]:
        """Grouped bar chart для сравнения нескольких гипотез по метрикам."""
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            import numpy as np

            # data = {hyp_title: {metric: value, ...}}
            hyp_names = list(data.keys())
            all_metrics = sorted({m for d in data.values() for m in d if self._is_numeric(d[m])})
            if not all_metrics or not hyp_names:
                return None

            x = np.arange(len(all_metrics))
            width = 0.8 / len(hyp_names)

            fig, ax = plt.subplots(figsize=(max(8, len(all_metrics) * 1.5), 5))
            for i, name in enumerate(hyp_names):
                values = [float(data[name].get(m, 0)) for m in all_metrics]
                ax.bar(x + i * width, values, width, label=name[:30])

            ax.set_title(title)
            ax.set_xticks(x + width * (len(hyp_names) - 1) / 2)
            ax.set_xticklabels(all_metrics, rotation=30, ha="right")
            ax.legend(bbox_to_anchor=(1.01, 1), loc="upper left")
            plt.tight_layout()

            output = self.output_dir / filename
            fig.savefig(output, dpi=120, bbox_inches="tight")
            plt.close(fig)
            return output
        except ImportError:
            return None

    def timeline(
        self,
        events: list[tuple[str, str]],  # [(datetime_str, label), ...]
        title: str = "Временная шкала",
        filename: str = "timeline.png",
    ) -> Optional[Path]:
        """Простая временная шкала событий."""
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            from datetime import datetime

            fig, ax = plt.subplots(figsize=(12, max(3, len(events) * 0.5)))
            for i, (dt_str, label) in enumerate(events):
                ax.barh(i, 1, left=0, height=0.6)
                ax.text(0.05, i, f"{dt_str[:10]} — {label}", va="center", fontsize=9)

            ax.set_yticks([])
            ax.set_xticks([])
            ax.set_title(title)
            plt.tight_layout()

            output = self.output_dir / filename
            fig.savefig(output, dpi=100)
            plt.close(fig)
            return output
        except ImportError:
            return None

    @staticmethod
    def _is_numeric(v) -> bool:
        try:
            float(v)
            return True
        except (TypeError, ValueError):
            return False
