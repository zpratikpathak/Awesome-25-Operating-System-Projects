"""Producer-Consumer Synchronization using Semaphores and Mutex Locks."""

import argparse
import random
import threading
import time
from typing import Any, List, Optional, Tuple

# ponytail: priority queue and multi-tier buffering omitted; add when QoS queueing needed.


class BoundedBuffer:
    def __init__(self, capacity: int = 5):
        self.capacity = capacity
        self.buffer: List[Any] = []
        self.empty_slots = threading.Semaphore(capacity)
        self.full_slots = threading.Semaphore(0)
        self.mutex = threading.Lock()

    def put(self, item: Any, timeout: Optional[float] = None) -> bool:
        if not self.empty_slots.acquire(timeout=timeout if timeout else -1):
            return False
        with self.mutex:
            self.buffer.append(item)
        self.full_slots.release()
        return True

    def get(self, timeout: Optional[float] = None) -> Optional[Any]:
        if not self.full_slots.acquire(timeout=timeout if timeout else -1):
            return None
        with self.mutex:
            item = self.buffer.pop(0)
        self.empty_slots.release()
        return item

    def size(self) -> int:
        with self.mutex:
            return len(self.buffer)


class ConditionBuffer:
    """Alternative implementation using Condition variable."""

    def __init__(self, capacity: int = 5):
        self.capacity = capacity
        self.buffer: List[Any] = []
        self.cond = threading.Condition()

    def put(self, item: Any) -> None:
        with self.cond:
            while len(self.buffer) >= self.capacity:
                self.cond.wait()
            self.buffer.append(item)
            self.cond.notify_all()

    def get(self) -> Any:
        with self.cond:
            while len(self.buffer) == 0:
                self.cond.wait()
            item = self.buffer.pop(0)
            self.cond.notify_all()
            return item


def producer_worker(
    buf: BoundedBuffer,
    pid: int,
    count: int,
    stop_ev: threading.Event,
    produced: List[int],
) -> None:
    for i in range(count):
        if stop_ev.is_set():
            break
        item = pid * 1000 + i
        if buf.put(item, timeout=1.0):
            produced.append(item)
            time.sleep(random.uniform(0.01, 0.05))


def consumer_worker(
    buf: BoundedBuffer, cid: int, stop_ev: threading.Event, consumed: List[int]
) -> None:
    while not stop_ev.is_set() or buf.size() > 0:
        item = buf.get(timeout=0.2)
        if item is not None:
            consumed.append(item)
            time.sleep(random.uniform(0.01, 0.05))


def run_simulation(
    producers_n: int = 2, consumers_n: int = 2, items_each: int = 10, cap: int = 5
) -> Tuple[List[int], List[int]]:
    buf = BoundedBuffer(capacity=cap)
    stop_event = threading.Event()
    produced: List[int] = []
    consumed: List[int] = []

    p_threads = [
        threading.Thread(
            target=producer_worker, args=(buf, i + 1, items_each, stop_event, produced)
        )
        for i in range(producers_n)
    ]
    c_threads = [
        threading.Thread(
            target=consumer_worker, args=(buf, i + 1, stop_event, consumed)
        )
        for i in range(consumers_n)
    ]

    for t in c_threads:
        t.start()
    for t in p_threads:
        t.start()

    for t in p_threads:
        t.join()

    # Producers finished; let consumers drain then trigger shutdown
    time.sleep(0.2)
    stop_event.set()

    for t in c_threads:
        t.join()

    return produced, consumed


def run_tests() -> None:
    # 1. Semaphore-based buffer tests
    buf = BoundedBuffer(capacity=2)
    assert buf.put(10)
    assert buf.put(20)
    assert buf.size() == 2
    assert buf.get() == 10
    assert buf.get() == 20
    assert buf.size() == 0

    # 2. Condition-based buffer test
    cbuf = ConditionBuffer(capacity=2)
    cbuf.put("A")
    cbuf.put("B")
    assert cbuf.get() == "A"
    assert cbuf.get() == "B"

    # 3. Concurrent multi-producer multi-consumer execution
    prod, cons = run_simulation(producers_n=3, consumers_n=2, items_each=20, cap=4)
    assert len(prod) == 60, f"Expected 60 produced items, got {len(prod)}"
    assert sorted(prod) == sorted(
        cons
    ), "Produced and consumed items must match exactly"
    print("[PASS] Producer-Consumer Synchronization tests passed.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Producer-Consumer Synchronization Simulator"
    )
    parser.add_argument("--producers", type=int, default=2)
    parser.add_argument("--consumers", type=int, default=2)
    parser.add_argument("--items", type=int, default=8)
    parser.add_argument("--capacity", type=int, default=4)
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()

    if args.test:
        run_tests()
        return

    print(
        f"Starting simulation: {args.producers} Producers, {args.consumers} Consumers, Buffer Cap {args.capacity}"
    )
    prod, cons = run_simulation(
        args.producers, args.consumers, args.items, args.capacity
    )
    print(f"\nTotal Items Produced : {len(prod)}")
    print(f"Total Items Consumed : {len(cons)}")
    print(f"Items Match Exactly  : {sorted(prod) == sorted(cons)}")


if __name__ == "__main__":
    main()
