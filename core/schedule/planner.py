"""Auto-scheduler: fit unfinished tasks into the free time of one day.

ALGORITHM (greedy, "first fit"):
  1. Turn the busy blocks into a list of FREE GAPS between day_start and
     day_end (sort busy blocks by start time, then sweep left to right).
  2. Take the unfinished tasks in TaskManager.suggested_order(), which is a
     topological sort (prerequisites first, then most urgent first).
  3. Put each task in the first gap where it fits, no earlier than the end
     of any prerequisite planned earlier that day. Leave break_minutes
     after it.
  4. Tasks that do not fit, or whose prerequisite is unfinished and not
     planned today, go in the "unscheduled" list.

Times are handled as "minutes since midnight" (ints) so arithmetic is easy.
Complexity: O(B log B) to sort B busy blocks, then O(T * G) for T tasks
and G gaps.
"""

from __future__ import annotations

from datetime import date, time
from typing import Callable, Iterable

from core.models import ScheduleItem, Task


def _to_min(t: time) -> int:
    return t.hour * 60 + t.minute


def _to_time(m: int) -> time:
    return time(m // 60, m % 60)


def free_gaps(
    busy: Iterable, day_start: time = time(9, 0), day_end: time = time(17, 0)
) -> list[tuple[time, time]]:
    """Free (start, end) intervals between day_start and day_end.

    busy: ScheduleItems, or anything with .start and .end times.
    Overlapping busy blocks are handled (the sweep keeps the latest end).
    """
    blocks = sorted((_to_min(b.start), _to_min(b.end)) for b in busy)
    gaps = []
    cursor = _to_min(day_start)  # first minute not yet covered
    end = _to_min(day_end)
    for b_start, b_end in blocks:
        if b_start > cursor:
            gaps.append((cursor, min(b_start, end)))
        cursor = max(cursor, b_end)
        if cursor >= end:
            break
    if cursor < end:
        gaps.append((cursor, end))
    return [(_to_time(s), _to_time(e)) for s, e in gaps if e > s]


def auto_schedule(
    task_manager,
    day: date,
    busy: Iterable = (),
    day_start: time = time(9, 0),
    day_end: time = time(17, 0),
    break_minutes: int = 10,
) -> tuple[list[ScheduleItem], list[Task]]:
    """Plan unfinished tasks into the free time of `day`.

    Returns (planned, unscheduled):
      planned:     new ScheduleItems with id=None and task_id set. Nothing is
                   saved; the caller adds them to the schedule if the user
                   accepts the plan.
      unscheduled: Tasks that could not be placed.
    """
    # Gaps as [start_min, end_min] lists so we can shrink them in place.
    gaps = [[_to_min(s), _to_min(e)] for s, e in free_gaps(busy, day_start, day_end)]

    planned: list[ScheduleItem] = []
    unscheduled: list[Task] = []
    finish_at: dict[int, int] = {}  # task id -> minute it ends today

    for task in task_manager.suggested_order():
        # Every unfinished prerequisite must be planned earlier today.
        earliest = 0
        blocked = False
        for pre in task_manager.dependencies_of(task.id):
            if pre.is_done:
                continue
            if pre.id not in finish_at:
                blocked = True
                break
            earliest = max(earliest, finish_at[pre.id])
        if blocked:
            unscheduled.append(task)
            continue

        duration = task.estimated_minutes
        placed = False
        for i, (g_start, g_end) in enumerate(gaps):
            start = max(g_start, earliest)
            if start + duration <= g_end:
                end = start + duration
                planned.append(
                    ScheduleItem(
                        id=None,
                        title=task.title,
                        day=day,
                        start=_to_time(start),
                        end=_to_time(end),
                        task_id=task.id,
                    )
                )
                finish_at[task.id] = end
                # Shrink the gap: keep any space before the task, and the
                # space after task + break.
                pieces = []
                if start > g_start:
                    pieces.append([g_start, start])
                if end + break_minutes < g_end:
                    pieces.append([end + break_minutes, g_end])
                gaps[i : i + 1] = pieces
                placed = True
                break
        if not placed:
            unscheduled.append(task)

    planned.sort(key=lambda item: item.start)
    return planned, unscheduled


def accept_plan(
    planned: Iterable[ScheduleItem], add_item: Callable[[ScheduleItem], object]
) -> list:
    """Add every planned block to the schedule ("Accept plan" button).

    add_item is the scheduler's own "add a block" method, passed in as a
    function (e.g. accept_plan(planned, scheduler.add_item)). Passing a
    function keeps planner.py independent of scheduler.py.
    Returns whatever add_item returned for each block, in order.
    """
    return [add_item(item) for item in planned]
