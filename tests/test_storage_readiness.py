import json
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from core.storage import Storage
from ui.app import SmartLifeApp


class StorageReadinessTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "smartlife.json"

    def open_app(self):
        root = tk.Tk()
        root.withdraw()

        def close():
            try:
                root.destroy()
            except tk.TclError:
                pass

        self.addCleanup(close)
        app = SmartLifeApp(root, Storage(str(self.path)))
        app.show_error = lambda error: None
        return app

    def test_untouched_second_window_does_not_overwrite_newer_data(self):
        for existing_file in (False, True):
            with self.subTest(existing_file=existing_file):
                if existing_file:
                    self.path.write_text("{}", encoding="utf-8")
                first = self.open_app()
                second = self.open_app()
                first.tasks.add_task("Keep this task")
                self.assertTrue(first.save())
                before = self.path.read_bytes()
                second.on_close()
                self.assertEqual(self.path.read_bytes(), before)
                with self.assertRaises(tk.TclError):
                    second.root.winfo_exists()

    def test_edited_second_window_keeps_both_versions_safe(self):
        first = self.open_app()
        second = self.open_app()
        first.tasks.add_task("Saved in first window")
        self.assertTrue(first.save())
        second.tasks.add_task("Unsaved in second window")
        with patch.object(second, "show_error") as error:
            second.on_close()
        self.assertIn("changed outside", str(error.call_args))
        self.assertTrue(second.root.winfo_exists())
        self.assertEqual(second.tasks.all_tasks()[0].title, "Unsaved in second window")
        self.assertEqual(
            json.loads(self.path.read_text())["tasks"]["tasks"][0]["title"],
            "Saved in first window",
        )

    def test_same_window_can_save_repeatedly(self):
        app = self.open_app()
        app.tasks.add_task("Read café notes 📚")
        self.assertTrue(app.save())
        app.tasks.add_task("Review")
        self.assertTrue(app.save())
        self.assertTrue(app.save())
        self.assertEqual(self.open_app().to_dict(), app.to_dict())

    def test_external_deletion_or_corruption_is_not_overwritten(self):
        app = self.open_app()
        app.tasks.add_task("Saved")
        self.assertTrue(app.save())
        original = self.path.read_bytes()
        app.tasks.add_task("Keep in memory")
        self.path.unlink()
        self.assertFalse(app.save())
        self.assertFalse(self.path.exists())
        self.path.write_bytes(b"damaged outside the app")
        self.assertFalse(app.save())
        self.assertEqual(self.path.read_bytes(), b"damaged outside the app")
        self.path.write_bytes(original)
        self.assertTrue(app.save())
        self.assertEqual(len(self.open_app().tasks.all_tasks()), 2)

    def test_recovered_file_can_be_saved_and_reopened(self):
        self.path.write_bytes(b"broken JSON")
        with patch("ui.app.messagebox.showwarning"):
            app = self.open_app()
            app.root.update()
        app.tasks.add_task("Start again")
        self.assertTrue(app.save())
        self.assertEqual(self.path.with_suffix(".json.bak").read_bytes(), b"broken JSON")
        self.assertEqual(self.open_app().tasks.all_tasks()[0].title, "Start again")


if __name__ == "__main__":
    unittest.main()
