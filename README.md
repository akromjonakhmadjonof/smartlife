# SmartLife: Task Engine
 
A desktop productivity app built in Python and Tkinter for CMPSC 462 (Data Structures) at Penn State.
 
This branch holds the task engine: it stores tasks, finds the most urgent one, tracks which tasks depend on others, plans tasks into free time, and saves everything to a JSON file.
 
## Files
 
| File | What it does |
| --- | --- |
| `models.py` | Data classes: `Task`, `Goal`, `ScheduleItem`, `Habit` |
| `task_manager.py` | Add, edit, delete, search and complete tasks (hash map + priority queue) |
| `dependencies.py` | Which tasks must be done first (directed graph, cycle check, topological sort) |
| `planner.py` | Auto-schedule: fits tasks into a day's free time |
| `storage.py` | Saves and loads all data as one JSON file |
| `tests/` | Unit tests for every file above |
 
## Data structures
 
- **Hash map** (`dict`): find any task by its ID in O(1)
- **Priority queue** (`heapq` min-heap): most urgent task on top, O(log n) to add
- **Directed graph** (adjacency lists): task dependencies; DFS blocks loops, Kahn's algorithm gives a work order
 
## Requirements
 
Python 3.10 or newer. No extra packages are needed.
 
## Run the tests
 
From this folder:
 
```sh
python3 -m unittest discover -s tests
```
 
## The full app
 
The complete app, with Safina's goals, schedule and habits and Akromjon's interface, is on the `main` branch. Run it with `python3 main.py`.
 
## Team
 
- **Sarah:** task engine, planner, storage
- **Safina:** goals, scheduler, habits, calendar
- **Akromjon:** user interface and combining the code
