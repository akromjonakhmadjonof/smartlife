
from datetime import date, datetime, timedelta

from habits import Habit


def get_today():
   
    return date.today()


def _parse_day(value):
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
        self.habits = {}  
        

    # Helpers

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

    
    # Methods 

    def add_habit(self, name):
        """Create a habit. Returns the new Habit."""
        habit = Habit(self._clean_name(name))
        while habit.id in self.habits:  
            habit = Habit(habit.name)
        self.habits[habit.id] = habit
        return habit

    def remove_habit(self, habit_id):
        self._get(habit_id)
        del self.habits[habit_id]

    def check_in(self, habit_id, day=None):
        
        habit = self._get(habit_id)
        the_day = _parse_day(day)
        if the_day > get_today():
            raise ValueError("Cannot check in on a future date.")
        key = the_day.isoformat()
        if key in habit.completed_dates:
            return False  
        habit.completed_dates.add(key)
        return True

    def current_streak(self, habit_id):
        dates = self._get(habit_id).completed_dates
        today = get_today()
        if today.isoformat() in dates:
            day = today
        elif (today - timedelta(days=1)).isoformat() in dates:
            day = today - timedelta(days=1)
        else:
            return 0
        streak = 0
        while day.isoformat() in dates:  
            streak += 1
            day -= timedelta(days=1)
        return streak

    def longest_streak(self, habit_id):
        days = sorted(datetime.strptime(d, "%Y-%m-%d").date()
                      for d in self._get(habit_id).completed_dates)
        best = 0
        run = 0
        previous = None
        for day in days:
            if previous is not None and (day - previous).days == 1:
                run += 1      
            else:
                run = 1       
            best = max(best, run)
            previous = day
        return best

    
    def rename_habit(self, habit_id, new_name):
        """PROPOSED ADDITION: change a habit's name. Returns the Habit."""
        habit = self._get(habit_id)
        habit.name = self._clean_name(new_name, ignore_id=habit_id)
        return habit

    def undo_check_in(self, habit_id, day=None):
        habit = self._get(habit_id)
        key = _parse_day(day).isoformat()
        if key in habit.completed_dates:
            habit.completed_dates.remove(key)
            return True
        return False

    def get_history(self, habit_id):
        return sorted(self._get(habit_id).completed_dates)

    def progress(self, habit_id, days=7):
        if not isinstance(days, int) or isinstance(days, bool) or days < 1:
            raise ValueError("days must be a whole number of at least 1.")
        dates = self._get(habit_id).completed_dates
        today = get_today()
        done = 0
        for back in range(days):
            if (today - timedelta(days=back)).isoformat() in dates:
                done += 1
        return done * 100.0 / days

    # Saving and loading (JSON-compatible)
    def to_dict(self):
        return [habit.to_dict() for habit in self.habits.values()]

    @classmethod
    def from_dict(cls, data):
        tracker = cls()
        if data is None:
            return tracker
        if not isinstance(data, list):
            raise ValueError("Saved habits must be a list.")
        for item in data:
            habit = Habit.from_dict(item)
            habit.name = tracker._clean_name(habit.name)  
            habit.completed_dates = {_parse_day(d).isoformat() for d in habit.completed_dates}
            if habit.id in tracker.habits:
                raise ValueError(f"Saved habits use the id '{habit.id}' more than once.")
            tracker.habits[habit.id] = habit
        return tracker
