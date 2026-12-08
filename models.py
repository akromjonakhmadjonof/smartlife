"""Data classes for SmartLife: Task, Goal, ScheduleItem and Habit.

Each class is a plain record (a Python dataclass). The interesting data
structures (hash map, heap, graph) live in task_manager.py and
dependencies.py; these classes only hold data.

Every class has:
  - to_dict():   turn the object into a dict of plain JSON values
                 (dates and times become ISO strings like "2026-12-01").
  - from_dict(): the reverse, used when loading smartlife_data.json.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, time
from typing import Optional


# small helpers for converting dates/times to and from strings 

def _date_to_str(d: Optional[date]) -> Optional[str]:
    return d.isoformat() if d is not None else None


def _str_to_date(s: Optional[str]) -> Optional[date]:
    return date.fromisoformat(s) if s else None


def _time_to_str(t: time) -> str:
    return t.strftime("%H:%M")


def _str_to_time(s: str) -> time:
    return time.fromisoformat(s)


# Priority levels: a LOWER number means MORE urgent. This matches Python's
# heapq, which is a min-heap (the smallest item is always on top).
PRIORITY_HIGH = 1
PRIORITY_MEDIUM = 3
PRIORITY_LOW = 5

STATUS_TODO = "todo"
STATUS_DONE = "done"


@dataclass
class Task:
    """One to-do item."""
    id: int
    title: str
    description: str = ""
    priority: int = PRIORITY_MEDIUM       # 1 (high) .. 5 (low)
    due_date: Optional[date] = None
    status: str = STATUS_TODO             # "todo" or "done"
    estimated_minutes: int = 30           # used by the auto-scheduler
    goal_id: Optional[int] = None         # the Goal this task counts toward

    @property
    def is_done(self) -> bool:
        return self.status == STATUS_DONE

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "priority": self.priority,
            "due_date": _date_to_str(self.due_date),
            "status": self.status,
            "estimated_minutes": self.estimated_minutes,
            "goal_id": self.goal_id,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Task":
        return cls(
            id=d["id"],
            title=d["title"],
            description=d.get("description", ""),
            priority=d.get("priority", PRIORITY_MEDIUM),
            due_date=_str_to_date(d.get("due_date")),
            status=d.get("status", STATUS_TODO),
            estimated_minutes=d.get("estimated_minutes", 30),
            goal_id=d.get("goal_id"),
        )


@dataclass
class Goal:
    """A longer-term goal. parent_id lets goals form a tree (sub-goals)."""
    id: int
    title: str
    description: str = ""
    target_date: Optional[date] = None
    parent_id: Optional[int] = None
    progress: float = 0.0                 # 0-100, used when no tasks are linked

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "target_date": _date_to_str(self.target_date),
            "parent_id": self.parent_id,
            "progress": self.progress,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Goal":
        return cls(
            id=d["id"],
            title=d["title"],
            description=d.get("description", ""),
            target_date=_str_to_date(d.get("target_date")),
            parent_id=d.get("parent_id"),
            progress=d.get("progress", 0.0),
        )


@dataclass
class ScheduleItem:
    """A time block on one day, e.g. a class 10:00-11:15.

    task_id is set when the block was created for a Task (by auto-schedule).
    id is None for a block that has been planned but not saved yet.
    """
    id: Optional[int]
    title: str
    day: date
    start: time
    end: time
    task_id: Optional[int] = None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "day": self.day.isoformat(),
            "start": _time_to_str(self.start),
            "end": _time_to_str(self.end),
            "task_id": self.task_id,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "ScheduleItem":
        return cls(
            id=d.get("id"),
            title=d["title"],
            day=date.fromisoformat(d["day"]),
            start=_str_to_time(d["start"]),
            end=_str_to_time(d["end"]),
            task_id=d.get("task_id"),
        )


@dataclass
class Habit:
    """A repeating habit and the days it was completed."""
    id: int
    name: str
    frequency: str = "daily"              # "daily" or "weekly"
    completed_dates: list[date] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "frequency": self.frequency,
            "completed_dates": [d.isoformat() for d in self.completed_dates],
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Habit":
        return cls(
            id=d["id"],
            name=d["name"],
            frequency=d.get("frequency", "daily"),
            completed_dates=[date.fromisoformat(s)
                             for s in d.get("completed_dates", [])],
        )
