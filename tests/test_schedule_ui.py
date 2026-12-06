from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import tkinter as tk
import unittest
from unittest.mock import patch

from core.storage import Storage
from ui.app import SmartLifeApp


class ScheduleUITests(unittest.TestCase):
    def setUp(self):
        self.folder = TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.storage = Storage(str(Path(self.folder.name) / "smartlife.json"))
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.app = SmartLifeApp(self.root, self.storage)
        self.page = self.app.tabs["Schedule"]
        self.errors = []
        self.app.show_error = lambda error: self.errors.append(str(error))

    def reload(self):
        root = tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        return SmartLifeApp(root, self.storage)

    def fill_form(self, form, **values):
        for key, value in values.items():
            form.variables[key].set(value)
        form.submit()

    def test_activity_forms_validate_and_show_overlaps(self):
        task = self.app.tasks.add_task(title="Read chapter", due_date=self.page.day)
        form = self.page.add_activity()
        self.fill_form(form, activity="Reading", task=f"Read chapter (#{task.id})")
        first = self.app.scheduler.day_schedule(self.page.day)[0]
        self.assertEqual(first.task_id, str(task.id))
        second = self.page.add_activity()
        self.fill_form(second, activity="Meeting", start="09:30", end="10:30")
        self.assertEqual(self.page.summary_vars[2].get(), "1")
        self.assertEqual(len(self.page.events), 3)
        self.page.tree.selection_set(f"activity:{first.id}")
        form = self.page.edit_activity()
        self.fill_form(form, start="11:00", end="10:00")
        self.assertTrue(form.winfo_exists())
        self.assertTrue(self.errors)
        self.assertEqual(first.start, "09:00")
        self.fill_form(form, start="11:00", end="12:00")
        self.assertEqual(self.page.summary_vars[2].get(), "0")
        restored = self.reload()
        self.assertEqual(restored.scheduler.day_schedule(self.page.day)[1].start, "11:00")
        self.page.tree.selection_set(f"activity:{first.id}")
        with patch("ui.schedule.messagebox.askyesno", return_value=True):
            self.page.delete_activity()
        self.assertEqual(len(self.app.scheduler.day_schedule(self.page.day)), 1)

    def test_completed_deadline_and_calendar_navigation(self):
        task = self.app.tasks.add_task(title="Submit report", due_date=self.page.day)
        self.app.tasks.complete_task(task.id)
        self.app.refresh()
        self.assertIn(f"task_done:{task.id}", self.page.tree.get_children())
        calendar = self.page.open_calendar()
        self.assertEqual(len(calendar.cells), 42)
        self.assertEqual(calendar.events[0].kind, "task_done")
        selected = self.page.day + timedelta(days=40)
        calendar.select_day(selected)
        self.assertEqual(calendar.model.month, selected.month)
        calendar.navigate(calendar.model.previous_year)
        self.assertEqual(calendar.model.year, selected.year - 1)
        calendar.select_day(selected)
        calendar.use_date()
        self.assertEqual(self.page.day, selected)
        self.page.day_text.set("invalid")
        self.page.apply_date()
        self.assertEqual(self.page.day, selected)
        self.assertTrue(self.errors)

    def test_planner_preview_cancel_accept_and_repeat(self):
        first = self.app.tasks.add_task(title="Research", estimated_minutes=30)
        second = self.app.tasks.add_task(title="Write", estimated_minutes=30)
        self.app.tasks.add_dependency(second.id, first.id)
        plan = self.page.open_planner()
        plan.start.set(" 09:00 ")
        plan.end.set(" 11:00 ")
        plan.preview()
        self.assertEqual([block.task_id for block in plan.planned], [first.id, second.id])
        self.assertEqual(self.app.scheduler.day_schedule(self.page.day), [])
        plan.destroy()
        plan = self.page.open_planner()
        plan.preview()
        plan.accept()
        self.assertFalse(plan.winfo_exists())
        self.assertEqual(len(self.reload().scheduler.day_schedule(self.page.day)), 2)
        plan = self.page.open_planner()
        plan.preview()
        self.assertEqual(plan.planned, [])
        self.assertIn("disabled", plan.accept_button.state())

    def test_changed_settings_and_stale_plans_cannot_be_accepted(self):
        self.app.tasks.add_task(title="Read", estimated_minutes=30)
        plan = self.page.open_planner()
        plan.preview()
        plan.break_minutes.set("-1")
        self.assertEqual(plan.planned, [])
        self.assertIn("disabled", plan.accept_button.state())
        plan.preview()
        self.assertTrue(self.errors)
        plan.break_minutes.set("10")
        plan.preview()
        self.app.tasks.add_task(title="New priority")
        plan.accept()
        self.assertTrue(plan.winfo_exists())
        self.assertEqual(self.app.scheduler.day_schedule(self.page.day), [])
        self.assertIn("changed", self.errors[-1])

        plan.preview()
        self.app.scheduler.add_item("Meeting", self.page.day, "09:00", "10:00")
        before = self.app.scheduler.to_dict()
        plan.accept()
        self.assertTrue(plan.winfo_exists())
        self.assertEqual(self.app.scheduler.to_dict(), before)
        self.assertIn("changed", self.errors[-1])


if __name__ == "__main__":
    unittest.main()
