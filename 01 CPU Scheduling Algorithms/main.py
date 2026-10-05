"""CPU Scheduling Algorithms simulator: FCFS, SJF, Priority, Round Robin."""

import argparse
from dataclasses import dataclass
from typing import List, Tuple

# ponytail: preemptive priority and MLFQ omitted; add when real-time scheduler needed.


@dataclass
class Process:
    pid: str
    arrival: int
    burst: int
    priority: int = 0
    start: int = 0
    finish: int = 0
    wait: int = 0
    turnaround: int = 0


def schedule_fcfs(
    procs: List[Process],
) -> Tuple[List[Process], List[Tuple[str, int, int]]]:
    queue = sorted(
        [Process(p.pid, p.arrival, p.burst, p.priority) for p in procs],
        key=lambda p: p.arrival,
    )
    time = 0
    gantt: List[Tuple[str, int, int]] = []
    for p in queue:
        if time < p.arrival:
            gantt.append(("IDLE", time, p.arrival))
            time = p.arrival
        p.start = time
        p.finish = time + p.burst
        p.turnaround = p.finish - p.arrival
        p.wait = p.turnaround - p.burst
        gantt.append((p.pid, p.start, p.finish))
        time = p.finish
    return queue, gantt


def schedule_sjf(
    procs: List[Process],
) -> Tuple[List[Process], List[Tuple[str, int, int]]]:
    pool = [Process(p.pid, p.arrival, p.burst, p.priority) for p in procs]
    time = 0
    done: List[Process] = []
    gantt: List[Tuple[str, int, int]] = []
    while pool:
        ready = [p for p in pool if p.arrival <= time]
        if not ready:
            next_arr = min(p.arrival for p in pool)
            gantt.append(("IDLE", time, next_arr))
            time = next_arr
            continue
        ready.sort(key=lambda p: (p.burst, p.arrival))
        p = ready[0]
        pool.remove(p)
        p.start = time
        p.finish = time + p.burst
        p.turnaround = p.finish - p.arrival
        p.wait = p.turnaround - p.burst
        gantt.append((p.pid, p.start, p.finish))
        time = p.finish
        done.append(p)
    return done, gantt


def schedule_priority(
    procs: List[Process],
) -> Tuple[List[Process], List[Tuple[str, int, int]]]:
    pool = [Process(p.pid, p.arrival, p.burst, p.priority) for p in procs]
    time = 0
    done: List[Process] = []
    gantt: List[Tuple[str, int, int]] = []
    while pool:
        ready = [p for p in pool if p.arrival <= time]
        if not ready:
            next_arr = min(p.arrival for p in pool)
            gantt.append(("IDLE", time, next_arr))
            time = next_arr
            continue
        ready.sort(key=lambda p: (p.priority, p.arrival))
        p = ready[0]
        pool.remove(p)
        p.start = time
        p.finish = time + p.burst
        p.turnaround = p.finish - p.arrival
        p.wait = p.turnaround - p.burst
        gantt.append((p.pid, p.start, p.finish))
        time = p.finish
        done.append(p)
    return done, gantt


def schedule_rr(
    procs: List[Process], quantum: int = 2
) -> Tuple[List[Process], List[Tuple[str, int, int]]]:
    plist = [Process(p.pid, p.arrival, p.burst, p.priority) for p in procs]
    rem_burst = {p.pid: p.burst for p in plist}
    proc_map = {p.pid: p for p in plist}
    time = 0
    ready: List[Process] = []
    unvisited = sorted(plist, key=lambda p: p.arrival)
    gantt: List[Tuple[str, int, int]] = []

    while unvisited and unvisited[0].arrival <= time:
        ready.append(unvisited.pop(0))

    while ready or unvisited:
        if not ready:
            time = unvisited[0].arrival
            while unvisited and unvisited[0].arrival <= time:
                ready.append(unvisited.pop(0))

        curr = ready.pop(0)
        run_len = min(quantum, rem_burst[curr.pid])
        start_t = time
        time += run_len
        rem_burst[curr.pid] -= run_len
        gantt.append((curr.pid, start_t, time))

        while unvisited and unvisited[0].arrival <= time:
            ready.append(unvisited.pop(0))

        if rem_burst[curr.pid] > 0:
            ready.append(curr)
        else:
            curr.finish = time
            curr.turnaround = curr.finish - curr.arrival
            curr.wait = curr.turnaround - curr.burst

    return plist, gantt


def print_gantt(gantt: List[Tuple[str, int, int]]) -> None:
    bar = "|"
    timeline = f"{gantt[0][1]}"
    for pid, start, end in gantt:
        seg = f" {pid} |"
        bar += seg
        timeline += str(end).rjust(len(seg))
    print("\nGantt Chart:")
    print("-" * len(bar))
    print(bar)
    print("-" * len(bar))
    print(timeline)


def print_metrics(procs: List[Process]) -> None:
    print(f"\n{'PID':<6}{'Arrival':<10}{'Burst':<8}{'Wait':<8}{'Turnaround':<12}")
    print("-" * 44)
    tot_w = 0
    tot_tat = 0
    for p in sorted(procs, key=lambda x: x.pid):
        print(f"{p.pid:<6}{p.arrival:<10}{p.burst:<8}{p.wait:<8}{p.turnaround:<12}")
        tot_w += p.wait
        tot_tat += p.turnaround
    n = len(procs)
    print("-" * 44)
    print(f"Avg Wait Time: {tot_w / n:.2f}")
    print(f"Avg Turnaround Time: {tot_tat / n:.2f}")


def run_tests() -> None:
    cases = [
        Process("P1", 0, 4, 2),
        Process("P2", 1, 3, 1),
        Process("P3", 2, 1, 3),
    ]
    fcfs_res, fcfs_g = schedule_fcfs(cases)
    assert [p.finish for p in fcfs_res] == [4, 7, 8], "FCFS finish times mismatch"
    assert sum(p.wait for p in fcfs_res) == (0 + 3 + 5), "FCFS wait time mismatch"

    sjf_res, _ = schedule_sjf(cases)
    sjf_map = {p.pid: p for p in sjf_res}
    assert sjf_map["P1"].finish == 4
    assert sjf_map["P3"].finish == 5
    assert sjf_map["P2"].finish == 8

    rr_res, rr_g = schedule_rr(cases, quantum=2)
    rr_map = {p.pid: p for p in rr_res}
    assert rr_map["P3"].finish == 5
    assert rr_map["P1"].finish == 7
    assert rr_map["P2"].finish == 8

    prio_res, _ = schedule_priority(cases)
    prio_map = {p.pid: p for p in prio_res}
    assert prio_map["P1"].finish == 4
    assert prio_map["P2"].finish == 7
    assert prio_map["P3"].finish == 8
    print("[PASS] CPU Scheduling tests passed.")


def main() -> None:
    parser = argparse.ArgumentParser(description="CPU Scheduling Simulator")
    parser.add_argument(
        "--algo", choices=["fcfs", "sjf", "priority", "rr"], default="fcfs"
    )
    parser.add_argument("--quantum", type=int, default=2)
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()

    if args.test:
        run_tests()
        return

    sample = [
        Process("P1", 0, 5, 2),
        Process("P2", 1, 3, 1),
        Process("P3", 2, 8, 4),
        Process("P4", 3, 6, 3),
    ]

    print(f"Running algorithm: {args.algo.upper()}")
    if args.algo == "fcfs":
        res, g = schedule_fcfs(sample)
    elif args.algo == "sjf":
        res, g = schedule_sjf(sample)
    elif args.algo == "priority":
        res, g = schedule_priority(sample)
    else:
        res, g = schedule_rr(sample, args.quantum)

    print_gantt(g)
    print_metrics(res)


if __name__ == "__main__":
    main()
