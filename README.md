# SmartLife

A Tkinter planner connecting Sarah's task engine and Safina's goals, schedule, calendar logic, and habits.

## Run

From the project folder:

```sh
.venv/bin/python main.py
```

Or run `main.py` in PyCharm with the project's Python interpreter. On another computer, use Python 3.10 or later with Tkinter installed. No pip packages are required.

The interface follows the supplied lavender dashboard design: a left sidebar, rounded white cards, purple accents, a central workspace, and a profile/task sidebar. It uses Inter when available, then Helvetica Neue or Arial. The default window is 1440×900, with a minimum size of 1260×820. No sample data is added to your saved file.

## Features

- **Dashboard:** a clickable month calendar, task checkboxes, live progress and totals, ongoing tasks, and recent changes.
- **Search:** search tasks, goals, and habits together from the top bar. Press Enter to see results; Command-F or Control-F focuses search.
- **Tasks:** add, edit, delete, complete/reopen, search, priority and deadline views, suggested work order, prerequisites, and goal links.
- **Goals:** goals and nested subgoals, rename, complete/reopen a subtree, progress, and linked-task progress/details.
- **Schedule:** add/edit/delete activities, browse dates and a month calendar, see task deadlines and overlapping activities, and preview/accept an automatic task plan. Existing task blocks are kept; repeated planning does not duplicate them.
- **Habits:** add, rename, delete, historical check-ins and undo, current/best streaks, weekly completion, and history.
- **Analytics:** current task/goal completion and actual habit check-ins over the last seven days.
- **Settings:** edit your profile name/subtitle, view the saved-file location, save, and refresh.

Each successful change saves automatically. The **Save** button retries saving if needed; closing saves any remaining changes. A failed save leaves the window open and retains changes in memory. **Refresh** redraws the current in-memory data without discarding unsaved changes.

Use one app window at a time. Before saving, the app checks whether the file changed outside that window and refuses to overwrite a newer version. Closing an unchanged window does not write its old copy. This check does not merge edits or support simultaneous writes from multiple processes.

Data is stored in `data/smartlife.json`, relative to this project rather than the terminal's working directory. This folder is ignored by Git. Damaged files are preserved as uniquely named `.bak` copies, and the app reports the recovery. Unreadable files prevent startup rather than being replaced.

## Organization

```text
smart-life/
├── main.py                 # Application entry point
├── core/                   # Teammates' functional modules
│   ├── models.py           # Sarah's shared data models
│   ├── storage.py          # JSON storage
│   ├── tasks/              # Task manager and dependency graph
│   ├── goals/              # Goals and goal tree
│   ├── habits/             # Habits and habit tracker
│   └── schedule/           # Scheduler, time blocks, calendar logic, planner
├── ui/                     # App shell, feature screens, and shared dialogs
├── tests/
│   ├── sarah/              # Sarah's original functional tests
│   ├── safina/             # Safina's original functional tests
│   └── test_*.py           # App, UI, and saved-data tests
└── data/                   # Local saved data; ignored by Git
```

`ui/app.py` opens the window, creates the four managers, and loads/saves data. Each feature file handles its own screen and calls the corresponding manager directly. `ui/theme.py` supplies colors, fonts, rounded cards, and icons; `ui/shell.py` handles navigation, search, and the profile sidebar. `ui/common.py` contains buttons, tables, selection, forms, and text dialogs.

Profile settings and the last 50 UI changes are stored in a separate `ui` section of the same JSON file. Existing saved files without that section still load normally. Dashboard statistics come from the managers; recent updates record changes made through the interface.

Task form validation lives in `ui/tasks.py`; calendar display and planning conversions live in `ui/calendar.py` and `ui/planner.py`. Existing saved data remains in the project's `data/smartlife.json`.

The folders use ordinary imports without `__init__.py` files or extra package setup.

## Original modules

Imported from the fetched branch versions:

- `sarah-task-engine` at `05ea5f8`: `models.py`, `dependencies.py`, `task_manager.py`, `planner.py`, `storage.py`.
- `safina` at `e70a964`: `goals.py`, `goal_tree.py`, `habits.py`, `habit_tracker.py`, `schedule_item.py`, `scheduler.py`, `calendar_logic.py`.

All 12 functional modules are retained under `core/`. Their function signatures and logic are unchanged; import paths and formatting match the project organization. Python files use four-space indentation and consistent line wrapping. Sarah's alternate model classes and whole-app storage helpers are retained. The app reads JSON once at startup, restores each manager with `from_dict`, and saves through Sarah's `Storage.save`.

Safina's original `calendar_view.py` and its UI-specific stub test are replaced by the new native-themed calendar and real Tkinter workflow tests. Generated bytecode and IDE files are excluded.

Deleting a goal unlinks its tasks, including tasks linked to removed subgoals. Deleting a task preserves its scheduled activities and clears their task links. Goal/subgoal progress and linked-task progress are shown separately; neither silently changes the other.

## Tests

Run each test folder:

```sh
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m unittest discover -s tests/sarah -v
.venv/bin/python -m unittest discover -s tests/safina -v
```

The UI tests require a graphical desktop and use temporary data files. They cover real forms, selection, validation, dependencies, goal links, check-ins, calendar events, planning, persistence, and failed saves.

## Original project diagrams

<img width="953" height="581" alt="SmartLife project diagram" src="https://github.com/user-attachments/assets/d9dd01b7-b517-4cf1-8405-b451b914b3c5" />
<img width="808" height="573" alt="SmartLife project diagram" src="https://github.com/user-attachments/assets/8f6e7656-c623-4392-8559-d2b02b398222" />
