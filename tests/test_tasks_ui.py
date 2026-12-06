import tempfile
import tkinter as tk
import unittest
from datetime import date
from pathlib import Path
from tkinter import ttk
from unittest.mock import patch

from core.storage import Storage
from ui.app import SmartLifeApp


def descendants(widget):
    for child in widget.winfo_children():
        yield child
        yield from descendants(child)


class TasksUiTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.storage = Storage(str(Path(self.directory.name) / "smartlife.json"))
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.errors = []
        self.app = SmartLifeApp(self.root, self.storage)
        self.app.show_error = lambda error: self.errors.append(str(error))
        self.page = self.app.tabs["Tasks"]

    def reload(self):
        root = tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        return SmartLifeApp(root, self.storage)

    def select(self, task):
        self.page.refresh()
        self.page.tree.selection_set(str(task.id))
        self.root.update()

    def button(self, window, text):
        return next(
            widget
            for widget in descendants(window)
            if isinstance(widget, ttk.Button) and widget.cget("text") == text
        )

    def test_form_submission_links_goal_and_survives_reload(self):
        goal = self.app.goals.add_goal("Finish course")
        form = self.page.add_task()
        form.submit()
        self.assertTrue(form.winfo_exists())
        self.assertEqual(self.app.tasks.all_tasks(), [])
        self.assertIn("title", self.errors[-1].lower())
        values = {
            "title": "  Read chapter  ",
            "description": "Read and take notes",
            "priority": "1 (High)",
            "due_date": "2026-12-06",
            "estimated_minutes": "45",
            "goal": f"Finish course ({goal.id})",
        }
        for key, value in values.items():
            form.variables[key].set(value)
        form.submit()
        self.assertFalse(form.winfo_exists())
        task = self.reload().tasks.all_tasks()[0]
        self.assertEqual(
            (task.title, task.priority, task.estimated_minutes, task.goal_id),
            ("Read chapter", 1, 45, goal.id),
        )
        self.assertEqual(task.due_date, date(2026, 12, 6))
        self.assertEqual(self.page.tree.item(str(task.id), "values")[-1], "Finish course")

    def test_edit_form_rejects_invalid_data_without_partial_changes(self):
        task = self.app.tasks.add_task(title="Original", estimated_minutes=30)
        self.select(task)
        form = self.page.edit_task()
        form.variables["title"].set("Revised")
        form.variables["estimated_minutes"].set("0")
        form.submit()
        self.assertTrue(form.winfo_exists())
        self.assertEqual(task.title, "Original")
        form.variables["estimated_minutes"].set("90")
        form.variables["priority"].set("2")
        form.submit()
        self.assertEqual((task.title, task.estimated_minutes, task.priority), ("Revised", 90, 2))
        self.assertEqual(self.page.tree.selection(), (str(task.id),))

    def test_dependency_editor_rejects_cycles_and_removes_prerequisites(self):
        first = self.app.tasks.add_task(title="Research")
        second = self.app.tasks.add_task(title="Draft")
        self.select(second)
        editor = self.page.edit_dependencies()
        self.button(editor, "Add prerequisite").invoke()
        self.assertEqual(self.app.tasks.dependencies_of(second.id), [first])
        editor.destroy()
        self.select(first)
        editor = self.page.edit_dependencies()
        self.button(editor, "Add prerequisite").invoke()
        self.assertIn("cycle", self.errors[-1])
        self.assertEqual(self.app.tasks.dependencies_of(first.id), [])
        editor.destroy()
        self.select(second)
        editor = self.page.edit_dependencies()
        tree = next(widget for widget in descendants(editor) if isinstance(widget, ttk.Treeview))
        tree.selection_set(str(first.id))
        self.button(editor, "Remove selected").invoke()
        self.assertEqual(self.app.tasks.dependencies_of(second.id), [])

    def test_search_and_status_views_preserve_selection(self):
        task = self.app.tasks.add_task(
            title="Lab report", description="Physics", due_date=date.today()
        )
        other = self.app.tasks.add_task(title="Groceries")
        self.select(task)
        self.page.search.set("PHYS")
        self.assertEqual(self.page.tree.get_children(), (str(task.id),))
        self.assertEqual(self.page.tree.selection(), (str(task.id),))
        self.page.toggle_task()
        self.page.view.set("Completed")
        self.assertEqual(self.page.tree.get_children(), (str(task.id),))
        self.page.toggle_task()
        self.assertEqual(self.page.tree.get_children(), ())
        self.page.search.set("")
        self.page.view.set("All tasks")
        self.assertEqual(set(self.page.tree.get_children()), {str(task.id), str(other.id)})
        self.assertEqual(self.page.summary_vars[1].get(), "1")

    def test_delete_preserves_activity_and_cleans_dependency_links(self):
        task = self.app.tasks.add_task(title="Research")
        other = self.app.tasks.add_task(title="Draft")
        self.app.tasks.add_dependency(other.id, task.id)
        activity = self.app.scheduler.add_item(
            "Research", "2026-12-06", "09:00", "10:00", task_id=str(task.id)
        )
        self.select(task)
        with patch("ui.tasks.messagebox.askyesno", return_value=True):
            self.page.delete_task()
        self.assertEqual(self.app.tasks.all_tasks(), [other])
        self.assertEqual(self.app.tasks.dependencies_of(other.id), [])
        self.assertEqual(self.app.scheduler.day_schedule("2026-12-06"), [activity])
        self.assertIsNone(activity.task_id)
        self.assertIsNone(self.reload().scheduler.day_schedule("2026-12-06")[0].task_id)


if __name__ == "__main__":
    unittest.main()
