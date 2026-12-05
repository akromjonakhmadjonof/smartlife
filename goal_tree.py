"""
goal_tree.py - GoalTree (Safina)

The Goal class itself lives in goals.py.

Goals are stored in a TREE:
  - GoalTree.roots is the list of top-level goals.
  - Each Goal has a `children` list of sub-goals, which can have their own sub-goals.

Methods marked "PROPOSED ADDITION" are not in Sarah's class diagram. We need them
because the GUI must be able to rename a goal and mark a goal as not completed.
"""
from goals import Goal


class GoalTree:
    def __init__(self):
        self.roots = []  # list of top-level Goal objects

    # ------------------------------------------------------------------
    # Helpers (depth-first search)
    # ------------------------------------------------------------------
    def _path_to(self, goal_id):
        """Return [root, ..., goal] for the goal with this id, or [] if it does not exist."""
        for root in self.roots:
            path = self._search(root, goal_id)
            if path:
                return path
        return []

    def _search(self, goal, goal_id):
        """Depth-first search below `goal`. Returns the path from `goal` down to the match."""
        if goal.id == goal_id:
            return [goal]
        for child in goal.children:
            path = self._search(child, goal_id)
            if path:
                return [goal] + path
        return []

    def _update_ancestors(self, path):
        """After a change, fix the `completed` flag of every ancestor of path[-1].
        A parent is completed only when ALL of its children are completed."""
        for ancestor in reversed(path[:-1]):  # nearest parent first, then up to the root
            if ancestor.children:  # a parent with no children left keeps its own flag
                ancestor.completed = all(child.completed for child in ancestor.children)

    @staticmethod
    def _clean_title(title):
        if not isinstance(title, str) or not title.strip():
            raise ValueError("Goal title cannot be empty.")
        return title.strip()

    def _set_subtree(self, goal, value):
        """Set completed=value on a goal and on every goal below it."""
        goal.completed = value
        for child in goal.children:
            self._set_subtree(child, value)

    # ------------------------------------------------------------------
    # Methods from Sarah's class diagram
    # ------------------------------------------------------------------
    def add_goal(self, title, parent_id=None):
        """Add a top-level goal (parent_id=None) or a sub-goal. Returns the new Goal."""
        title = self._clean_title(title)
        if parent_id is None:
            parent_path = []
        else:
            parent_path = self._path_to(parent_id)
            if not parent_path:
                raise ValueError("Parent goal not found.")
        goal = Goal(title)
        while self.find(goal.id) is not None:  # extremely unlikely, but ids must be unique
            goal = Goal(title)
        if parent_path:
            parent_path[-1].children.append(goal)
            # The parent now has a new unfinished sub-goal, so it (and its parents) are not done.
            self._update_ancestors(parent_path + [goal])
        else:
            self.roots.append(goal)
        return goal

    def remove_goal(self, goal_id):
        """Remove a goal together with all of its sub-goals."""
        path = self._path_to(goal_id)
        if not path:
            raise ValueError("Goal not found.")
        goal = path[-1]
        holder = path[-2].children if len(path) > 1 else self.roots
        holder.remove(goal)
        # The parents lost a child, so their completed flags may change.
        self._update_ancestors(path)

    def find(self, goal_id):
        """Return the Goal with this id, or None."""
        path = self._path_to(goal_id)
        return path[-1] if path else None

    def complete_goal(self, goal_id):
        """Mark a goal AND all of its sub-goals as completed."""
        path = self._path_to(goal_id)
        if not path:
            raise ValueError("Goal not found.")
        self._set_subtree(path[-1], True)
        self._update_ancestors(path)

    def progress(self, goal_id):
        """Progress of a goal from 0.0 to 100.0.
        - A goal with no sub-goals: 100 if completed, otherwise 0.
        - A goal with sub-goals: the AVERAGE of its children's progress (calculated recursively)."""
        goal = self.find(goal_id)
        if goal is None:
            raise ValueError("Goal not found.")
        return self._progress(goal)

    def _progress(self, goal):
        if not goal.children:
            return 100.0 if goal.completed else 0.0
        total = 0.0
        for child in goal.children:
            total += self._progress(child)  # children first (post-order)
        return total / len(goal.children)

    def traverse(self):
        """Depth-first, parent-before-children walk of the whole tree.
        Returns a list of (goal, depth) pairs; depth 0 = top level. The GUI indents by depth."""
        result = []
        self._walk(self.roots, 0, result)
        return result

    def _walk(self, goals, depth, result):
        for goal in goals:
            result.append((goal, depth))                  # visit the parent first
            self._walk(goal.children, depth + 1, result)  # then its sub-goals

    # ------------------------------------------------------------------
    # PROPOSED ADDITIONS (not in Sarah's diagram)
    # ------------------------------------------------------------------
    def edit_goal(self, goal_id, title):
        """PROPOSED ADDITION: rename a goal. Returns the Goal."""
        goal = self.find(goal_id)
        if goal is None:
            raise ValueError("Goal not found.")
        goal.title = self._clean_title(title)
        return goal

    def uncomplete_goal(self, goal_id):
        """PROPOSED ADDITION: mark a goal AND all of its sub-goals as NOT completed."""
        path = self._path_to(goal_id)
        if not path:
            raise ValueError("Goal not found.")
        self._set_subtree(path[-1], False)
        self._update_ancestors(path)

    # ------------------------------------------------------------------
    # Saving and loading (JSON-compatible)
    # ------------------------------------------------------------------
    def to_dict(self):
        """List of top-level goal dicts (each one contains its children). Matches "goals": [...]"""
        return [root.to_dict() for root in self.roots]

    @classmethod
    def from_dict(cls, data):
        """Rebuild the tree from to_dict() data. Raises ValueError if the data is damaged
        (bad structure, empty title, or the same goal id used twice)."""
        tree = cls()
        if data is None:
            return tree
        if not isinstance(data, list):
            raise ValueError("Saved goals must be a list.")
        for item in data:
            tree.roots.append(Goal.from_dict(item))
        seen = set()
        for goal, _ in tree.traverse():
            if goal.id in seen:
                raise ValueError(f"Saved goals use the id '{goal.id}' more than once.")
            seen.add(goal.id)
        for root in tree.roots:
            tree._fix_flags(root)  # old or hand-edited files may have a wrong parent flag
        return tree

    def _fix_flags(self, goal):
        """Make every parent's `completed` flag agree with its children (children first)."""
        for child in goal.children:
            self._fix_flags(child)
        if goal.children:
            goal.completed = all(child.completed for child in goal.children)
