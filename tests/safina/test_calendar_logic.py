import calendar as std_calendar
import json
import unittest
from datetime import date

from core.schedule.calendar_logic import (
    CalendarEvent,
    CalendarModel,
    KIND_ACTIVITY,
    KIND_TASK,
    KIND_TASK_DONE,
    MAX_VISIBLE_EVENTS,
    conflict_lines,
    day_has_conflict,
    day_heading,
    events_for_day,
    month_title,
    month_weeks,
    shift_month,
    shorten,
    split_visible,
)
from core.schedule.scheduler import Scheduler


class FakeTask:
    """Looks like Sarah's Task (only the fields the calendar reads)."""

    def __init__(self, task_id, title, due_date, completed=False, priority=2, description=""):
        self.id = task_id
        self.title = title
        self.due_date = due_date
        self.completed = completed
        self.priority = priority
        self.category = "School"
        self.description = description
        self.estimated_minutes = 90


class FakeTaskManager:
    """Looks like Sarah's TaskManager: tasks_due_on(day) with day as 'YYYY-MM-DD' text."""

    def __init__(self, tasks):
        self.tasks = tasks
        self.asked_with = []

    def tasks_due_on(self, day):
        self.asked_with.append(day)
        return [t for t in self.tasks if t.due_date == day]


class TestMonthGrid(unittest.TestCase):
    def test_always_six_weeks_of_seven_days(self):
        for year, month in [
            (2026, 12),
            (2026, 2),
            (2027, 2),
            (2026, 11),
            (2024, 2),
            (1900, 1),
            (2100, 12),
        ]:
            weeks = month_weeks(year, month)
            self.assertEqual(len(weeks), 6)
            self.assertTrue(all(len(week) == 7 for week in weeks))

    def test_sunday_first_and_month_position(self):
        weeks = month_weeks(2026, 12)  # Dec 1, 2026 is a Tuesday
        self.assertEqual(weeks[0][0], date(2026, 11, 29))  # the Sunday before
        self.assertEqual(weeks[0][2], date(2026, 12, 1))
        for week in weeks:
            self.assertEqual(week[0].weekday(), 6)  # every row starts on a Sunday

    def test_month_that_starts_on_sunday(self):
        self.assertEqual(month_weeks(2026, 2)[0][0], date(2026, 2, 1))  # Feb 1, 2026 is a Sunday

    def test_month_that_starts_on_saturday(self):
        weeks = month_weeks(2025, 11)  # Nov 1, 2025 is a Saturday
        self.assertEqual(weeks[0][6], date(2025, 11, 1))

    def test_every_day_of_the_month_is_in_the_grid(self):
        for year, month in [(2026, 12), (2024, 2), (2026, 2), (2026, 7)]:
            shown = {day for week in month_weeks(year, month) for day in week}
            for number in range(1, std_calendar.monthrange(year, month)[1] + 1):
                self.assertIn(date(year, month, number), shown)

    def test_days_are_consecutive(self):
        days = [day for week in month_weeks(2028, 2) for day in week]
        for before, after in zip(days, days[1:]):
            self.assertEqual((after - before).days, 1)

    def test_february_and_leap_years(self):
        self.assertIn(date(2024, 2, 29), [d for w in month_weeks(2024, 2) for d in w])
        self.assertEqual(sum(1 for w in month_weeks(2026, 2) for d in w if d.month == 2), 28)

    def test_month_title_and_heading(self):
        self.assertEqual(month_title(2026, 12), "December 2026")
        self.assertEqual(day_heading(date(2026, 12, 1)), "Tuesday, December 1, 2026")


class TestNavigation(unittest.TestCase):
    def test_shift_month_across_year_boundaries(self):
        self.assertEqual(shift_month(2026, 12, 1), (2027, 1))
        self.assertEqual(shift_month(2026, 1, -1), (2025, 12))
        self.assertEqual(shift_month(2026, 6, 0), (2026, 6))
        self.assertEqual(shift_month(2026, 3, 12), (2027, 3))
        self.assertEqual(shift_month(2026, 3, -12), (2025, 3))
        self.assertEqual(shift_month(2026, 11, 3), (2027, 2))

    def test_shift_month_stops_at_supported_years(self):
        self.assertEqual(shift_month(1900, 1, -1), (1900, 1))
        self.assertEqual(shift_month(2100, 12, 1), (2100, 12))
        self.assertEqual(shift_month(1900, 6, -12), (1900, 6))

    def test_model_starts_on_today(self):
        model = CalendarModel(date(2026, 12, 4))
        self.assertEqual((model.year, model.month, model.selected), (2026, 12, date(2026, 12, 4)))
        self.assertEqual(model.title(), "December 2026")

    def test_model_month_and_year_buttons(self):
        model = CalendarModel(date(2026, 12, 4))
        model.next_month()
        self.assertEqual((model.year, model.month), (2027, 1))
        model.previous_month()
        model.previous_month()
        self.assertEqual((model.year, model.month), (2026, 11))
        model.next_year()
        self.assertEqual((model.year, model.month), (2027, 11))
        model.previous_year()
        model.previous_year()
        self.assertEqual((model.year, model.month), (2025, 11))
        self.assertEqual(
            model.selected, date(2026, 12, 4)
        )  # navigating does not change the selection

    def test_model_go_today(self):
        model = CalendarModel(date(2026, 12, 4))
        model.next_year()
        model.select_day(date(2027, 5, 5))
        model.go_today(date(2026, 12, 5))  # the real date moved on one day
        self.assertEqual((model.year, model.month, model.selected), (2026, 12, date(2026, 12, 5)))

    def test_selecting_a_grey_day_switches_month(self):
        model = CalendarModel(date(2026, 12, 4))
        model.select_day(date(2026, 11, 29))  # visible in the December grid
        self.assertEqual((model.year, model.month), (2026, 11))
        self.assertEqual(model.selected, date(2026, 11, 29))

    def test_select_day_outside_supported_years(self):
        model = CalendarModel(date(2026, 12, 4))
        with self.assertRaises(ValueError):
            model.select_day(date(1850, 1, 1))
        self.assertEqual(model.selected, date(2026, 12, 4))


class TestEvents(unittest.TestCase):
    def setUp(self):
        self.s = Scheduler()
        self.day = date(2026, 12, 1)
        self.s.add_item("Study session", "2026-12-01", "13:00", "14:00")
        self.s.add_item("Lecture", "2026-12-01", "09:00", "10:15")
        self.tasks = FakeTaskManager(
            [
                FakeTask("t1", "Lab report", "2026-12-01", description="Chapter 5"),
                FakeTask("t2", "Essay draft", "2026-12-10"),
                FakeTask("t3", "Quiz", "2026-12-01", completed=True),
            ]
        )

    def test_activities_in_time_order_with_times(self):
        events = events_for_day(self.day, self.s)
        self.assertEqual(
            [e.list_text() for e in events], ["09:00-10:15  Lecture", "13:00-14:00  Study session"]
        )
        self.assertEqual([e.short_text() for e in events], ["09:00 Lecture", "13:00 Study session"])

    def test_tasks_come_first_and_completed_tasks_are_marked(self):
        events = events_for_day(self.day, self.s, self.tasks)
        self.assertEqual(
            [e.kind for e in events], [KIND_TASK, KIND_TASK_DONE, KIND_ACTIVITY, KIND_ACTIVITY]
        )
        self.assertEqual(events[0].short_text(), "Due: Lab report")
        self.assertEqual(events[1].short_text(), "Done: Quiz")

    def test_task_manager_is_asked_with_iso_text(self):
        events_for_day(date(2026, 12, 10), self.s, self.tasks)
        self.assertEqual(self.tasks.asked_with, ["2026-12-10"])

    def test_multiple_events_on_one_day(self):
        self.assertEqual(len(events_for_day(self.day, self.s, self.tasks)), 4)

    def test_day_without_events(self):
        self.assertEqual(events_for_day(date(2026, 12, 2), self.s, self.tasks), [])

    def test_works_without_a_task_manager(self):
        self.assertEqual(len(events_for_day(self.day, self.s, None)), 2)

    def test_event_ids_point_back_to_the_sources(self):
        events = events_for_day(self.day, self.s, self.tasks)
        self.assertEqual(events[0].ref_id, "t1")
        self.assertEqual(events[2].ref_id, self.s.day_schedule(self.day)[0].id)

    def test_task_details_text(self):
        event = events_for_day(self.day, self.s, self.tasks)[0]
        text = event.detail_text()
        for expected in (
            "Lab report",
            "2026-12-01",
            "Priority: 2",
            "Category: School",
            "Chapter 5",
        ):
            self.assertIn(expected, text)

    def test_conflicts_are_marked_and_described(self):
        self.assertFalse(day_has_conflict(events_for_day(self.day, self.s)))
        self.s.add_item("Gym", "2026-12-01", "10:00", "11:00")
        events = events_for_day(self.day, self.s)
        self.assertTrue(day_has_conflict(events))
        lecture = [e for e in events if e.title == "Lecture"][0]
        gym = [e for e in events if e.title == "Gym"][0]
        self.assertEqual(lecture.conflict_with, ["Gym"])
        self.assertEqual(gym.conflict_with, ["Lecture"])
        self.assertIn("(CONFLICT)", lecture.list_text())
        self.assertIn("Scheduling conflict with: Gym", lecture.detail_text())
        self.assertEqual(conflict_lines(events), ["CONFLICT: Lecture overlaps Gym"])

    def test_long_activity_conflicts_with_two_short_ones(self):
        s = Scheduler()
        s.add_item("Study", "2026-12-01", "09:00", "12:00")
        s.add_item("Meeting", "2026-12-01", "09:30", "10:00")
        s.add_item("Assignment", "2026-12-01", "11:00", "11:30")
        events = events_for_day(self.day, s)
        by_title = {e.title: e for e in events}
        self.assertEqual(sorted(by_title["Study"].conflict_with), ["Assignment", "Meeting"])
        self.assertEqual(by_title["Meeting"].conflict_with, ["Study"])
        self.assertEqual(len(conflict_lines(events)), 2)

    def test_task_deadlines_never_count_as_conflicts(self):
        events = events_for_day(self.day, self.s, self.tasks)
        self.assertFalse(day_has_conflict(events))
        self.assertEqual(conflict_lines(events), [])

    def test_too_many_events_are_split(self):
        events = [
            CalendarEvent(KIND_ACTIVITY, f"E{i}", "2026-12-01", "09:00", "10:00") for i in range(5)
        ]
        shown, hidden = split_visible(events)
        self.assertEqual((len(shown), hidden), (MAX_VISIBLE_EVENTS, 5 - MAX_VISIBLE_EVENTS))
        self.assertEqual(split_visible(events[:2]), (events[:2], 0))
        self.assertEqual(split_visible([]), ([], 0))
        self.assertEqual(split_visible(events, 5), (events, 0))

    def test_shorten(self):
        self.assertEqual(shorten("Short", 10), "Short")
        self.assertEqual(shorten("Study for the final exam", 12), "Study for...")
        self.assertEqual(len(shorten("x" * 50, 24)), 24)

    def test_calendar_shows_loaded_data(self):
        # After Storage loads a file, the app gets NEW Scheduler objects. The calendar must show them.
        self.s.add_item("Gym", "2026-12-01", "10:00", "11:00")
        loaded = Scheduler.from_dict(json.loads(json.dumps(self.s.to_dict())))
        before = [e.list_text() for e in events_for_day(self.day, self.s)]
        after = [e.list_text() for e in events_for_day(self.day, loaded)]
        self.assertEqual(before, after)
        self.assertTrue(day_has_conflict(events_for_day(self.day, loaded)))

    def test_calendar_updates_after_changes(self):
        self.assertEqual(len(events_for_day(self.day, self.s)), 2)
        item = self.s.add_item("Gym", "2026-12-01", "16:00", "17:00")
        self.assertEqual(len(events_for_day(self.day, self.s)), 3)
        self.s.edit_item(item.id, day="2026-12-02")
        self.assertEqual(len(events_for_day(self.day, self.s)), 2)
        self.assertEqual(len(events_for_day(date(2026, 12, 2), self.s)), 1)
        self.s.remove_item(item.id)
        self.assertEqual(events_for_day(date(2026, 12, 2), self.s), [])


if __name__ == "__main__":
    unittest.main()
