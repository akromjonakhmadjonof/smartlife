import tkinter as tk
from tkinter import ttk

from core.schedule.calendar_logic import (
    CalendarEvent,
    CalendarModel,
    KIND_TASK,
    KIND_TASK_DONE,
    day_heading,
    events_for_day,
    shorten,
)
from ui.common import choose_id, clear_tree, make_tree, show_text
from ui.theme import setup_dialog


def calendar_events(app, day):
    # Show task deadlines and scheduled activities together.
    events = []
    for task in app.tasks.tasks_due_on(day):
        details = f"Priority: {task.priority}\nEstimated time: {task.estimated_minutes} minutes"
        if task.description:
            details += "\n" + task.description
        events.append(
            CalendarEvent(
                KIND_TASK_DONE if task.is_done else KIND_TASK,
                task.title,
                day.isoformat(),
                ref_id=task.id,
                details=details,
            )
        )
    return events + events_for_day(day, app.scheduler)


class CalendarWindow(tk.Toplevel):
    def __init__(self, app, day, on_select):
        super().__init__(app.root)
        self.app = app
        self.on_select = on_select
        self.model = CalendarModel()
        self.model.select_day(day)
        self.title("Calendar")
        setup_dialog(self, app)
        self.geometry("1000x760")
        self.minsize(840, 740)
        frame = ttk.Frame(self, padding=18)
        frame.pack(fill="both", expand=True)
        bar = ttk.Frame(frame)
        bar.pack(fill="x", pady=(0, 12))
        for text, action in (
            ("« Year", self.model.previous_year),
            ("‹ Month", self.model.previous_month),
            ("Month ›", self.model.next_month),
            ("Year »", self.model.next_year),
        ):
            ttk.Button(bar, text=text, command=lambda move=action: self.navigate(move)).pack(
                side="left", padx=(0, 4)
            )
        self.title_label = ttk.Label(bar, font=app.heading_font)
        self.title_label.pack(side="left", padx=12)
        ttk.Button(bar, text="Today", command=lambda: self.navigate(self.model.go_today)).pack(
            side="right"
        )
        grid = ttk.Frame(frame)
        grid.pack(fill="both", expand=True)
        self.cells = []
        for column, name in enumerate(("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat")):
            grid.columnconfigure(column, weight=1, uniform="day")
            ttk.Label(grid, text=name, anchor="center").grid(
                row=0, column=column, sticky="ew", pady=(0, 6)
            )
        for row in range(6):
            grid.rowconfigure(row + 1, weight=1, uniform="week")
            for column in range(7):
                box = ttk.Frame(grid, padding=4, relief="solid", borderwidth=1)
                box.grid(row=row + 1, column=column, sticky="nsew", padx=2, pady=2)
                button = ttk.Button(box, width=10)
                button.pack(fill="x")
                summary = ttk.Label(box, text="", anchor="center", justify="center")
                summary.pack(fill="both", expand=True, pady=(4, 0))
                self.cells.append((button, summary))
        self.day_label = ttk.Label(frame)
        self.day_label.pack(anchor="w", pady=(12, 0))
        footer = ttk.Frame(frame)
        footer.pack(side="bottom", fill="x", pady=(12, 0))
        ttk.Label(
            footer, text="! Overlap   · Today is marked   · Select a day to see all events"
        ).pack(side="left")
        ttk.Button(
            footer, text="Use selected date", command=self.use_date, style="Primary.TButton"
        ).pack(side="right")
        self.tree = make_tree(
            frame, (("event", "Selected-day events", 650), ("status", "Status", 100))
        )
        self.tree.configure(height=4)
        self.tree.bind("<Double-1>", self.show_details)
        self.bind("<Escape>", lambda event: self.destroy())
        self.refresh()
        self.grab_set()

    def navigate(self, action):
        action()
        self.refresh()

    def select_day(self, day):
        try:
            self.model.select_day(day)
        except ValueError as error:
            self.app.show_error(error)
            return
        self.refresh()

    def refresh(self):
        self.title_label.configure(text=self.model.title())
        dates = []
        for week in self.model.weeks():
            dates.extend(week)
        for (button, summary), day in zip(self.cells, dates):
            events = calendar_events(self.app, day)
            label = str(day.day) if day.month == self.model.month else f"{day:%b} {day.day}"
            if day == self.model.today:
                label += " · Today"
            if any(event.has_conflict for event in events):
                label += " !"
            lines = [
                shorten(events[0].short_text(), 15) if events else "",
                f"+{len(events) - 1} more" if len(events) > 1 else "",
            ]
            button.configure(text=label, command=lambda selected=day: self.select_day(selected))
            summary.configure(text="\n".join(lines))
            summary.bind("<Button-1>", lambda event, selected=day: self.select_day(selected))
            button.state(["pressed"] if day == self.model.selected else ["!pressed"])
            button.configure(style="Primary.TButton" if day == self.model.selected else "TButton")
        self.day_label.configure(text=day_heading(self.model.selected))
        self.events = calendar_events(self.app, self.model.selected)
        clear_tree(self.tree)
        for index, event in enumerate(self.events):
            self.tree.insert(
                "",
                "end",
                iid=str(index),
                values=(event.list_text(), "Overlap" if event.has_conflict else ""),
            )

    def show_details(self, event=None):
        try:
            event = self.events[int(choose_id(self.tree))]
        except (ValueError, IndexError):
            return
        show_text(self.app, "Event details", event.detail_text())

    def use_date(self):
        self.on_select(self.model.selected)
        self.destroy()
