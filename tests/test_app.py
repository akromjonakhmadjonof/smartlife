import tkinter as tk
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from core.storage import Storage
from ui.app import SmartLifeApp


class AppTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = tk.Tk()
        self.root.withdraw()
        storage = Storage(str(Path(self.temp.name) / "smartlife.json"))
        self.app = SmartLifeApp(self.root, storage)
        self.addCleanup(self.close_window)

    def close_window(self):
        try:
            self.root.destroy()
        except tk.TclError:
            pass

    def test_tabs_can_be_selected(self):
        self.assertEqual(self.root.title(), "SmartLife")
        names = list(self.app.tabs)
        self.assertEqual(
            names, ["Dashboard", "Tasks", "Goals", "Habits", "Schedule", "Analytics", "Settings"]
        )
        for name in self.app.tabs:
            self.app.notebook.select(self.app.tabs[name])
            self.root.update()
            selected = self.app.notebook.select()
            self.assertEqual(self.app.notebook.tab(selected, "text"), name)

    def test_refresh_preserves_selected_tab(self):
        self.app.notebook.select(self.app.tabs["Habits"])
        self.app.refresh()
        selected = self.app.notebook.select()
        self.assertEqual(self.app.notebook.tab(selected, "text"), "Habits")
        self.assertEqual(self.app.tabs["Habits"].summary_vars[0].get(), "0")

    def test_error_dialog(self):
        with patch("ui.app.messagebox.showerror") as show_error:
            self.app.show_error("Something went wrong.")
        show_error.assert_called_once_with("SmartLife", "Something went wrong.", parent=self.root)

    def test_window_close_handler(self):
        self.app.tasks.add_task("Remember after closing")
        handler = self.root.protocol("WM_DELETE_WINDOW")
        self.root.tk.call(handler)
        restored_root = tk.Tk()
        restored_root.withdraw()
        self.addCleanup(restored_root.destroy)
        restored = SmartLifeApp(restored_root, self.app.storage)
        self.assertEqual(restored.tasks.all_tasks()[0].title, "Remember after closing")
        with self.assertRaises(tk.TclError):
            self.root.winfo_exists()

    def test_failed_save_keeps_window_and_data_open(self):
        self.app.tasks.add_task("Keep this task")
        with patch.object(
            self.app.storage, "save", side_effect=OSError("Disk unavailable")
        ), patch.object(self.app, "show_error") as error:
            self.app.on_close()
        error.assert_called_once()
        self.assertTrue(self.root.winfo_exists())
        self.assertIn("failed", self.app.status.get().lower())
        self.assertEqual(self.app.tasks.all_tasks()[0].title, "Keep this task")


if __name__ == "__main__":
    unittest.main()
