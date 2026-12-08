from datetime import date, datetime, time
import tkinter as tk
from tkinter import ttk

from core.models import ScheduleItem as PlannedItem
from core.schedule import planner
from core.schedule.scheduler import Scheduler
from core.tasks.dependencies import CycleError
from core.tasks.task_manager import TaskManager
from ui.common import make_tree, show_text
from ui.theme import setup_dialog


def busy_blocks(app, day):
    return [
        PlannedItem(
            item.id,
            item.activity,
            date.fromisoformat(item.day),
            datetime.strptime(item.start, "%H:%M").time(),
            datetime.strptime(item.end, "%H:%M").time(),
            item.task_id,
        )
        for item in app.scheduler.day_schedule(day)
    ]


def add_break(end, minutes, day_end):
    end_minutes = min(end.hour * 60 + end.minute + minutes, day_end.hour * 60 + day_end.minute)
    return time(end_minutes // 60, end_minutes % 60)


def plan_day(app, day, day_start, day_end, break_minutes):
    busy = busy_blocks(app, day)
    scheduled = {}
    for block in busy:
        if block.task_id is not None:
            task_id = int(block.task_id)
            scheduled[task_id] = max(scheduled.get(task_id, time.min), block.end)
            # Leave a break on both sides of an existing task.
            start_minutes = max(0, block.start.hour * 60 + block.start.minute - break_minutes)
            block.start = time(start_minutes // 60, start_minutes % 60)
            if block.end < day_end:
                block.end = add_break(block.end, break_minutes, day_end)

    finish_times = dict(scheduled)
    planned = []
    unscheduled = []
    for task in app.tasks.suggested_order():
        if task.id in scheduled:
            continue
        earliest = day_start
        blocked = False
        for prerequisite in app.tasks.dependencies_of(task.id):
            if prerequisite.is_done:
                continue
            if prerequisite.id not in finish_times:
                blocked = True
                break
            earliest = max(earliest, finish_times[prerequisite.id])
        if blocked or earliest >= day_end:
            unscheduled.append(task)
            continue

        one_task = TaskManager.from_dict({"tasks": [task.to_dict()]})
        additions, missing = planner.auto_schedule(
            one_task, day, busy, earliest, day_end, break_minutes
        )
        if missing:
            unscheduled.append(task)
            continue
        block = additions[0]
        planned.append(block)
        finish_times[task.id] = block.end
        reserved_end = add_break(block.end, break_minutes, day_end)
        busy.append(PlannedItem(None, block.title, day, block.start, reserved_end, task.id))
    planned.sort(key=lambda block: block.start)
    return planned, unscheduled


def accept_plan(app, planned, preview):
    if preview is None:
        raise ValueError("Preview a plan before accepting it.")
    original, expected = preview
    # Accept only the same tasks and activities shown in the preview.
    if app.to_dict() != original or [block.to_dict() for block in planned] != expected:
        raise ValueError("Tasks or activities changed. Preview the plan again.")
    schedule = Scheduler.from_dict(app.scheduler.to_dict())
    accepted = []
    for block in planned:
        item = schedule.add_item(
            block.title,
            block.day,
            block.start.strftime("%H:%M"),
            block.end.strftime("%H:%M"),
            task_id=str(block.task_id),
        )
        accepted.append(item)
    app.scheduler = schedule
    return accepted


class PlannerWindow(tk.Toplevel):
    def __init__(self, app, day):
        super().__init__(app.root)
        self.app = app
        self.day = day
        self.planned = []
        self.unscheduled = []
        self.preview_data = None
        self.title("Plan your day")
        setup_dialog(self, app)
        self.geometry("740x560")
        self.minsize(650, 480)
        frame = ttk.Frame(self, padding=20)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=f"Plan for {day:%B %d, %Y}", font=app.heading_font).pack(anchor="w")
        ttk.Label(
            frame,
            text="Fit unfinished tasks around your activities, with prerequisites first.",
            wraplength=650,
        ).pack(anchor="w", pady=(6, 16))
        settings = ttk.Frame(frame)
        settings.pack(fill="x")
        self.start = tk.StringVar(self, value="09:00")
        self.end = tk.StringVar(self, value="17:00")
        self.break_minutes = tk.StringVar(self, value="10")
        for label, variable in (
            ("Start", self.start),
            ("End", self.end),
            ("Break (min)", self.break_minutes),
        ):
            ttk.Label(settings, text=label).pack(side="left", padx=(0, 5))
            ttk.Entry(settings, textvariable=variable, width=7).pack(side="left", padx=(0, 12))
            variable.trace_add("write", self.invalidate)
        ttk.Button(settings, text="Preview", command=self.preview, style="Primary.TButton").pack(
            side="right"
        )
        self.summary = tk.StringVar(self, value="Preview a plan before adding it to your schedule.")
        footer = ttk.Frame(frame)
        footer.pack(side="bottom", fill="x", pady=(12, 0))
        ttk.Label(footer, textvariable=self.summary, wraplength=620).pack(anchor="w", pady=(0, 8))
        buttons = ttk.Frame(footer)
        buttons.pack(fill="x")
        ttk.Button(buttons, text="Unscheduled tasks", command=self.show_unscheduled).pack(
            side="left"
        )
        ttk.Button(buttons, text="Cancel", command=self.destroy).pack(side="right")
        self.accept_button = ttk.Button(
            buttons,
            text="Accept plan",
            command=self.accept,
            state="disabled",
            style="Primary.TButton",
        )
        self.accept_button.pack(side="right", padx=6)
        self.tree = make_tree(frame, (("time", "Time", 140), ("task", "Task", 380)))
        self.bind("<Escape>", lambda event: self.destroy())
        self.grab_set()

    def invalidate(self, *_):
        self.planned = []
        self.unscheduled = []
        self.preview_data = None
        self.tree.delete(*self.tree.get_children())
        self.accept_button.state(["disabled"])
        self.summary.set("Settings changed. Preview the plan again.")

    def preview(self):
        self.invalidate()
        try:
            start = datetime.strptime(self.start.get().strip(), "%H:%M").time()
            end = datetime.strptime(self.end.get().strip(), "%H:%M").time()
            break_minutes = int(self.break_minutes.get())
            if end <= start:
                raise ValueError("The day must end after it starts.")
            if break_minutes < 0:
                raise ValueError("Break length cannot be negative.")
            self.planned, self.unscheduled = plan_day(self.app, self.day, start, end, break_minutes)
        except (ValueError, TypeError, CycleError) as error:
            self.app.show_error(error)
            return
        for index, block in enumerate(self.planned):
            self.tree.insert(
                "",
                "end",
                iid=str(index),
                values=(f"{block.start:%H:%M}–{block.end:%H:%M}", block.title),
            )
        self.preview_data = (self.app.to_dict(), [block.to_dict() for block in self.planned])
        gaps = planner.free_gaps(
            busy_blocks(self.app, self.day),
            start,
            end,
        )
        minutes = sum(
            (end.hour * 60 + end.minute) - (start.hour * 60 + start.minute) for start, end in gaps
        )
        self.summary.set(
            f"{len(self.planned)} planned · {len(self.unscheduled)} unscheduled · "
            f"{minutes} free minutes before this plan. Existing task blocks are kept."
        )
        if self.planned:
            self.accept_button.state(["!disabled"])

    def show_unscheduled(self):
        lines = [f"{task.title} · {task.estimated_minutes} minutes" for task in self.unscheduled]
        text = "These tasks did not fit, or a prerequisite could not be scheduled.\n\n" + "\n".join(
            lines
        )
        show_text(
            self.app,
            "Unscheduled tasks",
            text if lines else "No unscheduled tasks in the current preview.",
        )

    def accept(self):
        if self.app.perform(
            lambda: accept_plan(self.app, self.planned, self.preview_data),
            "Plan added to your schedule.",
        ):
            self.destroy()
