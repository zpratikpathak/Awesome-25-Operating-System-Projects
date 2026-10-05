"""Readers-Writers Problem: Reader-Preference vs Writer-Fair Synchronization."""

import argparse
import random
import threading
import time
from typing import Dict, List, Tuple

# ponytail: Read-Copy-Update (RCU) lockless reader path omitted; add when read concurrency dominates.


class ReaderPreferenceLock:
    """Classic 1st readers-writers solution: readers can starve writers."""

    def __init__(self):
        self.readers = 0
        self.read_mutex = threading.Lock()
        self.resource_lock = threading.Lock()

    def acquire_read(self) -> None:
        with self.read_mutex:
            self.readers += 1
            if self.readers == 1:
                self.resource_lock.acquire()

    def release_read(self) -> None:
        with self.read_mutex:
            self.readers -= 1
            if self.readers == 0:
                self.resource_lock.release()

    def acquire_write(self) -> None:
        self.resource_lock.acquire()

    def release_write(self) -> None:
        self.resource_lock.release()


class FairLock:
    """Fair readers-writers solution using a turnstile to prevent writer starvation."""

    def __init__(self):
        self.readers = 0
        self.read_mutex = threading.Lock()
        self.resource_lock = threading.Lock()
        self.turnstile = threading.Lock()

    def acquire_read(self) -> None:
        with self.turnstile:
            pass  # wait for any pending writer in turnstile
        with self.read_mutex:
            self.readers += 1
            if self.readers == 1:
                self.resource_lock.acquire()

    def release_read(self) -> None:
        with self.read_mutex:
            self.readers -= 1
            if self.readers == 0:
                self.resource_lock.release()

    def acquire_write(self) -> None:
        self.turnstile.acquire()
        self.resource_lock.acquire()

    def release_write(self) -> None:
        self.resource_lock.release()
        self.turnstile.release()


class SharedData:
    def __init__(self):
        self.value = 0
        self.active_readers = 0
        self.active_writers = 0
        self.max_concurrent_readers = 0
        self.violations = 0
        self.state_lock = threading.Lock()

    def start_read(self) -> None:
        with self.state_lock:
            self.active_readers += 1
            if self.active_readers > self.max_concurrent_readers:
                self.max_concurrent_readers = self.active_readers
            if self.active_writers > 0:
                self.violations += 1

    def end_read(self) -> None:
        with self.state_lock:
            self.active_readers -= 1

    def start_write(self) -> None:
        with self.state_lock:
            self.active_writers += 1
            if self.active_readers > 0 or self.active_writers > 1:
                self.violations += 1

    def end_write(self) -> None:
        with self.state_lock:
            self.active_writers -= 1


def reader_task(
    lock, shared: SharedData, ops: int, read_log: List[int], stop_ev: threading.Event
) -> None:
    for _ in range(ops):
        if stop_ev.is_set():
            break
        lock.acquire_read()
        shared.start_read()
        val = shared.value
        read_log.append(val)
        time.sleep(random.uniform(0.005, 0.015))
        shared.end_read()
        lock.release_read()
        time.sleep(random.uniform(0.005, 0.01))


def writer_task(lock, shared: SharedData, ops: int, stop_ev: threading.Event) -> None:
    for _ in range(ops):
        if stop_ev.is_set():
            break
        lock.acquire_write()
        shared.start_write()
        shared.value += 1
        time.sleep(random.uniform(0.01, 0.02))
        shared.end_write()
        lock.release_write()
        time.sleep(random.uniform(0.005, 0.01))


def run_experiment(
    mode: str = "fair", num_readers: int = 5, num_writers: int = 2, ops_each: int = 5
) -> Tuple[SharedData, int]:
    lock = FairLock() if mode == "fair" else ReaderPreferenceLock()
    shared = SharedData()
    stop_ev = threading.Event()
    read_log: List[int] = []

    r_threads = [
        threading.Thread(
            target=reader_task, args=(lock, shared, ops_each, read_log, stop_ev)
        )
        for _ in range(num_readers)
    ]
    w_threads = [
        threading.Thread(target=writer_task, args=(lock, shared, ops_each, stop_ev))
        for _ in range(num_writers)
    ]

    for t in r_threads + w_threads:
        t.start()

    for t in r_threads + w_threads:
        t.join(timeout=10.0)

    stop_ev.set()
    return shared, len(read_log)


def run_tests() -> None:
    # Test fair lock with concurrent readers and writers
    shared_fair, reads_fair = run_experiment(
        mode="fair", num_readers=4, num_writers=2, ops_each=10
    )
    assert (
        shared_fair.violations == 0
    ), f"Found {shared_fair.violations} safety violations in FairLock"
    assert shared_fair.value == 20, f"Expected final value 20, got {shared_fair.value}"
    assert shared_fair.max_concurrent_readers >= 1, "Should allow concurrent reads"

    # Test reader-preference lock
    shared_pref, _ = run_experiment(
        mode="reader-preference", num_readers=4, num_writers=2, ops_each=10
    )
    assert (
        shared_pref.violations == 0
    ), f"Found {shared_pref.violations} safety violations in ReaderPreferenceLock"
    assert shared_pref.value == 20, f"Expected final value 20, got {shared_pref.value}"

    print("[PASS] Readers-Writers synchronization tests passed.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Readers-Writers Problem Simulator")
    parser.add_argument("--mode", choices=["reader-preference", "fair"], default="fair")
    parser.add_argument("--readers", type=int, default=5)
    parser.add_argument("--writers", type=int, default=2)
    parser.add_argument("--ops", type=int, default=5)
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()

    if args.test:
        run_tests()
        return

    print(f"Starting Readers-Writers Simulation ({args.mode} mode)")
    print(
        f"Readers: {args.readers}, Writers: {args.writers}, Operations each: {args.ops}"
    )
    shared, total_reads = run_experiment(
        args.mode, args.readers, args.writers, args.ops
    )

    print("\nResults:")
    print(
        f"Final Shared Value         : {shared.value} (Expected {args.writers * args.ops})"
    )
    print(f"Total Successful Reads     : {total_reads}")
    print(f"Max Concurrent Readers     : {shared.max_concurrent_readers}")
    print(f"Mutual Exclusion Violations: {shared.violations}")


if __name__ == "__main__":
    main()
