"""DependencyGraph: which tasks must be finished before which.

DATA STRUCTURE: a directed graph stored as an ADJACENCY LIST.

    self._after[a] = {b, c}   means   "a must be done before b and c"

The adjacency list is a dict (hash map) from a node to a set of its
neighbours, so adding/removing an edge and looking up a node's neighbours
are O(1) on average. Memory is O(V + E) for V tasks and E dependencies.

ALGORITHMS:
  - Cycle check with depth-first search (DFS), O(V + E).
    Before adding the edge a -> b we ask "can b already reach a?".
    If yes, the new edge would close a loop (a before b before ... before a),
    which can never be finished, so we raise CycleError.
  - Topological sort with Kahn's algorithm, O((V + E) log V) here because
    we use a heap to pick the most urgent ready task first.
"""

from __future__ import annotations

import heapq
from typing import Callable, Hashable, Iterable, Optional


class CycleError(Exception):
    """Raised when a dependency would create a cycle."""


class DependencyGraph:
    def __init__(self) -> None:
        # node -> set of nodes that must come AFTER it (outgoing edges)
        self._after: dict[Hashable, set] = {}
        # node -> set of nodes that must come BEFORE it (incoming edges).
        # Keeping both directions makes "what does X depend on?" O(1).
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
        """Record that `before` must be finished before `after`.

        Raises CycleError (and changes nothing) if this would create a cycle.
        """
        if before == after:
            raise CycleError(f"{before} cannot depend on itself")
        self.add_node(before)
        self.add_node(after)
        # If `after` can already reach `before`, adding before -> after
        # would close a loop.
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
        """Nodes that wait for `node`."""
        return set(self._after.get(node, set()))

    def edges(self) -> list[tuple]:
        """All edges as (before, after) pairs, e.g. for saving to JSON."""
        return [(a, b) for a, outs in self._after.items() for b in outs]

    #  algorithms 

    def has_path(self, start: Hashable, goal: Hashable) -> bool:
        """Iterative DFS: is there a path start -> ... -> goal?

        Uses an explicit stack (a Python list) and a visited set so each
        node is explored at most once: O(V + E).
        """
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
        """Kahn's algorithm: return the nodes in an order that respects
        every edge (each node appears after all its prerequisites).

        nodes: only sort these (edges to other nodes are ignored).
               Default: every node in the graph.
        key:   when several nodes are ready at once, the one with the
               smallest key(node) goes first. Ready nodes are kept in a
               heap (priority queue) so picking the best one is O(log V).
        """
        node_set = set(self._after) if nodes is None else set(nodes)
        if key is None:
            key = lambda n: n  # noqa: E731  (sort by the node itself)

        # in_degree[n] = how many unfinished prerequisites n still has
        in_degree = {n: 0 for n in node_set}
        for n in node_set:
            for nxt in self._after.get(n, ()):
                if nxt in node_set:
                    in_degree[nxt] += 1

        # Start with every node that has no prerequisites.
        ready = [(key(n), n) for n, deg in in_degree.items() if deg == 0]
        heapq.heapify(ready)

        order = []
        while ready:
            _, node = heapq.heappop(ready)
            order.append(node)
            # "Remove" node from the graph: its dependents lose one
            # prerequisite; any that reach 0 become ready.
            for nxt in self._after.get(node, ()):
                if nxt in in_degree:
                    in_degree[nxt] -= 1
                    if in_degree[nxt] == 0:
                        heapq.heappush(ready, (key(nxt), nxt))

        if len(order) != len(node_set):
            # add_edge prevents cycles, so this should never happen.
            raise CycleError("graph contains a cycle")
        return order
