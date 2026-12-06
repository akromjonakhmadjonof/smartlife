"""Storage: save and load all SmartLife data as one JSON file.

SAFE SAVING:
  - save() writes to "<file>.tmp" first, then os.replace() renames it over
    the real file. A rename is atomic on the same disk, so if the app
    crashes mid-save the old file is still complete.
  - load() never crashes on a bad file: if smartlife_data.json is not
    valid JSON, it is renamed to "<file>.bak" (so nothing is lost) and
    empty data is returned.

The file holds one dict:
    {"version": 1, "tasks": {...TaskManager.to_dict()...},
     "goals": [...], "schedule": [...], "habits": [...]}
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field

from core.models import Goal, Habit, ScheduleItem
from core.tasks.task_manager import TaskManager

DEFAULT_PATH = "smartlife_data.json"
FORMAT_VERSION = 1


def empty_data() -> dict:
    return {
        "version": FORMAT_VERSION,
        "tasks": {"next_id": 1, "tasks": [], "dependencies": []},
        "goals": [],
        "schedule": [],
        "habits": [],
    }


class Storage:
    def __init__(self, path: str = DEFAULT_PATH) -> None:
        self.path = path

    def save(self, data: dict) -> None:
        tmp_path = self.path + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
            f.flush()
            os.fsync(f.fileno())  # make sure bytes reach the disk
        os.replace(tmp_path, self.path)  # atomic swap

    def load(self) -> dict:
        if not os.path.exists(self.path):
            return empty_data()
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                raise ValueError("top level is not an object")
        except (json.JSONDecodeError, ValueError, UnicodeDecodeError):
            os.replace(self.path, self.path + ".bak")
            return empty_data()
        # Fill in any section missing from an older file.
        merged = empty_data()
        merged.update(data)
        return merged


# Whole-app load/save (feature 3: load on startup, save on close)
@dataclass
class AppData:
    """Everything the app keeps between runs, as real objects."""

    tasks: TaskManager = field(default_factory=TaskManager)
    goals: list[Goal] = field(default_factory=list)
    schedule: list[ScheduleItem] = field(default_factory=list)
    habits: list[Habit] = field(default_factory=list)


def load_app(storage: Storage) -> AppData:
    """Read the JSON file and rebuild the objects. Call once at startup."""
    data = storage.load()
    try:
        return AppData(
            tasks=TaskManager.from_dict(data["tasks"]),
            goals=[Goal.from_dict(g) for g in data["goals"]],
            schedule=[ScheduleItem.from_dict(s) for s in data["schedule"]],
            habits=[Habit.from_dict(h) for h in data["habits"]],
        )
    except (KeyError, TypeError, ValueError, AttributeError):
        # Valid JSON but wrong contents (e.g. a task with no title).
        # Same rule as a corrupted file: keep a .bak copy, start empty.
        if os.path.exists(storage.path):
            os.replace(storage.path, storage.path + ".bak")
        return AppData()


def save_app(storage: Storage, app: AppData) -> None:
    """Turn the objects back into dicts and save. Call when the app closes."""
    storage.save(
        {
            "version": FORMAT_VERSION,
            "tasks": app.tasks.to_dict(),
            "goals": [g.to_dict() for g in app.goals],
            "schedule": [s.to_dict() for s in app.schedule],
            "habits": [h.to_dict() for h in app.habits],
        }
    )
