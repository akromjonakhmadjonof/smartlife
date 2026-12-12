
import calendar as std_calendar  
from datetime import date, timedelta

MIN_YEAR = 1900   
MAX_YEAR = 2100
MAX_VISIBLE_EVENTS = 3   

KIND_ACTIVITY = "activity"   
KIND_TASK = "task"           
KIND_TASK_DONE = "task_done" 


class CalendarEvent:

    def __init__(self, kind, title, day, start=None, end=None, ref_id=None, details=""):
        self.kind = kind          
        self.title = title
        self.day = day            
        self.start = start        
        self.end = end           
        self.ref_id = ref_id      
        self.details = details    
        self.conflict_with = []   

    @property
    def has_conflict(self):
        return len(self.conflict_with) > 0

    def short_text(self):
        if self.kind == KIND_ACTIVITY:
            return f"{self.start} {self.title}"
        if self.kind == KIND_TASK_DONE:
            return f"Done: {self.title}"
        return f"Due: {self.title}"

    def list_text(self):
        if self.kind == KIND_ACTIVITY:
            warning = "  (CONFLICT)" if self.has_conflict else ""
            return f"{self.start}-{self.end}  {self.title}{warning}"
        return self.short_text()

    def detail_text(self):
        lines = [self.title]
        if self.kind == KIND_ACTIVITY:
            lines.append(f"Activity on {self.day}, {self.start} to {self.end}")
        elif self.kind == KIND_TASK_DONE:
            lines.append(f"Task deadline on {self.day} (completed)")
        else:
            lines.append(f"Task deadline on {self.day}")
        if self.details:
            lines.append(self.details)
        if self.has_conflict:
            lines.append("Scheduling conflict with: " + ", ".join(self.conflict_with))
        return "\n".join(lines)



# Month grid and navigation

def month_weeks(year, month):
    first = date(year, month, 1)
    start = first - timedelta(days=(first.weekday() + 1) % 7)
    return [[start + timedelta(days=week * 7 + offset) for offset in range(7)]
            for week in range(6)]


def shift_month(year, month, step):
    index = year * 12 + (month - 1) + step
    new_year, new_month = index // 12, index % 12 + 1
    if new_year < MIN_YEAR or new_year > MAX_YEAR:
        return year, month
    return new_year, new_month


def month_title(year, month):
    return f"{std_calendar.month_name[month]} {year}"


def day_heading(day):
    return f"{std_calendar.day_name[day.weekday()]}, {std_calendar.month_name[day.month]} {day.day}, {day.year}"


def shorten(text, width):
    if len(text) <= width:
        return text
    return text[:max(width - 3, 1)].rstrip() + "..."


# Events of one day
def _tasks_due_on(task_manager, day):
    if task_manager is None:
        return []
    return list(task_manager.tasks_due_on(day.isoformat()))


def _task_details(task):
    parts = []
    priority = getattr(task, "priority", None)
    if priority is not None:
        parts.append(f"Priority: {priority}")
    category = getattr(task, "category", "")
    if category:
        parts.append(f"Category: {category}")
    minutes = getattr(task, "estimated_minutes", None)
    if minutes:
        parts.append(f"Estimated time: {minutes} minutes")
    description = getattr(task, "description", "")
    if description:
        parts.append(description)
    return "\n".join(parts)


def events_for_day(day, scheduler, task_manager=None):
    events = []
    for task in _tasks_due_on(task_manager, day):
        kind = KIND_TASK_DONE if getattr(task, "completed", False) else KIND_TASK
        events.append(CalendarEvent(kind, task.title, day.isoformat(),
                                    ref_id=task.id, details=_task_details(task)))
    by_item_id = {}
    for item in scheduler.day_schedule(day):
        event = CalendarEvent(KIND_ACTIVITY, item.activity, item.day, item.start, item.end,
                              ref_id=item.id)
        by_item_id[item.id] = event
        events.append(event)
    for first, second in scheduler.find_conflicts(day):
        by_item_id[first.id].conflict_with.append(second.activity)
        by_item_id[second.id].conflict_with.append(first.activity)
    return events


def day_has_conflict(events):
    return any(event.has_conflict for event in events)


def split_visible(events, limit=MAX_VISIBLE_EVENTS):
    return events[:limit], max(len(events) - limit, 0)


def conflict_lines(events):
    lines = []
    for event in events:
        for other_title in event.conflict_with:
            line = f"CONFLICT: {event.title} overlaps {other_title}"
            reverse = f"CONFLICT: {other_title} overlaps {event.title}"
            if reverse not in lines:
                lines.append(line)
    return lines


# Calendar state 
class CalendarModel:
    def __init__(self, today=None):
        today = today or date.today()
        self.today = today
        self.year = today.year
        self.month = today.month
        self.selected = today

    def weeks(self):
        return month_weeks(self.year, self.month)

    def title(self):
        return month_title(self.year, self.month)

    def previous_month(self):
        self.year, self.month = shift_month(self.year, self.month, -1)

    def next_month(self):
        self.year, self.month = shift_month(self.year, self.month, 1)

    def previous_year(self):
        self.year, self.month = shift_month(self.year, self.month, -12)

    def next_year(self):
        self.year, self.month = shift_month(self.year, self.month, 12)

    def go_today(self, today=None):
        self.today = today or date.today()
        self.year, self.month = self.today.year, self.today.month
        self.selected = self.today

    def select_day(self, day):
        if day.year < MIN_YEAR or day.year > MAX_YEAR:
            raise ValueError("Date is outside the supported years.")
        self.selected = day
        self.year, self.month = day.year, day.month
