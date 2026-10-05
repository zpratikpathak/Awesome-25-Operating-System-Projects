"""Mutual Exclusion and Synchronization Primitives built from Hardware Atomics."""

import argparse
import threading
import time
from typing import List

# ponytail: hardware memory barriers and x86 LOCK CMPXCHG assembly omitted; add when writing bare-metal OS kernel.


class AtomicWord:
    """Simulates CPU atomic word instruction with Compare-And-Swap (CAS)."""

    def __init__(self, value: int = 0) -> None:
        self._value = value
        self._lock = threading.Lock()

    def get(self) -> int:
        with self._lock:
            return self._value

    def set(self, val: int) -> None:
        with self._lock:
            self._value = val

    def compare_and_swap(self, expected: int, new_val: int) -> bool:
        with self._lock:
            if self._value == expected:
                self._value = new_val
                return True
            return False

    def get_and_set(self, new_val: int) -> int:
        with self._lock:
            old = self._value
            self._value = new_val
            return old


class CASSpinlock:
    """Spinlock implemented using hardware Compare-And-Swap."""

    def __init__(self) -> None:
        self.state = AtomicWord(0)  # 0 = unlocked, 1 = locked

    def acquire(self) -> None:
        while not self.state.compare_and_swap(0, 1):
            time.sleep(0.0001)  # Yield CPU slice

    def release(self) -> None:
        self.state.set(0)

    def __enter__(self) -> None:
        self.acquire()

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.release()


class PetersonMutex:
    """Peterson's 2-Thread Mutual Exclusion Algorithm."""

    def __init__(self) -> None:
        self.flag = [False, False]
        self.turn = 0
        self._lock = threading.Lock()  # Protect volatile flag simulation

    def acquire(self, thread_id: int) -> None:
        other = 1 - thread_id
        with self._lock:
            self.flag[thread_id] = True
            self.turn = other

        while True:
            with self._lock:
                should_wait = self.flag[other] and self.turn == other
            if not should_wait:
                break
            time.sleep(0.0001)

    def release(self, thread_id: int) -> None:
        with self._lock:
            self.flag[thread_id] = False


class LamportBakeryMutex:
    """Lamport's Bakery Algorithm for N-Thread Mutual Exclusion."""

    def __init__(self, num_threads: int) -> None:
        self.n = num_threads
        self.entering = [False] * num_threads
        self.ticket = [0] * num_threads
        self._lock = threading.Lock()

    def acquire(self, thread_id: int) -> None:
        with self._lock:
            self.entering[thread_id] = True
            self.ticket[thread_id] = (max(self.ticket) + 1) if self.ticket else 1
            self.entering[thread_id] = False

        for other in range(self.n):
            if other == thread_id:
                continue

            # Wait while other thread is taking ticket
            while True:
                with self._lock:
                    wait_entering = self.entering[other]
                if not wait_entering:
                    break
                time.sleep(0.0001)

            # Wait while other thread has priority ticket
            while True:
                with self._lock:
                    other_num = self.ticket[other]
                    my_num = self.ticket[thread_id]
                if other_num == 0:
                    break
                # (ticket[other], other) < (ticket[i], i)
                if (other_num, other) > (my_num, thread_id):
                    break
                time.sleep(0.0001)

    def release(self, thread_id: int) -> None:
        with self._lock:
            self.ticket[thread_id] = 0


class AtomicCountingSemaphore:
    """Counting Semaphore built using CAS atomic loops."""

    def __init__(self, initial_permits: int = 1) -> None:
        self.permits = AtomicWord(initial_permits)

    def acquire(self) -> None:
        while True:
            curr = self.permits.get()
            if curr > 0 and self.permits.compare_and_swap(curr, curr - 1):
                return
            time.sleep(0.0001)

    def release(self) -> None:
        while True:
            curr = self.permits.get()
            if self.permits.compare_and_swap(curr, curr + 1):
                return


def run_tests() -> None:
    # 1. Peterson Mutex Test (2 threads)
    peterson = PetersonMutex()
    counter_p = 0
    increments_per_t = 1000

    def peterson_worker(tid: int):
        nonlocal counter_p
        for _ in range(increments_per_t):
            peterson.acquire(tid)
            try:
                curr = counter_p
                time.sleep(0.00001)
                counter_p = curr + 1
            finally:
                peterson.release(tid)

    t0 = threading.Thread(target=peterson_worker, args=(0,))
    t1 = threading.Thread(target=peterson_worker, args=(1,))
    t0.start()
    t1.start()
    t0.join()
    t1.join()
    assert counter_p == 2000, f"Peterson counter mismatch: {counter_p}"

    # 2. Lamport Bakery Mutex Test (4 threads)
    num_threads = 4
    bakery = LamportBakeryMutex(num_threads)
    counter_b = 0
    bakery_incs = 500

    def bakery_worker(tid: int):
        nonlocal counter_b
        for _ in range(bakery_incs):
            bakery.acquire(tid)
            try:
                curr = counter_b
                counter_b = curr + 1
            finally:
                bakery.release(tid)

    threads_b = [
        threading.Thread(target=bakery_worker, args=(i,)) for i in range(num_threads)
    ]
    for t in threads_b:
        t.start()
    for t in threads_b:
        t.join()
    assert (
        counter_b == num_threads * bakery_incs
    ), f"Bakery counter mismatch: {counter_b}"

    # 3. CAS Spinlock Test
    spinlock = CASSpinlock()
    counter_s = 0

    def spinlock_worker():
        nonlocal counter_s
        for _ in range(500):
            with spinlock:
                counter_s += 1

    threads_s = [threading.Thread(target=spinlock_worker) for _ in range(4)]
    for t in threads_s:
        t.start()
    for t in threads_s:
        t.join()
    assert counter_s == 2000, f"CAS spinlock counter mismatch: {counter_s}"

    # 4. Counting Semaphore Capacity Enforcement
    sem = AtomicCountingSemaphore(initial_permits=2)
    active_workers = 0
    max_concurrent = 0
    sem_lock = threading.Lock()

    def sem_worker():
        nonlocal active_workers, max_concurrent
        sem.acquire()
        try:
            with sem_lock:
                active_workers += 1
                if active_workers > max_concurrent:
                    max_concurrent = active_workers
            time.sleep(0.01)
            with sem_lock:
                active_workers -= 1
        finally:
            sem.release()

    threads_sem = [threading.Thread(target=sem_worker) for _ in range(6)]
    for t in threads_sem:
        t.start()
    for t in threads_sem:
        t.join()
    assert (
        max_concurrent <= 2
    ), f"Semaphore allowed {max_concurrent} concurrent threads (limit 2)"

    print("[PASS] Mutex and Semaphore from Atomics tests passed.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Mutex and Semaphore Primitives from Atomics"
    )
    parser.add_argument(
        "--primitive", choices=["cas", "peterson", "bakery", "sem"], default="bakery"
    )
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()

    if args.test:
        run_tests()
        return

    print(f"=== Synchronization Primitive Demo: {args.primitive.upper()} ===")
    if args.primitive == "bakery":
        bakery = LamportBakeryMutex(3)
        for i in range(3):
            bakery.acquire(i)
            print(
                f"[Thread {i}] Entered critical section via Lamport Bakery Ticket: {bakery.ticket}"
            )
            bakery.release(i)
    elif args.primitive == "cas":
        lock = CASSpinlock()
        with lock:
            print("Acquired CAS spinlock. Lock word is 1.")
        print("Released CAS spinlock. Lock word is 0.")
    elif args.primitive == "peterson":
        pm = PetersonMutex()
        pm.acquire(0)
        print("Thread 0 entered via Peterson Algorithm.")
        pm.release(0)
        pm.acquire(1)
        print("Thread 1 entered via Peterson Algorithm.")
        pm.release(1)
    else:
        sem = AtomicCountingSemaphore(2)
        print(f"Initial permits: {sem.permits.get()}")
        sem.acquire()
        print(f"Acquired 1 permit. Remaining: {sem.permits.get()}")
        sem.release()
        print(f"Released 1 permit. Total: {sem.permits.get()}")


if __name__ == "__main__":
    main()
