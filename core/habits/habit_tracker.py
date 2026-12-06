"""
habit_tracker.py - HabitTracker (Safina)

The Habit class itself lives in habits.py.

Data structures (from Sarah's data structure design):
    habits: dict   habit id -> Habit
    Habit.completed_dates: SET of 'YYYY-MM-DD' strings (a set cannot hold the same day twice)

Methods marked "PROPOSED ADDITION" are not in Sarah's class diagram (see the docs).
"""

from datetime import date, datetime, timedelta

from core.habits.habits import Habit


def get_today():
    """Today's date. Kept in its own function so the unit tests can replace it with a
    fixed date (unittest.mock.patch) and never depend on the real calendar day."""
    return date.today()


def _parse_day(value):
    """None -> today. A date object or 'YYYY-MM-DD' text -> a date object."""
    if value is None:
        return get_today()
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return datetime.strptime(value.strip(), "%Y-%m-%d").date()
        except ValueError:
            pass
    raise ValueError(f"'{value}' is not a valid date. Use YYYY-MM-DD.")


class HabitTracker:
    def __init__(self):
        self.habits = {}  # dict: habit id -> Habit

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _get(self, habit_id):
        if not isinstance(habit_id, str) or habit_id not in self.habits:
            raise ValueError("Habit not found.")
        return self.habits[habit_id]

    def _clean_name(self, name, ignore_id=None):
        """Check the name (not empty, not used by another habit). Returns the cleaned name."""
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Habit name cannot be empty.")
        name = name.strip()
        for habit in self.habits.values():
            if habit.id != ignore_id and habit.name.lower() == name.lower():
                raise ValueError("That habit already exists.")
        return name

    # ------------------------------------------------------------------
    # Methods from Sarah's class diagram
    # ------------------------------------------------------------------
    def add_habit(self, name):
        """Create a habit. Returns the new Habit."""
        habit = Habit(self._clean_name(name))
        while habit.id in self.habits:  # extremely unlikely, but ids must be unique
            habit = Habit(habit.name)
        self.habits[habit.id] = habit
        return habit

    def remove_habit(self, habit_id):
        self._get(habit_id)
        del self.habits[habit_id]

    def check_in(self, habit_id, day=None):
        """Mark the habit as done on a day (default: today).
        Returns True if the day was added, False if it was already recorded."""
        habit = self._get(habit_id)
        the_day = _parse_day(day)
        if the_day > get_today():
            raise ValueError("Cannot check in on a future date.")
        key = the_day.isoformat()
        if key in habit.completed_dates:
            return False  # a set would ignore it anyway, so the streak cannot grow twice
        habit.completed_dates.add(key)
        return True

    def current_streak(self, habit_id):
        """Number of consecutive completed days ending today.
        If today is not done yet but yesterday is, the streak is still alive
        (today is not over), so we start counting from yesterday."""
        dates = self._get(habit_id).completed_dates
        today = get_today()
        if today.isoformat() in dates:
            day = today
        elif (today - timedelta(days=1)).isoformat() in dates:
            day = today - timedelta(days=1)
        else:
            return 0
        streak = 0
        while day.isoformat() in dates:  # one set lookup per day, stepping backwards
            streak += 1
            day -= timedelta(days=1)
        return streak

    def longest_streak(self, habit_id):
        """Longest run of consecutive completed days anywhere in the history."""
        days = sorted(
            datetime.strptime(d, "%Y-%m-%d").date() for d in self._get(habit_id).completed_dates
        )
        best = 0
        run = 0
        previous = None
        for day in days:
            if previous is not None and (day - previous).days == 1:
                run += 1  # continues the run
            else:
                run = 1  # a gap (or the first day) starts a new run
            best = max(best, run)
            previous = day
        return best

    # ------------------------------------------------------------------
    # PROPOSED ADDITIONS (not in Sarah's diagram)
    # ------------------------------------------------------------------
    def rename_habit(self, habit_id, new_name):
        """PROPOSED ADDITION: change a habit's name. Returns the Habit."""
        habit = self._get(habit_id)
        habit.name = self._clean_name(new_name, ignore_id=habit_id)
        return habit

    def undo_check_in(self, habit_id, day=None):
        """PROPOSED ADDITION: remove a completed day (default: today).
        Returns True if it was removed, False if that day was not recorded."""
        habit = self._get(habit_id)
        key = _parse_day(day).isoformat()
        if key in habit.completed_dates:
            habit.completed_dates.remove(key)
            return True
        return False

    def get_history(self, habit_id):
        """PROPOSED ADDITION: all completed days as a sorted list of 'YYYY-MM-DD' text."""
        return sorted(self._get(habit_id).completed_dates)

    def progress(self, habit_id, days=7):
        """PROPOSED ADDITION: percent (0 to 100) of the last `days` days, including today,
        that were completed. Example: done on 5 of the last 7 days -> 71.4"""
        if not isinstance(days, int) or isinstance(days, bool) or days < 1:
            raise ValueError("days must be a whole number of at least 1.")
        dates = self._get(habit_id).completed_dates
        today = get_today()
        done = 0
        for back in range(days):
            if (today - timedelta(days=back)).isoformat() in dates:
                done += 1
        return done * 100.0 / days

    # ------------------------------------------------------------------
    # Saving and loading (JSON-compatible)
    # ------------------------------------------------------------------
    def to_dict(self):
        """List of habit dicts (sets are saved as sorted lists). Matches "habits": [...]"""
        return [habit.to_dict() for habit in self.habits.values()]

    @classmethod
    def from_dict(cls, data):
        """Rebuild the tracker. Dates are checked and the lists become sets again.
        Raises ValueError for damaged data (bad date, empty name, duplicate id or name)."""
        tracker = cls()
        if data is None:
            return tracker
        if not isinstance(data, list):
            raise ValueError("Saved habits must be a list.")
        for item in data:
            habit = Habit.from_dict(item)
            habit.name = tracker._clean_name(habit.name)  # also rejects duplicate names
            habit.completed_dates = {_parse_day(d).isoformat() for d in habit.completed_dates}
            if habit.id in tracker.habits:
                raise ValueError(f"Saved habits use the id '{habit.id}' more than once.")
            tracker.habits[habit.id] = habit
        return tracker
