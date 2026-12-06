import json
import unittest

from core.goals.goal_tree import GoalTree


class TestGoalTree(unittest.TestCase):
    def setUp(self):
        # The example from the project description:
        # Finish Fall Semester
        #   Pass CMPSC 462
        #     Complete SmartLife
        #     Study for the final
        #   Complete other courses
        #     Submit assignments
        #     Prepare for exams
        self.tree = GoalTree()
        self.fall = self.tree.add_goal("Finish Fall Semester")
        self.cs = self.tree.add_goal("Pass CMPSC 462", self.fall.id)
        self.project = self.tree.add_goal("Complete SmartLife", self.cs.id)
        self.final = self.tree.add_goal("Study for the final", self.cs.id)
        self.others = self.tree.add_goal("Complete other courses", self.fall.id)
        self.assignments = self.tree.add_goal("Submit assignments", self.others.id)
        self.exams = self.tree.add_goal("Prepare for exams", self.others.id)

    # ---------- creating and finding ----------
    def test_add_and_find(self):
        self.assertIs(self.tree.find(self.project.id), self.project)
        self.assertEqual(len(self.tree.roots), 1)
        self.assertEqual(len(self.fall.children), 2)

    def test_multiple_levels_of_subgoals(self):
        deep = self.tree.add_goal("Write the report", self.project.id)
        deeper = self.tree.add_goal("Write the abstract", deep.id)
        self.assertIs(self.tree.find(deeper.id), deeper)
        depths = {g.title: d for g, d in self.tree.traverse()}
        self.assertEqual(depths["Write the abstract"], 4)

    def test_find_missing_returns_none(self):
        self.assertIsNone(self.tree.find("nope"))
        self.assertIsNone(self.tree.find(None))

    def test_ids_are_unique(self):
        ids = [g.id for g, _ in self.tree.traverse()]
        self.assertEqual(len(ids), len(set(ids)))

    def test_empty_title_rejected(self):
        for bad in ["", "   ", None, 5]:
            with self.assertRaises(ValueError):
                self.tree.add_goal(bad)

    def test_title_is_trimmed(self):
        self.assertEqual(self.tree.add_goal("  Read  ").title, "Read")

    def test_missing_parent_rejected(self):
        with self.assertRaises(ValueError):
            self.tree.add_goal("Orphan", "missing-id")
        self.assertEqual(len(self.tree.traverse()), 7)  # nothing was added

    # ---------- editing ----------
    def test_edit_goal(self):
        self.tree.edit_goal(self.project.id, "Finish SmartLife")
        self.assertEqual(self.tree.find(self.project.id).title, "Finish SmartLife")

    def test_edit_goal_invalid(self):
        with self.assertRaises(ValueError):
            self.tree.edit_goal("missing", "New title")
        with self.assertRaises(ValueError):
            self.tree.edit_goal(self.project.id, "  ")
        self.assertEqual(self.project.title, "Complete SmartLife")

    # ---------- removing ----------
    def test_remove_goal_removes_subtree(self):
        self.tree.remove_goal(self.cs.id)
        self.assertIsNone(self.tree.find(self.cs.id))
        self.assertIsNone(self.tree.find(self.project.id))
        self.assertIsNone(self.tree.find(self.final.id))
        self.assertEqual(len(self.fall.children), 1)

    def test_remove_root(self):
        self.tree.remove_goal(self.fall.id)
        self.assertEqual(self.tree.roots, [])
        self.assertEqual(self.tree.traverse(), [])

    def test_remove_missing_goal(self):
        with self.assertRaises(ValueError):
            self.tree.remove_goal("missing")

    def test_remove_unfinished_child_can_complete_parent(self):
        self.tree.complete_goal(self.project.id)
        self.assertFalse(self.cs.completed)
        self.tree.remove_goal(self.final.id)  # the only unfinished child is gone
        self.assertTrue(self.cs.completed)

    def test_remove_last_child_keeps_parent_flag(self):
        self.tree.remove_goal(self.project.id)
        self.tree.remove_goal(self.final.id)  # CS has no children left: it is a leaf again
        self.assertEqual(self.cs.children, [])
        self.assertEqual(self.tree.progress(self.cs.id), 0.0)

    # ---------- completing ----------
    def test_complete_parent_completes_all_children(self):
        self.tree.complete_goal(self.cs.id)
        self.assertTrue(self.project.completed and self.final.completed)
        self.assertEqual(self.tree.progress(self.cs.id), 100.0)

    def test_complete_all_children_completes_parents(self):
        self.tree.complete_goal(self.project.id)
        self.tree.complete_goal(self.final.id)
        self.assertTrue(self.cs.completed)
        self.assertFalse(self.fall.completed)  # "Complete other courses" is still open
        self.tree.complete_goal(self.others.id)
        self.assertTrue(self.fall.completed)

    def test_uncomplete_goal(self):
        self.tree.complete_goal(self.fall.id)
        self.assertEqual(self.tree.progress(self.fall.id), 100.0)
        self.tree.uncomplete_goal(self.final.id)
        self.assertFalse(self.final.completed)
        self.assertFalse(self.cs.completed)  # a parent cannot stay completed
        self.assertFalse(self.fall.completed)
        self.assertTrue(self.project.completed)
        self.assertEqual(self.tree.progress(self.cs.id), 50.0)

    def test_uncomplete_parent_resets_subtree(self):
        self.tree.complete_goal(self.cs.id)
        self.tree.uncomplete_goal(self.cs.id)
        self.assertFalse(self.project.completed or self.final.completed)

    def test_complete_and_uncomplete_missing(self):
        with self.assertRaises(ValueError):
            self.tree.complete_goal("missing")
        with self.assertRaises(ValueError):
            self.tree.uncomplete_goal("missing")

    def test_adding_subgoal_reopens_completed_parent(self):
        self.tree.complete_goal(self.cs.id)
        self.assertTrue(self.fall.completed is False)
        self.tree.add_goal("Practice exam", self.cs.id)
        self.assertFalse(self.cs.completed)
        self.assertEqual(self.tree.progress(self.cs.id), 200.0 / 3)

    # ---------- progress ----------
    def test_progress_leaf(self):
        self.assertEqual(self.tree.progress(self.project.id), 0.0)
        self.tree.complete_goal(self.project.id)
        self.assertEqual(self.tree.progress(self.project.id), 100.0)

    def test_progress_nested_average(self):
        self.tree.complete_goal(self.project.id)  # CS = (100 + 0) / 2 = 50
        self.assertEqual(self.tree.progress(self.cs.id), 50.0)
        self.assertEqual(self.tree.progress(self.others.id), 0.0)
        self.assertEqual(self.tree.progress(self.fall.id), 25.0)  # (50 + 0) / 2
        self.tree.complete_goal(self.assignments.id)  # Others = (100 + 0) / 2 = 50
        self.assertEqual(self.tree.progress(self.fall.id), 50.0)  # (50 + 50) / 2

    def test_progress_three_levels(self):
        deep = self.tree.add_goal("Write the report", self.project.id)
        self.tree.add_goal("Draw diagrams", self.project.id)
        self.tree.complete_goal(deep.id)
        # project = (100 + 0) / 2 = 50 ; CS = (50 + 0) / 2 = 25 ; Fall = (25 + 0) / 2 = 12.5
        self.assertEqual(self.tree.progress(self.project.id), 50.0)
        self.assertEqual(self.tree.progress(self.cs.id), 25.0)
        self.assertEqual(self.tree.progress(self.fall.id), 12.5)

    def test_progress_averages_children_not_leaves(self):
        # Documents our chosen rule: every child counts equally, however big its subtree is.
        tree = GoalTree()
        top = tree.add_goal("Top")
        small = tree.add_goal("Small leaf", top.id)
        big = tree.add_goal("Big goal", top.id)
        for name in ("a", "b", "c"):
            tree.add_goal(name, big.id)
        tree.complete_goal(small.id)
        self.assertEqual(tree.progress(top.id), 50.0)  # 1 of 4 leaves done, but average = 50

    def test_progress_missing_goal(self):
        with self.assertRaises(ValueError):
            self.tree.progress("missing")

    # ---------- traversal ----------
    def test_traverse_order_and_depth(self):
        got = [(g.title, depth) for g, depth in self.tree.traverse()]
        self.assertEqual(
            got,
            [
                ("Finish Fall Semester", 0),
                ("Pass CMPSC 462", 1),
                ("Complete SmartLife", 2),
                ("Study for the final", 2),
                ("Complete other courses", 1),
                ("Submit assignments", 2),
                ("Prepare for exams", 2),
            ],
        )

    def test_empty_tree(self):
        empty = GoalTree()
        self.assertEqual(empty.traverse(), [])
        self.assertEqual(empty.to_dict(), [])
        self.assertIsNone(empty.find("x"))
        with self.assertRaises(ValueError):
            empty.remove_goal("x")

    # ---------- saving and loading ----------
    def test_json_round_trip_keeps_hierarchy_ids_and_flags(self):
        self.tree.complete_goal(self.project.id)
        self.tree.complete_goal(self.others.id)
        text = json.dumps(self.tree.to_dict())
        loaded = GoalTree.from_dict(json.loads(text))
        before = [(g.id, g.title, d, g.completed) for g, d in self.tree.traverse()]
        after = [(g.id, g.title, d, g.completed) for g, d in loaded.traverse()]
        self.assertEqual(before, after)
        self.assertEqual(loaded.progress(self.fall.id), self.tree.progress(self.fall.id))

    def test_loaded_tree_can_be_changed(self):
        loaded = GoalTree.from_dict(json.loads(json.dumps(self.tree.to_dict())))
        loaded.add_goal("New sub-goal", self.final.id)
        loaded.complete_goal(self.exams.id)
        self.assertEqual(len(loaded.traverse()), 8)

    def test_from_dict_none_and_empty(self):
        self.assertEqual(GoalTree.from_dict(None).roots, [])
        self.assertEqual(GoalTree.from_dict([]).roots, [])

    def test_from_dict_rejects_duplicate_ids(self):
        data = [
            {
                "id": "x",
                "title": "A",
                "completed": False,
                "children": [{"id": "x", "title": "B", "completed": False, "children": []}],
            }
        ]
        with self.assertRaises(ValueError):
            GoalTree.from_dict(data)

    def test_from_dict_rejects_damaged_data(self):
        for bad in [
            "text",
            {"a": 1},
            [5],
            [{"title": ""}],
            [{"id": "1"}],
            [{"title": "A", "children": "no"}],
        ]:
            with self.assertRaises(ValueError, msg=str(bad)):
                GoalTree.from_dict(bad)

    def test_from_dict_fixes_wrong_parent_flag(self):
        data = [
            {
                "id": "p",
                "title": "Parent",
                "completed": True,
                "children": [{"id": "c", "title": "Child", "completed": False, "children": []}],
            }
        ]
        loaded = GoalTree.from_dict(data)
        self.assertFalse(loaded.find("p").completed)
        self.assertEqual(loaded.progress("p"), 0.0)


if __name__ == "__main__":
    unittest.main()
