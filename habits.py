
import uuid


def _new_short_id():
    return uuid.uuid4().hex[:8]


class Habit:

    def __init__(self, name, habit_id=None, completed_dates=None):
        self.id = habit_id or _new_short_id()
        self.name = name
        self.completed_dates = set(completed_dates or [])  

    def to_dict(self):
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
        return cls(d["name"], d.get("id"), dates)  
