from typing import Optional

from .node import HypothesisNode


class HypothesisTree:
    """Операции над деревом гипотез внутри одного этапа."""

    def __init__(self, nodes: list[HypothesisNode]):
        self.nodes: dict[str, HypothesisNode] = {n.id: n for n in nodes}

    def get_children(self, parent_id: Optional[str]) -> list[HypothesisNode]:
        return [n for n in self.nodes.values() if n.parent_id == parent_id]

    def get_roots(self) -> list[HypothesisNode]:
        return self.get_children(None)

    def get_root(self) -> Optional[HypothesisNode]:
        roots = self.get_roots()
        return roots[0] if roots else None

    def get_ancestors(self, node_id: str) -> list[HypothesisNode]:
        """Возвращает цепочку предков от корня до родителя узла."""
        chain = []
        node = self.nodes.get(node_id)
        while node and node.parent_id:
            parent = self.nodes.get(node.parent_id)
            if parent:
                chain.insert(0, parent)
            node = parent
        return chain

    def get_subtree(self, root_id: str) -> list[HypothesisNode]:
        """Возвращает все узлы поддерева (включая root_id)."""
        result = []
        queue = [root_id]
        while queue:
            nid = queue.pop(0)
            node = self.nodes.get(nid)
            if node:
                result.append(node)
                queue.extend(c.id for c in self.get_children(nid))
        return result

    def get_all_sorted(self) -> list[HypothesisNode]:
        """Возвращает все узлы в порядке BFS (сверху вниз)."""
        result = []
        roots = self.get_roots()
        queue = list(roots)
        while queue:
            node = queue.pop(0)
            result.append(node)
            queue.extend(self.get_children(node.id))
        return result

    def get_leaves(self) -> list[HypothesisNode]:
        return [n for n in self.nodes.values() if not self.get_children(n.id)]

    def add(self, node: HypothesisNode) -> None:
        self.nodes[node.id] = node

    def remove(self, node_id: str) -> None:
        self.nodes.pop(node_id, None)
