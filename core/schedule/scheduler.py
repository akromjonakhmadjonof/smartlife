
from datetime import date, datetime

from core.schedule.schedule_item import ScheduleItem



def _clean_day(value):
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
    if isinstance(value, str):
        try:
            return datetime.strptime(value.strip(), "%H:%M").strftime("%H:%M")
        except ValueError:
            pass
    raise ValueError(f"{label} time '{value}' is not a valid HH:MM time.")


def _minutes(hhmm):
    hours, minutes = hhmm.split(":")
    return int(hours) * 60 + int(minutes)


def _overlaps(first, second):
    return (_minutes(first.start) < _minutes(second.end)
            and _minutes(second.start) < _minutes(first.end))


def _clean_fields(activity, day, start, end):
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
        self.items = {}  
        
    def _insert_sorted(self, item):
        day_list = self.items.setdefault(item.day, [])
        position = len(day_list)
        while position > 0 and _minutes(day_list[position - 1].start) > _minutes(item.start):
            position -= 1
        day_list.insert(position, item)  

    def _remove_from_day(self, item):
        day_list = self.items[item.day]
        day_list.remove(item)
        if not day_list:
            del self.items[item.day]  

    def _find(self, item_id):
        for day_list in self.items.values():
            for item in day_list:
                if item.id == item_id:
                    return item
        return None

   
    def add_item(self, activity, day, start, end, task_id=None):
        item = ScheduleItem(activity, day, start, end, task_id=task_id)
        return self.add_existing_item(item)

    def remove_item(self, item_id):
        item = self._find(item_id)
        if item is None:
            raise ValueError("Activity not found.")
        self._remove_from_day(item)

    def day_schedule(self, day):
        return list(self.items.get(_clean_day(day), []))

    def find_conflicts(self, day):
       
        day_list = self.items.get(_clean_day(day), [])
        conflicts = []
        for i in range(len(day_list)):
            for j in range(i + 1, len(day_list)):
                if not _overlaps(day_list[i], day_list[j]):
                    
                    break
                conflicts.append((day_list[i], day_list[j]))
        return conflicts

    
    def add_existing_item(self, item):
        if not isinstance(item, ScheduleItem):
            raise ValueError("Only ScheduleItem objects can be added.")
        item.activity, item.day, item.start, item.end = _clean_fields(
            item.activity, item.day, item.start, item.end)
        if item.task_id is not None and not isinstance(item.task_id, str):
            raise ValueError("task_id must be text or None.")
        if not isinstance(item.id, str) or not item.id:
            raise ValueError("Activity id must be non-empty text.")
        if self._find(item.id) is not None:
            raise ValueError(f"An activity with id '{item.id}' already exists.")
        self._insert_sorted(item)
        return item

    def edit_item(self, item_id, activity=None, day=None, start=None, end=None):
        item = self._find(item_id)
        if item is None:
            raise ValueError("Activity not found.")
        new_activity, new_day, new_start, new_end = _clean_fields(
            item.activity if activity is None else activity,
            item.day if day is None else day,
            item.start if start is None else start,
            item.end if end is None else end)
        self._remove_from_day(item)
        item.activity, item.day, item.start, item.end = new_activity, new_day, new_start, new_end
        self._insert_sorted(item)  
        return item

   
    def to_dict(self):
        return {day: [item.to_dict() for item in day_list]
                for day, day_list in self.items.items()}

    @classmethod
    def from_dict(cls, data):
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
