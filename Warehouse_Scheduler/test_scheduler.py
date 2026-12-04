"""Run with: python -m unittest -v"""
import unittest

from scheduler import Scheduler
from robot import Robot
from task import Task


class SchedulerTests(unittest.TestCase):
    def test_robot_selection_tie_and_availability(self):
        sched = Scheduler()
        bots = [Robot(1, 1, 1), Robot(1, 3, 2)]
        job = Task(1, 1, 1, (2, 2), (4, 4))
        self.assertEqual(sched.assign_robot(bots, job).id, 1)
        bots[0].set_available(False)
        self.assertEqual(sched.assign_robot(bots, job).id, 2)
        bots[1].status = 'Failed'
        self.assertIsNone(sched.assign_robot(bots, job))

    def test_existing_warehouse_seed_42(self):
        sched = Scheduler(seed=42)
        grid, bots, packages, zones = sched.get_grid('warehouse_1.txt')
        self.assertEqual(len(bots), 3)
        self.assertEqual(len(packages), 10)
        pending = sched.get_tasks(packages, zones)
        report = sched.run(grid, bots, packages, pending)
        self.assertEqual(report['outcome'], 'completed')
        self.assertEqual(report['completed_tasks'], 10)
        self.assertTrue(all(p.delivered for p in packages))
        self.assertEqual(report['pending_tasks'], 0)
        self.assertTrue(any(e['event'] == 'failure_requeued' for e in sched.history))
        self.assertTrue(all(0 <= b['utilization_percent'] <= 100 for b in report['robots']))

    def test_exhausted_robots_do_not_lose_work(self):
        sched = Scheduler(seed=1)
        grid, bots, packages, zones = sched.get_grid('warehouse_1.txt')
        report = sched.run(grid, bots, packages, sched.get_tasks(packages, zones))
        self.assertEqual(report['completed_tasks'] + report['pending_tasks'] + report['in_progress_tasks'], 10)
        self.assertIn(report['outcome'], ('completed', 'blocked_or_no_operational_robots'))

    def test_already_adjacent_path(self):
        bot = Robot(1, 1, 1)
        grid = [list('#####'), list('#1S.#'), list('#...#'), list('#####')]
        job = Task(1, 1, 1, (1, 2), (2, 2))
        parents, stop = bot.a_star(grid, job)
        self.assertEqual(stop, (1, 1))
        self.assertEqual(bot.build_path(parents, bot.get_coords(), stop), ['Lift'])

    def test_unreachable_path(self):
        bot = Robot(1, 1, 1)
        grid = [list('#####'), list('#1#S#'), list('#####')]
        job = Task(1, 1, 1, (1, 3), (1, 3))
        parents, stop = bot.a_star(grid, job)
        self.assertFalse(stop)


if __name__ == '__main__':
    unittest.main()
