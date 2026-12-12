
import uuid


def _new_short_id():
    return uuid.uuid4().hex[:8]


class ScheduleItem:

    def __init__(self, activity, day, start, end, item_id=None, task_id=None):
        self.id = item_id or _new_short_id()
        self.activity = activity
        self.day = day
        self.start = start
        self.end = end
        self.task_id = task_id  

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
