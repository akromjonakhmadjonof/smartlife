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


class GoalsPage(FeaturePage):
    def __init__(self, app):
        super().__init__(
            app,
            "Goals",
            "Small steps toward bigger things.",
            ("All goals", "In progress", "Completed"),
            "Your goals",
        )

        add_buttons(
            self.body,
            (
                ("New goal", self.add_goal),
                ("Add subgoal", self.add_subgoal),
                ("Rename", self.rename_goal),
                ("Complete", self.complete_goal),
                ("Reopen", self.reopen_goal),
                ("Delete", self.delete_goal),
            ),
        )

        footer = ttk.Frame(self.body)
        footer.pack(side="bottom", fill="x", pady=(10, 0))
        ttk.Button(footer, text="Linked tasks", command=self.show_linked_tasks).pack(side="right")
        self.selection_note = ttk.Label(
            footer, text="Select a goal to see its progress.", wraplength=440
        )
        self.selection_note.pack(side="left", fill="x", expand=True)

        self.tree = make_tree(
            self.body,
            (
                ("status", "Status", 100),
                ("progress", "Subgoals", 90),
                ("tasks", "Linked tasks", 110),
            ),
            hierarchy=True,
        )
        self.tree.heading("#0", text="Goal")
        self.tree.column("#0", width=240, minwidth=140)
        self.tree.bind("<<TreeviewSelect>>", self.selection_changed)

    def selected_goal(self):
        goal_id = self.selected_id()
        if goal_id is not None:
            return self.app.goals.find(goal_id)

    def add_goal(self, parent_id=None):
        show_form(
            self.app,
            "New goal" if parent_id is None else "Add subgoal",
            [("title", "Title", "", None)],
            lambda values: self.app.goals.add_goal(values["title"], parent_id),
        )

    def add_subgoal(self):
        goal = self.selected_goal()
        if goal is not None:
            self.add_goal(goal.id)

    def rename_goal(self):
        goal = self.selected_goal()
        if goal is not None:
            show_form(
                self.app,
                "Rename goal",
                [("title", "Title", goal.title, None)],
                lambda values: self.app.goals.edit_goal(goal.id, values["title"]),
            )

    def complete_goal(self):
        goal = self.selected_goal()
        if goal is not None:
            self.app.perform(
                lambda: self.app.goals.complete_goal(goal.id), "Goal and its subgoals completed."
            )

    def reopen_goal(self):
        goal = self.selected_goal()
        if goal is not None:
            self.app.perform(
                lambda: self.app.goals.uncomplete_goal(goal.id), "Goal and its subgoals reopened."
            )

    def delete_goal(self):
        goal = self.selected_goal()
        if goal is not None and messagebox.askyesno(
            "Delete goal",
            f'Delete "{goal.title}" and all its subgoals?\n'
            "Linked tasks will be kept and unlinked.",
            parent=self.app.root,
        ):

            def remove():
                # Unlink tasks from this goal and every subgoal before deleting them.
                pending = [goal]
                while pending:
                    current = pending.pop()
                    self.app.tasks.unlink_goal(current.id)
                    pending.extend(current.children)
                self.app.goals.remove_goal(goal.id)

            self.app.perform(remove, "Goal deleted.")

    def show_linked_tasks(self):
        goal = self.selected_goal()
        if goal is None:
            return
        tasks = self.app.tasks.tasks_for_goal(goal.id)
        lines = [goal.title, "", "Link tasks to this goal from the task editor."]
        if not tasks:
            lines.extend(["", "No tasks linked to this goal."])
        for task in tasks:
            state = "Completed" if task.is_done else "To do"
            due = task.due_date.isoformat() if task.due_date else "No due date"
            lines.extend(["", f"{task.title} — {state}", f"Priority {task.priority} · {due}"])
        show_text(self.app, "Linked tasks", "\n".join(lines))

    def selection_changed(self, event=None):
        selected = self.tree.selection()
        goal = self.app.goals.find(selected[0]) if selected else None
        if goal is None:
            self.selection_note.configure(text="Select a goal to see its progress.")
            return
        progress = self.app.goals.progress(goal.id)
        task_progress = self.app.tasks.goal_task_progress(goal.id)
        linked = (
            "No linked tasks" if task_progress is None else f"Linked tasks: {task_progress:.0f}%"
        )
        self.selection_note.configure(text=f"Goal progress: {progress:.0f}% · {linked}")

    def refresh(self):
        goals = self.app.goals.traverse()
        open_state = {}
        for goal, _ in goals:
            if self.tree.exists(goal.id):
                open_state[goal.id] = self.tree.item(goal.id, "open")
        selected = clear_tree(self.tree)

        # The traversal depth tells us where each goal belongs in the tree.
        parents = []
        for goal, depth in goals:
            parents = parents[:depth]
            parent = parents[-1] if parents else ""
            task_progress = self.app.tasks.goal_task_progress(goal.id)
            self.tree.insert(
                parent,
                "end",
                iid=goal.id,
                text=goal.title,
                values=(
                    "Completed" if goal.completed else "In progress",
                    f"{self.app.goals.progress(goal.id):.0f}%",
                    "—" if task_progress is None else f"{task_progress:.0f}%",
                ),
                open=open_state.get(goal.id, True),
            )
            parents.append(goal.id)
        completed = sum(goal.completed for goal, _ in goals)
        self.set_summary(len(goals), len(goals) - completed, completed)
        restore_selection(self.tree, selected)
        self.selection_changed()
