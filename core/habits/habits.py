"""
habits.py - Habit: one habit and the set of days it was completed (Safina)
"""

import uuid


def _new_short_id():
    """Short random id such as 'a1b2c3d4' (same style as the data structure diagram)."""
    return uuid.uuid4().hex[:8]


class Habit:
    """A habit and the SET of days it was completed (each day is 'YYYY-MM-DD')."""

    def __init__(self, name, habit_id=None, completed_dates=None):
        self.id = habit_id or _new_short_id()
        self.name = name
        self.completed_dates = set(completed_dates or [])  # a set: no duplicate days

    def to_dict(self):
        # JSON has no "set" type, so we save a sorted list instead.
        return {
            "id": self.id,
            "name": self.name,
            "completed_dates": sorted(self.completed_dates),
        }

    @classmethod
    def from_dict(cls, d):
        if not isinstance(d, dict):
            raise ValueError("Habit data must be a dictionary.")
        if "name" not in d:
            raise ValueError("Saved habit is missing 'name'.")
        dates = d.get("completed_dates", [])
        if not isinstance(dates, list):
            raise ValueError("Saved habit 'completed_dates' must be a list.")
        if not all(isinstance(day, str) for day in dates):
            raise ValueError("Saved habit dates must be text like 2026-12-01.")
        return cls(d["name"], d.get("id"), dates)  # list -> set happens in __init__
