# SmartLife

SmartLife is a desktop planner built with Python and Tkinter. It brings tasks, goals, habits, and daily schedules into one app so you can organize your work and track your progress.

Your information is saved locally on your computer. No account, API key, or database server is needed.

[GitHub repository](https://github.com/akromjonakhmadjonof/smartlife)

## Features

| Page | What you can do |
| --- | --- |
| Dashboard | View your calendar, check off tasks, see progress, and review recent changes. |
| Tasks | Add, edit, delete, complete, and reopen tasks. Set priorities and deadlines, add prerequisites, and link tasks to goals. |
| Goals | Create goals and subgoals, update their status, and view progress and linked tasks. |
| Habits | Record check-ins for today or an earlier date, undo check-ins, and view history and streaks. |
| Schedule | Manage activities, view task deadlines, check overlapping activities, and preview an automatic daily plan. |
| Analytics | View task and goal completion and habit check-ins from the last seven days. |
| Settings | Change your profile name and subtitle, view the saved-file location, and save or refresh the app. |

The search bar finds tasks, goals, and habits. Press **Enter** to search, or use **Command + F** on macOS or **Ctrl + F** on Windows/Linux to focus the search bar.

## Requirements

- Python **3.10 or later**.
- Tkinter installed for the Python interpreter you use.
- A graphical desktop to display the app.
- Enough screen space for the minimum window size of **1260 × 820**.

The app uses Python's standard library. There are no third-party packages to install with `pip`.

## Download the project

### Option 1: Download a ZIP

1. Open the [SmartLife repository](https://github.com/akromjonakhmadjonof/smartlife).
2. Click the green **Code** button, then **Download ZIP**.
3. Extract the ZIP file.
4. Open the extracted folder, usually named `smartlife-main`.

Run the app from the extracted folder, not from inside the ZIP file.

### Option 2: Clone with Git

If Git is installed, open a terminal and run:

```sh
git clone https://github.com/akromjonakhmadjonof/smartlife.git
cd smartlife
```

Both options give you the project files, including `main.py`, `core/`, and `ui/`.

## Run the app

Install Python from [python.org](https://www.python.org/downloads/) if it is not already installed. Open a terminal in the project folder containing `main.py`.

### Windows

Check Python and Tkinter:

```powershell
py --version
py -m tkinter
```

The second command should open a small Tkinter test window. Close it, then start SmartLife:

```powershell
py main.py
```

If your installation uses `python` instead of `py`, use `python` in these commands.

### macOS or Linux

Check Python and Tkinter:

```sh
python3 --version
python3 -m tkinter
```

Close the Tkinter test window, then start SmartLife:

```sh
python3 main.py
```

If Tkinter is missing, see the troubleshooting section below.

### Run in PyCharm

1. Open the downloaded or cloned project folder in PyCharm.
2. Select a Python 3.10 or later interpreter with Tkinter available.
3. Open `main.py`.
4. Right-click the file and select **Run 'main'**.

A virtual environment is optional because the project has no third-party dependencies. If you use one, run the app with that environment's Python interpreter.

## First steps

The app starts empty on the first launch. It does not add sample tasks or habits.

1. Open **Goals** and create a goal, such as “Finish the course project.”
2. Open **Tasks**, click **Add**, and enter a task. You can choose a priority, deadline, estimated duration, and linked goal.
3. Open **Schedule** to add activities. Use **Plan day** to preview where unfinished tasks can fit, then select **Accept plan** to add them.
4. Open **Habits** to create a habit and record a check-in.
5. Return to **Dashboard** or **Analytics** to see your progress.

### Input formats and behavior

- Dates use `YYYY-MM-DD`, for example `2026-12-13`.
- Activity times use 24-hour `HH:MM`, for example `14:30`.
- Task priorities range from **1 (highest)** to **5 (lowest)**.
- Estimated task duration is entered in minutes and must be greater than zero.
- A task's due date is optional.
- Task prerequisites must be completed before the dependent task can be completed. Dependency loops are rejected.
- Planning preserves existing task blocks and avoids adding them again. A preview only changes the schedule after you accept it.
- Goal/subgoal progress and linked-task progress are shown separately.
- Deleting a goal keeps its tasks and removes their goal links. Deleting a task keeps its scheduled activities and clears their task links.

## Saving your data

Changes save automatically. Data is stored in this file inside the project folder:

```text
data/smartlife.json
```

The file contains tasks, goals, habits, schedules, profile settings, and up to 50 recent interface changes. Its location is based on the project folder, so starting the app from a different terminal directory does not change where it saves.

- Closing the app saves any remaining changes.
- If saving fails, the app keeps your changes in memory and displays an error. Keep the window open and use **Save** in Settings to retry after fixing the problem.
- **Refresh** redraws the current data. It does not reload the file or discard unsaved changes.
- Damaged saved data is preserved in a uniquely named `.bak` file, and the app shows a recovery warning.
- If the saved file cannot be accessed, the app stops startup instead of replacing it.

Use one app window at a time. The app checks for outside changes before saving and refuses to overwrite a changed file. It does not merge changes from multiple windows.

To back up your information, close the app and copy `data/smartlife.json` to a safe location. If you move to a new project copy, keep that file in its `data/` folder. The `data/` folder is ignored by Git and is not included in a fresh download.

## Project structure

```text
smartlife/
├── main.py                  # Starts the application
├── core/
│   ├── models.py            # Shared data models
│   ├── storage.py           # JSON storage helpers
│   ├── tasks/               # Task manager and dependency graph
│   ├── goals/               # Goals and goal tree
│   ├── habits/              # Habits and check-in tracking
│   └── schedule/            # Scheduling, calendar logic, and planning
├── ui/
│   ├── app.py               # Main application and save/load handling
│   ├── shell.py             # Navigation, search bar, and profile area
│   ├── dashboard.py         # Dashboard
│   ├── tasks.py             # Task screen and forms
│   ├── goals.py             # Goal screen and forms
│   ├── habits.py            # Habit screen and forms
│   ├── schedule.py          # Schedule screen
│   ├── calendar.py          # Calendar window
│   ├── planner.py           # Planning window and module connections
│   ├── analytics.py         # Progress displays
│   ├── settings.py          # Profile and save controls
│   ├── common.py            # Shared forms, tables, and dialogs
│   └── theme.py             # Colors, fonts, and drawing helpers
├── tests/
│   ├── sarah/               # Task, dependency, planner, and storage tests
│   ├── safina/              # Goal, habit, schedule, and calendar tests
│   └── test_*.py            # Application, interface, and integration tests
└── data/                    # Created when data is saved; ignored by Git
```

`SmartLifeApp` creates the managers and pages. Each feature page calls the corresponding manager. Shared interface helpers keep forms and styling consistent across the app.

## Run the tests

From the project folder, run all three commands to cover the application and both sets of module tests.

On macOS or Linux:

```sh
python3 -m unittest discover -s tests -v
python3 -m unittest discover -s tests/sarah -v
python3 -m unittest discover -s tests/safina -v
```

On Windows:

```powershell
py -m unittest discover -s tests -v
py -m unittest discover -s tests/sarah -v
py -m unittest discover -s tests/safina -v
```

Use the same Python interpreter that runs the app. The interface tests require a graphical desktop and use temporary data files. They cover forms, validation, navigation, dependencies, goal links, check-ins, calendar events, planning, persistence, and failed saves.

## Troubleshooting

| Problem | What to check |
| --- | --- |
| `python3`, `python`, or `py` is not found | Install Python and reopen your terminal. Use the command available for your installation. |
| `No module named tkinter` or `_tkinter` | Install Tkinter for the interpreter you are using. On Windows/macOS, check your Python installer's Tcl/Tk support. On Ubuntu/Debian with system Python, install it with `sudo apt install python3-tk`. |
| `main.py` cannot be found | Open a terminal in the extracted project folder. Check that `main.py`, `core/`, and `ui/` are there. |
| The app cannot open a window or reports a display error | Run it in a graphical desktop session. A terminal-only server does not provide the display Tkinter needs. |
| The window does not fit | The app requires a minimum window size of 1260 × 820. Check your screen resolution and display scaling. |
| Changes cannot be saved | Check write permission for the project folder. If the file changed outside the app, preserve both versions before resolving the conflict. |
| Fonts look different | The app uses Inter when available, then falls back to Helvetica Neue or Arial. No custom font installation is required. |

## Team contributions

| Member | Main contribution |
| --- | --- |
| Sarah | Task management, dependencies, shared models, planning functions, and storage. |
| Safina | Goals, habits, scheduling, and calendar logic. |
| Akromjon | Tkinter interface, shared styling, dashboard, module integration, and application testing. |

## Original design diagrams

These diagrams show the original project design. The current interface also includes separate page and helper classes.

<img width="953" height="581" alt="SmartLife original class diagram" src="https://github.com/user-attachments/assets/d9dd01b7-b517-4cf1-8405-b451b914b3c5" />

<img width="808" height="573" alt="SmartLife original data structure diagram" src="https://github.com/user-attachments/assets/8f6e7656-c623-4392-8559-d2b02b398222" />
