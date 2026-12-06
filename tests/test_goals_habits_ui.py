from datetime import date, timedelta
from pathlib import Path
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch

from core.storage import Storage
from ui.app import SmartLifeApp


class GoalsHabitsUITests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.storage = Storage(str(Path(folder.name) / "smartlife.json"))
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.errors = []
        self.app = SmartLifeApp(self.root, self.storage)
        self.app.show_error = self.errors.append
        self.goals = self.app.tabs["Goals"]
        self.habits = self.app.tabs["Habits"]

    def reload(self):
        root = tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        return SmartLifeApp(root, self.storage)

    def submit_form(self, action, **values):
        action()
        window = next(
            child for child in self.root.winfo_children() if isinstance(child, tk.Toplevel)
        )
        for key, value in values.items():
            window.variables[key].set(value)
        window.submit()
        return window

    def select(self, page, item_id):
        page.tree.selection_set(item_id)
        self.root.update()

    def test_goal_forms_and_empty_title_validation(self):
        self.submit_form(self.goals.add_goal, title="Semester")
        parent = self.app.goals.roots[0]
        self.select(self.goals, parent.id)
        self.submit_form(self.goals.add_subgoal, title="Finish project")
        child = parent.children[0]
        self.assertEqual(self.goals.tree.parent(child.id), parent.id)
        self.select(self.goals, child.id)
        self.submit_form(self.goals.rename_goal, title="Submit project")
        self.assertEqual(child.title, "Submit project")
        invalid = self.submit_form(self.goals.rename_goal, title="   ")
        self.assertTrue(invalid.winfo_exists())
        self.assertEqual(child.title, "Submit project")
        self.assertIn("cannot be empty", str(self.errors[-1]))
        invalid.destroy()

    def test_nested_completion_linked_progress_and_saved_state(self):
        data = self.app
        parent = data.goals.add_goal("Semester")
        child = data.goals.add_goal("Project", parent.id)
        leaf = data.goals.add_goal("Submit", child.id)
        first = data.tasks.add_task("Write", goal_id=leaf.id)
        data.tasks.add_task("Review", goal_id=leaf.id)
        data.tasks.complete_task(first.id)
        self.goals.refresh()
        self.select(self.goals, leaf.id)
        self.assertIn("Linked tasks: 50%", self.goals.selection_note.cget("text"))
        self.select(self.goals, parent.id)
        self.goals.complete_goal()
        self.assertTrue(all(goal.completed for goal, _ in data.goals.traverse()))
        self.assertEqual(data.tasks.goal_task_progress(leaf.id), 50)
        self.assertEqual(self.goals.tree.item(leaf.id, "values")[1:], ("100%", "50%"))
        saved = self.reload()
        self.assertEqual(saved.goals.progress(parent.id), 100)
        self.assertEqual(saved.tasks.goal_task_progress(leaf.id), 50)
        self.goals.reopen_goal()
        self.assertFalse(any(goal.completed for goal, _ in data.goals.traverse()))
        self.assertEqual(data.goals.progress(parent.id), 0)

    def test_deleting_goal_unlinks_its_descendants_tasks(self):
        data = self.app
        parent = data.goals.add_goal("Semester")
        child = data.goals.add_goal("Project", parent.id)
        parent_task = data.tasks.add_task("Plan semester", goal_id=parent.id)
        task = data.tasks.add_task("Write", goal_id=child.id)
        self.goals.refresh()
        self.select(self.goals, parent.id)
        with patch("ui.goals.messagebox.askyesno", return_value=True):
            self.goals.delete_goal()
        self.assertEqual(data.goals.traverse(), [])
        self.assertIsNone(parent_task.goal_id)
        self.assertIsNone(data.tasks.get_task(task.id).goal_id)
        self.assertEqual(self.goals.tree.get_children(), ())
        self.assertEqual(len(self.reload().tasks.all_tasks()), 2)

    def test_habit_check_in_undo_history_and_invalid_date(self):
        today = date.today()
        yesterday = today - timedelta(days=1)
        self.submit_form(self.habits.add_habit, name="Read")
        habit = next(iter(self.app.habits.habits.values()))
        self.select(self.habits, habit.id)
        self.submit_form(self.habits.rename_habit, name="Read a chapter")
        self.assertEqual(habit.name, "Read a chapter")
        self.habits.check_in_day.set(yesterday.isoformat())
        self.habits.check_in()
        self.habits.select_today()
        self.habits.check_in()
        self.habits.check_in()
        self.assertEqual(habit.completed_dates, {today.isoformat(), yesterday.isoformat()})
        self.assertEqual(
            self.habits.tree.item(habit.id, "values"), ("Done", "2 days", "2 days", "29%")
        )
        with patch("ui.habits.show_text") as show_history:
            self.habits.show_history()
        self.assertIn(yesterday.isoformat(), show_history.call_args.args[2])
        for bad_day in ("not-a-date", (today + timedelta(days=1)).isoformat()):
            self.habits.check_in_day.set(bad_day)
            self.habits.check_in()
        self.assertEqual(len(self.errors), 2)
        self.assertEqual(len(habit.completed_dates), 2)
        self.habits.select_today()
        self.habits.undo_check_in()
        self.assertEqual(habit.completed_dates, {yesterday.isoformat()})
        self.assertEqual(self.habits.tree.item(habit.id, "values")[0], "Not yet")
        loaded = self.reload()
        self.assertEqual(loaded.habits.get_history(habit.id), [yesterday.isoformat()])

    def test_habit_delete_and_actions_without_selection(self):
        self.goals.complete_goal()
        self.habits.check_in()
        self.assertEqual(len(self.errors), 2)
        habit = self.app.habits.add_habit("Read")
        self.habits.refresh()
        self.select(self.habits, habit.id)
        with patch("ui.habits.messagebox.askyesno", return_value=True):
            self.habits.delete_habit()
        self.assertEqual(self.app.habits.habits, {})
        self.assertEqual(self.habits.tree.get_children(), ())


if __name__ == "__main__":
    unittest.main()
