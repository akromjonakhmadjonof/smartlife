"""
calendar_logic.py - the calendar's logic WITHOUT any Tkinter (Safina)

The Tkinter drawing is in calendar_view.py. Keeping the logic here lets us unit test it.
(This file must not be called calendar.py: that would hide Python's built-in calendar module.)

The calendar does not store any events of its own. Every time it draws a day it asks:
    Scheduler.day_schedule(day) / Scheduler.find_conflicts(day)   -> activities and conflicts
    TaskManager.tasks_due_on(day)                                 -> task and assignment deadlines
"""
import calendar as std_calendar  # Python's built-in calendar module (month lengths, leap years)
from datetime import date, timedelta

MIN_YEAR = 1900   # navigation stops at these years so date arithmetic never overflows
MAX_YEAR = 2100
MAX_VISIBLE_EVENTS = 3   # events shown inside one calendar cell; the rest become "+N more"

KIND_ACTIVITY = "activity"   # an activity from the Scheduler
KIND_TASK = "task"           # a task deadline from the TaskManager
KIND_TASK_DONE = "task_done" # a completed task


# ----------------------------------------------------------------------
# One thing shown on the calendar
# ----------------------------------------------------------------------
class CalendarEvent:
    """A temporary object built from a ScheduleItem or a Task just for display."""

    def __init__(self, kind, title, day, start=None, end=None, ref_id=None, details=""):
        self.kind = kind          # KIND_ACTIVITY, KIND_TASK or KIND_TASK_DONE
        self.title = title
        self.day = day            # 'YYYY-MM-DD'
        self.start = start        # 'HH:MM' (activities only)
        self.end = end            # 'HH:MM' (activities only)
        self.ref_id = ref_id      # ScheduleItem id or Task id
        self.details = details    # extra text for the details window
        self.conflict_with = []   # titles of activities this one overlaps

    @property
    def has_conflict(self):
        return len(self.conflict_with) > 0

    def short_text(self):
        """One short line for a calendar cell, for example '09:00 Lecture' or 'Due: Lab report'."""
        if self.kind == KIND_ACTIVITY:
            return f"{self.start} {self.title}"
        if self.kind == KIND_TASK_DONE:
            return f"Done: {self.title}"
        return f"Due: {self.title}"

    def list_text(self):
        """One line for the selected-day list (activities show start AND end time)."""
        if self.kind == KIND_ACTIVITY:
            warning = "  (CONFLICT)" if self.has_conflict else ""
            return f"{self.start}-{self.end}  {self.title}{warning}"
        return self.short_text()

    def detail_text(self):
        """Several lines for the details window."""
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


# ----------------------------------------------------------------------
# Month grid and navigation
# ----------------------------------------------------------------------
def month_weeks(year, month):
    """The month as 6 weeks of 7 dates, Sunday first (like Canvas).
    Dates from the previous and next month fill the empty cells."""
    first = date(year, month, 1)
    # date.weekday(): Monday = 0 ... Sunday = 6. This goes back to the Sunday on or before the 1st.
    start = first - timedelta(days=(first.weekday() + 1) % 7)
    return [[start + timedelta(days=week * 7 + offset) for offset in range(7)]
            for week in range(6)]


def shift_month(year, month, step):
    """Move by `step` months (use 1, -1, 12, -12 ...). Returns (year, month).
    If the result would leave MIN_YEAR..MAX_YEAR the month does not change."""
    index = year * 12 + (month - 1) + step
    new_year, new_month = index // 12, index % 12 + 1
    if new_year < MIN_YEAR or new_year > MAX_YEAR:
        return year, month
    return new_year, new_month


def month_title(year, month):
    return f"{std_calendar.month_name[month]} {year}"


def day_heading(day):
    """For example 'Tuesday, December 1, 2026'."""
    return f"{std_calendar.day_name[day.weekday()]}, {std_calendar.month_name[day.month]} {day.day}, {day.year}"


def shorten(text, width):
    """Cut long text so it fits a calendar cell, for example 'Study for the final' -> 'Study for the...'"""
    if len(text) <= width:
        return text
    return text[:max(width - 3, 1)].rstrip() + "..."


# ----------------------------------------------------------------------
# Events of one day
# ----------------------------------------------------------------------
def _tasks_due_on(task_manager, day):
    """Ask Sarah's TaskManager for the tasks due on this day.
    If her tasks_due_on() expects a date object instead of 'YYYY-MM-DD' text,
    change `day.isoformat()` below. This is the ONLY place that calls it."""
    if task_manager is None:
        return []
    return list(task_manager.tasks_due_on(day.isoformat()))


def _task_details(task):
    """Optional extra lines about a task. getattr() keeps this safe if a field is missing."""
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
    """All events of one day: task deadlines first, then activities in time order.
    Activities that overlap each other are marked (see CalendarEvent.conflict_with)."""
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
    """True if any activity in this list overlaps another one."""
    return any(event.has_conflict for event in events)


def split_visible(events, limit=MAX_VISIBLE_EVENTS):
    """Split a day's events into (the first `limit` events, number of hidden events)."""
    return events[:limit], max(len(events) - limit, 0)


def conflict_lines(events):
    """Readable warning lines such as 'CONFLICT: Lecture overlaps Gym' (each pair once)."""
    lines = []
    for event in events:
        for other_title in event.conflict_with:
            line = f"CONFLICT: {event.title} overlaps {other_title}"
            reverse = f"CONFLICT: {other_title} overlaps {event.title}"
            if reverse not in lines:
                lines.append(line)
    return lines


# ----------------------------------------------------------------------
# Calendar state (which month is shown, which day is selected)
# ----------------------------------------------------------------------
class CalendarModel:
    """Remembers the month being shown and the selected day. No Tkinter here."""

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
        """Show the month of today and select today. Pass today's date (it may have changed)."""
        self.today = today or date.today()
        self.year, self.month = self.today.year, self.today.month
        self.selected = self.today

    def select_day(self, day):
        """Select a date. Clicking a grey day from another month also switches to that month."""
        if day.year < MIN_YEAR or day.year > MAX_YEAR:
            raise ValueError("Date is outside the supported years.")
        self.selected = day
        self.year, self.month = day.year, day.month
