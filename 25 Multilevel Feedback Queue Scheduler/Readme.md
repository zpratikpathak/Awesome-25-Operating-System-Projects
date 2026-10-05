# 25 Multilevel Feedback Queue Scheduler

## Description

Simulates the standard 3-tier Multilevel Feedback Queue (MLFQ) CPU scheduling algorithm based on the classic OSTEP rules. Dynamically balances interactive response times against overall throughput without requiring prior knowledge of process burst times. Short interactive I/O-bound tasks remain at high-priority tiers with small time quantums, while long-running CPU-bound tasks are systematically demoted to lower-priority queues with larger time slices. Incorporates periodic priority boosts to prevent thread starvation.

## Features

- 3-tier hierarchical queue priority system ($Q_0$, $Q_1$, $Q_2$)
- Variable time slice quantums and queue allotment ceilings
- OSTEP Rule 1-5 enforcement:
  - Rule 1 & 2: Strict priority ordering with Round-Robin at equal priority
  - Rule 3: Newly arriving jobs start at top priority ($Q_0$)
  - Rule 4: Allotment tracking demotes long-running CPU jobs across queue boundaries
  - Rule 5: Periodic global priority boost resets all active processes to $Q_0$
- I/O blocking and priority retention for interactive tasks
- Full turnaround time, response time, and wait time performance metrics
- Embedded self-testing suite (`--test`)

## Tools Needed

- Python 3.8+ (no third-party dependencies required)

## How to Run

Run default MLFQ simulation:
```bash
python main.py
```

Run simulation with custom priority boost interval:
```bash
python main.py --boost 50
```

Run test suite:
```bash
python main.py --test
```

## Usage / Examples

```text
$ python main.py --boost 30
=================================================================
  Multilevel Feedback Queue (MLFQ) CPU Scheduler
=================================================================

--- [Gantt Timeline (PID @ Queue Level)] ---
[ 0- 2] Job_CPU_1          (Q0)
[ 2- 4] Job_CPU_1          (Q0)
[ 4- 6] Job_CPU_2          (Q0)
[ 6- 8] Job_IO_Interactive (Q0)
...

--- [Process Performance Metrics] ---
PID                 Arrival   Burst   Finish    Wait    Turnaround  
--------------------------------------------------------------------
Job_CPU_1           0         25      52        27      52          
Job_CPU_2           2         20      57        35      55          
Job_IO_Interactive  4         12      38        14      34          
```
