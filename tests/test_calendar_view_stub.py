"""
Smoke test for calendar_view.py using a FAKE Tkinter.

!!! This is NOT a visual test. !!!
It only proves that the code in calendar_view.py runs without Python errors (wrong names,
bad arguments, crashes in refresh() and in the click handlers) and that the right text and
colors are passed to the widgets. It cannot show how the real window looks.

If real Tkinter is installed, this whole file is skipped and nothing is replaced.
Use demo_calendar_window.py to look at the real calendar.
"""
import importlib.util
import sys
import types
import unittest
from datetime import date
from unittest.mock import MagicMock, patch

REAL_TK = importlib.util.find_spec("tkinter") is not None


class FakeWidget:
    """Remembers its settings, bindings and text. Any other method call does nothing."""
    created = []
    picked = ()   # pretend nothing is selected in a Listbox

    def __init__(self, parent=None, **options):
        self.options = dict(options)
        self.bindings = {}
        self.rows = []
        FakeWidget.created.append(self)

    def config(self, **options):
        self.options.update(options)

    configure = config

    def bind(self, sequence, function, add=None):
        self.bindings[sequence] = function

    def bind_all(self, sequence, function, add=None):
        self.bindings[sequence] = function

    def winfo_exists(self):
        return 1

    def insert(self, where, text):
        self.rows.append(text)

    def delete(self, first, last=None):
        self.rows = []

    def curselection(self):
        return self.picked

    def __getattr__(self, name):          # pack, grid, grid_columnconfigure, ...
        return MagicMock()


def build_fake_tkinter():
    tk = types.ModuleType("tkinter")
    for name in ("Frame", "Label", "Listbox"):
        setattr(tk, name, type(name, (FakeWidget,), {}))
    ttk = types.ModuleType("tkinter.ttk")
    ttk.Button = type("Button", (FakeWidget,), {})
    messagebox = types.ModuleType("tkinter.messagebox")
    messagebox.showinfo = MagicMock()
    tk.ttk, tk.messagebox = ttk, messagebox
    return {"tkinter": tk, "tkinter.ttk": ttk, "tkinter.messagebox": messagebox}


class FakeTask:
    def __init__(self, task_id, title, due_date, completed=False):
        self.id, self.title, self.due_date, self.completed = task_id, title, due_date, completed
        self.priority, self.category, self.description, self.estimated_minutes = 1, "School", "", 60


class FakeTaskManager:
    def __init__(self, tasks):
        self.tasks = tasks

    def tasks_due_on(self, day):
        return [t for t in self.tasks if t.due_date == day]


class FakeApp:
    """Looks like SmartLifeApp: .schedule and .tasks."""
    def __init__(self, schedule, tasks):
        self.schedule, self.tasks = schedule, tasks


@unittest.skipIf(REAL_TK, "Real Tkinter is installed: run demo_calendar_window.py instead.")
class TestCalendarViewWithFakeTk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.patcher = patch.dict(sys.modules, build_fake_tkinter())
        cls.patcher.start()
        sys.modules.pop("calendar_view", None)
        import calendar_view
        cls.module = calendar_view

    @classmethod
    def tearDownClass(cls):
        cls.patcher.stop()
        sys.modules.pop("calendar_view", None)

    def setUp(self):
        from scheduler import Scheduler
        self.schedule = Scheduler()
        self.schedule.add_item("Lecture", "2026-12-01", "09:00", "10:15")
        self.schedule.add_item("Gym", "2026-12-01", "10:00", "11:00")
        for hour in (12, 13, 14, 15):
            self.schedule.add_item(f"Block {hour}", "2026-12-01", f"{hour}:00", f"{hour}:30")
        self.tasks = FakeTaskManager([FakeTask("t1", "Lab report", "2026-12-03")])
        self.app = FakeApp(self.schedule, self.tasks)
        self.selected = []
        with patch.object(self.module, "date") as fake_date:
            fake_date.today.return_value = date(2026, 12, 1)
            fake_date.side_effect = lambda *a, **k: date(*a, **k)
            self.view = self.module.CalendarView(None, self.app, self.selected.append)
        self.view.model.go_today(date(2026, 12, 1))
        self.view.refresh()

    def cell_for(self, day):
        return self.view.cells[self.view.cell_dates.index(day)]

    def test_title_and_42_boxes(self):
        self.assertEqual(self.view.title_label.options["text"], "December 2026")
        self.assertEqual(len(self.view.cells), 42)
        self.assertEqual(len(self.view.cell_dates), 42)

    def test_cell_shows_events_with_colors_and_more_link(self):
        box, number, labels, more = self.cell_for(date(2026, 12, 1))
        self.assertEqual(labels[0].options["text"], "09:00 Lecture")
        self.assertEqual(labels[0].options["bg"], self.module.CONFLICT_BG)    # overlaps Gym
        self.assertEqual(labels[1].options["text"], "10:00 Gym")
        self.assertEqual(more.options["text"], "+3 more")                     # 6 events, 3 shown
        self.assertTrue(number.options["text"].startswith("!"))               # conflict marker

    def test_task_deadline_cell(self):
        _, _, labels, more = self.cell_for(date(2026, 12, 3))
        self.assertEqual(labels[0].options["text"], "Due: Lab report")
        self.assertEqual(labels[0].options["bg"], self.module.TASK_BG)
        self.assertEqual(more.options["text"], "")

    def test_empty_day_cell(self):
        _, _, labels, more = self.cell_for(date(2026, 12, 9))
        self.assertEqual([label.options["text"] for label in labels], ["", "", ""])

    def test_selected_day_panel_lists_everything(self):
        rows = self.view.details_list.rows
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows[0], "09:00-10:15  Lecture  (CONFLICT)")
        self.assertEqual(self.view.details_title.options["text"], "Tuesday, December 1, 2026")
        self.assertIn("CONFLICT: Lecture overlaps Gym", self.view.conflict_label.options["text"])

    def test_clicking_a_day_selects_it_and_tells_the_app(self):
        index = self.view.cell_dates.index(date(2026, 12, 3))
        self.view.cells[index][0].bindings["<Button-1>"](None)
        self.assertEqual(self.view.model.selected, date(2026, 12, 3))
        self.assertEqual(self.selected[-1], "2026-12-03")
        self.assertEqual(self.view.details_list.rows, ["Due: Lab report"])

    def test_clicking_an_event_opens_details(self):
        self.module.messagebox.showinfo.reset_mock()
        index = self.view.cell_dates.index(date(2026, 12, 3))
        self.view.cells[index][2][0].bindings["<Button-1>"](None)
        text = self.module.messagebox.showinfo.call_args[0][1]
        self.assertIn("Lab report", text)

    def test_clicking_a_grey_day_event_shows_the_right_event_after_month_switch(self):
        self.schedule.add_item("Dec 31 party", "2026-12-31", "20:00", "23:00")
        self.view._next_month()                      # January grid still shows Dec 27-31 in grey
        self.module.messagebox.showinfo.reset_mock()
        index = self.view.cell_dates.index(date(2026, 12, 31))
        self.view.cells[index][2][0].bindings["<Button-1>"](None)
        self.assertIn("Dec 31 party", self.module.messagebox.showinfo.call_args[0][1])
        self.assertEqual(self.view.model.month, 12)   # clicking switched back to December

    def test_double_click_on_list_shows_details(self):
        self.module.messagebox.showinfo.reset_mock()
        self.view.details_list.picked = (1,)
        self.view.details_list.bindings["<Double-Button-1>"](None)
        self.assertIn("Gym", self.module.messagebox.showinfo.call_args[0][1])
        self.view.details_list.picked = (99,)         # out of range: must not crash
        self.view.details_list.bindings["<Double-Button-1>"](None)

    def test_month_and_year_buttons(self):
        self.view._next_month()
        self.assertEqual(self.view.title_label.options["text"], "January 2027")
        self.view._previous_year()
        self.assertEqual(self.view.title_label.options["text"], "January 2026")
        self.view._previous_month()
        self.assertEqual(self.view.title_label.options["text"], "December 2025")
        self.view._next_year()
        self.assertEqual(self.view.title_label.options["text"], "December 2026")

    def test_today_button(self):
        self.view._next_year()
        with patch.object(self.module, "date") as fake_date:
            fake_date.today.return_value = date(2026, 12, 1)
            self.view._go_today()
        self.assertEqual(self.view.title_label.options["text"], "December 2026")
        self.assertEqual(self.selected[-1], "2026-12-01")

    def test_refresh_event_uses_new_data_after_loading(self):
        # Storage creates a NEW Scheduler object when it loads a file; the app swaps it in.
        from scheduler import Scheduler
        self.app.schedule = Scheduler.from_dict({})
        self.view.bindings[self.module.DATA_CHANGED_EVENT](None)
        _, _, labels, _ = self.cell_for(date(2026, 12, 1))
        self.assertEqual(labels[0].options["text"], "")
        self.assertEqual(self.view.details_list.rows, ["Nothing scheduled."])

    def test_no_callback_is_fine(self):
        view = self.module.CalendarView(None, self.app)
        view.select_date(date(2026, 12, 2))


if __name__ == "__main__":
    unittest.main()
