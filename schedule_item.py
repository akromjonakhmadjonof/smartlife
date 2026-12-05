"""
schedule_item.py - ScheduleItem: one activity in the schedule (Safina)

Start and end are 'HH:MM' text, day is 'YYYY-MM-DD' text, task_id links to a Task (or None).
"""
import uuid


def _new_short_id():
    """Short random id such as 'a1b2c3d4' (same style as the data structure diagram)."""
    return uuid.uuid4().hex[:8]


class ScheduleItem:
    """One activity on one day. day is 'YYYY-MM-DD'; start and end are 'HH:MM'."""

    def __init__(self, activity, day, start, end, item_id=None, task_id=None):
        self.id = item_id or _new_short_id()
        self.activity = activity
        self.day = day
        self.start = start
        self.end = end
        self.task_id = task_id  # id of the related Task, or None

    def to_dict(self):
        return {
            "id": self.id,
            "activity": self.activity,
            "day": self.day,
            "start": self.start,
            "end": self.end,
            "task_id": self.task_id,
        }

    @classmethod
    def from_dict(cls, d):
        if not isinstance(d, dict):
            raise ValueError("Schedule item data must be a dictionary.")
        for key in ("activity", "day", "start", "end"):
            if key not in d:
                raise ValueError(f"Saved schedule item is missing '{key}'.")
        return cls(d["activity"], d["day"], d["start"], d["end"],
                   d.get("id"), d.get("task_id"))
