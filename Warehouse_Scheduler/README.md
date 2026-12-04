# Warehouse Robot Task Scheduler

A Python fleet-management simulator that assigns prioritized pickup-and-delivery jobs to autonomous mobile robots operating in a 2D warehouse. Robots use **A\* search** to plan paths around static obstacles, execute movement and package-handling commands on a **shared simulated clock**, and become available for new work after delivery. The scheduler tracks task progress, robot health, failures, recovery, and fleet performance.

The project has three principal stages:

1. **Warehouse initialization:** load a predefined grid, instantiate the robots and packages, identify delivery zones, and generate prioritized tasks.
2. **Task scheduling and execution:** choose the highest-priority queued task, assign an available robot by Manhattan distance, plan routes with A\*, and advance each robot's commands through simulated time.
3. **Failure recovery and reporting:** return interrupted work to the queue, allow another robot to retrieve a dropped package, and report completion statistics and utilization.

The emphasis is on **resource allocation, discrete-time simulation, robot and task state transitions, failure handling, and object-oriented Python design**—not a physically realistic warehouse or a multi-robot collision-avoidance system.

## Features

- Predefined **2D warehouse grids** containing walls, traversable spaces, three robot starting locations, small/medium/large packages, and delivery zones
- Grid parser that creates `Robot` and `Package` objects and returns indexed delivery-zone coordinates
- Priority queue (`heapq`) for pickup-and-delivery jobs with reproducible task priorities and delivery assignments using a configurable random seed
- Documented **priority-first, nearest-available-robot** scheduling policy and deterministic tie-breaking
- Four-directional **A\*** navigation using a Manhattan-distance heuristic and parent-map path reconstruction
- Command sequences containing `Up`, `Down`, `Left`, `Right`, followed by `Lift` or `Place`
- Fixed-timestep simulation that advances multiple robots during the same simulated interval without Python threads or wall-clock delays
- Separate durations for movement and package handling
- Package-size-dependent robot degradation, failure detection, task requeuing, and dropped-package recovery
- Console event history for assignments, pickups, completions, and failures
- Summary statistics for task throughput/completion, average completion time, individual and fleet utilization, and remaining robot health
- Five automated `unittest` cases covering scheduling, successful execution, failures, and basic pathfinding conditions

## Project layout

```text
warehouse_scheduler_complete/
├── main.py                # CLI, simulation setup, and console report
├── scheduler.py           # Grid/task loading, assignment, timing, recovery, and metrics
├── robot.py               # Robot state, A* search, path reconstruction, and actions
├── node.py                # A* search node with g, h, and f scores
├── package.py             # Package identity, size, location, and delivery state
├── task.py                # Pickup/delivery job identity, priority, and status
├── test_scheduler.py      # Automated tests using Python unittest
├── warehouse_grids/
│   ├── warehouse_1.txt
│   ├── warehouse_2.txt
│   ├── warehouse_3.txt
│   ├── warehouse_4.txt
│   └── warehouse_5.txt
└── README.md
```

## Warehouse representation

Each grid file is read row by row; positions are represented as **`(row, column)`**, with `(0, 0)` at the upper-left. The supplied grid files are rectangular, 25 columns by 17 rows, and contain three robots and ten packages each.

| Character | Meaning | Traversable by A*? |
|---|---|---|
| `#` | Wall or fixed obstacle | No |
| `.` | Open floor | Yes |
| `1`, `2`, `3` | Initial robot locations | No in the original grid |
| `S` | Small package | No |
| `M` | Medium package | No |
| `L` | Large package | No |
| `D` | Delivery zone | No |

A robot **stops one cardinal step away** from a package or delivery zone to interact with it; it does not occupy the target's grid cell. The scheduler refreshes the occupancy representation as packages are picked up, delivered, or dropped, and as robots fail. Live, nonfailed robots are deliberately *not* treated as mutual collision obstacles.

The input loader accepts a supplied filename from `warehouse_grids/` or a path to another grid file. It checks for rectangular rows and requires at least one robot and delivery zone. The numbered robot-character convention supports the three-robot scenarios supplied with the project.

## Scheduling policy

Jobs are created with a package pickup location, a randomly selected delivery zone, and a priority number in **`1..3`** (where **1 is most urgent**). The chosen seed makes this task-generation process reproducible.

The scheduler follows these rules:

1. **Task selection:** choose the queued job with the lowest priority number; for equal priorities, choose the lower task ID.
2. **Robot eligibility:** consider robots that are `available` and have not failed.
3. **Robot selection:** choose the eligible robot with the smallest Manhattan distance to the **pickup location**; if two robots have equal distances, choose the lower robot ID.
4. **Route feasibility:** request an A* route for that pairing. If no valid route exists, defer the task in the pending queue rather than losing it.
5. **Availability:** a robot remains occupied through travel, pickup, delivery, and completion, or until a failure interrupts the assignment. Waiting tasks become eligible for assignment when a robot becomes free.

Manhattan distance is used for the **assignment decision**, while A* computes the actual route around walls and occupied package/zone cells. As a result, the nearest robot by Manhattan distance is not necessarily the robot with the shortest traversable route. This is an intentional greedy scheduling policy, not global fleet optimization.

### Distance and pathfinding model

For robot position `(r_1, c_1)` and pickup position `(r_2, c_2)`, the assignment distance is:

$$
d_{\mathrm{Manhattan}} = |r_2-r_1| + |c_2-c_1|
$$

A* tracks the cost already incurred, `g(n)`, and the Manhattan-distance estimate to the current target, `h(n)`. It selects candidate nodes by:

$$
f(n)=g(n)+h(n)
$$

Each cardinal movement has a unit path cost. Discovered cells retain a parent reference; after A* reaches an **adjacent stopping cell**, `build_path()` backtracks through those references and translates successive coordinate differences into movement commands. The final command is `Lift` on the pickup leg and `Place` on the delivery leg.

The route planner cannot step onto walls, package cells, or delivery zones. A successful search returns both the parent mapping and its chosen adjacent stopping coordinates. If no stopping cell is reachable, the scheduler leaves the task pending.

## Simulation and timing model

The simulation uses a **fixed timestep** `dt`, measured in simulated seconds. This is an event-like progression of each robot's queued actions **within** a shared time-stepped loop; it does not use concurrent processes or real-time waiting.

At each simulated interval, the scheduler assigns eligible queued work, then advances every active robot's current action by up to `dt`. Actions with durations longer than `dt` span multiple ticks. When an action finishes, the robot performs its corresponding state update, and remaining time within that tick may advance the next action.

| Action | Simulated duration | State change |
|---|---:|---|
| `Up`, `Down`, `Left`, `Right` | 1 second per grid step | Update robot row/column; carrying may reduce health |
| `Lift` | 3 seconds | Attach the package to the robot and apply handling wear |
| `Place` | 3 seconds | Mark the package delivered, complete the task, and release the robot if operational |

The supplied implementation reuses the robot's `lift_time` for both lifting and placing. These are **discrete simulated action durations**, not estimates from a physical robot model. Robot velocities, acceleration, turning duration, and real-world controller timing are not modeled.

For a normal task, the execution lifecycle is:

```text
Pending → Assigned → Navigate to package → Lift
        → Navigate to delivery zone → Place → Complete
```

A robot may execute only **one assigned task at a time**, but all three robots can make progress over the same simulation duration. The scheduler's event log records the simulated timestamps of significant changes.

## Degradation, failure, and recovery

Robots start with **100 health points** in a field named `degradation`. Despite the field's name, the value represents *remaining health*: it **decreases** as the robot handles and carries packages.

| Package size | Cost to lift | Cost per movement while carrying | Cost to place |
|---|---:|---:|---:|
| Small | 1 | 1 | 1 |
| Medium | 2 | 2 | 2 |
| Large | 3 | 3 | 3 |

Travel **before** pickup does not incur the package-carrying movement penalty. The model is intentionally simple: it is a mechanism for exercising failure and reassignment, not a calibrated reliability or battery-life model.

When robot health reaches zero or below:

- The robot is marked `Failed`, becomes unavailable, and stops executing further commands.
- Its unfinished job is returned to the pending priority queue rather than discarded.
- If the robot was carrying the package, the package is dropped at the failed robot's current coordinates. Future route planning uses that updated pickup position.
- The failed robot remains an obstacle for future route planning where applicable.
- Another operational robot may attempt the requeued job, subject to the normal scheduling rules and route availability.

If the fleet cannot make further progress—because no robot can take an available job or no operational robot remains—the simulation exits with an explicit blocked outcome. A robot that reaches zero health on its final `Place` can still have completed the delivery before being marked failed.

## Requirements

- **Python 3**
- **NumPy**, used by the robot's Manhattan heuristic
- Standard-library modules including `argparse`, `heapq`, `math`, `os`, `random`, and `unittest`

Install the external dependency:

```bash
python -m pip install numpy
```

No robotics hardware, ROS 2 installation, simulator GUI, or additional pip packages are required.

## Run the simulation

From the project root, where `main.py` and `warehouse_grids/` are located:

```bash
python main.py
```

This runs `warehouse_1.txt` with random seed `42`, `dt = 1.0` simulated second, and a maximum duration of `10000` simulated seconds.

To choose another warehouse and seed:

```bash
python main.py warehouse_3.txt --seed 1
```

To specify a different simulation timestep and maximum simulated duration:

```bash
python main.py warehouse_2.txt --dt 0.5 --max-time 500
```

### Command-line options

| Argument | Default | Purpose |
|---|---|---|
| `grid` | `warehouse_1.txt` | Input warehouse filename or path |
| `--seed` | `42` | Seed for task priorities and delivery-zone assignments |
| `--dt` | `1.0` | Shared simulation timestep, in seconds; must be positive |
| `--max-time` | `10000` | Upper bound on simulated duration, in seconds |

The console displays the termination reason; completed/total tasks; elapsed simulated time; mean completion time (if any task completed); fleet utilization; per-robot status, coordinates, health, and utilization; and a timestamped event history.

### Example output

The following summary was observed with `warehouse_1.txt` and seed `42` using the default timestep:

```text
Outcome: completed
Completed: 10/10
Time: 142.0 simulated seconds
Average task completion time: 76.00s
Fleet utilization: 85.4%
Robot 1: Failed; position=(10, 3); health=-1.0; utilization=70.4%
Robot 2: Good; position=(13, 3); health=1.0; utilization=100.0%
Robot 3: Good; position=(13, 3); health=31.0; utilization=85.9%
Events:
  t=   0.0s assigned: robot=1, task=2
  t=   0.0s assigned: robot=2, task=3
  t=   0.0s assigned: robot=3, task=4
  ...
```

**Note:** Both live robots may end on the same cell because multi-robot collision avoidance is deliberately out of scope. Different seeds, warehouse layouts, or timing settings can produce other results, including a blocked run with unfinished work.

## Performance metrics and termination

The final report describes the outcome of the simulation, not just its pathfinding performance.

| Metric | Definition |
|---|---|
| **Completed tasks** | Number of jobs whose packages reached their delivery zone |
| **Pending tasks** | Jobs still waiting or returned to the queue after failure |
| **In-progress tasks** | Jobs assigned but not yet completed |
| **Average completion time** | Mean elapsed time from task creation (initially `t = 0`) to completed delivery, across completed tasks only |
| **Robot utilization** | Percentage of total simulated duration that each robot spent executing assigned actions |
| **Fleet utilization** | Sum of robot busy times divided by simulated duration multiplied by the number of robots |
| **Remaining health** | Health left after package-related wear; negative values can appear on a final damaging action |

For robot `i` and simulated duration `T`, utilization is:

$$
U_i = \frac{T_{\mathrm{busy},i}}{T}\times100\%
$$

Fleet utilization is:

$$
U_{\mathrm{fleet}} = \frac{\sum_i T_{\mathrm{busy},i}}{N\,T}\times100\%
$$

The denominator includes idle time and time spent failed; it does not exclude downtime. The same denominator is used for every robot, making per-robot utilization values directly comparable within one run.

The program reports one of three termination outcomes:

- **`completed`:** no unfinished jobs remain and no robots are still executing assigned work.
- **`blocked_or_no_operational_robots`:** work remains, but the fleet cannot continue making progress.
- **`max_time_reached`:** the simulation reached its configured duration limit.

## Architecture

| Component | Responsibility |
|---|---|
| `main.py` | Reads CLI arguments, initializes a run, and prints summary and event output |
| `Scheduler` (`scheduler.py`) | Loads grids, creates and prioritizes tasks, selects robots, maintains simulated time, handles recovery, and computes metrics |
| `Robot` (`robot.py`) | Stores position/health/package state; computes A* paths and movement commands; applies physical-action state changes |
| `Node` (`node.py`) | Stores coordinates and the A* `g`, `h`, and `f` values |
| `Package` (`package.py`) | Stores package identity, size, location, and delivery status |
| `Task` (`task.py`) | Stores package pickup/destination, task priority, and completion state |
| `test_scheduler.py` | Checks scheduling rules, known-run outcomes, and selected navigation edge cases |

The division between **fleet scheduling** and **individual robot behavior** is intentional. `Scheduler` decides *which work runs and when*; `Robot` determines *how to reach and interact with a target*. The scheduler advances multiple robots in simulated time and coordinates their task state transitions.

## Testing and verification

Run the included automated test suite from the project root:

```bash
python -m unittest -v
```

The five tests currently cover:

1. Assignment tie-breaking, robot availability, and exclusion of failed robots.
2. The supplied first warehouse with seed `42`: all ten tasks complete and a failure/requeue event is observed.
3. Task accounting when robots become exhausted: no work silently disappears.
4. A robot already adjacent to a package: path reconstruction returns `Lift` without movement.
5. An unreachable package: A* reports that no stopping point is available.

The bundled test suite passed **5/5 tests** in the documented environment. For further manual verification, vary the warehouse, seed, timestep, and time limit; inspect the event chronology, completed/pending totals, and per-robot health and utilization.

These tests demonstrate representative operation and important edge cases, but they are **not** exhaustive verification of every possible grid, scheduling tie, or failure scenario.

## Scope and limitations

- **Discrete warehouse abstraction:** cells represent positions; there is no physical robot model, sensor data, acceleration, or velocity control.
- **Greedy scheduling:** the nearest available robot is chosen by Manhattan distance, not by estimated obstacle-aware travel time or globally optimal fleet performance.
- **No robot-to-robot collision avoidance:** live robots can traverse or share positions, and their routes are not synchronized to avoid conflicts.
- **Static route execution between major task stages:** routes are planned at pickup/delivery transitions, not continuously replanned during each movement.
- **Single-task robots:** each robot carries at most one package and executes at most one assignment at a time.
- **Simplified failure physics:** wear is tied to package size rather than realistic battery, motor load, or maintenance models; failed robots do not recover or get repaired.
- **Deterministic seeded job generation:** priorities and delivery zones are randomly assigned from fixed choices, not inferred from external warehouse demand.
- **Input conventions:** grid symbols and three numeric robot identifiers follow the supplied layouts; alternative map conventions are not automatically supported.
- **CLI output only:** the project does not include visualization, a GUI, network services, or hardware integration.

These constraints keep the focus on the original project goals: scheduling, simulated execution, state management, and resilience to failures.

## Technologies and concepts

**Python 3 · NumPy · `heapq` · `unittest` · A\* search · Manhattan heuristic · priority queues · greedy resource allocation · finite-state behavior · fixed-timestep simulation · task lifecycle management · failure recovery · performance metrics · object-oriented design**

---

This project is part of a broader software engineering and robotics portfolio.
