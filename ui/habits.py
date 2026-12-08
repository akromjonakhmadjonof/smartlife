from datetime import date
import tkinter as tk
from tkinter import messagebox, ttk

from ui.common import (
    FeaturePage,
    add_buttons,
    clear_tree,
    make_tree,
    restore_selection,
    show_form,
    show_text,
)


class HabitsPage(FeaturePage):
    def __init__(self, app):
        super().__init__(
            app,
            "Habits",
            "Build a rhythm that works for you.",
            ("All habits", "Checked in today", "Best streak"),
            "Your habits",
        )

        add_buttons(
            self.body,
            (
                ("New habit", self.add_habit),
                ("Rename", self.rename_habit),
                ("Delete", self.delete_habit),
                ("History", self.show_history),
            ),
        )

        check_in = ttk.Frame(self.body)
        check_in.pack(fill="x", pady=(0, 10))
        ttk.Label(check_in, text="Date").pack(side="left", padx=(0, 6))
        self.check_in_day = tk.StringVar(master=app.root, value=date.today().isoformat())
        ttk.Entry(check_in, textvariable=self.check_in_day, width=12).pack(side="left", padx=(0, 6))
        ttk.Button(check_in, text="Today", command=self.select_today).pack(side="left", padx=(0, 4))
        actions = ttk.Frame(self.body)
        actions.pack(fill="x", pady=(0, 10))
        ttk.Button(actions, text="Check in", command=self.check_in, style="Primary.TButton").pack(
            side="left", padx=(0, 4)
        )
        ttk.Button(actions, text="Undo check-in", command=self.undo_check_in).pack(side="left")

        ttk.Label(
            self.body,
            text="Choose a habit, then check in for today or an earlier date.",
            wraplength=600,
        ).pack(side="bottom", anchor="w", pady=(10, 0))
        self.tree = make_tree(
            self.body,
            (
                ("today", "Today", 85),
                ("current", "Current streak", 110),
                ("longest", "Best streak", 100),
                ("week", "Last 7 days", 100),
            ),
            hierarchy=True,
        )
        self.tree.heading("#0", text="Habit")
        self.tree.column("#0", width=220, minwidth=130)
        self.tree.bind(
            "<Double-1>",
            lambda event: self.show_history() if self.tree.identify_row(event.y) else None,
        )

    def selected_habit(self):
        habit_id = self.selected_id()
        if habit_id is not None:
            return self.app.habits.habits[habit_id]

    def select_today(self):
        self.check_in_day.set(date.today().isoformat())

    def add_habit(self):
        show_form(
            self.app,
            "New habit",
            [("name", "Name", "", None)],
            lambda values: self.app.habits.add_habit(values["name"]),
        )

    def rename_habit(self):
        habit = self.selected_habit()
        if habit is not None:
            show_form(
                self.app,
                "Rename habit",
                [("name", "Name", habit.name, None)],
                lambda values: self.app.habits.rename_habit(habit.id, values["name"]),
            )

    def delete_habit(self):
        habit = self.selected_habit()
        if habit is not None and messagebox.askyesno(
            "Delete habit", f'Delete "{habit.name}" and its check-in history?', parent=self.app.root
        ):
            self.app.perform(lambda: self.app.habits.remove_habit(habit.id), "Habit deleted.")

    def check_in(self):
        habit = self.selected_habit()
        if habit is not None:
            self.app.perform(
                lambda: self.app.habits.check_in(habit.id, self.check_in_day.get()),
                "Habit check-in updated.",
            )

    def undo_check_in(self):
        habit = self.selected_habit()
        if habit is not None:
            self.app.perform(
                lambda: self.app.habits.undo_check_in(habit.id, self.check_in_day.get()),
                "Habit check-in updated.",
            )

    def show_history(self):
        habit = self.selected_habit()
        if habit is None:
            return
        tracker = self.app.habits
        history = tracker.get_history(habit.id)
        lines = [
            habit.name,
            "",
            f"Current streak: {tracker.current_streak(habit.id)} days",
            f"Best streak: {tracker.longest_streak(habit.id)} days",
            f"Last 7 days: {tracker.progress(habit.id):.0f}%",
            "",
            "Check-in history",
        ]
        lines.extend(reversed(history) if history else ["No check-ins yet."])
        show_text(self.app, "Habit history", "\n".join(lines))

    def refresh(self):
        selected = clear_tree(self.tree)
        tracker = self.app.habits
        # Summary cards always use today, even when checking in for an older date.
        today = date.today().isoformat()
        checked_in = 0
        best_streak = 0
        for habit in tracker.habits.values():
            done_today = today in habit.completed_dates
            current = tracker.current_streak(habit.id)
            longest = tracker.longest_streak(habit.id)
            checked_in += done_today
            best_streak = max(best_streak, longest)
            self.tree.insert(
                "",
                "end",
                iid=habit.id,
                text=habit.name,
                values=(
                    "Done" if done_today else "Not yet",
                    f"{current} days",
                    f"{longest} days",
                    f"{tracker.progress(habit.id):.0f}%",
                ),
            )
        self.set_summary(len(tracker.habits), checked_in, best_streak)
        restore_selection(self.tree, selected)
