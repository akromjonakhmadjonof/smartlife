"""TaskManager: stores tasks and answers questions about them.

DATA STRUCTURES (each one is explained where it is created in __init__):
  1. Hash map (dict)          task id -> Task           O(1) lookup by id
  2. Priority queue (heapq)   most urgent task on top   O(log n) push/pop
     with LAZY DELETION       (removed tasks are only marked, not searched for)
  3. Directed graph           task dependencies         see dependencies.py
"""

from __future__ import annotations

import heapq
import itertools
from datetime import date
from typing import Optional

from core.tasks.dependencies import CycleError, DependencyGraph  # noqa: F401 (re-export)
from core.models import STATUS_DONE, STATUS_TODO, Task

# Marker placed in a heap entry whose task was deleted, completed, or
# re-prioritised. The entry stays in the heap until it reaches the top,
# where it is thrown away. This is "lazy deletion".
_REMOVED = None

# Tasks with no due date sort after every real date.
_NO_DUE = date.max


def _due_label(d: date, today: date) -> str:
    """Heading for a due-date group, e.g. "Today" or "Fri 4 Dec 2026"."""
    days_away = (d - today).days
    if days_away == 0:
        return "Today"
    if days_away == 1:
        return "Tomorrow"
    return f"{d:%a} {d.day} {d:%b %Y}"


class TaskManager:
    def __init__(self) -> None:
        # 1. HASH MAP: id -> Task. get/update/delete by id are O(1) average.
        self._tasks: dict[int, Task] = {}
        self._next_id = 1

        # 2. PRIORITY QUEUE: a min-heap (Python list kept in heap order by
        #    heapq). Each entry is a list:
        #        [priority, due_date, tie_breaker, task_id]
        #    Python compares lists left to right, so the top of the heap is
        #    the lowest priority number, then the earliest due date, then
        #    the oldest entry. The tie_breaker is a counter that makes every
        #    entry unique, so two entries never compare by task_id alone.
        self._heap: list[list] = []
        # task id -> its CURRENT heap entry. Needed for lazy deletion: to
        # "remove" a task we find its entry here in O(1) and set the
        # task_id slot to _REMOVED, instead of searching the heap in O(n).
        self._heap_entry: dict[int, list] = {}
        self._counter = itertools.count()

        # 3. GRAPH of dependencies between task ids.
        self._graph = DependencyGraph()

    # Priority queue helpers (private)

    def _push(self, task: Task) -> None:
        """Put a (new or changed) unfinished task into the heap. O(log n)"""
        self._mark_removed(task.id)  # forget any older entry for this task
        if task.is_done:
            return
        entry = [task.priority, task.due_date or _NO_DUE, next(self._counter), task.id]
        self._heap_entry[task.id] = entry
        heapq.heappush(self._heap, entry)

    def _mark_removed(self, task_id: int) -> None:
        """Lazy deletion: mark the entry dead; it is skipped later. O(1)"""
        entry = self._heap_entry.pop(task_id, None)
        if entry is not None:
            entry[-1] = _REMOVED

    def _drop_dead_top(self) -> None:
        """Pop dead entries off the top so heap[0] is a real task."""
        while self._heap and self._heap[0][-1] is _REMOVED:
            heapq.heappop(self._heap)

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    def add_task(
        self,
        title: str,
        priority: int = 3,
        due_date: Optional[date] = None,
        estimated_minutes: int = 30,
        goal_id: Optional[int] = None,
        description: str = "",
    ) -> Task:
        if not title.strip():
            raise ValueError("title cannot be empty")
        task = Task(
            id=self._next_id,
            title=title.strip(),
            description=description,
            priority=priority,
            due_date=due_date,
            estimated_minutes=estimated_minutes,
            goal_id=goal_id,
        )
        self._next_id += 1
        self._tasks[task.id] = task
        self._graph.add_node(task.id)
        self._push(task)
        return task

    def get_task(self, task_id: int) -> Task:
        """Raises KeyError if there is no such task."""
        return self._tasks[task_id]

    def all_tasks(self) -> list[Task]:
        return list(self._tasks.values())

    def update_task(self, task_id: int, **changes) -> Task:
        """Change fields, e.g. update_task(3, priority=1, title="New").

        If priority, due date or status change, the old heap entry is marked
        removed and a fresh one is pushed (lazy deletion again).
        """
        task = self.get_task(task_id)
        for name, value in changes.items():
            if name == "id" or not hasattr(task, name):
                raise AttributeError(f"cannot update field {name!r}")
            setattr(task, name, value)
        if {"priority", "due_date", "status"} & changes.keys():
            self._push(task)
        return task

    def complete_task(self, task_id: int) -> Task:
        return self.update_task(task_id, status=STATUS_DONE)

    def reopen_task(self, task_id: int) -> Task:
        return self.update_task(task_id, status=STATUS_TODO)

    def delete_task(self, task_id: int) -> Task:
        task = self._tasks.pop(task_id)  # KeyError if missing
        self._mark_removed(task_id)
        self._graph.remove_node(task_id)
        return task

    # Queries
    def search(self, text: str) -> list[Task]:
        """Case-insensitive search in title and description. O(n)"""
        needle = text.lower()
        return [
            t
            for t in self._tasks.values()
            if needle in t.title.lower() or needle in t.description.lower()
        ]

    def next_task(self) -> Optional[Task]:
        """The most urgent unfinished task, or None. Amortised O(log n)."""
        self._drop_dead_top()
        return self._tasks[self._heap[0][-1]] if self._heap else None

    def tasks_by_priority(self) -> list[Task]:
        """All unfinished tasks, most urgent first. O(n log n)"""
        live = [e for e in self._heap if e[-1] is not _REMOVED]
        return [self._tasks[e[-1]] for e in sorted(live)]

    def tasks_due_on(self, day: date) -> list[Task]:
        return [t for t in self._tasks.values() if t.due_date == day]

    def overdue_tasks(self, today: date) -> list[Task]:
        """Unfinished tasks whose due date is before today, oldest first."""
        late = [
            t
            for t in self._tasks.values()
            if not t.is_done and t.due_date is not None and t.due_date < today
        ]
        return sorted(late, key=lambda t: (t.due_date, t.priority))

    def tasks_grouped_by_due(
        self, today: date, include_done: bool = False
    ) -> list[tuple[str, list[Task]]]:
        """Tasks grouped for the due-date list (feature 4).

        Returns an ordered list of (label, tasks) pairs:
            ("Overdue", [...]), ("Today", [...]), ("Tomorrow", [...]),
            ("Fri 4 Dec 2026", [...]), ..., ("No due date", [...])
        Overdue comes first, then each date in order, then undated tasks.
        Inside a group, tasks are sorted by priority. Empty groups are left
        out.

        How: one pass puts each task into a dict keyed by its due date
        (a hash map from date to list of tasks), then we sort the keys.
        O(n log n).
        """
        overdue: list[Task] = []
        by_date: dict[date, list[Task]] = {}
        no_date: list[Task] = []
        for t in self._tasks.values():
            if t.is_done and not include_done:
                continue
            if t.due_date is None:
                no_date.append(t)
            elif t.due_date < today and not t.is_done:
                overdue.append(t)
            else:
                by_date.setdefault(t.due_date, []).append(t)

        def by_priority(tasks: list[Task]) -> list[Task]:
            return sorted(tasks, key=lambda t: (t.priority, t.id))

        groups: list[tuple[str, list[Task]]] = []
        if overdue:
            groups.append(
                ("Overdue", sorted(overdue, key=lambda t: (t.due_date, t.priority, t.id)))
            )
        for d in sorted(by_date):
            groups.append((_due_label(d, today), by_priority(by_date[d])))
        if no_date:
            groups.append(("No due date", by_priority(no_date)))
        return groups

    # Dependencies

    def add_dependency(self, task_id: int, depends_on_id: int) -> None:
        """task_id cannot start until depends_on_id is done.

        Raises KeyError for unknown tasks and CycleError for a loop.
        """
        self.get_task(task_id)
        self.get_task(depends_on_id)
        self._graph.add_edge(depends_on_id, task_id)

    def remove_dependency(self, task_id: int, depends_on_id: int) -> None:
        self._graph.remove_edge(depends_on_id, task_id)

    def dependencies_of(self, task_id: int) -> list[Task]:
        """Tasks that must be done before task_id."""
        return [self._tasks[i] for i in sorted(self._graph.prerequisites(task_id))]

    def is_blocked(self, task_id: int) -> bool:
        """True if any prerequisite is not done yet."""
        return any(not t.is_done for t in self.dependencies_of(task_id))

    def suggested_order(self) -> list[Task]:
        """Unfinished tasks in a valid work order.

        Topological sort (dependencies first), among tasks that are ready at
        the same time, the more urgent one (priority, then due date) comes
        first.
        """
        todo_ids = [t.id for t in self._tasks.values() if not t.is_done]

        def urgency(task_id: int):
            t = self._tasks[task_id]
            return (t.priority, t.due_date or _NO_DUE, t.id)

        order = self._graph.topological_sort(nodes=todo_ids, key=urgency)
        return [self._tasks[i] for i in order]

    # Goal links

    def tasks_for_goal(self, goal_id: int) -> list[Task]:
        return [t for t in self._tasks.values() if t.goal_id == goal_id]

    def goal_task_progress(self, goal_id: int) -> Optional[float]:
        """Percent (0-100) of the goal's linked tasks that are done.

        Returns None when no tasks are linked, so the caller can fall back
        to the goal's own manual progress value.
        """
        linked = self.tasks_for_goal(goal_id)
        if not linked:
            return None
        done = sum(1 for t in linked if t.is_done)
        return 100.0 * done / len(linked)

    def unlink_goal(self, goal_id: int) -> int:
        """Clear goal_id on every task linked to a deleted goal.
        Returns how many tasks were changed."""
        linked = self.tasks_for_goal(goal_id)
        for t in linked:
            t.goal_id = None
        return len(linked)

    # Saving and loading (used by storage.py)

    def to_dict(self) -> dict:
        return {
            "next_id": self._next_id,
            "tasks": [t.to_dict() for t in self._tasks.values()],
            # dependencies saved as [before_id, after_id] pairs
            "dependencies": [list(e) for e in self._graph.edges()],
        }

    @classmethod
    def from_dict(cls, d: dict) -> "TaskManager":
        tm = cls()
        for td in d.get("tasks", []):
            task = Task.from_dict(td)
            tm._tasks[task.id] = task
            tm._graph.add_node(task.id)
            tm._push(task)
        for before, after in d.get("dependencies", []):
            if before in tm._tasks and after in tm._tasks:
                tm._graph.add_edge(before, after)
        biggest = max(tm._tasks, default=0)
        tm._next_id = max(d.get("next_id", 1), biggest + 1)
        return tm
