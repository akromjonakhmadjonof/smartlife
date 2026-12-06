"""
goals.py - Goal: one goal, which can hold sub-goals in `children` (Safina)
"""

import uuid


def _new_short_id():
    """Short random id such as 'a1b2c3d4' (same style as the data structure diagram)."""
    return uuid.uuid4().hex[:8]


class Goal:
    """One goal. A goal can have sub-goals in `children`, so goals form a tree."""

    def __init__(self, title, goal_id=None, completed=False, children=None):
        self.id = goal_id or _new_short_id()
        self.title = title
        self.completed = completed
        self.children = children if children is not None else []  # list of Goal

    def to_dict(self):
        """Turn this goal AND all of its sub-goals into plain dicts/lists (for JSON)."""
        return {
            "id": self.id,
            "title": self.title,
            "completed": self.completed,
            "children": [child.to_dict() for child in self.children],
        }

    @classmethod
    def from_dict(cls, d):
        """Rebuild a Goal (and its sub-goals) from a dict made by to_dict()."""
        if not isinstance(d, dict):
            raise ValueError("Goal data must be a dictionary.")
        title = d.get("title")
        if not isinstance(title, str) or not title.strip():
            raise ValueError("Saved goal has no valid title.")
        child_dicts = d.get("children", [])
        if not isinstance(child_dicts, list):
            raise ValueError("Saved goal 'children' must be a list.")
        children = [cls.from_dict(child) for child in child_dicts]
        return cls(title, d.get("id"), bool(d.get("completed", False)), children)
