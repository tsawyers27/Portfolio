# Warehouse Robot Task Scheduler

A small deterministic (seeded) Python time-stepped simulation of autonomous mobile robots performing pickup-and-delivery jobs. Based on the original user-provided class structure and A* planner.

## Run

```bash
python main.py                         # warehouse_1.txt, seed 42
python main.py warehouse_3.txt --seed 1
python main.py warehouse_2.txt --dt 0.5
python -m unittest -v
```

Requires Python 3 and NumPy (`pip install numpy`). Launch from the directory containing `main.py`.

## Scheduling policy

* Tasks are ordered by **ascending priority number** (1 most urgent), then by ascending task ID.
* Each task is assigned to the **nearest available, nonfailed robot** by Manhattan distance to pickup; robot ID resolves equal distances (lower ID wins).
* The simulator plans an A* route ending *adjacent* to the package or delivery zone. Impassable characters are walls, packages, delivery cells, and static robot labels. Other moving robots do not need collision avoidance by the original project requirements.
* A robot is busy until it completes a task or fails. Work stays queued while all robots are busy.

## Timing / failure / recovery

* `Scheduler.dt` advances a **shared simulated clock**; each robot runs its own actions for up to `dt` seconds per tick. This is simulated concurrency, not threads or wall-clock sleeps.
* Each cardinal movement costs 1 simulated second; `Lift` and `Place` each take 3 simulated seconds (the robot's existing `lift_time`).
* Robot degradation starts at 100. Carrying costs 1/2/3 health points per movement for small/medium/large packages; lifting and placing cause the same respective one-time costs. The design intentionally treats `degradation` as remaining health.
* At health <= 0 the robot fails and cannot receive new work. Its unfinished task is returned to the priority queue. A carried package is dropped at the failed robot's coordinates for another robot to collect, as long as it can approach. If the fleet cannot make progress, the simulation stops with `blocked_or_no_operational_robots` rather than looping indefinitely.
* Tasks without a route remain queued; A* uses a refreshed occupancy map after pickup or failure.

## Metrics / termination

Reports completed task count, pending/in-progress task counts, simulated duration, mean **completion time from initial task creation**, fleet utilization, per-robot utilization, remaining health, and logged assignments, pickups, completions, failures. Utilization denominator is the full simulation time, including idle and failed periods.

Stops when all tasks finish, when no progress can be made, or at `--max-time`.

## Deliberate simplifications

No robot/robot collision avoidance, physical acceleration, animation, replanning during travel, maintenance/repair, or optimization beyond greedy task scheduling. Fixed priority ordering, constant movement speed, one task per robot.
