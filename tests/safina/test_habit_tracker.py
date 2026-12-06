import json
import unittest
from datetime import date
from unittest.mock import patch

from core.habits.habit_tracker import HabitTracker


def fixed_today(year, month, day):
    """Pretend that today is a fixed date, so these tests give the same result on any day."""
    return patch("core.habits.habit_tracker.get_today", return_value=date(year, month, day))


class TestHabitTracker(unittest.TestCase):
    def setUp(self):
        self.t = HabitTracker()
        self.h = self.t.add_habit("Study")

    def check_in_all(self, *days):
        for day in days:
            self.t.check_in(self.h.id, day)

    # ---------- creating, renaming, deleting ----------
    def test_add_habit(self):
        habit = self.t.add_habit("  Read for 20 minutes ")
        self.assertEqual(habit.name, "Read for 20 minutes")
        self.assertIs(self.t.habits[habit.id], habit)

    def test_add_validation(self):
        for bad in ["", "   ", None, 5]:
            with self.assertRaises(ValueError):
                self.t.add_habit(bad)
        with self.assertRaises(ValueError):
            self.t.add_habit("STUDY")  # duplicate name, ignoring case
        self.assertEqual(len(self.t.habits), 1)

    def test_rename(self):
        self.t.rename_habit(self.h.id, "Study for CMPSC 462")
        self.assertEqual(self.h.name, "Study for CMPSC 462")
        self.t.rename_habit(self.h.id, "study for cmpsc 462")  # same name, new capitals: allowed

    def test_rename_invalid(self):
        other = self.t.add_habit("Exercise")
        with self.assertRaises(ValueError):
            self.t.rename_habit(self.h.id, "exercise")
        with self.assertRaises(ValueError):
            self.t.rename_habit(self.h.id, " ")
        with self.assertRaises(ValueError):
            self.t.rename_habit("missing", "X")
        self.assertEqual((self.h.name, other.name), ("Study", "Exercise"))

    def test_remove(self):
        self.t.remove_habit(self.h.id)
        self.assertEqual(self.t.habits, {})
        with self.assertRaises(ValueError):
            self.t.remove_habit(self.h.id)

    # ---------- check in, undo, history ----------
    def test_check_in_defaults_to_today(self):
        with fixed_today(2026, 12, 1):
            self.assertTrue(self.t.check_in(self.h.id))
        self.assertEqual(self.t.get_history(self.h.id), ["2026-12-01"])

    def test_check_in_accepts_text_and_date_objects(self):
        with fixed_today(2026, 12, 1):
            self.assertTrue(self.t.check_in(self.h.id, "2026-11-30"))
            self.assertTrue(self.t.check_in(self.h.id, date(2026, 11, 29)))
        self.assertEqual(self.t.get_history(self.h.id), ["2026-11-29", "2026-11-30"])

    def test_same_day_twice_is_not_counted_twice(self):
        with fixed_today(2026, 12, 1):
            self.assertTrue(self.t.check_in(self.h.id, "2026-12-01"))
            self.assertFalse(self.t.check_in(self.h.id, "2026-12-01"))
            self.assertFalse(self.t.check_in(self.h.id))
            self.assertEqual(len(self.h.completed_dates), 1)
            self.assertEqual(self.t.current_streak(self.h.id), 1)
            self.assertEqual(self.t.longest_streak(self.h.id), 1)

    def test_bad_check_in(self):
        with fixed_today(2026, 12, 1):
            with self.assertRaises(ValueError):
                self.t.check_in("missing")
            with self.assertRaises(ValueError):
                self.t.check_in(self.h.id, "not-a-date")
            with self.assertRaises(ValueError):
                self.t.check_in(self.h.id, "2026-12-02")  # tomorrow
            with self.assertRaises(ValueError):
                self.t.check_in(self.h.id, "2027-02-29")  # no such date
        self.assertEqual(self.h.completed_dates, set())

    def test_undo_check_in(self):
        with fixed_today(2026, 12, 1):
            self.check_in_all("2026-11-30", "2026-12-01")
            self.assertTrue(self.t.undo_check_in(self.h.id))  # today
            self.assertFalse(self.t.undo_check_in(self.h.id))  # already removed
            self.assertTrue(self.t.undo_check_in(self.h.id, "2026-11-30"))
            self.assertEqual(self.t.get_history(self.h.id), [])
            with self.assertRaises(ValueError):
                self.t.undo_check_in("missing")

    def test_history_is_sorted(self):
        with fixed_today(2026, 12, 1):
            self.check_in_all("2026-11-20", "2026-01-05", "2026-12-01")
        self.assertEqual(self.t.get_history(self.h.id), ["2026-01-05", "2026-11-20", "2026-12-01"])

    # ---------- current streak ----------
    def test_empty_history(self):
        with fixed_today(2026, 12, 1):
            self.assertEqual(self.t.current_streak(self.h.id), 0)
            self.assertEqual(self.t.longest_streak(self.h.id), 0)
            self.assertEqual(self.t.progress(self.h.id), 0.0)

    def test_consecutive_days_through_today(self):
        with fixed_today(2026, 12, 1):
            self.check_in_all("2026-11-28", "2026-11-29", "2026-11-30", "2026-12-01")
            self.assertEqual(self.t.current_streak(self.h.id), 4)

    def test_yesterday_done_today_not_yet_keeps_streak_alive(self):
        with fixed_today(2026, 12, 1):
            self.check_in_all("2026-11-28", "2026-11-29", "2026-11-30")
            self.assertEqual(self.t.current_streak(self.h.id), 3)

    def test_missed_yesterday_and_today_resets_streak(self):
        with fixed_today(2026, 12, 1):
            self.check_in_all("2026-11-26", "2026-11-27", "2026-11-28")
            self.assertEqual(self.t.current_streak(self.h.id), 0)
            self.assertEqual(self.t.longest_streak(self.h.id), 3)

    def test_gap_in_the_middle(self):
        with fixed_today(2026, 12, 1):
            self.check_in_all(
                "2026-12-01",
                "2026-11-30",  # current run of 2
                "2026-11-27",
                "2026-11-26",
                "2026-11-25",
                "2026-11-24",
            )  # older run of 4
            self.assertEqual(self.t.current_streak(self.h.id), 2)
            self.assertEqual(self.t.longest_streak(self.h.id), 4)

    def test_streak_across_months(self):
        with fixed_today(2026, 12, 2):
            self.check_in_all("2026-11-29", "2026-11-30", "2026-12-01", "2026-12-02")
            self.assertEqual(self.t.current_streak(self.h.id), 4)

    def test_streak_across_years(self):
        with fixed_today(2027, 1, 2):
            self.check_in_all("2026-12-30", "2026-12-31", "2027-01-01", "2027-01-02")
            self.assertEqual(self.t.current_streak(self.h.id), 4)
            self.assertEqual(self.t.longest_streak(self.h.id), 4)

    def test_streak_across_leap_day(self):
        with fixed_today(2028, 3, 1):
            self.check_in_all("2028-02-28", "2028-02-29", "2028-03-01")
            self.assertEqual(self.t.current_streak(self.h.id), 3)  # Feb 29 exists in 2028

    def test_streak_across_february_in_non_leap_year(self):
        with fixed_today(2027, 3, 1):
            self.check_in_all("2027-02-27", "2027-02-28", "2027-03-01")
            self.assertEqual(self.t.current_streak(self.h.id), 3)  # Feb 28 is followed by Mar 1

    def test_century_year_is_not_a_leap_year(self):
        with fixed_today(2100, 3, 1):
            self.check_in_all("2100-02-28", "2100-03-01")
            self.assertEqual(self.t.current_streak(self.h.id), 2)

    def test_streaks_are_per_habit(self):
        other = self.t.add_habit("Exercise")
        with fixed_today(2026, 12, 1):
            self.t.check_in(other.id, "2026-12-01")
            self.assertEqual(self.t.current_streak(other.id), 1)
            self.assertEqual(self.t.current_streak(self.h.id), 0)

    def test_unhashable_or_non_string_id_is_a_clean_error(self):
        for bad in (None, 5, ["x"], {"a": 1}):
            with self.assertRaises(ValueError):
                self.t.current_streak(bad)

    def test_streak_of_missing_habit(self):
        with self.assertRaises(ValueError):
            self.t.current_streak("missing")
        with self.assertRaises(ValueError):
            self.t.longest_streak("missing")

    # ---------- progress ----------
    def test_progress(self):
        with fixed_today(2026, 12, 1):
            self.check_in_all("2026-12-01", "2026-11-30", "2026-11-28", "2026-11-26", "2026-11-25")
            self.assertAlmostEqual(self.t.progress(self.h.id, 7), 500.0 / 7)
            self.assertEqual(self.t.progress(self.h.id, 1), 100.0)
            self.assertEqual(self.t.progress(self.h.id, 2), 100.0)
            self.assertEqual(self.t.progress(self.h.id, 4), 75.0)

    def test_progress_invalid_days(self):
        for bad in (0, -3, 2.5, "7", True, None):
            with self.assertRaises(ValueError, msg=str(bad)):
                self.t.progress(self.h.id, bad)

    # ---------- saving and loading ----------
    def test_json_round_trip_restores_sets(self):
        with fixed_today(2026, 12, 1):
            self.check_in_all("2026-12-01", "2026-11-30", "2026-11-20")
            self.t.add_habit("Drink water")
            text = json.dumps(self.t.to_dict())  # sets must be JSON friendly
            loaded = HabitTracker.from_dict(json.loads(text))
            self.assertEqual(len(loaded.habits), 2)
            restored = loaded.habits[self.h.id]
            self.assertIsInstance(restored.completed_dates, set)
            self.assertEqual(restored.completed_dates, self.h.completed_dates)
            self.assertEqual(loaded.current_streak(self.h.id), 2)
            self.assertEqual(loaded.longest_streak(self.h.id), 2)

    def test_saved_dates_are_sorted_lists(self):
        with fixed_today(2026, 12, 1):
            self.check_in_all("2026-12-01", "2026-11-20")
        self.assertEqual(self.t.to_dict()[0]["completed_dates"], ["2026-11-20", "2026-12-01"])

    def test_loaded_duplicates_collapse(self):
        data = [{"id": "a", "name": "Read", "completed_dates": ["2026-11-01", "2026-11-01"]}]
        self.assertEqual(len(HabitTracker.from_dict(data).habits["a"].completed_dates), 1)

    def test_from_dict_none_and_empty(self):
        self.assertEqual(HabitTracker.from_dict(None).habits, {})
        self.assertEqual(HabitTracker.from_dict([]).habits, {})

    def test_from_dict_rejects_damaged_data(self):
        damaged = [
            "text",
            {"a": 1},
            [5],
            [{"id": "a"}],
            [{"id": "a", "name": "", "completed_dates": []}],
            [{"id": "a", "name": "X", "completed_dates": "2026-12-01"}],
            [{"id": "a", "name": "X", "completed_dates": ["not-a-date"]}],
            [{"id": "a", "name": "X", "completed_dates": [20261201]}],
            [
                {"id": "a", "name": "X", "completed_dates": []},
                {"id": "a", "name": "Y", "completed_dates": []},
            ],
            [
                {"id": "a", "name": "X", "completed_dates": []},
                {"id": "b", "name": "x", "completed_dates": []},
            ],
        ]
        for bad in damaged:
            with self.assertRaises(ValueError, msg=str(bad)):
                HabitTracker.from_dict(bad)


if __name__ == "__main__":
    unittest.main()
