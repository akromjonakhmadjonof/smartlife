import json
import unittest
from datetime import date, datetime

from core.schedule.schedule_item import ScheduleItem
from core.schedule.scheduler import Scheduler

DAY = "2026-12-01"


def names(items):
    return [item.activity for item in items]


class TestScheduler(unittest.TestCase):
    def setUp(self):
        self.s = Scheduler()

    # ---------- adding and ordering ----------
    def test_items_sorted_by_start_time(self):
        self.s.add_item("Study session", DAY, "13:00", "14:00")
        self.s.add_item("Lecture", DAY, "09:00", "10:15")
        self.s.add_item("Group meeting", DAY, "18:00", "19:30")
        self.s.add_item("Breakfast", DAY, "07:30", "08:00")
        self.assertEqual(
            names(self.s.day_schedule(DAY)),
            ["Breakfast", "Lecture", "Study session", "Group meeting"],
        )

    def test_same_start_keeps_adding_order(self):
        self.s.add_item("First", DAY, "09:00", "10:00")
        self.s.add_item("Second", DAY, "09:00", "11:00")
        self.assertEqual(names(self.s.day_schedule(DAY)), ["First", "Second"])

    def test_add_item_returns_item_with_fields(self):
        item = self.s.add_item("  Gym ", DAY, "9:05", "9:30", task_id="t1")
        self.assertEqual(
            (item.activity, item.day, item.start, item.end, item.task_id),
            ("Gym", DAY, "09:05", "09:30", "t1"),
        )
        self.assertTrue(item.id)

    def test_add_item_without_task_id(self):
        self.assertIsNone(self.s.add_item("Gym", DAY, "10:00", "11:00").task_id)

    def test_accepts_date_objects_for_day(self):
        self.s.add_item("A", date(2026, 12, 1), "09:00", "10:00")
        self.s.add_item("B", datetime(2026, 12, 1, 5, 0), "11:00", "12:00")
        self.assertEqual(len(self.s.day_schedule(date(2026, 12, 1))), 2)
        self.assertEqual(len(self.s.day_schedule(DAY)), 2)

    def test_days_are_separate(self):
        self.s.add_item("A", "2026-12-01", "09:00", "10:00")
        self.s.add_item("B", "2026-12-02", "09:00", "10:00")
        self.assertEqual(names(self.s.day_schedule("2026-12-01")), ["A"])
        self.assertEqual(self.s.find_conflicts("2026-12-01"), [])

    def test_empty_day(self):
        self.assertEqual(self.s.day_schedule(DAY), [])
        self.assertEqual(self.s.find_conflicts(DAY), [])

    # ---------- conflicts ----------
    def test_simple_overlap(self):
        self.s.add_item("CMPSC 462 lecture", DAY, "09:00", "10:15")
        self.s.add_item("Gym", DAY, "10:00", "11:00")
        self.s.add_item("Study session", DAY, "13:00", "14:00")
        pairs = [(a.activity, b.activity) for a, b in self.s.find_conflicts(DAY)]
        self.assertEqual(pairs, [("CMPSC 462 lecture", "Gym")])

    def test_long_activity_conflicts_with_non_adjacent_activities(self):
        self.s.add_item("Study", DAY, "09:00", "12:00")
        self.s.add_item("Meeting", DAY, "09:30", "10:00")
        self.s.add_item("Assignment", DAY, "11:00", "11:30")
        pairs = [(a.activity, b.activity) for a, b in self.s.find_conflicts(DAY)]
        # Study overlaps both; Meeting and Assignment do not overlap each other.
        self.assertEqual(sorted(pairs), [("Study", "Assignment"), ("Study", "Meeting")])

    def test_touching_activities_do_not_conflict(self):
        self.s.add_item("A", DAY, "09:00", "10:00")
        self.s.add_item("B", DAY, "10:00", "11:00")
        self.assertEqual(self.s.find_conflicts(DAY), [])

    def test_identical_times_conflict(self):
        self.s.add_item("A", DAY, "09:00", "10:00")
        self.s.add_item("B", DAY, "09:00", "10:00")
        self.assertEqual(len(self.s.find_conflicts(DAY)), 1)

    def test_three_way_overlap_reports_three_pairs(self):
        self.s.add_item("A", DAY, "09:00", "11:00")
        self.s.add_item("B", DAY, "09:30", "11:00")
        self.s.add_item("C", DAY, "10:00", "10:30")
        self.assertEqual(len(self.s.find_conflicts(DAY)), 3)

    def test_overlapping_activity_is_saved_not_rejected(self):
        self.s.add_item("A", DAY, "09:00", "10:00")
        self.s.add_item("B", DAY, "09:30", "10:30")
        self.assertEqual(len(self.s.day_schedule(DAY)), 2)

    # ---------- validation ----------
    def test_invalid_input_is_rejected_and_nothing_added(self):
        bad_calls = [
            ("", DAY, "09:00", "10:00"),
            ("   ", DAY, "09:00", "10:00"),
            (None, DAY, "09:00", "10:00"),
            ("X", "2026-13-45", "09:00", "10:00"),
            ("X", "12/01/2026", "09:00", "10:00"),
            ("X", "20261201", "09:00", "10:00"),
            ("X", "", "09:00", "10:00"),
            ("X", None, "09:00", "10:00"),
            ("X", DAY, "9am", "10:00"),
            ("X", DAY, "24:00", "25:00"),
            ("X", DAY, "12:60", "13:00"),
            ("X", DAY, None, "10:00"),
            ("X", DAY, 900, "10:00"),
            ("X", DAY, "09:00", "later"),
            ("X", DAY, "10:00", "09:00"),  # end before start
            ("X", DAY, "10:00", "10:00"),  # same start and end
        ]
        for args in bad_calls:
            with self.assertRaises(ValueError, msg=str(args)):
                self.s.add_item(*args)
        self.assertEqual(self.s.items, {})

    def test_feb_29_only_valid_in_leap_year(self):
        self.s.add_item("Leap day", "2028-02-29", "09:00", "10:00")
        with self.assertRaises(ValueError):
            self.s.add_item("Not a leap year", "2027-02-29", "09:00", "10:00")

    # ---------- removing ----------
    def test_remove(self):
        item = self.s.add_item("Gym", DAY, "10:00", "11:00")
        self.s.remove_item(item.id)
        self.assertEqual(self.s.day_schedule(DAY), [])
        self.assertNotIn(DAY, self.s.items)

    def test_remove_missing(self):
        with self.assertRaises(ValueError):
            self.s.remove_item("missing")

    # ---------- editing ----------
    def test_edit_time_keeps_order(self):
        early = self.s.add_item("Early", DAY, "08:00", "09:00")
        self.s.add_item("Late", DAY, "15:00", "16:00")
        self.s.edit_item(early.id, start="17:00", end="18:00")
        self.assertEqual(names(self.s.day_schedule(DAY)), ["Late", "Early"])

    def test_edit_keeps_id_and_task_id(self):
        item = self.s.add_item("Study", DAY, "09:00", "10:00", task_id="t9")
        edited = self.s.edit_item(item.id, activity="Study hard")
        self.assertIs(edited, item)
        self.assertEqual((edited.activity, edited.task_id), ("Study hard", "t9"))

    def test_edit_can_move_to_another_day(self):
        item = self.s.add_item("Gym", "2026-12-01", "10:00", "11:00")
        self.s.edit_item(item.id, day="2026-12-05")
        self.assertEqual(self.s.day_schedule("2026-12-01"), [])
        self.assertEqual(names(self.s.day_schedule("2026-12-05")), ["Gym"])
        self.assertNotIn("2026-12-01", self.s.items)

    def test_edit_creates_and_removes_conflict(self):
        self.s.add_item("A", DAY, "09:00", "10:00")
        b = self.s.add_item("B", DAY, "09:30", "10:30")
        self.assertEqual(len(self.s.find_conflicts(DAY)), 1)
        self.s.edit_item(b.id, start="10:00", end="11:00")
        self.assertEqual(self.s.find_conflicts(DAY), [])

    def test_bad_edit_changes_nothing(self):
        item = self.s.add_item("Gym", DAY, "10:00", "11:00")
        for kwargs in (
            {"activity": " "},
            {"day": "bad"},
            {"start": "xx"},
            {"end": "09:00"},
            {"start": "11:00"},
        ):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                self.s.edit_item(item.id, **kwargs)
        self.assertEqual(
            (item.activity, item.day, item.start, item.end), ("Gym", DAY, "10:00", "11:00")
        )
        self.assertEqual(names(self.s.day_schedule(DAY)), ["Gym"])

    def test_edit_missing(self):
        with self.assertRaises(ValueError):
            self.s.edit_item("missing", activity="X")

    # ---------- Planner integration (task_id) ----------
    def test_add_existing_item_from_planner(self):
        # Sarah's Planner builds ScheduleItem objects itself (with task_id) and returns them.
        planned = ScheduleItem("Write report", DAY, "9:00", "10:30", task_id="task42")
        returned = self.s.add_existing_item(planned)
        self.assertIs(returned, planned)
        self.assertEqual(planned.start, "09:00")  # cleaned in place
        self.assertEqual(self.s.day_schedule(DAY)[0].task_id, "task42")

    def test_planner_items_are_inserted_in_order(self):
        self.s.add_item("Lecture", DAY, "09:00", "10:00")
        for start, end, name in (("14:00", "15:00", "Task B"), ("10:30", "11:30", "Task A")):
            self.s.add_existing_item(ScheduleItem(name, DAY, start, end, task_id=name))
        self.assertEqual(names(self.s.day_schedule(DAY)), ["Lecture", "Task A", "Task B"])

    def test_duplicate_id_rejected(self):
        item = self.s.add_item("Gym", DAY, "10:00", "11:00")
        clone = ScheduleItem("Other", DAY, "12:00", "13:00", item_id=item.id)
        with self.assertRaises(ValueError):
            self.s.add_existing_item(clone)
        self.assertEqual(len(self.s.day_schedule(DAY)), 1)

    def test_add_existing_item_validates(self):
        with self.assertRaises(ValueError):
            self.s.add_existing_item("not an item")
        with self.assertRaises(ValueError):
            self.s.add_existing_item(ScheduleItem("X", DAY, "10:00", "09:00"))
        with self.assertRaises(ValueError):
            self.s.add_existing_item(ScheduleItem("X", DAY, "09:00", "10:00", task_id=5))

    # ---------- saving and loading ----------
    def make_busy_day(self):
        self.s.add_item("Lecture", DAY, "09:00", "10:15", task_id="t1")
        self.s.add_item("Gym", DAY, "10:00", "11:00")
        self.s.add_item("Group meeting", "2026-12-03", "18:00", "19:30")

    def test_json_round_trip(self):
        self.make_busy_day()
        loaded = Scheduler.from_dict(json.loads(json.dumps(self.s.to_dict())))
        self.assertEqual(loaded.to_dict(), self.s.to_dict())
        self.assertEqual(names(loaded.day_schedule(DAY)), ["Lecture", "Gym"])
        self.assertEqual(loaded.day_schedule(DAY)[0].task_id, "t1")
        self.assertEqual(len(loaded.find_conflicts(DAY)), 1)

    def test_from_dict_sorts_unsorted_data(self):
        data = {
            DAY: [
                {
                    "id": "b",
                    "activity": "Late",
                    "day": DAY,
                    "start": "15:00",
                    "end": "16:00",
                    "task_id": None,
                },
                {
                    "id": "a",
                    "activity": "Early",
                    "day": DAY,
                    "start": "08:00",
                    "end": "09:00",
                    "task_id": None,
                },
            ]
        }
        self.assertEqual(names(Scheduler.from_dict(data).day_schedule(DAY)), ["Early", "Late"])

    def test_from_dict_none_and_empty(self):
        self.assertEqual(Scheduler.from_dict(None).items, {})
        self.assertEqual(Scheduler.from_dict({}).items, {})

    def test_from_dict_rejects_damaged_data(self):
        good = {
            "id": "a",
            "activity": "X",
            "day": DAY,
            "start": "09:00",
            "end": "10:00",
            "task_id": None,
        }
        dup = dict(good, activity="Y", start="11:00", end="12:00")
        damaged = [
            "text",
            [1],
            {DAY: "no"},
            {DAY: [5]},
            {DAY: [{"activity": "X", "day": DAY, "start": "09:00"}]},  # missing 'end'
            {DAY: [dict(good, start="25:00")]},  # bad time
            {DAY: [dict(good, end="08:00")]},  # end before start
            {DAY: [dict(good, day="bad")]},  # bad date
            {"2026-12-02": [good]},  # wrong day key
            {DAY: [good, dup]},  # duplicate id
        ]
        for bad in damaged:
            with self.assertRaises(ValueError, msg=str(bad)):
                Scheduler.from_dict(bad)


if __name__ == "__main__":
    unittest.main()
