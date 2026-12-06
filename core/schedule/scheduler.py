"""
scheduler.py - Scheduler (Safina)

Data structure (from Sarah's data structure design):
    items: dict   day ('YYYY-MM-DD')  ->  SORTED list of ScheduleItem (sorted by start time)

Policy for overlapping activities (matches the diagram, where an overlapping
activity is still shown in the day with an "overlaps" warning):
    overlapping activities are SAVED, and find_conflicts(day) reports them so the
    GUI can warn the user.

Methods marked "PROPOSED ADDITION" are not in Sarah's class diagram (see the docs).
"""

from datetime import date, datetime

from core.schedule.schedule_item import ScheduleItem


# ----------------------------------------------------------------------
# Small helper functions
# ----------------------------------------------------------------------
def _clean_day(value):
    """Accept a date object or 'YYYY-MM-DD' text. Return the text 'YYYY-MM-DD'."""
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, str):
        try:
            return datetime.strptime(value.strip(), "%Y-%m-%d").date().isoformat()
        except ValueError:
            pass
    raise ValueError(f"'{value}' is not a valid date. Use YYYY-MM-DD.")


def _clean_time(value, label):
    """Accept 'HH:MM' (24-hour) text. Return it zero-padded, for example '9:05' -> '09:05'."""
    if isinstance(value, str):
        try:
            return datetime.strptime(value.strip(), "%H:%M").strftime("%H:%M")
        except ValueError:
            pass
    raise ValueError(f"{label} time '{value}' is not a valid HH:MM time.")


def _minutes(hhmm):
    """'09:30' -> 570 (minutes after midnight), so times can be compared as numbers."""
    hours, minutes = hhmm.split(":")
    return int(hours) * 60 + int(minutes)


def _overlaps(first, second):
    """True if two activities overlap: start1 < end2 and start2 < end1.
    An activity that ends exactly when the other starts does NOT overlap."""
    return _minutes(first.start) < _minutes(second.end) and _minutes(second.start) < _minutes(
        first.end
    )


def _clean_fields(activity, day, start, end):
    """Check all four fields. Returns the cleaned (activity, day, start, end)."""
    if not isinstance(activity, str) or not activity.strip():
        raise ValueError("Activity name cannot be empty.")
    day = _clean_day(day)
    start = _clean_time(start, "Start")
    end = _clean_time(end, "End")
    if _minutes(end) == _minutes(start):
        raise ValueError("Start and end time cannot be the same.")
    if _minutes(end) < _minutes(start):
        raise ValueError("Activity must end after it starts.")
    return activity.strip(), day, start, end


class Scheduler:
    def __init__(self):
        self.items = {}  # dict: day text -> list of ScheduleItem sorted by start time

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _insert_sorted(self, item):
        """Put the item in its correct place in that day's list (keeps the list sorted).
        We walk backwards from the end, so adding activities in time order is fast."""
        day_list = self.items.setdefault(item.day, [])
        position = len(day_list)
        while position > 0 and _minutes(day_list[position - 1].start) > _minutes(item.start):
            position -= 1
        day_list.insert(position, item)  # shifting the later items over costs O(n)

    def _remove_from_day(self, item):
        day_list = self.items[item.day]
        day_list.remove(item)
        if not day_list:
            del self.items[item.day]  # never keep an empty day

    def _find(self, item_id):
        """Return the ScheduleItem with this id, or None (searches every day: O(total items))."""
        for day_list in self.items.values():
            for item in day_list:
                if item.id == item_id:
                    return item
        return None

    # ------------------------------------------------------------------
    # Methods from Sarah's class diagram
    # ------------------------------------------------------------------
    def add_item(self, activity, day, start, end, task_id=None):
        """Create and add an activity. Returns the new ScheduleItem.
        `task_id` is optional (PROPOSED ADDITION: it was missing from the diagram, but
        ScheduleItem has a task_id field). Existing 4-argument calls still work."""
        item = ScheduleItem(activity, day, start, end, task_id=task_id)
        return self.add_existing_item(item)

    def remove_item(self, item_id):
        """Delete one activity by id."""
        item = self._find(item_id)
        if item is None:
            raise ValueError("Activity not found.")
        self._remove_from_day(item)

    def day_schedule(self, day):
        """All activities of one day in chronological order (a new list; empty if none)."""
        return list(self.items.get(_clean_day(day), []))

    def find_conflicts(self, day):
        """Return every overlapping pair on that day as (earlier_item, later_item) tuples.
        Works for non-adjacent activities too: a long 09:00-12:00 activity is checked
        against EVERY later activity until one starts after it ends."""
        day_list = self.items.get(_clean_day(day), [])
        conflicts = []
        for i in range(len(day_list)):
            for j in range(i + 1, len(day_list)):
                if not _overlaps(day_list[i], day_list[j]):
                    # The list is sorted by start time, so every later activity starts even
                    # later and cannot overlap day_list[i] either. Stop checking this one.
                    break
                conflicts.append((day_list[i], day_list[j]))
        return conflicts

    # ------------------------------------------------------------------
    # PROPOSED ADDITIONS (not in Sarah's diagram)
    # ------------------------------------------------------------------
    def add_existing_item(self, item):
        """PROPOSED ADDITION: add a ScheduleItem that already exists, for example one that
        Planner.auto_schedule() created (it keeps its id and its task_id).
        The item is checked and cleaned in place, then inserted in sorted order."""
        if not isinstance(item, ScheduleItem):
            raise ValueError("Only ScheduleItem objects can be added.")
        item.activity, item.day, item.start, item.end = _clean_fields(
            item.activity, item.day, item.start, item.end
        )
        if item.task_id is not None and not isinstance(item.task_id, str):
            raise ValueError("task_id must be text or None.")
        if not isinstance(item.id, str) or not item.id:
            raise ValueError("Activity id must be non-empty text.")
        if self._find(item.id) is not None:
            raise ValueError(f"An activity with id '{item.id}' already exists.")
        self._insert_sorted(item)
        return item

    def edit_item(self, item_id, activity=None, day=None, start=None, end=None):
        """PROPOSED ADDITION: change an activity. Leave a field as None to keep it.
        Everything is checked BEFORE anything changes, so a bad edit changes nothing."""
        item = self._find(item_id)
        if item is None:
            raise ValueError("Activity not found.")
        new_activity, new_day, new_start, new_end = _clean_fields(
            item.activity if activity is None else activity,
            item.day if day is None else day,
            item.start if start is None else start,
            item.end if end is None else end,
        )
        self._remove_from_day(item)
        item.activity, item.day, item.start, item.end = new_activity, new_day, new_start, new_end
        self._insert_sorted(item)  # day or time may have changed, so insert again
        return item

    # ------------------------------------------------------------------
    # Saving and loading (JSON-compatible)
    # ------------------------------------------------------------------
    def to_dict(self):
        """{ 'YYYY-MM-DD': [item dicts in time order] }  matches "schedule" in the JSON sketch."""
        return {day: [item.to_dict() for item in day_list] for day, day_list in self.items.items()}

    @classmethod
    def from_dict(cls, data):
        """Rebuild the scheduler. Items are checked and re-sorted, so the lists are always in
        order. Raises ValueError for damaged data (bad time, duplicate id, wrong day key)."""
        scheduler = cls()
        if data is None:
            return scheduler
        if not isinstance(data, dict):
            raise ValueError("Saved schedule must be a dictionary.")
        for day_key, item_dicts in data.items():
            if not isinstance(item_dicts, list):
                raise ValueError("Saved schedule days must hold lists of activities.")
            for item_dict in item_dicts:
                item = ScheduleItem.from_dict(item_dict)
                scheduler.add_existing_item(item)
                if item.day != _clean_day(day_key):
                    raise ValueError(f"Activity '{item.activity}' is stored under the wrong day.")
        return scheduler
