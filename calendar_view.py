"""
calendar_view.py - Canvas-style month calendar drawn with Tkinter (Safina)

All the logic lives in calendar_logic.py. This file only draws the widgets.

HOW TO ADD IT TO THE APP (Akromnjon): in SmartLifeApp.build_tabs() add a tab like this:

    from calendar_view import CalendarView
    self.calendar_view = CalendarView(notebook, self, on_day_selected=self.show_events)
    notebook.add(self.calendar_view, text="Calendar")

CalendarView(parent, app) reads  app.schedule  (Scheduler)  and  app.tasks  (TaskManager)
EVERY TIME it redraws, so it still works after Storage loads new objects into the app.

HOW IT REFRESHES: call  self.calendar_view.refresh()  at the end of SmartLifeApp.refresh(),
or, without touching anything else, fire this event after any data change:

    self.root.event_generate("<<SmartLifeDataChanged>>")

NOTE: this file could NOT be run where it was written (no Tkinter installed there).
Run demo_calendar_window.py on a computer with Tkinter to check how it looks.
"""
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date

from calendar_logic import (
    CalendarModel, KIND_ACTIVITY, KIND_TASK_DONE, MAX_VISIBLE_EVENTS,
    day_has_conflict, day_heading, conflict_lines, events_for_day, shorten, split_visible)

DATA_CHANGED_EVENT = "<<SmartLifeDataChanged>>"

WHITE = "#FFFFFF"
OTHER_MONTH_BG = "#F5F5F5"
TODAY_BG = "#FFF2CC"            # today's cell
ACTIVITY_BG = "#D9EAD3"         # green: activity from the Scheduler
TASK_BG = "#CFE2F3"             # blue: task deadline
DONE_BG = "#E7E7E7"             # grey: completed task
CONFLICT_BG = "#F4CCCC"         # red: activity that overlaps another one
BORDER = "#BBBBBB"
SELECTED_BORDER = "#3D85C6"
CONFLICT_BORDER = "#CC0000"
DAY_NAMES = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
SMALL_FONT = ("Helvetica", 8)


class CalendarView(tk.Frame):
    def __init__(self, parent, app, on_day_selected=None):
        super().__init__(parent, bg=WHITE)
        self.app = app                          # must have .schedule and .tasks
        self.on_day_selected = on_day_selected  # optional function(day_text)
        self.model = CalendarModel()
        self.cell_dates = []     # the date of each of the 42 boxes
        self.cell_events = []    # for each box: the events SHOWN in it
        self.cells = []          # for each box: (box, number label, event labels, "+N more" label)
        self.selected_events = []  # events in the list under the calendar
        self._build_header()
        self._build_grid()
        self._build_details()
        self._build_legend()
        self.bind_all(DATA_CHANGED_EVENT, self._on_data_changed)
        self.refresh()

    # ------------------------------------------------------------------
    # Building the widgets
    # ------------------------------------------------------------------
    def _build_header(self):
        bar = tk.Frame(self, bg=WHITE)
        bar.pack(fill="x", padx=4, pady=(6, 6))
        ttk.Button(bar, text="«", width=3, command=self._previous_year).pack(side="left")
        ttk.Button(bar, text="‹", width=3, command=self._previous_month).pack(side="left", padx=2)
        ttk.Button(bar, text="›", width=3, command=self._next_month).pack(side="left")
        ttk.Button(bar, text="»", width=3, command=self._next_year).pack(side="left", padx=2)
        self.title_label = tk.Label(bar, text="", bg=WHITE, font=("Helvetica", 15, "bold"))
        self.title_label.pack(side="left", padx=14)
        ttk.Button(bar, text="Today", command=self._go_today).pack(side="right")

    def _build_grid(self):
        grid = tk.Frame(self, bg=WHITE)
        grid.pack(fill="both", expand=True, padx=4)
        for column in range(7):
            grid.grid_columnconfigure(column, weight=1, uniform="day")
            tk.Label(grid, text=DAY_NAMES[column], bg=WHITE, fg="#555555").grid(row=0, column=column)
        for row in range(6):
            grid.grid_rowconfigure(row + 1, weight=1, uniform="week")
            for column in range(7):
                index = row * 7 + column
                box = tk.Frame(grid, bg=WHITE, highlightbackground=BORDER, highlightthickness=1)
                box.grid(row=row + 1, column=column, sticky="nsew")
                number = tk.Label(box, text="", bg=WHITE, anchor="e")
                number.pack(fill="x", padx=3)
                event_labels = []
                for slot in range(MAX_VISIBLE_EVENTS):
                    label = tk.Label(box, text="", bg=WHITE, anchor="w", font=SMALL_FONT, width=1)
                    label.pack(fill="x", padx=2, pady=1)
                    label.bind("<Button-1>", lambda event, i=index, s=slot: self._click_event(i, s))
                    event_labels.append(label)
                more = tk.Label(box, text="", bg=WHITE, fg="#3D85C6", anchor="w", font=SMALL_FONT, width=1)
                more.pack(fill="x", padx=2)
                for widget in (box, number, more):   # clicking the box (or "+N more") selects the day
                    widget.bind("<Button-1>", lambda event, i=index: self._click_day(i))
                self.cells.append((box, number, event_labels, more))

    def _build_details(self):
        self.details_title = tk.Label(self, text="", bg=WHITE, anchor="w",
                                      font=("Helvetica", 12, "bold"))
        self.details_title.pack(fill="x", padx=6, pady=(10, 0))
        self.conflict_label = tk.Label(self, text="", bg=WHITE, fg=CONFLICT_BORDER,
                                       anchor="w", justify="left")
        self.conflict_label.pack(fill="x", padx=6)
        self.details_list = tk.Listbox(self, height=6)
        self.details_list.pack(fill="x", padx=6, pady=(2, 2))
        self.details_list.bind("<Double-Button-1>", self._double_click_list)
        tk.Label(self, text="Double-click an item for details.", bg=WHITE, fg="#777777",
                 anchor="w", font=SMALL_FONT).pack(fill="x", padx=6)

    def _build_legend(self):
        legend = tk.Frame(self, bg=WHITE)
        legend.pack(fill="x", padx=6, pady=(4, 6))
        for text, color in (("Activity", ACTIVITY_BG), ("Task deadline", TASK_BG),
                            ("Completed task", DONE_BG), ("Conflict", CONFLICT_BG)):
            tk.Label(legend, text="   ", bg=color, relief="solid", borderwidth=1).pack(side="left")
            tk.Label(legend, text=text, bg=WHITE).pack(side="left", padx=(3, 12))

    # ------------------------------------------------------------------
    # Button and mouse actions
    # ------------------------------------------------------------------
    def _previous_month(self):
        self.model.previous_month()
        self.refresh()

    def _next_month(self):
        self.model.next_month()
        self.refresh()

    def _previous_year(self):
        self.model.previous_year()
        self.refresh()

    def _next_year(self):
        self.model.next_year()
        self.refresh()

    def _go_today(self):
        self.model.go_today(date.today())
        self.refresh()
        self._notify()

    def _click_day(self, index):
        self.select_date(self.cell_dates[index])

    def _click_event(self, index, slot):
        """Clicking an event inside a calendar box shows its details."""
        day = self.cell_dates[index]
        shown = self.cell_events[index]
        clicked = shown[slot] if slot < len(shown) else None  # read BEFORE redrawing
        self.select_date(day)  # may switch month, so the boxes change
        if clicked is not None:
            self._show_details(clicked)

    def _double_click_list(self, event):
        picked = self.details_list.curselection()
        if picked and picked[0] < len(self.selected_events):
            self._show_details(self.selected_events[picked[0]])

    def _show_details(self, calendar_event):
        messagebox.showinfo("Details", calendar_event.detail_text(), parent=self)

    def _on_data_changed(self, event=None):
        if self.winfo_exists():
            self.refresh()

    def _notify(self):
        if self.on_day_selected is not None:
            self.on_day_selected(self.model.selected.isoformat())

    def select_date(self, day):
        """Select a date (a datetime.date), show its month, and tell the app."""
        self.model.select_day(day)
        self.refresh()
        self._notify()

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------
    def refresh(self):
        """Redraw everything from the CURRENT Scheduler and TaskManager data."""
        today = date.today()
        scheduler = self.app.schedule
        task_manager = getattr(self.app, "tasks", None)
        self.title_label.config(text=self.model.title())
        self.cell_dates = [day for week in self.model.weeks() for day in week]
        self.cell_events = []
        for day, cell in zip(self.cell_dates, self.cells):
            events = events_for_day(day, scheduler, task_manager)
            shown, hidden = split_visible(events)
            self.cell_events.append(shown)
            self._draw_cell(day, cell, events, shown, hidden, today)
        self._draw_details(scheduler, task_manager)

    def _draw_cell(self, day, cell, events, shown, hidden, today):
        box, number, event_labels, more = cell
        in_month = day.month == self.model.month
        background = TODAY_BG if day == today else (WHITE if in_month else OTHER_MONTH_BG)
        conflict = day_has_conflict(events)
        box.config(bg=background)
        if day == self.model.selected:
            box.config(highlightbackground=SELECTED_BORDER, highlightthickness=3)
        elif conflict:
            box.config(highlightbackground=CONFLICT_BORDER, highlightthickness=2)
        else:
            box.config(highlightbackground=BORDER, highlightthickness=1)
        number.config(text=("! " if conflict else "") + str(day.day), bg=background,
                      fg="black" if in_month else "#AAAAAA",
                      font=("Helvetica", 10, "bold" if day == today else "normal"))
        for slot, label in enumerate(event_labels):
            if slot < len(shown):
                event = shown[slot]
                if event.kind == KIND_ACTIVITY:
                    color = CONFLICT_BG if event.has_conflict else ACTIVITY_BG
                elif event.kind == KIND_TASK_DONE:
                    color = DONE_BG
                else:
                    color = TASK_BG
                label.config(text=shorten(event.short_text(), 24), bg=color)
            else:
                label.config(text="", bg=background)
        more.config(text=f"+{hidden} more" if hidden else "", bg=background)

    def _draw_details(self, scheduler, task_manager):
        selected = self.model.selected
        events = events_for_day(selected, scheduler, task_manager)
        self.selected_events = events
        self.details_title.config(text=day_heading(selected))
        self.conflict_label.config(text="\n".join(conflict_lines(events)))
        self.details_list.delete(0, "end")
        if not events:
            self.details_list.insert("end", "Nothing scheduled.")
        for event in events:
            self.details_list.insert("end", event.list_text())
