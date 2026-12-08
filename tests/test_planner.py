"""Tests for planner.py."""

import unittest
from datetime import date, time

from models import ScheduleItem
from planner import accept_plan, auto_schedule, free_gaps
from task_manager import TaskManager

DAY = date(2026, 12, 1)


def block(start, end):
    return ScheduleItem(id=None, title="busy", day=DAY, start=start, end=end)


class TestFreeGaps(unittest.TestCase):
    def test_no_busy_blocks_gives_whole_day(self):
        self.assertEqual(free_gaps([], time(9), time(17)),
                         [(time(9), time(17))])

    def test_overlapping_and_unsorted_blocks(self):
        busy = [block(time(13), time(14)), block(time(10), time(11)),
                block(time(10, 30), time(12))]
        self.assertEqual(free_gaps(busy, time(9), time(17)),
                         [(time(9), time(10)), (time(12), time(13)),
                          (time(14), time(17))])

    def test_busy_all_day(self):
        self.assertEqual(free_gaps([block(time(8), time(18))],
                                   time(9), time(17)), [])


class TestAutoSchedule(unittest.TestCase):
    def test_fills_gaps_in_priority_order_with_breaks(self):
        tm = TaskManager()
        tm.add_task("low", priority=5, estimated_minutes=30)
        tm.add_task("high", priority=1, estimated_minutes=60)
        planned, unscheduled = auto_schedule(
            tm, DAY, busy=[block(time(10), time(12))],
            day_start=time(9), day_end=time(13), break_minutes=10)
        self.assertEqual([(p.title, p.start, p.end) for p in planned],
                         [("high", time(9), time(10)),
                          ("low", time(12), time(12, 30))])
        self.assertEqual(unscheduled, [])
        self.assertTrue(all(p.id is None and p.task_id for p in planned))

    def test_task_too_long_is_unscheduled(self):
        tm = TaskManager()
        tm.add_task("huge", estimated_minutes=600)
        planned, unscheduled = auto_schedule(tm, DAY)
        self.assertEqual(planned, [])
        self.assertEqual([t.title for t in unscheduled], ["huge"])

    def test_dependent_task_starts_after_prerequisite(self):
        tm = TaskManager()
        research = tm.add_task("research", priority=3, estimated_minutes=60)
        draft = tm.add_task("draft", priority=1, estimated_minutes=30)
        tm.add_dependency(draft.id, research.id)
        planned, _ = auto_schedule(tm, DAY, break_minutes=0)
        times = {p.title: (p.start, p.end) for p in planned}
        self.assertGreaterEqual(times["draft"][0], times["research"][1])

    def test_blocked_by_unplanned_prerequisite(self):
        tm = TaskManager()
        big = tm.add_task("big", estimated_minutes=600)
        small = tm.add_task("small", estimated_minutes=15)
        tm.add_dependency(small.id, big.id)
        planned, unscheduled = auto_schedule(tm, DAY)
        self.assertEqual(planned, [])
        self.assertEqual({t.title for t in unscheduled}, {"big", "small"})

    def test_done_tasks_are_ignored(self):
        tm = TaskManager()
        t = tm.add_task("finished")
        tm.complete_task(t.id)
        self.assertEqual(auto_schedule(tm, DAY), ([], []))


class TestAcceptPlan(unittest.TestCase):
    def test_every_block_is_added_in_order(self):
        tm = TaskManager()
        tm.add_task("a", priority=1)
        tm.add_task("b", priority=2)
        planned, _ = auto_schedule(tm, DAY)
        schedule = []                     # stands in for the Scheduler
        accept_plan(planned, schedule.append)
        self.assertEqual([s.title for s in schedule], ["a", "b"])


if __name__ == "__main__":
    unittest.main()
