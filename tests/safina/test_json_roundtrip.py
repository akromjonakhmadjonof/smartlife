"""
Checks that my three modules save into and load from ONE JSON file shaped like the
Storage sketch in Sarah's data structure diagram:

    { "tasks": [...], "dependencies": {...}, "goals": [...], "schedule": {...}, "habits": [...] }

This test uses its own tiny save/load helpers. It does NOT test Sarah's real Storage class
(not available to me); see the checklist in the documentation.
"""

import json
import os
import tempfile
import unittest
from datetime import date
from unittest.mock import patch

from core.goals.goal_tree import GoalTree
from core.habits.habit_tracker import HabitTracker
from core.schedule.scheduler import Scheduler

TEAMMATES_DATA = {  # sections owned by Sarah; they must survive untouched
    "tasks": [{"id": "a1b2c3d4", "title": "Essay draft", "priority": 1, "due_date": "2026-12-01"}],
    "dependencies": {"a1b2c3d4": []},
}


def save_all(path, extra, goals, schedule, habits):
    data = dict(extra)
    data["goals"] = goals.to_dict()
    data["schedule"] = schedule.to_dict()
    data["habits"] = habits.to_dict()
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)


def load_all(path):
    with open(path, encoding="utf-8") as file:
        data = json.load(file)
    return (
        data,
        GoalTree.from_dict(data.get("goals", [])),
        Scheduler.from_dict(data.get("schedule", {})),
        HabitTracker.from_dict(data.get("habits", [])),
    )


class TestJsonRoundTrip(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "smartlife_data.json")

        self.goals = GoalTree()
        fall = self.goals.add_goal("Finish Fall Semester")
        cs = self.goals.add_goal("Pass CMPSC 462", fall.id)
        done = self.goals.add_goal("Complete SmartLife", cs.id)
        self.goals.add_goal("Study for the final", cs.id)
        self.goals.complete_goal(done.id)

        self.schedule = Scheduler()
        self.schedule.add_item("Lecture", "2026-12-01", "09:00", "10:15", task_id="a1b2c3d4")
        self.schedule.add_item("Gym", "2026-12-01", "10:00", "11:00")

        self.habits = HabitTracker()
        with patch("core.habits.habit_tracker.get_today", return_value=date(2026, 12, 1)):
            study = self.habits.add_habit("Study")
            for day in ("2026-11-30", "2026-12-01"):
                self.habits.check_in(study.id, day)
        self.study_id = study.id

    def test_everything_survives_a_save_and_load(self):
        save_all(self.path, TEAMMATES_DATA, self.goals, self.schedule, self.habits)
        data, goals, schedule, habits = load_all(self.path)
        self.assertEqual(goals.to_dict(), self.goals.to_dict())
        self.assertEqual(schedule.to_dict(), self.schedule.to_dict())
        self.assertEqual(habits.to_dict(), self.habits.to_dict())
        self.assertEqual(len(goals.traverse()), 4)
        self.assertEqual(len(schedule.find_conflicts("2026-12-01")), 1)
        self.assertEqual(habits.habits[self.study_id].completed_dates, {"2026-11-30", "2026-12-01"})

    def test_teammates_sections_are_preserved(self):
        save_all(self.path, TEAMMATES_DATA, self.goals, self.schedule, self.habits)
        data, goals, schedule, habits = load_all(self.path)
        self.assertEqual(data["tasks"], TEAMMATES_DATA["tasks"])
        self.assertEqual(data["dependencies"], TEAMMATES_DATA["dependencies"])
        save_all(self.path, {k: data[k] for k in TEAMMATES_DATA}, goals, schedule, habits)
        again, *_ = load_all(self.path)
        self.assertEqual(again["tasks"], TEAMMATES_DATA["tasks"])

    def test_loading_twice_does_not_duplicate_data(self):
        save_all(self.path, TEAMMATES_DATA, self.goals, self.schedule, self.habits)
        _, goals, schedule, habits = load_all(self.path)
        save_all(self.path, TEAMMATES_DATA, goals, schedule, habits)
        _, goals, schedule, habits = load_all(self.path)
        self.assertEqual(len(goals.traverse()), 4)
        self.assertEqual(len(schedule.day_schedule("2026-12-01")), 2)
        self.assertEqual(len(habits.habits), 1)

    def test_file_without_my_sections_loads_as_empty(self):
        with open(self.path, "w", encoding="utf-8") as file:
            json.dump(TEAMMATES_DATA, file)
        _, goals, schedule, habits = load_all(self.path)
        self.assertEqual(goals.traverse(), [])
        self.assertEqual(schedule.items, {})
        self.assertEqual(habits.habits, {})

    def test_ids_stay_the_same_after_loading(self):
        before = [g.id for g, _ in self.goals.traverse()]
        save_all(self.path, {}, self.goals, self.schedule, self.habits)
        _, goals, schedule, _ = load_all(self.path)
        self.assertEqual([g.id for g, _ in goals.traverse()], before)
        item = schedule.day_schedule("2026-12-01")[0]
        self.assertEqual(item.task_id, "a1b2c3d4")

    def test_saved_file_is_plain_json(self):
        save_all(self.path, {}, self.goals, self.schedule, self.habits)
        with open(self.path, encoding="utf-8") as file:
            text = file.read()
        self.assertIn('"completed_dates": [', text)  # sets were saved as lists
        self.assertNotIn("set(", text)


if __name__ == "__main__":
    unittest.main()
