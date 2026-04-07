from rich.tree import Tree
from rich.text import Text
from rich.console import Console

from ..core import HypothesisNode, HypothesisStatus, HypothesisTree, Stage


# Цвет по статусу гипотезы
STATUS_STYLE = {
    HypothesisStatus.DRAFT: "dim white",
    HypothesisStatus.ACTIVE: "bold cyan",
    HypothesisStatus.VERIFYING: "bold yellow",
    HypothesisStatus.VERIFIED: "bold green",
    HypothesisStatus.FAILED: "bold red",
    HypothesisStatus.FROZEN: "dim blue",
    HypothesisStatus.MERGED: "dim magenta",
}

STATUS_ICON = {
    HypothesisStatus.DRAFT: "○",
    HypothesisStatus.ACTIVE: "●",
    HypothesisStatus.VERIFYING: "⟳",
    HypothesisStatus.VERIFIED: "✓",
    HypothesisStatus.FAILED: "✗",
    HypothesisStatus.FROZEN: "❄",
    HypothesisStatus.MERGED: "⋈",
}


def render_hypothesis_tree(stage: Stage, hypotheses: list[HypothesisNode], console: Console | None = None) -> Tree:
    """Строит rich.Tree для дерева гипотез этапа."""
    if console is None:
        console = Console()

    tree = HypothesisTree(hypotheses)
    rich_tree = Tree(
        f"[bold]{stage.order}. {stage.title}[/] [dim]({stage.mode.value})[/] [{_stage_color(stage.status.value)}]{stage.status.value}[/]"
    )

    def add_node(parent_tree: Tree, node: HypothesisNode) -> None:
        style = STATUS_STYLE.get(node.status, "white")
        icon = STATUS_ICON.get(node.status, "?")
        short_id = node.id[:8]
        label = Text()
        label.append(f"{icon} ", style=style)
        label.append(f"[{short_id}] ", style="dim")
        label.append(node.title, style=style)
        if node.metrics:
            metrics_str = "  " + "  ".join(f"{k}={v}" for k, v in list(node.metrics.items())[:3])
            label.append(metrics_str, style="dim cyan")

        branch = parent_tree.add(label)
        for child in tree.get_children(node.id):
            add_node(branch, child)

    roots = tree.get_roots()
    for root in roots:
        add_node(rich_tree, root)

    if not roots:
        rich_tree.add("[dim](нет гипотез)[/]")

    return rich_tree


def _stage_color(status: str) -> str:
    return {"draft": "dim", "active": "cyan", "completed": "green"}.get(status, "white")
