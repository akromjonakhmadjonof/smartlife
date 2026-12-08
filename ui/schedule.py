from datetime import date, datetime, timedelta
import tkinter as tk
from tkinter import messagebox, ttk

from core.schedule.calendar_logic import KIND_ACTIVITY, conflict_lines, day_heading
from ui.calendar import CalendarWindow, calendar_events
from ui.common import (
    FeaturePage,
    add_buttons,
    clear_tree,
    make_tree,
    restore_selection,
    show_form,
    show_text,
)
from ui.planner import PlannerWindow


class SchedulePage(FeaturePage):
    def __init__(self, app):
        super().__init__(
            app,
            "Schedule",
            "Make space for your day.",
            ("Activities", "Planned time", "Conflicts"),
            "Your daily schedule",
        )
        self.day = date.today()
        self.day_text = tk.StringVar(self, value=self.day.isoformat())
        self.heading = tk.StringVar(self)
        self.conflicts = tk.StringVar(self)
        dates = ttk.Frame(self.body)
        dates.pack(fill="x", pady=(0, 8))
        ttk.Label(dates, text="Date").pack(side="left", padx=(0, 6))
        entry = ttk.Entry(dates, textvariable=self.day_text, width=12)
        entry.pack(side="left", padx=(0, 4))
        entry.bind("<Return>", self.apply_date)
        ttk.Button(dates, text="Go", command=self.apply_date).pack(side="left", padx=(0, 4))
        navigation = ttk.Frame(self.body)
        navigation.pack(fill="x", pady=(0, 12))
        for label, callback in (
            ("Previous", lambda: self.select_day(self.day - timedelta(days=1))),
            ("Next", lambda: self.select_day(self.day + timedelta(days=1))),
            ("Today", lambda: self.select_day(date.today())),
            ("Calendar", self.open_calendar),
        ):
            ttk.Button(navigation, text=label, command=callback).pack(side="left", padx=(0, 4))
        add_buttons(
            self.body,
            (
                ("New activity", self.add_activity),
                ("Edit", self.edit_activity),
                ("Delete", self.delete_activity),
                ("Details", self.show_details),
                ("Plan day", self.open_planner),
            ),
        )
        ttk.Label(self.body, textvariable=self.heading).pack(anchor="w")
        footer = ttk.Frame(self.body)
        footer.pack(side="bottom", fill="x", pady=(8, 0))
        ttk.Label(footer, textvariable=self.conflicts, wraplength=540).pack(
            side="left", fill="x", expand=True
        )
        ttk.Button(footer, text="View conflicts", command=self.show_conflicts).pack(side="right")
        self.tree = make_tree(
            self.body,
            (
                ("time", "Time", 115),
                ("title", "Activity / task deadline", 270),
                ("type", "Type", 110),
                ("note", "Status", 125),
            ),
        )
        self.tree.bind("<Double-1>", self.show_details)
        self.events = {}

    def select_day(self, day):
        if not 1900 <= day.year <= 2100:
            self.app.show_error("Choose a date between 1900 and 2100.")
            return
        self.day = day
        self.day_text.set(day.isoformat())
        self.refresh()

    def apply_date(self, event=None):
        try:
            self.select_day(date.fromisoformat(self.day_text.get().strip()))
        except ValueError:
            self.app.show_error("Enter a valid date as YYYY-MM-DD.")

    def selected_event(self):
        selected = self.selected_id()
        return self.events.get(selected)

    def selected_activity(self):
        event = self.selected_event()
        if event is None:
            return None
        # Deadline rows belong to tasks, so only activity rows can be edited here.
        if event.kind != KIND_ACTIVITY:
            self.app.show_error("Edit task deadlines in the Tasks tab.")
            return None
        for item in self.app.scheduler.day_schedule(self.day):
            if item.id == event.ref_id:
                return item

    def activity_form(self, item=None):
        choices = {"None": None}
        selected = "None"
        for task in self.app.tasks.all_tasks():
            label = f"{task.title} (#{task.id})"
            choices[label] = str(task.id)
            if item is not None and item.task_id == str(task.id):
                selected = label
        fields = [
            ("activity", "Activity", item.activity if item else "", None),
            ("day", "Date (YYYY-MM-DD)", item.day if item else self.day.isoformat(), None),
            ("start", "Start (HH:MM)", item.start if item else "09:00", None),
            ("end", "End (HH:MM)", item.end if item else "10:00", None),
            ("task", "Linked task", selected, list(choices)),
        ]
        return show_form(
            self.app,
            "Edit activity" if item else "New activity",
            fields,
            lambda values: self.save_activity(values, choices, item.id if item else None),
        )

    def save_activity(self, values, choices, item_id=None):
        day = date.fromisoformat(values["day"])
        if not 1900 <= day.year <= 2100:
            raise ValueError("Choose a date between 1900 and 2100.")
        task_id = choices[values["task"]]
        if task_id is not None:
            self.app.tasks.get_task(int(task_id))
        fields = {key: values[key] for key in ("activity", "day", "start", "end")}
        scheduler = self.app.scheduler
        if item_id is None:
            item = scheduler.add_item(**fields, task_id=task_id)
        else:
            item = scheduler.edit_item(item_id, **fields)
            item.task_id = task_id
        self.day = day
        self.day_text.set(day.isoformat())
        return item

    def add_activity(self):
        return self.activity_form()

    def edit_activity(self):
        item = self.selected_activity()
        if item is not None:
            return self.activity_form(item)

    def delete_activity(self):
        item = self.selected_activity()
        if item is not None and messagebox.askyesno(
            "Delete activity", f'Delete "{item.activity}"?', parent=self.app.root
        ):
            self.app.perform(lambda: self.app.scheduler.remove_item(item.id), "Activity deleted.")

    def show_details(self, event=None):
        event = self.selected_event()
        if event is not None:
            show_text(self.app, "Schedule details", event.detail_text())

    def show_conflicts(self):
        lines = conflict_lines(list(self.events.values()))
        show_text(
            self.app,
            "Schedule conflicts",
            "\n\n".join(lines) or "No overlapping activities on this day.",
        )

    def open_calendar(self):
        return CalendarWindow(self.app, self.day, self.select_day)

    def open_planner(self):
        return PlannerWindow(self.app, self.day)

    def refresh(self):
        selected = clear_tree(self.tree)
        events = calendar_events(self.app, self.day)
        self.events = {f"{event.kind}:{event.ref_id}": event for event in events}
        for key, event in self.events.items():
            activity = event.kind == KIND_ACTIVITY
            status = ""
            if event.has_conflict:
                status = "Overlap"
            elif event.kind == "task_done":
                status = "Completed"
            self.tree.insert(
                "",
                "end",
                iid=key,
                values=(
                    f"{event.start}–{event.end}" if activity else "Due today",
                    event.title,
                    "Activity" if activity else "Task",
                    status,
                ),
            )
        restore_selection(self.tree, selected)
        items = self.app.scheduler.day_schedule(self.day)
        minutes = 0
        for item in items:
            start = datetime.strptime(item.start, "%H:%M")
            end = datetime.strptime(item.end, "%H:%M")
            minutes += int((end - start).total_seconds() / 60)
        count = len(self.app.scheduler.find_conflicts(self.day))
        self.set_summary(len(items), f"{minutes // 60}h {minutes % 60:02d}m", count)
        self.heading.set(day_heading(self.day))
        self.conflicts.set(
            f"{count} overlapping pair{'s' if count != 1 else ''}. Review conflicts below."
            if count
            else "No overlaps. Task deadlines appear alongside activities."
        )
