# 17 Mutex and Semaphore from Atomics

## Description

Implementation of mutual exclusion and synchronization algorithms constructed from basic atomic memory operations. Features Peterson's Algorithm, Lamport's Bakery Algorithm (N-process mutual exclusion), hardware Compare-And-Swap (CAS) spinlocks, and counting semaphores.

## Features

- Hardware CAS instruction emulation (`compare_and_swap`, `get_and_set`)
- Peterson's 2-Thread mutual exclusion algorithm with `flag` and `turn` variables
- Lamport's Bakery Algorithm for $N$ threads using ticket numbers and lexicographic ordering without hardware atomic locks
- CAS Spinlock supporting Python context manager syntax (`with spinlock:`)
- Atomic Counting Semaphore built using CAS retry loops
- Thread race condition prevention validation test suite (`--test`)

## Tools Needed

- Python 3.8+ (Standard Library only)

## How to Run

Run Lamport Bakery demo:
```bash
python main.py --primitive bakery
```

Run other primitives:
```bash
python main.py --primitive cas
python main.py --primitive peterson
python main.py --primitive sem
```

Run test suite:
```bash
python main.py --test
```

## Usage / Examples

```text
$ python main.py --primitive bakery
=== Synchronization Primitive Demo: BAKERY ===
[Thread 0] Entered critical section via Lamport Bakery Ticket: [1, 0, 0]
[Thread 1] Entered critical section via Lamport Bakery Ticket: [0, 2, 0]
[Thread 2] Entered critical section via Lamport Bakery Ticket: [0, 0, 3]
```
