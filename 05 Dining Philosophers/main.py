"""Dining Philosophers Problem: Deadlock Prevention via Resource Hierarchy."""

import argparse
import random
import threading
import time
from typing import List

# ponytail: waiter/monitor-based central arbitrator omitted; add when strict FIFO fairness required.

STATUS_THINKING = "THINKING"
STATUS_HUNGRY = "HUNGRY"
STATUS_EATING = "EATING"


class Philosopher(threading.Thread):
    def __init__(
        self,
        pid: int,
        left_fork: threading.Lock,
        right_fork: threading.Lock,
        meals_target: int,
        status_table: List[str],
        print_lock: threading.Lock,
        stop_event: threading.Event,
    ):
        super().__init__()
        self.pid = pid
        # Resource hierarchy deadlock prevention: acquire lower index first
        left_idx = pid
        right_idx = (pid + 1) % len(status_table)
        if left_idx < right_idx:
            self.first_fork = left_fork
            self.second_fork = right_fork
        else:
            self.first_fork = right_fork
            self.second_fork = left_fork

        self.meals_target = meals_target
        self.meals_eaten = 0
        self.status_table = status_table
        self.print_lock = print_lock
        self.stop_event = stop_event

    def update_status(self, new_status: str) -> None:
        self.status_table[self.pid] = new_status
        with self.print_lock:
            statuses = " | ".join(
                f"P{i}: {self.status_table[i]:<8}"
                for i in range(len(self.status_table))
            )
            print(f"[Cycle] {statuses}")

    def run(self) -> None:
        while not self.stop_event.is_set():
            if self.meals_target > 0 and self.meals_eaten >= self.meals_target:
                break

            # Thinking
            self.update_status(STATUS_THINKING)
            time.sleep(random.uniform(0.01, 0.04))

            # Hungry
            self.update_status(STATUS_HUNGRY)
            with self.first_fork:
                with self.second_fork:
                    # Eating
                    self.update_status(STATUS_EATING)
                    self.meals_eaten += 1
                    time.sleep(random.uniform(0.01, 0.04))

        self.update_status("DONE")


def run_dining_simulation(
    num_philosophers: int = 5, meals: int = 3, verbose: bool = True
) -> List[int]:
    forks = [threading.Lock() for _ in range(num_philosophers)]
    status = [STATUS_THINKING] * num_philosophers
    print_lock = threading.Lock()
    stop_event = threading.Event()

    philosophers = [
        Philosopher(
            pid=i,
            left_fork=forks[i],
            right_fork=forks[(i + 1) % num_philosophers],
            meals_target=meals,
            status_table=status,
            print_lock=print_lock if verbose else threading.Lock(),
            stop_event=stop_event,
        )
        for i in range(num_philosophers)
    ]

    for p in philosophers:
        p.start()

    for p in philosophers:
        p.join(timeout=10.0)

    stop_event.set()
    return [p.meals_eaten for p in philosophers]


def run_tests() -> None:
    # Verify deadlock-free completion with 5 philosophers eating 4 times
    eaten = run_dining_simulation(num_philosophers=5, meals=4, verbose=False)
    assert len(eaten) == 5, "All 5 philosophers must report meal counts"
    assert all(
        m == 4 for m in eaten
    ), f"Every philosopher must eat 4 meals, got {eaten}"
    print("[PASS] Dining Philosophers deadlock prevention tests passed.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Dining Philosophers Simulator")
    parser.add_argument("--count", type=int, default=5, help="Number of philosophers")
    parser.add_argument(
        "--meals", type=int, default=3, help="Meals each philosopher eats before done"
    )
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()

    if args.test:
        run_tests()
        return

    print(
        f"Starting Dining Philosophers ({args.count} philosophers, {args.meals} meals each)..."
    )
    results = run_dining_simulation(args.count, args.meals, verbose=True)
    print("\nSimulation complete. Meals eaten by philosopher:")
    for idx, count in enumerate(results):
        print(f"Philosopher {idx}: {count} meals")


if __name__ == "__main__":
    main()
