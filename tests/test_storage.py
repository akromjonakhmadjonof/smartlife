"""Tests for storage.py."""

import os
import tempfile
import unittest

from datetime import date, time

from models import Goal, Habit, ScheduleItem
from storage import AppData, Storage, empty_data, load_app, save_app
from task_manager import TaskManager


class TestStorage(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "smartlife_data.json")
        self.storage = Storage(self.path)

    def tearDown(self):
        self.dir.cleanup()

    def test_missing_file_gives_empty_data(self):
        self.assertEqual(self.storage.load(), empty_data())

    def test_save_then_load(self):
        tm = TaskManager()
        tm.add_task("Essay")
        data = empty_data()
        data["tasks"] = tm.to_dict()
        self.storage.save(data)
        loaded = self.storage.load()
        self.assertEqual(loaded, data)
        self.assertFalse(os.path.exists(self.path + ".tmp"))

    def test_corrupted_file_is_backed_up(self):
        with open(self.path, "w") as f:
            f.write("{not json")
        self.assertEqual(self.storage.load(), empty_data())
        self.assertTrue(os.path.exists(self.path + ".bak"))
        self.assertFalse(os.path.exists(self.path))

    def test_old_file_missing_sections_is_filled_in(self):
        self.storage.save({"version": 1, "goals": [{"id": 1}]})
        loaded = self.storage.load()
        self.assertEqual(loaded["goals"], [{"id": 1}])
        self.assertEqual(loaded["habits"], [])


class TestWholeApp(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "smartlife_data.json")
        self.storage = Storage(self.path)

    def tearDown(self):
        self.dir.cleanup()

    def test_first_run_gives_empty_app(self):
        app = load_app(self.storage)
        self.assertEqual(app.tasks.all_tasks(), [])
        self.assertEqual((app.goals, app.schedule, app.habits), ([], [], []))

    def test_save_on_close_then_load_on_startup(self):
        app = AppData()
        goal = Goal(id=1, title="Pass 462")
        research = app.tasks.add_task("research", goal_id=goal.id)
        draft = app.tasks.add_task("draft", due_date=date(2026, 12, 5))
        app.tasks.add_dependency(draft.id, research.id)
        app.goals.append(goal)
        app.schedule.append(ScheduleItem(id=1, title="Class", day=date(2026, 12, 1),
                                         start=time(10), end=time(11)))
        app.habits.append(Habit(id=1, name="Run"))
        save_app(self.storage, app)

        again = load_app(self.storage)
        self.assertEqual([t.title for t in again.tasks.suggested_order()],
                         ["research", "draft"])
        self.assertEqual(again.goals, app.goals)
        self.assertEqual(again.schedule, app.schedule)
        self.assertEqual(again.habits, app.habits)

    def test_valid_json_with_bad_contents_is_backed_up(self):
        self.storage.save({"version": 1, "goals": [{"no_title": True}]})
        app = load_app(self.storage)
        self.assertEqual(app.goals, [])
        self.assertTrue(os.path.exists(self.path + ".bak"))


if __name__ == "__main__":
    unittest.main()
