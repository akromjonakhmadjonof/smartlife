"""Tests for models.py, dependencies.py and task_manager.py."""

import unittest
from datetime import date, time

from dependencies import CycleError, DependencyGraph
from models import Goal, Habit, ScheduleItem, Task
from task_manager import TaskManager

TODAY = date(2026, 12, 1)


class TestModels(unittest.TestCase):
    def test_task_round_trip(self):
        t = Task(id=1, title="Essay", due_date=TODAY, goal_id=4,
                 estimated_minutes=90)
        self.assertEqual(Task.from_dict(t.to_dict()), t)

    def test_other_models_round_trip(self):
        g = Goal(id=1, title="Pass 462", target_date=TODAY, progress=25.0)
        s = ScheduleItem(id=2, title="Class", day=TODAY,
                         start=time(10), end=time(11, 15), task_id=3)
        h = Habit(id=3, name="Run", completed_dates=[TODAY])
        self.assertEqual(Goal.from_dict(g.to_dict()), g)
        self.assertEqual(ScheduleItem.from_dict(s.to_dict()), s)
        self.assertEqual(Habit.from_dict(h.to_dict()), h)


class TestDependencyGraph(unittest.TestCase):
    def test_cycle_is_rejected_and_graph_unchanged(self):
        g = DependencyGraph()
        g.add_edge("a", "b")
        g.add_edge("b", "c")
        with self.assertRaises(CycleError):
            g.add_edge("c", "a")
        self.assertEqual(g.prerequisites("a"), set())

    def test_self_loop_is_rejected(self):
        with self.assertRaises(CycleError):
            DependencyGraph().add_edge(1, 1)

    def test_topological_sort_respects_edges(self):
        g = DependencyGraph()
        g.add_edge(3, 1)
        g.add_edge(1, 2)
        g.add_node(0)
        order = g.topological_sort()
        self.assertLess(order.index(3), order.index(1))
        self.assertLess(order.index(1), order.index(2))
        self.assertEqual(len(order), 4)

    def test_remove_node_removes_its_edges(self):
        g = DependencyGraph()
        g.add_edge(1, 2)
        g.remove_node(1)
        self.assertEqual(g.prerequisites(2), set())
        self.assertNotIn(1, g)


class TestTaskManagerCrud(unittest.TestCase):
    def setUp(self):
        self.tm = TaskManager()

    def test_add_and_get(self):
        t = self.tm.add_task("Read chapter 5", priority=2)
        self.assertEqual(self.tm.get_task(t.id).title, "Read chapter 5")
        self.assertEqual(t.id, 1)

    def test_empty_title_rejected(self):
        with self.assertRaises(ValueError):
            self.tm.add_task("   ")

    def test_update_and_bad_field(self):
        t = self.tm.add_task("A")
        self.tm.update_task(t.id, title="B")
        self.assertEqual(t.title, "B")
        with self.assertRaises(AttributeError):
            self.tm.update_task(t.id, colour="red")

    def test_delete(self):
        t = self.tm.add_task("A")
        self.tm.delete_task(t.id)
        with self.assertRaises(KeyError):
            self.tm.get_task(t.id)

    def test_search_is_case_insensitive(self):
        self.tm.add_task("Lab report", description="physics")
        self.tm.add_task("Groceries")
        self.assertEqual([t.title for t in self.tm.search("PHYS")],
                         ["Lab report"])


class TestPriorityQueue(unittest.TestCase):
    def setUp(self):
        self.tm = TaskManager()

    def test_next_task_is_most_urgent(self):
        self.tm.add_task("low", priority=5)
        self.tm.add_task("high", priority=1)
        self.assertEqual(self.tm.next_task().title, "high")

    def test_due_date_breaks_ties(self):
        self.tm.add_task("later", priority=2, due_date=date(2026, 12, 9))
        self.tm.add_task("sooner", priority=2, due_date=date(2026, 12, 3))
        self.assertEqual(self.tm.next_task().title, "sooner")

    def test_lazy_deletion_skips_completed_and_deleted(self):
        a = self.tm.add_task("a", priority=1)
        b = self.tm.add_task("b", priority=2)
        self.tm.add_task("c", priority=3)
        self.tm.complete_task(a.id)
        self.tm.delete_task(b.id)
        self.assertEqual(self.tm.next_task().title, "c")
        self.tm.complete_task(3)
        self.assertIsNone(self.tm.next_task())

    def test_reprioritise_moves_task(self):
        self.tm.add_task("a", priority=2)
        b = self.tm.add_task("b", priority=4)
        self.tm.update_task(b.id, priority=1)
        self.assertEqual([t.title for t in self.tm.tasks_by_priority()],
                         ["b", "a"])

    def test_priority_changed_back_is_not_duplicated(self):
        t = self.tm.add_task("a", priority=3)
        self.tm.update_task(t.id, priority=1)
        self.tm.update_task(t.id, priority=3)
        self.assertEqual(len(self.tm.tasks_by_priority()), 1)


class TestDatesAndGoals(unittest.TestCase):
    def setUp(self):
        self.tm = TaskManager()

    def test_due_on_and_overdue(self):
        self.tm.add_task("old", due_date=date(2026, 11, 20))
        self.tm.add_task("older", due_date=date(2026, 11, 1))
        done = self.tm.add_task("done late", due_date=date(2026, 11, 2))
        self.tm.complete_task(done.id)
        self.tm.add_task("today", due_date=TODAY)
        self.assertEqual([t.title for t in self.tm.tasks_due_on(TODAY)],
                         ["today"])
        self.assertEqual([t.title for t in self.tm.overdue_tasks(TODAY)],
                         ["older", "old"])

    def test_goal_progress_and_unlink(self):
        a = self.tm.add_task("a", goal_id=7)
        self.tm.add_task("b", goal_id=7)
        self.tm.add_task("other", goal_id=8)
        self.assertEqual(self.tm.goal_task_progress(7), 0.0)
        self.tm.complete_task(a.id)
        self.assertEqual(self.tm.goal_task_progress(7), 50.0)
        self.assertIsNone(self.tm.goal_task_progress(99))
        self.assertEqual(self.tm.unlink_goal(7), 2)
        self.assertEqual(self.tm.tasks_for_goal(7), [])


class TestGroupedByDue(unittest.TestCase):
    def test_groups_in_order_overdue_first(self):
        tm = TaskManager()
        tm.add_task("no date")
        tm.add_task("later", due_date=date(2026, 12, 4))
        tm.add_task("today low", priority=5, due_date=TODAY)
        tm.add_task("today high", priority=1, due_date=TODAY)
        tm.add_task("tomorrow", due_date=date(2026, 12, 2))
        tm.add_task("late", due_date=date(2026, 11, 28))
        groups = tm.tasks_grouped_by_due(TODAY)
        self.assertEqual(
            [(label, [t.title for t in tasks]) for label, tasks in groups],
            [("Overdue", ["late"]),
             ("Today", ["today high", "today low"]),
             ("Tomorrow", ["tomorrow"]),
             ("Fri 4 Dec 2026", ["later"]),
             ("No due date", ["no date"])])

    def test_done_tasks_hidden_unless_asked(self):
        tm = TaskManager()
        t = tm.add_task("finished", due_date=date(2026, 11, 1))
        tm.complete_task(t.id)
        self.assertEqual(tm.tasks_grouped_by_due(TODAY), [])
        groups = tm.tasks_grouped_by_due(TODAY, include_done=True)
        # A finished task is never "Overdue"; it sits under its own date.
        self.assertEqual(groups[0][0], "Sun 1 Nov 2026")


class TestTaskDependencies(unittest.TestCase):
    def setUp(self):
        self.tm = TaskManager()
        self.research = self.tm.add_task("research", priority=3)
        self.draft = self.tm.add_task("draft", priority=1)
        self.email = self.tm.add_task("email", priority=2)
        self.tm.add_dependency(self.draft.id, self.research.id)

    def test_suggested_order_puts_prerequisites_first(self):
        order = [t.title for t in self.tm.suggested_order()]
        # research must precede draft even though draft is more urgent;
        # email is ready at the start and beats research on priority.
        self.assertEqual(order, ["email", "research", "draft"])

    def test_blocked_until_prerequisite_done(self):
        self.assertTrue(self.tm.is_blocked(self.draft.id))
        self.tm.complete_task(self.research.id)
        self.assertFalse(self.tm.is_blocked(self.draft.id))

    def test_cycle_and_unknown_task(self):
        with self.assertRaises(CycleError):
            self.tm.add_dependency(self.research.id, self.draft.id)
        with self.assertRaises(KeyError):
            self.tm.add_dependency(self.draft.id, 999)

    def test_to_dict_round_trip(self):
        copy = TaskManager.from_dict(self.tm.to_dict())
        self.assertEqual([t.title for t in copy.suggested_order()],
                         ["email", "research", "draft"])
        self.assertEqual(copy.add_task("new").id, 4)


if __name__ == "__main__":
    unittest.main()
