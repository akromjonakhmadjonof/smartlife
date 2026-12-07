from datetime import date, time
from types import SimpleNamespace
import unittest

from core.schedule.scheduler import Scheduler
from core.tasks.task_manager import TaskManager
from ui.planner import plan_day


class PlannerReadinessTests(unittest.TestCase):
    def setUp(self):
        self.day = date(2026, 12, 7)
        self.app = SimpleNamespace(tasks=TaskManager(), scheduler=Scheduler())

    def add_existing_task(self, start, end):
        task = self.app.tasks.add_task("Existing task")
        self.app.scheduler.add_item(task.title, self.day, start, end, task_id=str(task.id))

    def test_break_before_existing_task_prevents_tight_fit(self):
        self.add_existing_task("10:00", "11:00")
        task = self.app.tasks.add_task("New task", estimated_minutes=60)
        before = self.app.scheduler.to_dict()

        planned, missing = plan_day(self.app, self.day, time(9), time(12), 10)

        self.assertEqual(planned, [])
        self.assertEqual(missing, [task])
        self.assertEqual(self.app.scheduler.to_dict(), before)

    def test_exact_fit_before_existing_task_keeps_break(self):
        self.add_existing_task("10:00", "11:00")
        task = self.app.tasks.add_task("New task", estimated_minutes=50)

        planned, missing = plan_day(self.app, self.day, time(9), time(12), 10)

        self.assertEqual(missing, [])
        self.assertEqual(len(planned), 1)
        self.assertEqual(planned[0].task_id, task.id)
        self.assertEqual((planned[0].start, planned[0].end), (time(9), time(9, 50)))

    def test_task_moves_after_existing_task_with_exact_fit(self):
        self.add_existing_task("10:00", "11:00")
        self.app.tasks.add_task("New task", estimated_minutes=60)

        planned, missing = plan_day(self.app, self.day, time(9), time(12, 10), 10)

        self.assertEqual(missing, [])
        self.assertEqual(len(planned), 1)
        self.assertEqual((planned[0].start, planned[0].end), (time(11, 10), time(12, 10)))

    def test_zero_break_allows_adjacent_tasks(self):
        self.add_existing_task("10:00", "11:00")
        self.app.tasks.add_task("New task", estimated_minutes=60)

        planned, missing = plan_day(self.app, self.day, time(9), time(12), 0)

        self.assertEqual(missing, [])
        self.assertEqual(len(planned), 1)
        self.assertEqual((planned[0].start, planned[0].end), (time(9), time(10)))

    def test_break_near_midnight_does_not_change_existing_task(self):
        self.add_existing_task("00:05", "00:20")
        self.app.tasks.add_task("New task", estimated_minutes=30)
        before = self.app.scheduler.to_dict()

        planned, missing = plan_day(self.app, self.day, time(0), time(1), 10)

        self.assertEqual(missing, [])
        self.assertEqual(len(planned), 1)
        self.assertEqual((planned[0].start, planned[0].end), (time(0, 30), time(1)))
        self.assertEqual(self.app.scheduler.to_dict(), before)


if __name__ == "__main__":
    unittest.main()
