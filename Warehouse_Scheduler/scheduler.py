"""Time-stepped fleet scheduler for the existing warehouse robot project."""
import heapq
import math
import os
import random

import package
import robot
import task


class Scheduler:
    def __init__(self, dt=1.0, seed=42):
        self.dt = float(dt)
        if self.dt <= 0:
            raise ValueError('dt must be positive')
        self.rng = random.Random(seed)
        self.time = 0.0
        self.history = []

    @staticmethod
    def get_grid(grid):
        robots, packages, delivery_zones, warehouse = [], [], {}, []
        filename = grid if os.path.isfile(grid) else os.path.join('warehouse_grids', grid)
        with open(filename, encoding='utf-8') as file:
            for line in file:
                row = list(line.rstrip('\r\n'))
                if not row:
                    continue
                for col, char in enumerate(row):
                    coords = (len(warehouse), col)
                    if char in {'S', 'M', 'L'}:
                        size = {'S': 'Small', 'M': 'Medium', 'L': 'Large'}[char]
                        packages.append(package.Package(len(packages) + 1, size, *coords))
                    elif char in {'1', '2', '3'}:
                        robots.append(robot.Robot(*coords, int(char)))
                    elif char == 'D':
                        delivery_zones[len(delivery_zones) + 1] = coords
                if warehouse and len(row) != len(warehouse[0]):
                    raise ValueError('Nonrectangular warehouse grid')
                warehouse.append(row)
        if not warehouse or not robots or not delivery_zones:
            raise ValueError('Warehouse needs grid, robots and delivery zones')
        return warehouse, robots, packages, delivery_zones

    def get_tasks(self, packages, delivery_zones):
        tasks = []
        destinations = list(delivery_zones.values())
        for p in packages:
            job = task.Task(p.id, p.id, self.rng.randint(1, 3), p.get_coords(), self.rng.choice(destinations))
            heapq.heappush(tasks, (job.priority, job.id, job))
        return tasks

    @staticmethod
    def manhattan_dist(bot, job):
        return abs(bot.x - job.package_start[0]) + abs(bot.y - job.package_start[1])

    def assign_robot(self, robots, job):
        """Closest available robot; equal distances resolve to lower robot ID."""
        eligible = [bot for bot in robots if bot.available and bot.status != 'Failed']
        return min(eligible, key=lambda bot: (self.manhattan_dist(bot, job), bot.id), default=None)

    @staticmethod
    def _refresh_grid(base_grid, packages, robots):
        """Use immutable walls/zones but rebuild package occupancy from live state.

        Other active robots are intentionally not collision obstacles (project simplification).
        Failed robots remain obstacles. A package dropped at a failure point is represented
        as the package cell, which robots can approach but never enter.
        """
        grid = [row.copy() for row in base_grid]
        for r, row in enumerate(grid):
            for c, cell in enumerate(row):
                if cell in {'S', 'M', 'L', '1', '2', '3'}:
                    grid[r][c] = '.'
        for p in packages:
            if not p.delivered and not getattr(p, 'carried', False):
                grid[p.x][p.y] = {'Small':'S','Medium':'M','Large':'L'}[p.size]
        for bot in robots:
            if bot.status == 'Failed' and grid[bot.x][bot.y] == '.':
                grid[bot.x][bot.y] = '#'
        return grid

    def _plan(self, bot, job, base_grid, packages, robots):
        grid = self._refresh_grid(base_grid, packages, robots)
        parents, stopping_cell = bot.a_star(grid, job)
        if not stopping_cell:
            return None
        return bot.build_path(parents, bot.get_coords(), stopping_cell)

    def _log(self, kind, bot=None, job=None, **details):
        item = {'time': self.time, 'event': kind, 'robot': bot.id if bot else None,
                'task': job.id if job else None, **details}
        self.history.append(item)

    def _fail(self, bot, job, p, pending):
        bot.status = 'Failed'
        bot.available = False
        bot.commands = []
        bot.action_left = 0.0
        if bot.hasPackage:
            # Package remains recoverable at the failed robot's position.
            p.x, p.y = bot.get_coords()
            p.carried = False
            bot.hasPackage = False
            bot.package = None
        job.package_start = p.get_coords()
        job.status = 'Pending'
        job.start_time = None
        heapq.heappush(pending, (job.priority, job.id, job))
        bot.task = None
        self._log('failure_requeued', bot, job, package_position=p.get_coords())

    def _finish_action(self, bot, job, p, base_grid, packages, robots, pending):
        action = bot.current_action
        if action in bot.actions:
            bot.move(action)
        elif action == 'Lift':
            bot.lift(p)
            p.carried = True
            self._log('pickup', bot, job)
        elif action == 'Place':
            bot.place()
            p.carried = False
            p.x, p.y = job.package_end
            p.delivered = True
            job.status = 'Complete'
            job.end_time = self.time
            bot.available = bot.degradation > 0
            if bot.degradation <= 0:
                bot.status = 'Failed'
                self._log('robot_failed_after_delivery', bot, job)
            bot.task = None
            self._log('completed', bot, job, duration=job.end_time - job.created_time)
            return
        else:
            raise ValueError(f'Unknown action: {action}')

        if bot.degradation <= 0:
            self._fail(bot, job, p, pending)
            return

        if action == 'Lift':
            commands = self._plan(bot, job, base_grid, packages, robots)
            if commands is None:
                # Cannot reach delivery. Keep task and package recoverable.
                self._fail(bot, job, p, pending)
                return
            bot.commands.extend(commands)
        elif action != 'Place' and not bot.commands:
            raise RuntimeError('Movement sequence ended without Lift/Place')

    def run(self, base_grid, robots, packages, pending, max_time=10000):
        """Run fixed dt steps. Every active robot progresses within the same clock tick."""
        self.time = 0.0
        self.history = []
        all_tasks = [entry[2] for entry in pending]
        package_by_id = {p.id:p for p in packages}
        for job in all_tasks:
            job.created_time = 0.0
            job.start_time = None
            job.end_time = None
            job.status = 'Pending'
        for bot in robots:
            bot.busy_time = 0.0
            bot.commands = []
            bot.current_action = None
            bot.action_left = 0.0
        for p in packages:
            p.carried = False

        while self.time < max_time:
            # Assign in priority order; restore tasks for which no valid route exists.
            postponed = []
            while pending and any(b.available and b.status != 'Failed' for b in robots):
                priority, task_id, job = heapq.heappop(pending)
                bot = self.assign_robot(robots, job)
                if bot is None:
                    postponed.append((priority, task_id, job))
                    break
                route = self._plan(bot, job, base_grid, packages, robots)
                if route is None:
                    postponed.append((priority, task_id, job))
                    # This job may be reachable from a different available robot.
                    # Keep the same policy; defer it rather than loop forever.
                    continue
                bot.task = job
                bot.set_available(False)
                bot.commands = list(route)
                bot.current_action = None
                bot.action_left = 0.0
                job.status = 'Assigned'
                if job.start_time is None:
                    job.start_time = self.time
                self._log('assigned', bot, job, distance=self.manhattan_dist(bot,job))
            for item in postponed:
                heapq.heappush(pending, item)

            active = [b for b in robots if b.task is not None and b.status != 'Failed']
            if not pending and not active:
                reason = 'completed'
                break
            if not active:
                reason = 'blocked_or_no_operational_robots'
                break

            # Advance all robots by one shared simulated interval.
            # Robot actions can have durations longer than dt.
            next_time = self.time + self.dt
            for bot in active:
                job = bot.task[2] if isinstance(bot.task, tuple) else bot.task
                p = package_by_id[job.package_id]
                remaining = self.dt
                while remaining > 1e-9 and bot.task is not None and bot.status != 'Failed':
                    if bot.action_left <= 1e-9:
                        if not bot.commands:
                            raise RuntimeError(f'Robot {bot.id} has no remaining commands')
                        bot.current_action = bot.commands.pop(0)
                        bot.action_left = (bot.move_time if bot.current_action in bot.actions
                                           else bot.lift_time)
                    elapsed = min(remaining, bot.action_left)
                    bot.action_left -= elapsed
                    bot.busy_time += elapsed
                    remaining -= elapsed
                    if bot.action_left <= 1e-9:
                        # Time of action completion, within this shared tick.
                        self.time = next_time - remaining
                        self._finish_action(bot, job, p, base_grid, packages, robots, pending)
            self.time = next_time
        else:
            reason = 'max_time_reached'

        completed = [job for job in all_tasks if job.status == 'Complete']
        busy = sum(bot.busy_time for bot in robots)
        duration = self.time
        metrics = {
            'outcome': reason,
            'simulated_seconds': round(duration, 2),
            'completed_tasks': len(completed),
            'total_tasks': len(all_tasks),
            'pending_tasks': sum(1 for job in all_tasks if job.status == 'Pending'),
            'in_progress_tasks': sum(1 for job in all_tasks if job.status == 'Assigned'),
            'failed_robots': sum(1 for bot in robots if bot.status == 'Failed'),
            'average_completion_seconds': (sum(job.end_time - job.created_time for job in completed) / len(completed)
                                           if completed else None),
            'fleet_utilization_percent': (100 * busy / (duration * len(robots)) if duration else 0),
            'robots': [{ 'id': bot.id, 'status': bot.status,
                         'position': bot.get_coords(),
                         'degradation': round(bot.degradation, 1),
                         'busy_seconds': round(bot.busy_time, 2),
                         'utilization_percent': (round(100 * bot.busy_time / duration, 1) if duration else 0)}
                       for bot in robots],
        }
        return metrics
