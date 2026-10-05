"""Real-Time Task Scheduler: Rate-Monotonic (RMS) & Earliest Deadline First (EDF)."""

import argparse
import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

# ponytail: sporadic tasks and priority inversion protocols (PCP/PIP) omitted; add when hard-real-time avionics RTOS needed.


@dataclass
class PeriodicTask:
    name: str
    cost: int  # Computation execution time (C)
    period: int  # Period (T)
    deadline: int  # Relative deadline (D), defaults to period


@dataclass
class TaskJob:
    task: PeriodicTask
    arrival_time: int
    absolute_deadline: int
    remaining_cost: int


def calculate_utilization(tasks: List[PeriodicTask]) -> float:
    return sum(t.cost / t.period for t in tasks)


def rms_bound(n: int) -> float:
    if n <= 0:
        return 0.0
    return n * (2 ** (1.0 / n) - 1.0)


def calculate_hyperperiod(tasks: List[PeriodicTask]) -> int:
    periods = [t.period for t in tasks]
    return math.lcm(*periods) if periods else 0


def response_time_analysis(tasks: List[PeriodicTask]) -> Dict[str, Tuple[bool, int]]:
    # RMS priority: shorter period = higher priority
    sorted_tasks = sorted(tasks, key=lambda t: t.period)
    results: Dict[str, Tuple[bool, int]] = {}

    for idx, t in enumerate(sorted_tasks):
        r = t.cost
        higher_priority = sorted_tasks[:idx]
        while True:
            r_next = t.cost + sum(
                math.ceil(r / hp.period) * hp.cost for hp in higher_priority
            )
            if r_next == r:
                results[t.name] = (r <= t.deadline, r)
                break
            if r_next > t.deadline:
                results[t.name] = (False, r_next)
                break
            r = r_next
    return results


def check_schedulability(tasks: List[PeriodicTask]) -> Dict[str, str]:
    u = calculate_utilization(tasks)
    n = len(tasks)
    bound = rms_bound(n)

    # RMS check
    if u <= bound:
        rms_status = f"Guaranteed Schedulable (U = {u:.3f} <= Bound {bound:.3f})"
    else:
        rta = response_time_analysis(tasks)
        if all(sched for sched, _ in rta.values()):
            rms_status = f"Schedulable via Response Time Analysis (U = {u:.3f} > Bound {bound:.3f})"
        else:
            rms_status = f"Not Schedulable under RMS (Deadline miss found in RTA)"

    # EDF check (D = T assumption)
    if u <= 1.0:
        edf_status = f"Guaranteed Schedulable (U = {u:.3f} <= 1.0)"
    else:
        edf_status = f"Overloaded / Infeasible (U = {u:.3f} > 1.0)"

    return {"utilization": f"{u:.3f}", "rms": rms_status, "edf": edf_status}


def simulate_schedule(
    tasks: List[PeriodicTask],
    policy: str = "edf",
    duration: Optional[int] = None,
) -> Tuple[List[str], List[Tuple[int, str]], int]:
    h = duration if duration is not None else calculate_hyperperiod(tasks)
    timeline: List[str] = []
    deadline_misses: List[Tuple[int, str]] = []

    active_jobs: List[TaskJob] = []

    for t in range(h):
        # 1. Release periodic jobs
        for task in tasks:
            if t % task.period == 0:
                active_jobs.append(
                    TaskJob(
                        task=task,
                        arrival_time=t,
                        absolute_deadline=t + task.deadline,
                        remaining_cost=task.cost,
                    )
                )

        # 2. Check for deadline misses before scheduling tick
        for j in active_jobs:
            if t >= j.absolute_deadline and j.remaining_cost > 0:
                deadline_misses.append((t, j.task.name))

        # 3. Select job according to policy
        ready_jobs = [
            j for j in active_jobs if j.remaining_cost > 0 and t < j.absolute_deadline
        ]

        if not ready_jobs:
            timeline.append("IDLE")
        else:
            if policy == "rms":
                # Static priority: smallest period
                selected = min(
                    ready_jobs,
                    key=lambda j: (j.task.period, j.arrival_time, j.task.name),
                )
            else:  # EDF
                # Dynamic priority: earliest absolute deadline
                selected = min(
                    ready_jobs,
                    key=lambda j: (j.absolute_deadline, j.arrival_time, j.task.name),
                )

            timeline.append(selected.task.name)
            selected.remaining_cost -= 1

        # Purge completed or expired jobs
        active_jobs = [
            j
            for j in active_jobs
            if j.remaining_cost > 0 and t + 1 <= j.absolute_deadline
        ]

    return timeline, deadline_misses, h


def render_gantt(timeline: List[str], max_len: int = 60) -> str:
    sub = timeline[:max_len]
    bar = "|" + "".join(f" {tok[:3]:^3} |" for tok in sub)
    times = "".join(f"{i:<6}" for i in range(len(sub) + 1))
    sep = "-" * len(bar)
    return f"{sep}\n{bar}\n{sep}\n{times[:len(bar)]}"


def run_tests() -> None:
    # 1. Task set meeting Liu-Layland bound
    t_set1 = [
        PeriodicTask("T1", cost=1, period=4, deadline=4),
        PeriodicTask("T2", cost=2, period=6, deadline=6),
        PeriodicTask("T3", cost=1, period=8, deadline=8),
    ]
    u1 = calculate_utilization(t_set1)
    bound1 = rms_bound(3)
    assert u1 <= bound1, "Task set 1 should be under RMS bound"
    assert calculate_hyperperiod(t_set1) == 24

    _, misses_rms1, _ = simulate_schedule(t_set1, policy="rms", duration=24)
    assert len(misses_rms1) == 0, "RMS failed on schedulable task set 1"

    _, misses_edf1, _ = simulate_schedule(t_set1, policy="edf", duration=24)
    assert len(misses_edf1) == 0, "EDF failed on schedulable task set 1"

    # 2. Classic RMS Failure vs EDF Success Benchmark
    # T1: (C=2, T=5), T2: (C=4, T=7). U = 2/5 + 4/7 = 0.4 + 0.5714 = 0.9714 <= 1.0.
    # RMS assigns higher priority to T1 (T=5 < T=7).
    # At t=0..2: T1. t=2..5: T2 executes 3/4 units.
    # At t=5: T1 arrives again and preempts T2. T1 executes t=5..7.
    # At t=7: T2 reaches deadline having executed only 3 out of 4 units -> DEADLINE MISS!
    # EDF dynamically prioritizes T2 whose deadline at t=7 precedes T1's next deadline at t=10!
    t_set2 = [
        PeriodicTask("T1", cost=2, period=5, deadline=5),
        PeriodicTask("T2", cost=4, period=7, deadline=7),
    ]
    assert calculate_hyperperiod(t_set2) == 35

    _, misses_rms2, _ = simulate_schedule(t_set2, policy="rms", duration=35)
    assert len(misses_rms2) > 0, "RMS should have encountered deadline miss"
    assert misses_rms2[0][1] == "T2"

    _, misses_edf2, _ = simulate_schedule(t_set2, policy="edf", duration=35)
    assert (
        len(misses_edf2) == 0
    ), "EDF must successfully schedule task set 2 with 0 misses"

    print("[PASS] Real Time Task Scheduler tests passed.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Real-Time Task Scheduler (RMS & EDF)")
    parser.add_argument("--policy", choices=["rms", "edf", "both"], default="both")
    parser.add_argument("--duration", type=int, default=None)
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()

    if args.test:
        run_tests()
        return

    # Benchmark task set
    tasks = [
        PeriodicTask("T1", cost=2, period=5, deadline=5),
        PeriodicTask("T2", cost=4, period=7, deadline=7),
    ]

    h = calculate_hyperperiod(tasks)
    print("=== Real-Time Periodic Task Schedulability Analysis ===")
    print(f"Hyperperiod (LCM): {h} ticks")
    analysis = check_schedulability(tasks)
    for k, v in analysis.items():
        print(f"[{k.upper():<11}] {v}")

    policies = ["rms", "edf"] if args.policy == "both" else [args.policy]
    for pol in policies:
        print(f"\n--- Policy: {pol.upper()} ---")
        timeline, misses, dur = simulate_schedule(
            tasks, policy=pol, duration=args.duration or h
        )
        print(f"Total Misses: {len(misses)}")
        if misses:
            for tick, tname in misses[:5]:
                print(f"  [MISS] Tick {tick}: Task {tname}")
        print("\nGantt Timeline (First 35 ticks):")
        print(render_gantt(timeline, max_len=35))


if __name__ == "__main__":
    main()
