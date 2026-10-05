# 15 User Level Thread Scheduler

## Description

A pure user-space cooperative thread (green thread / fiber) scheduler. Implements context saving and yielding via generator execution states, run queues, sleep queues, and cooperative blocking (`yield`, `sleep`, `join`).

## Features

- M:1 user-level thread scheduler running multiple logical execution contexts on a single OS thread
- Explicit cooperative context yielding (`fiber_yield`)
- Timed sleep queue with tick-based awakening (`fiber_sleep`)
- Fiber lifecycle states: `READY`, `RUNNING`, `SLEEPING`, `BLOCKED`, `TERMINATED`
- Cooperative thread joining with return value resolution (`fiber_join`)
- Execution trace audit logging
- Embedded verification test suite (`--test`)

## Tools Needed

- Python 3.8+ (Standard Library only)

## How to Run

Run scheduler simulation:
```bash
python main.py
```

Run test suite:
```bash
python main.py --test
```

## Usage / Examples

```text
$ python main.py
=== User-Level Cooperative Thread Scheduler ===

Starting Fiber Run Loop:
[Producer] Created block_A
[Consumer] Processing available item...
[Timer] Sleeping for 2 ticks...
[Producer] Created block_B
[Consumer] Processing available item...
[Producer] Created block_C
[Timer] Timer expired, waking up!
[Consumer] Processing available item...

Execution finished in 9 ticks.
```
