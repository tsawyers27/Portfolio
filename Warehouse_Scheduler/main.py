"""Run the warehouse fleet simulation (all durations in simulated seconds)."""
import argparse
from scheduler import Scheduler


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('grid', nargs='?', default='warehouse_1.txt')
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--dt', type=float, default=1.0)
    parser.add_argument('--max-time', type=float, default=10000)
    args = parser.parse_args()

    sim_sched = Scheduler(dt=args.dt, seed=args.seed)
    warehouse, robots, packages, delivery_zones = sim_sched.get_grid(args.grid)
    tasks = sim_sched.get_tasks(packages, delivery_zones)
    report = sim_sched.run(warehouse, robots, packages, tasks, max_time=args.max_time)

    print(f"Outcome: {report['outcome']}")
    print(f"Completed: {report['completed_tasks']}/{report['total_tasks']}")
    print(f"Time: {report['simulated_seconds']:.1f} simulated seconds")
    avg = report['average_completion_seconds']
    print(f"Average task completion time: {avg:.2f}s" if avg is not None else 'Average task completion time: N/A')
    print(f"Fleet utilization: {report['fleet_utilization_percent']:.1f}%")
    for bot in report['robots']:
        print(f"Robot {bot['id']}: {bot['status']}; position={bot['position']}; "
              f"health={bot['degradation']}; utilization={bot['utilization_percent']}%")
    print('Events:')
    for event in sim_sched.history:
        print(f"  t={event['time']:6.1f}s {event['event']}: "
              f"robot={event['robot']}, task={event['task']}")


if __name__ == '__main__':
    main()
