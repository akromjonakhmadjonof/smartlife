import json
from pathlib import Path
import tkinter as tk
from tkinter import font, messagebox, ttk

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
        root.title("SmartLife")
        root.geometry("1000x720")
        root.minsize(800, 640)
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.status = tk.StringVar(root, value="Ready. Changes save automatically.")
        self.style = ttk.Style(root)
        if "aqua" in self.style.theme_names():
            self.style.theme_use("aqua")
        family = (
            "Montserrat"
            if "Montserrat" in font.families(root)
            else font.nametofont("TkDefaultFont").actual("family")
        )
        self.body_font = font.Font(root=root, family=family, size=12)
        for name in (
            "TLabel",
            "TButton",
            "TNotebook.Tab",
            "TLabelframe.Label",
            "TEntry",
            "TCombobox",
            "TCheckbutton",
            "Treeview",
            "Treeview.Heading",
        ):
            self.style.configure(name, font=self.body_font)
        self.style.configure("Treeview", rowheight=28)
        root.option_add("*TCombobox*Listbox.font", self.body_font)
        self.title_font = font.Font(root=root, family=family, size=22, weight="bold")
        self.heading_font = font.Font(root=root, family=family, size=15, weight="bold")
        self.value_font = font.Font(root=root, family=family, size=26)
        container = ttk.Frame(root, padding=20)
        container.pack(fill="both", expand=True)
        toolbar = ttk.Frame(container)
        toolbar.pack(fill="x", pady=(0, 14))
        ttk.Label(toolbar, text="SmartLife", font=self.heading_font).pack(side="left")
        ttk.Button(toolbar, text="Save", command=self.save).pack(side="right")
        ttk.Button(toolbar, text="Refresh", command=self.refresh).pack(side="right", padx=6)
        self.notebook = ttk.Notebook(container)
        self.notebook.pack(fill="both", expand=True)
        self.notebook.enable_traversal()
        self.build_tabs()
        ttk.Label(container, textvariable=self.status, wraplength=700).pack(
            side="bottom", fill="x", pady=(12, 0), before=self.notebook
        )
        self.refresh()
        if self.load_warning:
            self.status.set(self.load_warning)
            root.after_idle(
                lambda: messagebox.showwarning("SmartLife", self.load_warning, parent=root)
            )

    def build_tabs(self):
        for name, page_class in (
            ("Tasks", TasksPage),
            ("Goals", GoalsPage),
            ("Schedule", SchedulePage),
            ("Habits", HabitsPage),
        ):
            page = page_class(self)
            self.tabs[name] = page
            self.notebook.add(page, text=name, underline=0)

    def refresh(self):
        for page in self.tabs.values():
            page.refresh()

    def perform(self, callback, message="Changes saved."):
        try:
            callback()
        except (ValueError, KeyError, TypeError, CycleError) as error:
            self.show_error(error)
            return False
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
        }
