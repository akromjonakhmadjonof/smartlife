
from __future__ import annotations

import heapq
from typing import Callable, Hashable, Iterable, Optional


class CycleError(Exception):
    pass


class DependencyGraph:
    def __init__(self) -> None:
        self._after: dict[Hashable, set] = {}
        self._before: dict[Hashable, set] = {}

    #  nodes 

    def add_node(self, node: Hashable) -> None:
        self._after.setdefault(node, set())
        self._before.setdefault(node, set())

    def remove_node(self, node: Hashable) -> None:
        """Remove a node and every edge touching it."""
        for nxt in self._after.pop(node, set()):
            self._before[nxt].discard(node)
        for prev in self._before.pop(node, set()):
            self._after[prev].discard(node)

    def __contains__(self, node: Hashable) -> bool:
        return node in self._after

    # edges 

    def add_edge(self, before: Hashable, after: Hashable) -> None:
        
        if before == after:
            raise CycleError(f"{before} cannot depend on itself")
        self.add_node(before)
        self.add_node(after)
        
        if self.has_path(after, before):
            raise CycleError(f"{before} -> {after} would create a cycle")
        self._after[before].add(after)
        self._before[after].add(before)

    def remove_edge(self, before: Hashable, after: Hashable) -> None:
        self._after.get(before, set()).discard(after)
        self._before.get(after, set()).discard(before)

    def prerequisites(self, node: Hashable) -> set:
        """Nodes that must be done before `node` (a copy, safe to change)."""
        return set(self._before.get(node, set()))

    def dependents(self, node: Hashable) -> set:
        
        return set(self._after.get(node, set()))

    def edges(self) -> list[tuple]:
        
        return [(a, b) for a, outs in self._after.items() for b in outs]

    #  algorithms 

    def has_path(self, start: Hashable, goal: Hashable) -> bool:
       
        stack = [start]
        visited = set()
        while stack:
            node = stack.pop()            # LIFO = depth-first
            if node == goal:
                return True
            if node in visited:
                continue
            visited.add(node)
            stack.extend(self._after.get(node, ()))
        return False

    def topological_sort(self, nodes: Optional[Iterable[Hashable]] = None,
                         key: Optional[Callable] = None) -> list:
       
        node_set = set(self._after) if nodes is None else set(nodes)
        if key is None:
            key = lambda n: n  
        in_degree = {n: 0 for n in node_set}
        for n in node_set:
            for nxt in self._after.get(n, ()):
                if nxt in node_set:
                    in_degree[nxt] += 1

        
        ready = [(key(n), n) for n, deg in in_degree.items() if deg == 0]
        heapq.heapify(ready)

        order = []
        while ready:
            _, node = heapq.heappop(ready)
            order.append(node)
            
            for nxt in self._after.get(node, ()):
                if nxt in in_degree:
                    in_degree[nxt] -= 1
                    if in_degree[nxt] == 0:
                        heapq.heappush(ready, (key(nxt), nxt))

        if len(order) != len(node_set):
            
            raise CycleError("graph contains a cycle")
        return order
