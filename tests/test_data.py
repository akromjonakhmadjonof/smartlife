import json
import tempfile
import tkinter as tk
import unittest
from datetime import date, time
from pathlib import Path
from unittest.mock import patch

from core.storage import Storage
from ui.app import SmartLifeApp


class DataTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "smartlife.json"
        self.storage = Storage(str(self.path))
        warnings = patch("ui.app.messagebox.showwarning")
        warnings.start()
        self.addCleanup(warnings.stop)
        self.errors = []
        self.app = self.open_app()

    def open_app(self):
        root = tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        app = SmartLifeApp(root, self.storage)
        app.show_error = lambda error: self.errors.append(str(error))
        return app

    def planner(self):
        page = self.app.tabs["Schedule"]
        page.select_day(date(2026, 12, 6))
        return page.open_planner()

    def test_all_modules_roundtrip_together(self):
        goal = self.app.goals.add_goal("Finish course")
        child = self.app.goals.add_goal("Submit project", goal.id)
        task = self.app.tasks.add_task(
            "Build project", due_date=date(2026, 12, 6), goal_id=child.id
        )
        review = self.app.tasks.add_task("Review project", priority=1)
        self.app.tasks.add_dependency(review.id, task.id)
        self.app.scheduler.add_item("Project time", "2026-12-06", "10:00", "11:00", str(task.id))
        habit = self.app.habits.add_habit("Study")
        self.app.habits.check_in(habit.id, date(2020, 1, 1))
        self.assertTrue(self.app.save())
        restored = self.open_app()
        self.assertEqual(restored.to_dict(), self.app.to_dict())
        self.assertEqual(restored.tasks.dependencies_of(review.id)[0].id, task.id)
        self.assertEqual(restored.tasks.tasks_for_goal(child.id)[0].id, task.id)
        self.assertEqual(restored.goals.find(goal.id).children[0].id, child.id)
        self.assertEqual(restored.habits.get_history(habit.id), ["2020-01-01"])

    def test_plan_uses_existing_prerequisite_without_duplicates(self):
        prerequisite = self.app.tasks.add_task("First", estimated_minutes=60)
        dependent = self.app.tasks.add_task("Then", estimated_minutes=30)
        self.app.tasks.add_dependency(dependent.id, prerequisite.id)
        self.app.scheduler.add_item("First", "2026-12-06", "14:00", "15:00", str(prerequisite.id))
        plan = self.planner()
        plan.preview()
        self.assertEqual(plan.unscheduled, [])
        self.assertEqual([block.task_id for block in plan.planned], [dependent.id])
        self.assertEqual(plan.planned[0].start, time(15, 10))
        self.assertEqual(len(self.app.scheduler.day_schedule("2026-12-06")), 1)
        plan.accept()
        self.assertEqual(len(self.app.scheduler.day_schedule("2026-12-06")), 2)
        repeated = self.planner()
        repeated.preview()
        self.assertEqual((repeated.planned, repeated.unscheduled), ([], []))

    def test_planner_keeps_breaks_and_reports_unplaceable_dependencies(self):
        first = self.app.tasks.add_task("First", priority=1, estimated_minutes=30)
        second = self.app.tasks.add_task("Second", priority=2, estimated_minutes=30)
        third = self.app.tasks.add_task("Third", priority=3, estimated_minutes=60)
        self.app.tasks.add_dependency(third.id, second.id)
        plan = self.planner()
        plan.end.set("10:30")
        plan.preview()
        self.assertEqual(
            [(p.task_id, p.start, p.end) for p in plan.planned],
            [(first.id, time(9), time(9, 30)), (second.id, time(9, 40), time(10, 10))],
        )
        self.assertEqual([task.id for task in plan.unscheduled], [third.id])

    def test_corrupt_data_keeps_existing_backup(self):
        self.path.write_text("not JSON", encoding="utf-8")
        backup = self.path.with_name(self.path.name + ".bak")
        backup.write_text("older backup", encoding="utf-8")
        restored = self.open_app()
        self.assertTrue(restored.load_warning)
        self.assertEqual(restored.tasks.all_tasks(), [])
        self.assertEqual(backup.read_text(), "older backup")
        self.assertEqual(self.path.with_name(self.path.name + ".bak.1").read_text(), "not JSON")

    def test_cyclic_saved_dependencies_are_preserved_for_recovery(self):
        first = self.app.tasks.add_task("First")
        second = self.app.tasks.add_task("Second")
        data = self.app.to_dict()
        data["tasks"]["dependencies"] = [[first.id, second.id], [second.id, first.id]]
        self.path.write_text(json.dumps(data), encoding="utf-8")
        restored = self.open_app()
        self.assertTrue(restored.load_warning)
        self.assertEqual(restored.tasks.all_tasks(), [])
        self.assertTrue(self.path.with_name(self.path.name + ".bak").exists())

    def test_save_failure_preserves_previous_file(self):
        self.app.tasks.add_task("Saved")
        self.assertTrue(self.app.save())
        before = self.path.read_bytes()
        self.app.tasks.add_task("Unsaved")
        with patch("core.storage.os.replace", side_effect=OSError("Disk unavailable")):
            self.assertFalse(self.app.save())
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual([task.title for task in self.open_app().tasks.all_tasks()], ["Saved"])

    def test_unreadable_file_is_not_replaced_with_empty_data(self):
        self.path.write_text("{}", encoding="utf-8")
        with patch("ui.app.Path.read_text", side_effect=PermissionError("Not readable")):
            with self.assertRaises(PermissionError):
                self.open_app()
        self.assertEqual(self.path.read_text(), "{}")

    def test_invalid_goal_and_habit_ids_are_backed_up(self):
        for section, record in (
            ("goals", {"id": 42, "title": "Goal"}),
            ("habits", {"id": 42, "name": "Habit"}),
        ):
            with self.subTest(section=section):
                data = self.app.to_dict()
                data[section] = [record]
                self.path.write_text(json.dumps(data), encoding="utf-8")
                restored = self.open_app()
                self.assertTrue(restored.load_warning)
                self.assertEqual(restored.goals.roots, [])
                self.assertEqual(restored.habits.habits, {})


if __name__ == "__main__":
    unittest.main()
