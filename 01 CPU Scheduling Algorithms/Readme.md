# 01 CPU Scheduling Algorithms

## Description

Simulates key OS CPU scheduling algorithms: First-Come First-Served (FCFS), Shortest Job First (SJF, non-preemptive), Priority Scheduling, and Round Robin (RR). Computes completion time, turnaround time, and waiting time, and renders an ASCII Gantt chart.

## Features

- FCFS, SJF (non-preemptive), Priority (lowest value = highest priority), and Round Robin
- Idle CPU time accounting
- Visual text Gantt chart
- Process metrics (Arrival, Burst, Waiting, Turnaround) and averages
- Embedded self-testing suite (`--test`)

## Tools Needed

- Python 3.8+ (no third-party dependencies required)

## How to Run

Run default simulation (FCFS):
```bash
python main.py
```

Run specific algorithm:
```bash
python main.py --algo sjf
python main.py --algo priority
python main.py --algo rr --quantum 3
```

Run test suite:
```bash
python main.py --test
```

## Usage / Examples

```text
$ python main.py --algo rr --quantum 2
Running algorithm: RR

Gantt Chart:
---------------------------------------------
| P1 | P2 | P3 | P4 | P1 | P2 | P3 | P4 | ...
---------------------------------------------
0    2    4    6    8   10   11   13   15 ...

PID   Arrival   Burst   Wait    Turnaround
--------------------------------------------
P1    0         5       8       13
P2    1         3       7       10
P3    2         8       12      20
P4    3         6       11      17
--------------------------------------------
Avg Wait Time: 9.50
Avg Turnaround Time: 15.00
```
