"""Multilevel Feedback Queue (MLFQ) CPU Scheduler Simulator."""

import argparse
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

# ponytail: dynamic queue count and proportional share lottery tickets omitted; add when arbitrary SLAs and weighted fair queuing needed.


@dataclass
class Job:
    pid: str
    arrival: int
    burst: int
    io_freq: int = 0  # Yields for I/O every io_freq CPU ticks
    io_dur: int = 0  # Duration of I/O wait in ticks
    remaining: int = 0
    priority: int = 0
    allotment_used: int = 0
    io_remaining: int = 0
    start_time: Optional[int] = None
    finish_time: int = 0
    wait_time: int = 0

    def __post_init__(self):
        self.remaining = self.burst


class MLFQScheduler:
    """OSTEP-compliant 3-tier Multilevel Feedback Queue CPU Scheduler."""

    def __init__(
        self,
        quantums: List[int] = None,
        allotments: List[int] = None,
        boost_interval: int = 50,
    ):
        # 3 Queues: Q0 (highest), Q1 (medium), Q2 (lowest)
        self.quantums = quantums or [2, 4, 8]
        self.allotments = allotments or [4, 8, 16]
        self.boost_interval = boost_interval
        self.queues: List[List[Job]] = [[], [], []]
        self.time = 0
        self.gantt: List[Tuple[str, int, int, int]] = (
            []
        )  # (pid, priority, start_time, end_time)

    def add_job(self, job: Job) -> None:
        job.priority = 0
        job.allotment_used = 0
        self.queues[0].append(job)

    def priority_boost(self) -> None:
        """Rule 5: Periodically boost all active jobs back to top queue Q0."""
        boosted = []
        for q_idx in range(len(self.queues)):
            while self.queues[q_idx]:
                job = self.queues[q_idx].pop(0)
                job.priority = 0
                job.allotment_used = 0
                boosted.append(job)
        self.queues[0] = boosted

    def schedule(
        self, jobs: List[Job]
    ) -> Tuple[List[Job], List[Tuple[str, int, int, int]]]:
        unstarted = sorted(
            [Job(j.pid, j.arrival, j.burst, j.io_freq, j.io_dur) for j in jobs],
            key=lambda x: x.arrival,
        )
        completed: List[Job] = []
        blocked: List[Job] = []

        current_job: Optional[Job] = None
        current_slice = 0

        while unstarted or any(self.queues) or blocked or current_job:
            # 1. Admit arriving jobs (Rule 3: new jobs start at Q0)
            while unstarted and unstarted[0].arrival <= self.time:
                new_j = unstarted.pop(0)
                self.add_job(new_j)

            # 2. Advance I/O blocked jobs
            unblocked = []
            for b_job in blocked:
                b_job.io_remaining -= 1
                if b_job.io_remaining <= 0:
                    unblocked.append(b_job)
            for ub in unblocked:
                blocked.remove(ub)
                self.queues[ub.priority].append(ub)

            # 3. Rule 5: Priority Boost
            if self.time > 0 and (self.time % self.boost_interval) == 0:
                self.priority_boost()
                if current_job:
                    current_job.priority = 0
                    current_job.allotment_used = 0

            # 4. Context Switch if current job is done or preempted by higher priority
            highest_active_queue = None
            for q_idx, q in enumerate(self.queues):
                if q:
                    highest_active_queue = q_idx
                    break

            if (
                current_job
                and highest_active_queue is not None
                and highest_active_queue < current_job.priority
            ):
                # Preempt current job
                self.queues[current_job.priority].append(current_job)
                current_job = None
                current_slice = 0

            if current_job is None and highest_active_queue is not None:
                current_job = self.queues[highest_active_queue].pop(0)
                current_slice = 0

            if current_job is None:
                # CPU Idle
                if not self.gantt or self.gantt[-1][0] != "IDLE":
                    self.gantt.append(("IDLE", -1, self.time, self.time + 1))
                else:
                    last = self.gantt[-1]
                    self.gantt[-1] = (last[0], last[1], last[2], self.time + 1)
                self.time += 1
                continue

            # 5. Execute 1 tick on current job
            if current_job.start_time is None:
                current_job.start_time = self.time

            # Update Gantt log
            if (
                self.gantt
                and self.gantt[-1][0] == current_job.pid
                and self.gantt[-1][1] == current_job.priority
            ):
                last = self.gantt[-1]
                self.gantt[-1] = (last[0], last[1], last[2], self.time + 1)
            else:
                self.gantt.append(
                    (current_job.pid, current_job.priority, self.time, self.time + 1)
                )

            current_job.remaining -= 1
            current_job.allotment_used += 1
            current_slice += 1
            self.time += 1

            # 6. Check Job Completion
            if current_job.remaining <= 0:
                current_job.finish_time = self.time
                completed.append(current_job)
                current_job = None
                current_slice = 0
                continue

            # 7. Check I/O Yield
            if (
                current_job.io_freq > 0
                and (current_job.burst - current_job.remaining) % current_job.io_freq
                == 0
            ):
                current_job.io_remaining = current_job.io_dur
                blocked.append(current_job)
                current_job = None
                current_slice = 0
                continue

            # 8. Rule 4: Demote job if allotment exhausted, or round-robin if quantum expired
            q_idx = current_job.priority
            if current_job.allotment_used >= self.allotments[q_idx]:
                # Demote
                next_prio = min(len(self.queues) - 1, current_job.priority + 1)
                current_job.priority = next_prio
                current_job.allotment_used = 0
                self.queues[next_prio].append(current_job)
                current_job = None
                current_slice = 0
            elif current_slice >= self.quantums[q_idx]:
                # Slice expired: Round robin at same level
                self.queues[q_idx].append(current_job)
                current_job = None
                current_slice = 0

        # Calculate metrics
        for c in completed:
            tat = c.finish_time - c.arrival
            c.wait_time = tat - c.burst

        return completed, self.gantt


def run_tests() -> None:
    # Test 1: Demotion of CPU-bound job
    long_job = Job(pid="CPU_BOUND", arrival=0, burst=20)
    scheduler = MLFQScheduler(
        quantums=[2, 4, 8], allotments=[4, 8, 16], boost_interval=100
    )
    done, gantt = scheduler.schedule([long_job])

    assert done[0].finish_time == 20, "Total finish time mismatch"
    # Verify demotion sequence in Gantt: Q0 -> Q1 -> Q2
    priorities_visited = [g[1] for g in gantt if g[0] == "CPU_BOUND"]
    assert (
        0 in priorities_visited and 1 in priorities_visited and 2 in priorities_visited
    ), "Job failed to demote across tiers"

    # Test 2: I/O job retains priority in Q0
    io_job = Job(pid="IO_JOB", arrival=0, burst=10, io_freq=1, io_dur=2)
    scheduler2 = MLFQScheduler(
        quantums=[2, 4, 8], allotments=[15, 20, 30], boost_interval=100
    )
    done_io, gantt_io = scheduler2.schedule([io_job])
    io_prios = {g[1] for g in gantt_io if g[0] == "IO_JOB"}
    assert io_prios == {0}, "I/O job should have stayed in Q0"

    # Test 3: Priority Boost resets demoted jobs
    scheduler3 = MLFQScheduler(
        quantums=[2, 4, 8], allotments=[2, 4, 8], boost_interval=10
    )
    j_boost = Job(pid="BOOST_TEST", arrival=0, burst=25)
    done_b, gantt_b = scheduler3.schedule([j_boost])
    # Check that Q0 appears multiple times in gantt due to boost
    q0_segments = [g for g in gantt_b if g[1] == 0]
    assert len(q0_segments) >= 2, "Priority boost failed to return demoted job to Q0"

    print("[PASS] Multilevel Feedback Queue Scheduler tests passed.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Multilevel Feedback Queue (MLFQ) Simulator"
    )
    parser.add_argument("--test", action="store_true", help="Run automated test suite")
    parser.add_argument("--boost", type=int, default=30, help="Priority boost period")
    args = parser.parse_args()

    if args.test:
        run_tests()
        return

    print("=================================================================")
    print("  Multilevel Feedback Queue (MLFQ) CPU Scheduler")
    print("=================================================================\n")

    test_jobs = [
        Job(pid="Job_CPU_1", arrival=0, burst=25),
        Job(pid="Job_CPU_2", arrival=2, burst=20),
        Job(pid="Job_IO_Interactive", arrival=4, burst=12, io_freq=2, io_dur=2),
    ]

    scheduler = MLFQScheduler(
        quantums=[2, 4, 8], allotments=[4, 8, 16], boost_interval=args.boost
    )
    completed, gantt = scheduler.schedule(test_jobs)

    print("--- [Gantt Timeline (PID @ Queue Level)] ---")
    timeline_str = ""
    for pid, prio, start, end in gantt:
        p_str = f"Q{prio}" if prio >= 0 else "IDLE"
        timeline_str += f"[{start:2d}-{end:2d}] {pid:<18} ({p_str})\n"
    print(timeline_str)

    print("--- [Process Performance Metrics] ---")
    print(
        f"{'PID':<20}{'Arrival':<10}{'Burst':<8}{'Finish':<10}{'Wait':<8}{'Turnaround':<12}"
    )
    print("-" * 68)
    for j in sorted(completed, key=lambda x: x.pid):
        tat = j.finish_time - j.arrival
        print(
            f"{j.pid:<20}{j.arrival:<10}{j.burst:<8}{j.finish_time:<10}{j.wait_time:<8}{tat:<12}"
        )


if __name__ == "__main__":
    main()
