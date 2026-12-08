import tkinter as tk
from datetime import date
from tkinter import messagebox, ttk

from ui.common import (
    FeaturePage,
    add_buttons,
    choose_id,
    clear_tree,
    make_tree,
    restore_selection,
    show_form,
    show_text,
)
from ui.theme import setup_dialog


class TasksPage(FeaturePage):
    priority_labels = ("1 (High)", "2", "3 (Medium)", "4", "5 (Low)")
    views = ("All tasks", "Priority", "Suggested order", "Due today", "Overdue", "Completed")

    def __init__(self, app):
        super().__init__(
            app,
            "Tasks",
            "Keep your priorities in view.",
            ("All tasks", "Due today", "Completed"),
            "Your task list",
        )
        self.search = tk.StringVar()
        self.view = tk.StringVar(value="All tasks")
        self.next_text = tk.StringVar()

        filters = ttk.Frame(self.body)
        filters.pack(fill="x", pady=(0, 8))
        ttk.Label(filters, text="Search").pack(side="left", padx=(0, 6))
        ttk.Entry(filters, textvariable=self.search, width=20).pack(
            side="left", fill="x", expand=True
        )
        ttk.Combobox(
            filters, textvariable=self.view, values=self.views, state="readonly", width=17
        ).pack(side="left", padx=(12, 0))

        add_buttons(
            self.body,
            (
                ("Add", self.add_task),
                ("Edit", self.edit_task),
                ("Complete / Reopen", self.toggle_task),
                ("Delete", self.delete_task),
                ("Dependencies", self.edit_dependencies),
            ),
        )

        bottom = ttk.Frame(self.body)
        bottom.pack(side="bottom", fill="x", pady=(8, 0))
        links = add_buttons(
            bottom, (("Details", self.show_details), ("Due-date groups", self.show_due_groups))
        )
        ttk.Label(bottom, textvariable=self.next_text, wraplength=420, style="Muted.TLabel").pack(
            anchor="w", fill="x"
        )

        self.tree = make_tree(
            self.body,
            (
                ("title", "Task", 220),
                ("priority", "Priority", 70),
                ("due", "Due date", 100),
                ("status", "Status", 95),
                ("goal", "Goal", 130),
            ),
        )
        self.tree.bind("<Double-1>", lambda event: self.edit_task())
        self.search.trace_add("write", lambda *_: self.refresh())
        self.view.trace_add("write", lambda *_: self.refresh())

    def selected_task(self):
        task_id = self.selected_id()
        if task_id is not None:
            return self.app.tasks.get_task(int(task_id))

    def task_fields(self, task=None):
        choices = {"None": None}
        current_goal = "None"
        # IDs distinguish goals that have the same title.
        for goal, depth in self.app.goals.traverse():
            label = f"{'  ' * depth}{goal.title} ({goal.id})"
            choices[label] = goal.id
            if task is not None and goal.id == task.goal_id:
                current_goal = label
        fields = [
            ("title", "Title", task.title if task else "", None),
            ("description", "Description", task.description if task else "", None),
            (
                "priority",
                "Priority",
                self.priority_labels[task.priority - 1] if task else "3 (Medium)",
                self.priority_labels,
            ),
            (
                "due_date",
                "Due date (YYYY-MM-DD, optional)",
                task.due_date.isoformat() if task and task.due_date else "",
                None,
            ),
            (
                "estimated_minutes",
                "Estimated minutes",
                str(task.estimated_minutes) if task else "30",
                None,
            ),
            ("goal", "Linked goal", current_goal, list(choices)),
        ]
        return fields, choices

    def save_task(self, values, task_id=None, goal_choices=None):
        title = values["title"].strip()
        if not title:
            raise ValueError("Enter a task title.")
        try:
            priority = int(values["priority"].split()[0])
            minutes = int(values["estimated_minutes"])
        except (ValueError, IndexError):
            raise ValueError("Priority and estimated minutes must be whole numbers.") from None
        if not 1 <= priority <= 5:
            raise ValueError("Choose a priority from 1 to 5.")
        if minutes < 1:
            raise ValueError("Estimated minutes must be greater than zero.")
        due_text = values["due_date"].strip()
        try:
            due_date = date.fromisoformat(due_text) if due_text else None
        except ValueError:
            raise ValueError("Enter the due date as YYYY-MM-DD, or leave it blank.") from None
        goal_id = None
        if goal_choices:
            goal_id = goal_choices[values["goal"]]
        if goal_id is not None and self.app.goals.find(goal_id) is None:
            raise ValueError("The selected goal no longer exists.")
        changes = dict(
            title=title,
            description=values["description"].strip(),
            priority=priority,
            due_date=due_date,
            estimated_minutes=minutes,
            goal_id=goal_id,
        )
        if task_id is None:
            return self.app.tasks.add_task(**changes)
        return self.app.tasks.update_task(task_id, **changes)

    def add_task(self):
        fields, choices = self.task_fields()
        return show_form(
            self.app,
            "Add task",
            fields,
            lambda values: self.save_task(values, goal_choices=choices),
        )

    def edit_task(self):
        task = self.selected_task()
        if task is None:
            return
        fields, choices = self.task_fields(task)
        return show_form(
            self.app, "Edit task", fields, lambda values: self.save_task(values, task.id, choices)
        )

    def toggle_task(self):
        task = self.selected_task()
        if task is None:
            return
        manager = self.app.tasks
        action = manager.reopen_task if task.is_done else manager.complete_task
        self.app.perform(
            lambda: action(task.id), "Task reopened." if task.is_done else "Task completed."
        )

    def delete_task(self):
        task = self.selected_task()
        if task is not None and messagebox.askyesno(
            "Delete task",
            f'Delete "{task.title}"? Scheduled activities will remain with their task links cleared.',
            parent=self.app.root,
        ):

            def remove():
                self.app.tasks.delete_task(task.id)
                # Keep the activities, but remove their link to the deleted task.
                for items in self.app.scheduler.items.values():
                    for item in items:
                        if item.task_id == str(task.id):
                            item.task_id = None

            self.app.perform(remove, "Task deleted.")

    def edit_dependencies(self):
        task = self.selected_task()
        if task is None:
            return
        window = tk.Toplevel(self.app.root)
        window.title("Task dependencies")
        setup_dialog(window, self.app)
        window.geometry("600x410")
        window.minsize(500, 340)
        frame = ttk.Frame(window, padding=20)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=task.title, font=self.app.heading_font, wraplength=540).pack(
            anchor="w"
        )
        ttk.Label(frame, text="These tasks must be finished first.").pack(anchor="w", pady=(6, 12))

        controls = ttk.Frame(frame)
        controls.pack(side="bottom", fill="x", pady=(12, 0))
        choices = {
            f"{other.title} (#{other.id})": other.id
            for other in self.app.tasks.all_tasks()
            if other.id != task.id
        }
        choice = tk.StringVar(value=next(iter(choices), ""))
        picker = ttk.Combobox(controls, textvariable=choice, values=list(choices), state="readonly")
        picker.pack(fill="x", pady=(0, 8))
        buttons = ttk.Frame(controls)
        buttons.pack(fill="x")
        tree = make_tree(frame, (("title", "Prerequisite", 370), ("status", "Status", 100)))

        def refresh_dependencies():
            tree.delete(*tree.get_children())
            for prerequisite in self.app.tasks.dependencies_of(task.id):
                tree.insert(
                    "",
                    "end",
                    iid=str(prerequisite.id),
                    values=(prerequisite.title, "Completed" if prerequisite.is_done else "To do"),
                )

        def add_dependency():
            if not choice.get():
                self.app.show_error("Add another task before choosing a prerequisite.")
                return
            if self.app.perform(
                lambda: self.app.tasks.add_dependency(task.id, choices[choice.get()]),
                "Dependency added.",
            ):
                refresh_dependencies()

        def remove_dependency():
            if self.app.perform(
                lambda: self.app.tasks.removxe_dependency(task.id, int(choose_id(tree))),
                "Dependency removed.",
            ):
                refresh_dependencies()

        ttk.Button(
            buttons,
            text="Add prerequisite",
            command=add_dependency,
            style="Primary.TButton",
            state="normal" if choices else "disabled",
        ).pack(side="left")
        ttk.Button(buttons, text="Remove selected", command=remove_dependency).pack(
            side="left", padx=6
        )
        ttk.Button(buttons, text="Done", command=window.destroy).pack(side="right")
        refresh_dependencies()
        window.bind("<Escape>", lambda event: window.destroy())
        window.grab_set()
        return window

    def show_details(self):
        task = self.selected_task()
        if task is None:
            return
        prerequisites = self.app.tasks.dependencies_of(task.id)
        goal = self.app.goals.find(task.goal_id) if task.goal_id is not None else None
        lines = [
            task.title,
            "",
            f"Status: {'Completed' if task.is_done else 'To do'}",
            f"Priority: {task.priority} (1 is highest)",
            f"Due: {task.due_date.isoformat() if task.due_date else 'No due date'}",
            f"Estimated time: {task.estimated_minutes} minutes",
            f"Goal: {goal.title if goal else 'None'}",
            "Prerequisites: " + (", ".join(t.title for t in prerequisites) or "None"),
            "",
            task.description or "No description.",
        ]
        show_text(self.app, "Task details", "\n".join(lines))

    def show_due_groups(self):
        lines = []
        for heading, tasks in self.app.tasks.tasks_grouped_by_due(date.today()):
            lines.append(heading)
            for task in tasks:
                lines.append(f"  {task.title} — priority {task.priority}")
            lines.append("")
        show_text(self.app, "Tasks by due date", "\n".join(lines) or "No unfinished tasks.")

    def refresh(self):
        manager = self.app.tasks
        tasks = manager.all_tasks()
        today = date.today()
        self.set_summary(
            len(tasks), len(manager.tasks_due_on(today)), sum(task.is_done for task in tasks)
        )
        query_ids = {task.id for task in manager.search(self.search.get())}
        selected_view = self.view.get()
        if selected_view == "Priority":
            tasks = manager.tasks_by_priority()
        elif selected_view == "Suggested order":
            tasks = manager.suggested_order()
        elif selected_view == "Due today":
            tasks = manager.tasks_due_on(today)
        elif selected_view == "Overdue":
            tasks = manager.overdue_tasks(today)
        elif selected_view == "Completed":
            tasks = [task for task in tasks if task.is_done]
        selection = clear_tree(self.tree)
        for task in tasks:
            if task.id not in query_ids:
                continue
            goal = self.app.goals.find(task.goal_id) if task.goal_id is not None else None
            status = "To do"
            if task.is_done:
                status = "Completed"
            elif manager.is_blocked(task.id):
                status = "Blocked"
            self.tree.insert(
                "",
                "end",
                iid=str(task.id),
                values=(
                    task.title,
                    task.priority,
                    task.due_date.isoformat() if task.due_date else "—",
                    status,
                    goal.title if goal else "—",
                ),
            )
        restore_selection(self.tree, selection)
        urgent = manager.next_task()
        self.next_text.set(
            f"Highest priority: {urgent.title}" if urgent else "No unfinished tasks."
        )
