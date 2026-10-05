# 16 Real Time Task Scheduler

## Description

A simulation of Real-Time Operating System (RTOS) periodic task scheduling algorithms: Rate-Monotonic Scheduling (RMS, static priority) and Earliest Deadline First (EDF, dynamic priority). Computes utilization bounds, Response Time Analysis (RTA), hyperperiod LCM, deadline miss detection, and ASCII Gantt charts.

## Features

- Rate-Monotonic Scheduling (RMS) with Liu & Layland utilization bound checks
- Exact iterative Response Time Analysis (RTA) for RMS
- Earliest Deadline First (EDF) dynamic deadline-driven priority scheduling
- Hyperperiod computation via least common multiple ($\text{lcm}(T_1, \dots, T_n)$)
- Preemptive discrete-time timeline simulation with deadline violation detection
- Visual ASCII Gantt chart renderer
- Self-test suite containing classical RTOS benchmark comparisons (`--test`)

## Tools Needed

- Python 3.8+ (Standard Library only)

## How to Run

Run comparison simulation of both RMS and EDF on benchmark task set:
```bash
python main.py
```

Run specific scheduling policy:
```bash
python main.py --policy rms
python main.py --policy edf
```

Run test suite:
```bash
python main.py --test
```

## Usage / Examples

```text
$ python main.py
=== Real-Time Periodic Task Schedulability Analysis ===
Hyperperiod (LCM): 35 ticks
[UTILIZATION] 0.971
[RMS        ] Not Schedulable under RMS (Deadline miss found in RTA)
[EDF        ] Guaranteed Schedulable (U = 0.971 <= 1.0)

--- Policy: RMS ---
Total Misses: 2
  [MISS] Tick 7: Task T2
  [MISS] Tick 14: Task T2

--- Policy: EDF ---
Total Misses: 0
Gantt Timeline (First 35 ticks):
-------------------------------------------------------------------------------------------------------------------------------------------------------
| T1  | T1  | T2  | T2  | T2  | T1  | T1  | T2  | T2  | T2  | T1  | T1  | T2  | T2  | T1  | T1  | T2  | T2  | T2  | T2  | T1  | T1  | T2  | T2  | T2  | ...
-------------------------------------------------------------------------------------------------------------------------------------------------------
```
