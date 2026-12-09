from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import tkinter as tk
from tkinter import ttk
import unittest

from core.storage import Storage
from ui.app import SmartLifeApp


def descendants(widget):
    for child in widget.winfo_children():
        yield child
        yield from descendants(child)


class RedesignTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.storage = Storage(str(Path(folder.name) / "smartlife.json"))
        self.errors = []
        self.app = self.open_app()

    def open_app(self):
        root = tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        app = SmartLifeApp(root, self.storage)
        app.show_error = self.errors.append
        return app

    def test_dashboard_toggle_updates_counts_and_saved_task(self):
        task = self.app.tasks.add_task("Read chapter", due_date=date.today())
        self.app.refresh()
        dashboard = self.app.tabs["Dashboard"]
        dashboard.toggle_task(task.id)
        labels = [
            dashboard.canvas.itemcget(item, "text")
            for item in dashboard.canvas.find_all()
            if dashboard.canvas.type(item) == "text"
        ]
        self.assertIn("My Tasks (1)", labels)
        self.assertIn("100%", labels)
        self.assertIn("(1 of 1 tasks)", labels)
        self.assertTrue(self.open_app().tasks.get_task(task.id).is_done)
        self.assertEqual(self.app.tabs["Analytics"].stats["completed"], 1)
        self.assertEqual(self.app.updates[0]["title"], task.title)
        dashboard.toggle_task(task.id)
        self.assertFalse(task.is_done)
        self.assertEqual(self.app.tabs["Analytics"].stats["completed"], 0)
        self.assertEqual(self.errors, [])

    def test_dashboard_calendar_selection_updates_the_schedule(self):
        dashboard = self.app.tabs["Dashboard"]
        dashboard.select_day(date(2026, 12, 31))
        dashboard.change_month(1)
        self.assertEqual(dashboard.month, date(2027, 1, 1))
        calendar = dashboard.open_calendar()
        calendar.select_day(date(2027, 1, 4))
        calendar.use_date()
        self.assertFalse(calendar.winfo_exists())
        self.assertEqual(dashboard.selected_day, date(2027, 1, 4))
        self.assertEqual(dashboard.month, date(2027, 1, 1))
        self.assertEqual(self.app.tabs["Schedule"].day, date(2027, 1, 4))

    def test_search_opens_matching_tasks_goals_and_habits(self):
        task = self.app.tasks.add_task("Review report", description="Graphs and results")
        parent = self.app.goals.add_goal("Semester")
        goal = self.app.goals.add_goal("Review course", parent.id)
        habit = self.app.habits.add_habit("Review daily")
        self.app.refresh()
        self.app.tabs["Goals"].tree.item(parent.id, open=False)
        expected = {"Tasks": task.id, "Goals": goal.id, "Habits": habit.id}
        results = self.app.search_results("  rEvIeW  ")
        self.assertEqual({area: item_id for area, item_id, _ in results}, expected)
        self.assertEqual(self.app.search_results("GRAPHS"), [("Tasks", task.id, task.title)])
        self.assertEqual(self.app.search_results("   "), [])
        self.assertEqual(self.app.search_results("missing item"), [])
        for area, item_id in expected.items():
            with self.subTest(area=area):
                window = self.app.show_search("review")
                tree = next(w for w in descendants(window) if isinstance(w, ttk.Treeview))
                row = next(
                    row for row in tree.get_children() if tree.item(row, "values")[1] == area
                )
                tree.selection_set(row)
                button = next(w for w in descendants(window) if isinstance(w, ttk.Button))
                button.invoke()
                self.assertFalse(window.winfo_exists())
                self.assertEqual(self.app.current_page, area)
                self.assertEqual(self.app.tabs[area].tree.selection(), (str(item_id),))
                if area == "Tasks":
                    form = next(
                        w for w in self.app.root.winfo_children() if isinstance(w, tk.Toplevel)
                    )
                    self.assertEqual(form.variables["title"].get(), task.title)
                    form.destroy()
        self.assertTrue(self.app.tabs["Goals"].tree.item(parent.id, "open"))
        self.assertEqual(self.errors, [])

    def test_profile_name_and_blank_subtitle_survive_restart(self):
        settings = self.app.tabs["Settings"]
        settings.name.set("  My profile  ")
        settings.subtitle.set("")
        settings.save_profile()
        expected = {"name": "My profile", "subtitle": ""}
        self.assertEqual(self.app.profile, expected)
        restored = self.open_app()
        self.assertEqual(restored.profile, expected)
        self.assertEqual(restored.tabs["Settings"].subtitle.get(), "")
        self.assertEqual(self.errors, [])

    def test_global_search_matches_unicode_in_every_feature(self):
        task = self.app.tasks.add_task("Straße review")
        goal = self.app.goals.add_goal("Straße project")
        habit = self.app.habits.add_habit("Straße walk")
        expected = {("Tasks", task.id), ("Goals", goal.id), ("Habits", habit.id)}
        for query in ("Straße", "STRASSE"):
            matches = {(area, item_id) for area, item_id, _ in self.app.search_results(query)}
            self.assertEqual(matches, expected)

    def test_profile_draft_is_preserved_and_invalid_name_is_rejected(self):
        settings = self.app.tabs["Settings"]
        original = dict(self.app.profile)
        settings.name.set("Work in progress")
        settings.subtitle.set("Student")
        self.app.refresh()
        self.assertEqual(settings.name.get(), "Work in progress")
        self.assertEqual(self.app.profile, original)
        settings.name.set("   ")
        settings.save_profile()
        self.assertIn("profile name", str(self.errors[-1]))
        self.assertEqual(self.app.profile, original)
        self.assertEqual(self.app.updates, [])
        settings.load_profile()
        self.assertEqual(settings.name.get(), original["name"])
        self.assertEqual(settings.subtitle.get(), original["subtitle"])

    def test_updates_roundtrip_without_duplicates_or_snapshot_aliases(self):
        self.app.perform(lambda: self.app.tasks.add_task("Read"), "Task created.")
        before = self.app.to_dict()
        self.app.load_data()
        self.app.load_data()
        self.assertEqual(self.app.to_dict(), before)
        restored = self.open_app()
        self.assertEqual(restored.updates, self.app.updates)
        self.app.updates[0]["title"] = "Changed in memory"
        self.assertEqual(before["ui"]["updates"][0]["title"], "Read")
        self.assertEqual(self.app.saved_data["ui"]["updates"][0]["title"], "Read")

    def test_analytics_uses_real_task_goal_and_habit_data(self):
        today = date.today()
        finished = self.app.tasks.add_task("Finished", due_date=today - timedelta(days=1))
        self.app.tasks.complete_task(finished.id)
        self.app.tasks.add_task("Late", due_date=today - timedelta(days=1))
        self.app.tasks.add_task("Future", due_date=today + timedelta(days=1))
        goal = self.app.goals.add_goal("Coursework")
        self.app.goals.complete_goal(goal.id)
        self.app.goals.add_goal("Reading")
        habit = self.app.habits.add_habit("Study")
        self.app.habits.check_in(habit.id, today)
        self.app.habits.check_in(habit.id, today - timedelta(days=1))
        self.app.habits.check_in(habit.id, today - timedelta(days=8))
        self.app.refresh()
        analytics = self.app.tabs["Analytics"]
        self.assertEqual(
            analytics.stats,
            {"tasks": 3, "completed": 1, "overdue": 1, "goals": 2, "goals_completed": 1},
        )
        self.assertEqual(analytics.days[-1], today)
        self.assertEqual(analytics.daily_counts, [0, 0, 0, 0, 0, 1, 1])


if __name__ == "__main__":
    unittest.main()
