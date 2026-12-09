import json
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

from core.tasks.dependencies import CycleError
from core.goals.goal_tree import GoalTree
from core.habits.habit_tracker import HabitTracker
from core.schedule.scheduler import Scheduler
from core.storage import FORMAT_VERSION, Storage, empty_data
from core.tasks.task_manager import TaskManager
from ui.goals import GoalsPage
from ui.habits import HabitsPage
from ui.schedule import SchedulePage
from ui.tasks import TasksPage
from ui.analytics import AnalyticsPage
from ui.dashboard import DashboardPage
from ui.settings import SettingsPage
from ui.shell import AppShell
from ui.common import make_tree, show_text
from ui.theme import configure_style, setup_dialog

DEFAULT_DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "smartlife.json"


class SmartLifeApp:
    def __init__(self, root, storage=None):
        self.root = root
        self.storage = storage if storage is not None else Storage(str(DEFAULT_DATA_PATH))
        self.load_warning = ""
        self.saved_text = None
        self.reset_data()
        self.load_data()
        self.saved_data = self.to_dict()
        self.tabs = {}
        self.current_page = "Dashboard"
        root.title("SmartLife")
        root.geometry("1440x900")
        root.minsize(1260, 820)
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.status = tk.StringVar(root, value="Changes save automatically.")
        configure_style(self)
        self.shell = AppShell(self)
        self.notebook = self.shell.notebook
        self.notebook.enable_traversal()
        self.build_tabs()
        self.notebook.bind("<<NotebookTabChanged>>", self.page_changed)
        root.bind("<Command-f>", lambda event: self.shell.search_entry.focus_set())
        root.bind("<Control-f>", lambda event: self.shell.search_entry.focus_set())
        self.select_page("Dashboard")
        self.refresh()
        if self.load_warning:
            self.status.set(self.load_warning)
            self.warning_job = root.after_idle(self.show_load_warning)
            root.bind(
                "<Destroy>",
                lambda event: (
                    root.after_cancel(self.warning_job)
                    if event.widget is root and self.warning_job
                    else None
                ),
                add="+",
            )

    def show_load_warning(self):
        self.warning_job = None
        messagebox.showwarning("SmartLife", self.load_warning, parent=self.root)

    def build_tabs(self):
        for name, page_class in (
            ("Dashboard", DashboardPage),
            ("Tasks", TasksPage),
            ("Goals", GoalsPage),
            ("Habits", HabitsPage),
            ("Schedule", SchedulePage),
            ("Analytics", AnalyticsPage),
            ("Settings", SettingsPage),
        ):
            page = page_class(self)
            self.tabs[name] = page
            self.notebook.add(page, text=name, underline=0)

    def refresh(self):
        for page in self.tabs.values():
            page.refresh()
        self.shell.refresh()

    def select_page(self, name):
        self.current_page = name
        self.notebook.select(self.tabs[name])
        self.shell.draw_sidebar()

    def page_changed(self, event=None):
        selected = self.notebook.select()
        if selected:
            self.current_page = self.notebook.tab(selected, "text")
            self.shell.draw_sidebar()

    def new_task(self):
        self.select_page("Tasks")
        return self.tabs["Tasks"].add_task()

    def open_task(self, task_id):
        page = self.tabs["Tasks"]
        page.search.set("")
        page.view.set("All tasks")
        self.select_page("Tasks")
        page.tree.selection_set(str(task_id))
        page.tree.see(str(task_id))
        return page.edit_task()

    def show_updates(self):
        lines = []
        for update in self.updates:
            stamp = datetime.fromisoformat(update["at"]).strftime("%b %d, %I:%M %p")
            lines.append(f"{update['title']}\n{update['detail']} · {stamp}")
        return show_text(
            self, "Recent updates", "\n\n".join(lines) or "Your changes will appear here."
        )

    def search_results(self, query):
        query = query.strip().casefold()
        if not query:
            return []
        results = [
            ("Tasks", task.id, task.title)
            for task in self.tasks.all_tasks()
            if query in f"{task.title} {task.description}".casefold()
        ]
        results += [
            ("Goals", goal.id, goal.title)
            for goal, _ in self.goals.traverse()
            if query in goal.title.casefold()
        ]
        results += [
            ("Habits", habit.id, habit.name)
            for habit in self.habits.habits.values()
            if query in habit.name.casefold()
        ]
        return results

    def show_search(self, query):
        results = self.search_results(query)
        window = tk.Toplevel(self.root)
        setup_dialog(window, self)
        window.title("Search results")
        window.geometry("640x440")
        frame = ttk.Frame(window, padding=24)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Search results", font=self.heading_font).pack(anchor="w")
        ttk.Label(frame, text=f"{len(results)} results for “{query}”", style="Muted.TLabel").pack(
            anchor="w", pady=(4, 14)
        )
        tree = make_tree(frame, (("name", "Name", 390), ("area", "Area", 120)))
        for index, (area, item_id, title) in enumerate(results):
            tree.insert("", "end", iid=str(index), values=(title, area))
        if results:
            tree.selection_set("0")
        tree.focus_set()

        def open_result(event=None):
            if not tree.selection():
                return
            area, item_id, _ = results[int(tree.selection()[0])]
            window.destroy()
            if area == "Tasks":
                self.open_task(item_id)
            else:
                self.select_page(area)
                self.tabs[area].tree.selection_set(item_id)
                self.tabs[area].tree.see(item_id)

        ttk.Button(
            frame,
            text="Open selected",
            style="Primary.TButton",
            command=open_result,
            state="normal" if results else "disabled",
        ).pack(anchor="e", pady=(14, 0))
        tree.bind("<Double-1>", open_result)
        window.bind("<Return>", open_result)
        window.bind("<Escape>", lambda event: window.destroy())
        window.grab_set()
        return window

    def perform(self, callback, message="Changes saved."):
        try:
            result = callback()
        except (ValueError, KeyError, TypeError, CycleError) as error:
            self.show_error(error)
            return False
        # Record real changes only; the dashboard never invents activity.
        self.updates.insert(
            0,
            {
                "title": getattr(result, "title", getattr(result, "name", message.rstrip("."))),
                "detail": message,
                "at": datetime.now().isoformat(timespec="seconds"),
            },
        )
        self.updates = self.updates[:50]
        self.refresh()
        if self.save():
            self.status.set(message)
        return True

    def save(self):
        try:
            path = Path(self.storage.path)
            current_text = path.read_text(encoding="utf-8") if path.exists() else None
            # Keep another window's newer save safe.
            if current_text != self.saved_text:
                raise ValueError(
                    "The saved file changed outside this window. "
                    "Your changes are still in memory; the newer file was not overwritten."
                )
            data = self.to_dict()
            path.parent.mkdir(parents=True, exist_ok=True)
            self.storage.save(data)
            self.saved_text = json.dumps(data, indent=2)
            self.saved_data = data
        except (OSError, ValueError, TypeError) as error:
            self.status.set("Changes are in memory. Saving failed; use Save to retry.")
            self.show_error(f"Could not save your changes: {error}")
            return False
        self.status.set("All changes saved.")
        return True

    def show_error(self, msg):
        messagebox.showerror("SmartLife", str(msg), parent=self.root)

    def on_close(self):
        # An unchanged window can close without writing its old copy.
        if self.to_dict() == self.saved_data or self.save():
            self.root.destroy()

    def reset_data(self):
        self.tasks = TaskManager()
        self.goals = GoalTree()
        self.scheduler = Scheduler()
        self.habits = HabitTracker()
        self.profile = {"name": "My profile", "subtitle": "SmartLife planner"}
        self.updates = []

    def recover_data(self, reason):
        original = Path(self.storage.path)
        backup = original.with_name(original.name + ".bak")
        counter = 1
        # Keep earlier backups when more than one file needs recovery.
        while backup.exists():
            backup = original.with_name(original.name + f".bak.{counter}")
            counter += 1
        original.replace(backup)
        self.saved_text = None
        self.reset_data()
        self.load_warning = (
            f"Could not read saved data: {reason}. The original is preserved at {backup}."
        )

    def load_data(self):
        saved_path = Path(self.storage.path)
        if not saved_path.exists():
            return
        try:
            self.saved_text = saved_path.read_text(encoding="utf-8")
            saved = json.loads(self.saved_text)
            if not isinstance(saved, dict):
                raise ValueError("the file must contain a JSON object")
            data = empty_data()
            data.update(saved)
            if data.get("version", FORMAT_VERSION) != FORMAT_VERSION:
                raise ValueError("unsupported saved-data version")
            task_data = data["tasks"]
            self.validate_saved_tasks(task_data)
            tasks = TaskManager.from_dict(task_data)
            goals = GoalTree.from_dict(data["goals"])
            schedule_data = data["schedule"]
            scheduler = Scheduler.from_dict({} if schedule_data == [] else schedule_data)
            habits = HabitTracker.from_dict(data["habits"])
            for goal, _ in goals.traverse():
                if not isinstance(goal.id, str) or not goal.id.strip():
                    raise ValueError("saved goal IDs must be non-empty text")
            for habit_id in habits.habits:
                if not isinstance(habit_id, str) or not habit_id.strip():
                    raise ValueError("saved habit IDs must be non-empty text")
            for task in tasks.all_tasks():
                if task.goal_id is not None and goals.find(task.goal_id) is None:
                    raise ValueError(f"task '{task.title}' links to a missing goal")
            task_ids = {str(task.id) for task in tasks.all_tasks()}
            for items in scheduler.items.values():
                for item in items:
                    if item.task_id is not None and item.task_id not in task_ids:
                        raise ValueError(f"activity '{item.activity}' links to a missing task")
            self.tasks, self.goals = tasks, goals
            self.scheduler, self.habits = scheduler, habits
            self.profile = {"name": "My profile", "subtitle": "SmartLife planner"}
            self.updates = []
            interface = data.get("ui", {})
            if isinstance(interface, dict):
                profile = interface.get("profile", {})
                if isinstance(profile, dict):
                    for key in ("name", "subtitle"):
                        if isinstance(profile.get(key), str) and (
                            key == "subtitle" or profile[key].strip()
                        ):
                            self.profile[key] = profile[key].strip()
                updates = interface.get("updates", [])
                if isinstance(updates, list):
                    for item in updates[:50]:
                        if not isinstance(item, dict) or not all(
                            isinstance(item.get(key), str) for key in ("title", "detail", "at")
                        ):
                            continue
                        try:
                            datetime.fromisoformat(item["at"])
                        except ValueError:
                            continue
                        self.updates.append({key: item[key] for key in ("title", "detail", "at")})
        except (
            KeyError,
            TypeError,
            ValueError,
            AttributeError,
            CycleError,
            RecursionError,
        ) as error:
            self.recover_data(str(error))

    def validate_saved_tasks(self, data):
        if not isinstance(data, dict) or not isinstance(data.get("tasks", []), list):
            raise ValueError("saved tasks must contain a list of tasks")
        seen = set()
        for task in data.get("tasks", []):
            task_id = task["id"]
            if type(task_id) is not int or task_id < 1 or task_id in seen:
                raise ValueError("saved task IDs must be unique positive integers")
            seen.add(task_id)
            if not isinstance(task["title"], str) or not task["title"].strip():
                raise ValueError("saved task title cannot be empty")
            if not isinstance(task.get("description", ""), str):
                raise ValueError("saved task descriptions must be text")
            priority = task.get("priority", 3)
            if type(priority) is not int or not 1 <= priority <= 5:
                raise ValueError("saved priority must be a whole number from 1 to 5")
            minutes = task.get("estimated_minutes", 30)
            if type(minutes) is not int or minutes < 1:
                raise ValueError("saved duration must be a positive whole number")
            if task.get("status", "todo") not in ("todo", "done"):
                raise ValueError("saved task status must be todo or done")
        for before, after in data.get("dependencies", []):
            if before not in seen or after not in seen:
                raise ValueError("a saved dependency refers to a missing task")
        next_id = data.get("next_id", 1)
        if type(next_id) is not int or next_id < 1:
            raise ValueError("saved next task ID must be a positive integer")

    def to_dict(self):
        return {
            "version": FORMAT_VERSION,
            "tasks": self.tasks.to_dict(),
            "goals": self.goals.to_dict(),
            "schedule": self.scheduler.to_dict(),
            "habits": self.habits.to_dict(),
            "ui": {"profile": dict(self.profile), "updates": [dict(item) for item in self.updates]},
        }
