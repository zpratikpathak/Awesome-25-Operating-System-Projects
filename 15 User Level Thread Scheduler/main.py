"""User-Level Thread (Fiber / Green Thread) Cooperative Scheduler."""

import argparse
import collections
from enum import Enum
from typing import Any, Callable, Deque, Dict, Generator, List, Optional

# ponytail: assembly swapcontext/setjmp register saving and preemptive signal timers omitted; add when native C ABI fiber runtime needed.


class FiberState(Enum):
    READY = "READY"
    RUNNING = "RUNNING"
    SLEEPING = "SLEEPING"
    BLOCKED = "BLOCKED"
    TERMINATED = "TERMINATED"


class Fiber:
    def __init__(self, tid: int, name: str, gen: Generator, priority: int = 10) -> None:
        self.tid = tid
        self.name = name
        self.gen = gen
        self.priority = priority
        self.state = FiberState.READY
        self.wake_tick = 0
        self.return_value: Any = None
        self.wait_tid: Optional[int] = None


class YieldSyscall:
    pass


class SleepSyscall:
    def __init__(self, ticks: int) -> None:
        self.ticks = ticks


class JoinSyscall:
    def __init__(self, target_tid: int) -> None:
        self.target_tid = target_tid


class FiberScheduler:
    def __init__(self) -> None:
        self.next_tid = 1
        self.current_fiber: Optional[Fiber] = None
        self.ready_queue: Deque[Fiber] = collections.deque()
        self.sleep_list: List[Fiber] = []
        self.all_fibers: Dict[int, Fiber] = {}
        # target_tid -> list of waiting fibers
        self.join_waiters: Dict[int, List[Fiber]] = {}
        self.ticks = 0
        self.trace_log: List[str] = []

    def spawn(
        self,
        fn: Callable[..., Generator],
        *args: Any,
        name: Optional[str] = None,
        priority: int = 10,
    ) -> int:
        tid = self.next_tid
        self.next_tid += 1
        fiber_name = name or f"Fiber-{tid}"
        gen = fn(*args)
        f = Fiber(tid=tid, name=fiber_name, gen=gen, priority=priority)
        self.all_fibers[tid] = f
        self.ready_queue.append(f)
        return tid

    def run(self, max_ticks: int = 1000) -> None:
        while (self.ready_queue or self.sleep_list) and self.ticks < max_ticks:
            self.ticks += 1

            # 1. Wake sleeping fibers whose wake_tick <= self.ticks
            woken: List[Fiber] = []
            remaining_sleep: List[Fiber] = []
            for f in self.sleep_list:
                if f.wake_tick <= self.ticks:
                    f.state = FiberState.READY
                    woken.append(f)
                else:
                    remaining_sleep.append(f)
            self.sleep_list = remaining_sleep
            self.ready_queue.extend(woken)

            if not self.ready_queue:
                continue

            # 2. Pick next ready fiber (Round-Robin)
            fiber = self.ready_queue.popleft()
            self.current_fiber = fiber
            fiber.state = FiberState.RUNNING

            try:
                # Step generator context
                cmd = fiber.gen.send(None)
                self.trace_log.append(f"T{self.ticks}:{fiber.name}:RUN")

                # Handle cooperative syscalls
                if isinstance(cmd, SleepSyscall):
                    fiber.state = FiberState.SLEEPING
                    fiber.wake_tick = self.ticks + cmd.ticks
                    self.sleep_list.append(fiber)
                elif isinstance(cmd, JoinSyscall):
                    target = self.all_fibers.get(cmd.target_tid)
                    if target and target.state != FiberState.TERMINATED:
                        fiber.state = FiberState.BLOCKED
                        fiber.wait_tid = cmd.target_tid
                        self.join_waiters.setdefault(cmd.target_tid, []).append(fiber)
                    else:
                        fiber.state = FiberState.READY
                        self.ready_queue.append(fiber)
                else:  # YieldSyscall or generic yield
                    fiber.state = FiberState.READY
                    self.ready_queue.append(fiber)

            except StopIteration as ret:
                fiber.state = FiberState.TERMINATED
                fiber.return_value = ret.value
                self.trace_log.append(f"T{self.ticks}:{fiber.name}:TERM")

                # Unblock fibers waiting on this fiber
                waiters = self.join_waiters.pop(fiber.tid, [])
                for w in waiters:
                    w.state = FiberState.READY
                    self.ready_queue.append(w)

            self.current_fiber = None


# Public Fiber API (used by fiber generator functions)
def fiber_yield() -> Generator:
    return (yield YieldSyscall())


def fiber_sleep(ticks: int) -> Generator:
    return (yield SleepSyscall(ticks))


def fiber_join(tid: int) -> Generator:
    return (yield JoinSyscall(tid))


def run_tests() -> None:
    sched = FiberScheduler()
    events: List[str] = []

    # 1. Cooperative Yielding Interleaving Test
    def task_a():
        events.append("A1")
        yield from fiber_yield()
        events.append("A2")
        yield from fiber_yield()
        events.append("A3")

    def task_b():
        events.append("B1")
        yield from fiber_yield()
        events.append("B2")

    sched.spawn(task_a, name="TaskA")
    sched.spawn(task_b, name="TaskB")
    sched.run()

    # Round robin yields should produce: A1, B1, A2, B2, A3
    assert events == ["A1", "B1", "A2", "B2", "A3"], f"Interleaving failed: {events}"

    # 2. Fiber Sleep Test
    sched_sleep = FiberScheduler()
    sleep_events: List[str] = []

    def sleeping_fiber():
        sleep_events.append("S_START")
        yield from fiber_sleep(2)
        sleep_events.append("S_WOKE")

    def busy_fiber():
        for i in range(3):
            sleep_events.append(f"B{i}")
            yield from fiber_yield()

    sched_sleep.spawn(sleeping_fiber, name="Sleeper")
    sched_sleep.spawn(busy_fiber, name="Busy")
    sched_sleep.run()

    assert sleep_events[0] == "S_START"
    assert "S_WOKE" in sleep_events
    # Busy fiber must make progress while Sleeper is asleep
    assert sleep_events.index("B0") < sleep_events.index("S_WOKE")

    # 3. Fiber Join Test
    sched_join = FiberScheduler()
    join_res: List[str] = []

    def worker():
        yield from fiber_yield()
        return 42

    def parent():
        tid = sched_join.spawn(worker, name="Worker")
        join_res.append("PARENT_WAITING")
        yield from fiber_join(tid)
        child = sched_join.all_fibers[tid]
        join_res.append(f"PARENT_DONE:{child.return_value}")

    sched_join.spawn(parent, name="Parent")
    sched_join.run()
    assert join_res == ["PARENT_WAITING", "PARENT_DONE:42"]

    print("[PASS] User Level Thread Scheduler tests passed.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="User-Level Green Thread / Fiber Scheduler"
    )
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()

    if args.test:
        run_tests()
        return

    print("=== User-Level Cooperative Thread Scheduler ===")
    sched = FiberScheduler()

    def producer():
        for item in ["block_A", "block_B", "block_C"]:
            print(f"[Producer] Created {item}")
            yield from fiber_yield()

    def consumer():
        for _ in range(3):
            print("[Consumer] Processing available item...")
            yield from fiber_yield()

    def background_timer():
        print("[Timer] Sleeping for 2 ticks...")
        yield from fiber_sleep(2)
        print("[Timer] Timer expired, waking up!")

    sched.spawn(producer, name="Producer")
    sched.spawn(consumer, name="Consumer")
    sched.spawn(background_timer, name="Timer")

    print("\nStarting Fiber Run Loop:")
    sched.run()
    print(f"\nExecution finished in {sched.ticks} ticks.")
    print("Trace log:", sched.trace_log[:8])


if __name__ == "__main__":
    main()
