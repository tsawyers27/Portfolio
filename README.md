# Software Engineering & Robotics Portfolio

Hello, World! This repository collects my independent software projects and hands-on engineering work, with an emphasis on **C++**, **Python**, **robotics**, and **systems-oriented problem solving**.

I'm a technology consultant and Georgia Tech OMSCS student concentrating on computational perception and robotics. I'm building on my professional software and systems experience through projects that take an idea from requirements and design through implementation, testing, and documentation.

My interests include robotics software, autonomous systems, embedded development, and general-purpose software engineering.

## Featured projects

| Project | Technologies | Status | Focus |
| --- | --- | --- | --- |
| **Duplicate File Finder** | Python, pandas, SHA-256 | **Complete** | Recursive filesystem scanning, content-based duplicate detection, reporting, permission-error handling |
| **Grid-Based Robot Path Planner** | C++ | **Complete** | Graph search, BFS, A*, occupancy grids |
| **LiDAR Obstacle Detector** | Python | **Complete** | 2D LiDAR processing, coordinate transforms, obstacle clustering |
| **Differential-Drive Robot Simulator** | C++ | **Complete** | Robot kinematics, numerical simulation, trajectory logging |
| **Warehouse Robot Task Scheduler** | Python, NumPy | **Complete** | Priority-based fleet scheduling, A* navigation, discrete-time simulation, failure recovery, utilization reporting |

### Duplicate File Finder — Python

A command-line utility that scans a directory and its subdirectories to identify duplicate files **by file contents**, even when filenames differ. It groups matching files by SHA-256 hash, reports their paths and sizes, and estimates potentially reclaimable disk space while retaining one copy per group. Permission errors are reported, and unreadable files are excluded from the duplicate report. The utility does **not** modify or delete files.

**Demonstrates:** filesystem traversal, hashing, error handling, data grouping, and reporting.

### Grid-Based Robot Path Planner — C++

A command-line grid pathfinding application that implements **Breadth-First Search (BFS)** and **A\*** to navigate two-dimensional maze maps. Both algorithms find shortest routes using four-directional, unit-cost movement while avoiding blocked cells. The program reads maps from text files, reconstructs routes using parent coordinates, displays solved grids, and reports path length and nodes expanded for comparison. Both algorithms produced optimal paths across three test mazes.

**Design considerations:** BFS uses a FIFO queue and tracks visited cells, while A* uses a min-priority queue, a Manhattan-distance heuristic, best-known path-cost tracking, and a closed set. Separate parent and cost grids keep route reconstruction independent of search order; a consistent node-expansion metric supports meaningful comparisons. Unreachable destinations are handled without attempting to display an invalid route.

**Demonstrates:** C++ data structures, graph-search algorithms, heuristic path planning, priority queues, path reconstruction, debugging, and algorithm validation.

### LiDAR Obstacle Detector — Python

A Python application that processes real-world **2D LiDAR scan data** recorded from an RPLIDAR A2 sensor using ROS 2. The program reads MCAP recordings, extracts `LaserScan` messages, filters invalid range measurements, and converts polar coordinates into Cartesian coordinates using NumPy. It then applies **DBSCAN clustering** to identify spatially distinct obstacle groups and visualizes the resulting point clouds using Matplotlib.

**Design considerations:** The processing pipeline separates data extraction, range filtering, coordinate transformation, and obstacle clustering. NumPy vectorization supports efficient scan processing, while DBSCAN identifies groups of nearby measurements without requiring a predefined number of obstacles. Cluster analysis calculates centroid positions, nearest detected points, and approximate maximum spatial extents. Noise points are distinguished from valid clusters, and the application supports selecting recordings for analysis.

**Demonstrates:** Python, ROS 2 sensor data processing, MCAP/rosbags integration, NumPy vectorization, polar-to-Cartesian coordinate transformations, DBSCAN clustering, spatial analysis, and scientific visualization.

### Differential-Drive Robot Simulator — C++ / Webots

A C++ application that models and simulates the motion of a **differential-drive mobile robot** using forward kinematics and numerical integration. The simulator calculates linear and angular velocities from independently controlled wheel speeds, updates the robot's position and heading using forward Euler integration, and executes time-scheduled motor commands over a configurable simulation duration. Robot trajectories are recorded and visualized as two-dimensional plots using **Matplot++**.

**Design considerations:** A reusable `Robot` class encapsulates the robot's physical parameters, pose, wheel velocities, and kinematic calculations, while the standalone application manages simulation timing, scheduled commands, and trajectory visualization. A separate **Cyberbotics Webots** C++ controller integrates the existing model with a simulated e-puck robot, converting linear wheel velocities into angular motor commands and using Webots' simulation clock to synchronize motion. The implementation separates ideal mathematical motion prediction from physics-based simulation without requiring modifications to the underlying kinematic model.

**Demonstrates:** C++ object-oriented programming, differential-drive kinematics, coordinate transformations, forward Euler integration, discrete-time simulation, scheduled control inputs, trajectory visualization, CMake dependency management, and Webots controller integration.

### Warehouse Robot Task Scheduler — Python

A Python simulation of a small autonomous mobile robot fleet performing **package pickup-and-delivery tasks** in predefined two-dimensional warehouse grids. The program generates prioritized jobs, assigns them to the closest available robot using Manhattan distance, and plans obstacle-aware routes using **A\*** search. Robots follow reconstructed movement commands, pick up and deliver packages, and progress independently under a shared simulated clock. The program reports completed tasks, average task completion time, and individual and fleet utilization.

**Design considerations:** The `Scheduler` coordinates priority-queue management, robot assignment, discrete-time execution, and task lifecycle state, while `Robot`, `Task`, and `Package` objects encapsulate the corresponding entities. A* uses a Manhattan-distance heuristic and reconstructs movement commands from parent relationships, stopping adjacent to occupied pickup and delivery cells. Robot degradation depends on package size and handling activity; failed robots become unavailable, and interrupted tasks are preserved for recovery or reassignment. Scheduling ties are handled deterministically, and repeatable random seeds support validation. The simulation intentionally omits multi-robot collision avoidance and detailed motion dynamics to focus on fleet coordination.

**Demonstrates:** Python object-oriented design, priority queues, greedy resource allocation, A* pathfinding, finite-state task execution, discrete-time simulation, failure handling and recovery, operational metrics, and automated testing.

## Additional engineering work

These projects provide context for my robotics and embedded-systems experience. 

**Raspberry Pi 5 mobile robotics platform (ongoing).** A ROS 2 Jazzy–based indoor rover project involving a Raspberry Pi 5, 2D LiDAR, camera, IMU, and motor-control hardware. Work has included Linux bring-up, peripheral integration, and embedded motor-control experimentation. The broader SLAM/navigation system remains in development.

**ESP32-S3 soil-monitoring prototype (in development).** Embedded C++ work using ESP-IDF for Wi-Fi connectivity and notification delivery, intended to support garden soil-moisture monitoring. Future plans include sensor-driven alerts and optional watering automation; those extensions should not be interpreted as completed features.

## Technical areas

- **Languages:** Python, C++
- **Robotics:** ROS 2, robot sensing, mobile robot integration, motion and navigation fundamentals
- **Embedded / hardware:** ESP32-S3, Raspberry Pi, microcontrollers, sensors, motor control
- **Development environment:** Linux, Git, command-line tooling
- **Engineering practices:** requirements definition, modular design, debugging, testing, and technical documentation

## How to explore this portfolio

Each completed project is intended to include its own README covering the problem, requirements, setup and execution, design decisions, and known limitations. 

## About me

I work in technology consulting and am pursuing an M.S. in Computer Science through **Georgia Tech's Online Master of Science in Computer Science (OMSCS)** program, with a focus on computational perception and robotics. I'm interested in roles that combine strong software engineering with robotics, automation, and real-world systems.

**Contact:** [LinkedIn profile](https://www.linkedin.com/in/trevor-sawyers-baa282127/) · [Email](mailto:tsawyers3@gatech.edu)
