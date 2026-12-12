
from goals import Goal


class GoalTree:
    def __init__(self):
        self.roots = []  
      
    # Helpers (depth-first search)
    def _path_to(self, goal_id):
        for root in self.roots:
            path = self._search(root, goal_id)
            if path:
                return path
        return []

    def _search(self, goal, goal_id):
        if goal.id == goal_id:
            return [goal]
        for child in goal.children:
            path = self._search(child, goal_id)
            if path:
                return [goal] + path
        return []

    def _update_ancestors(self, path):
        
        for ancestor in reversed(path[:-1]):  
            if ancestor.children:  
                ancestor.completed = all(child.completed for child in ancestor.children)

    @staticmethod
    def _clean_title(title):
        if not isinstance(title, str) or not title.strip():
            raise ValueError("Goal title cannot be empty.")
        return title.strip()

    def _set_subtree(self, goal, value):
        goal.completed = value
        for child in goal.children:
            self._set_subtree(child, value)

   
    def add_goal(self, title, parent_id=None):
        
        title = self._clean_title(title)
        if parent_id is None:
            parent_path = []
        else:
            parent_path = self._path_to(parent_id)
            if not parent_path:
                raise ValueError("Parent goal not found.")
        goal = Goal(title)
        while self.find(goal.id) is not None: 
            goal = Goal(title)
        if parent_path:
            parent_path[-1].children.append(goal)
            
            self._update_ancestors(parent_path + [goal])
        else:
            self.roots.append(goal)
        return goal

    def remove_goal(self, goal_id):
        path = self._path_to(goal_id)
        if not path:
            raise ValueError("Goal not found.")
        goal = path[-1]
        holder = path[-2].children if len(path) > 1 else self.roots
        holder.remove(goal)
        self._update_ancestors(path)

    def find(self, goal_id):
        path = self._path_to(goal_id)
        return path[-1] if path else None

    def complete_goal(self, goal_id):
        path = self._path_to(goal_id)
        if not path:
            raise ValueError("Goal not found.")
        self._set_subtree(path[-1], True)
        self._update_ancestors(path)

    def progress(self, goal_id):
        goal = self.find(goal_id)
        if goal is None:
            raise ValueError("Goal not found.")
        return self._progress(goal)

    def _progress(self, goal):
        if not goal.children:
            return 100.0 if goal.completed else 0.0
        total = 0.0
        for child in goal.children:
            total += self._progress(child)  
        return total / len(goal.children)

    def traverse(self):
        result = []
        self._walk(self.roots, 0, result)
        return result

    def _walk(self, goals, depth, result):
        for goal in goals:
            result.append((goal, depth))                  
            self._walk(goal.children, depth + 1, result)  
          
          
    def edit_goal(self, goal_id, title):
        goal = self.find(goal_id)
        if goal is None:
            raise ValueError("Goal not found.")
        goal.title = self._clean_title(title)
        return goal

    def uncomplete_goal(self, goal_id):
        path = self._path_to(goal_id)
        if not path:
            raise ValueError("Goal not found.")
        self._set_subtree(path[-1], False)
        self._update_ancestors(path)
      

    # Saving and loading (JSON-compatible)
  
    def to_dict(self):
        return [root.to_dict() for root in self.roots]

    @classmethod
    def from_dict(cls, data):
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
            tree._fix_flags(root)  
        return tree

    def _fix_flags(self, goal):
        for child in goal.children:
            self._fix_flags(child)
        if goal.children:
            goal.completed = all(child.completed for child in goal.children)
