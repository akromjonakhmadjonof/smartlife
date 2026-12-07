import tempfile
import tkinter as tk
import unittest
from pathlib import Path

from core.storage import Storage
from ui.app import SmartLifeApp


class FeatureReadinessTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.storage = Storage(str(Path(folder.name) / "smartlife.json"))
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.app = SmartLifeApp(self.root, self.storage)
        self.errors = []
        self.app.show_error = self.errors.append
        self.page = self.app.tabs["Tasks"]
        self.parent = self.app.goals.add_goal("Semester")
        self.child = self.app.goals.add_goal("Project", self.parent.id)
        self.leaf = self.app.goals.add_goal("Presentation", self.child.id)

    def test_add_task_to_nested_goal_trims_text_and_saves(self):
        form = self.page.add_task()
        form.variables["title"].set("  Prepare slides  ")
        form.variables["description"].set("  Include results  ")
        form.variables["priority"].set("1 (High)")
        form.variables["goal"].set(f"    Presentation ({self.leaf.id})")
        form.submit()
        self.assertEqual(self.errors, [])
        self.assertFalse(form.winfo_exists())
        task = self.app.tasks.all_tasks()[0]
        self.assertEqual(task.title, "Prepare slides")
        self.assertEqual(task.description, "Include results")
        self.assertEqual(task.priority, 1)
        self.assertEqual(task.goal_id, self.leaf.id)
        self.app.load_data()
        self.assertEqual(self.app.tasks.get_task(task.id).goal_id, self.leaf.id)

    def test_edit_task_keeps_nested_goal_and_can_change_or_clear_it(self):
        task = self.app.tasks.add_task("Prepare slides", goal_id=self.child.id)
        self.app.refresh()
        self.page.tree.selection_set(str(task.id))
        for label, goal_id in (
            (f"  Project ({self.child.id})", self.child.id),
            (f"    Presentation ({self.leaf.id})", self.leaf.id),
            (f"Semester ({self.parent.id})", self.parent.id),
            ("None", None),
        ):
            with self.subTest(goal=label):
                form = self.page.edit_task()
                form.variables["goal"].set(label)
                form.submit()
                self.assertEqual(self.errors, [])
                self.assertFalse(form.winfo_exists())
                self.assertEqual(task.goal_id, goal_id)
                self.assertEqual(self.page.tree.selection(), (str(task.id),))


if __name__ == "__main__":
    unittest.main()
