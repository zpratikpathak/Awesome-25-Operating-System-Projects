# 05 Dining Philosophers

## Description

Solves the classic synchronization and concurrency benchmark problem: the Dining Philosophers Problem. Illustrates deadlock prevention using Dijkstra's resource hierarchy solution (partial resource ordering).

## Features

- Resource hierarchy deadlock prevention: philosophers acquire the lower-indexed fork first
- Multithreaded execution with randomized thinking and eating intervals
- Live visual status table tracking (`THINKING`, `HUNGRY`, `EATING`, `DONE`)
- Clean deadlock-free termination
- Automated self-test verifying complete starvation- and deadlock-free runs (`--test`)

## Tools Needed

- Python 3.8+ (no third-party dependencies required)

## How to Run

Run simulation:
```bash
python main.py
```

Run custom setup (e.g., 7 philosophers, 5 meals):
```bash
python main.py --count 7 --meals 5
```

Run test suite:
```bash
python main.py --test
```

## Usage / Examples

```text
$ python main.py --count 5 --meals 2
Starting Dining Philosophers (5 philosophers, 2 meals each)...
[Cycle] P0: HUNGRY   | P1: THINKING | P2: THINKING | P3: THINKING | P4: THINKING
[Cycle] P0: EATING   | P1: THINKING | P2: HUNGRY   | P3: THINKING | P4: THINKING
[Cycle] P0: EATING   | P1: THINKING | P2: EATING   | P3: THINKING | P4: THINKING
...
Simulation complete. Meals eaten by philosopher:
Philosopher 0: 2 meals
Philosopher 1: 2 meals
Philosopher 2: 2 meals
Philosopher 3: 2 meals
Philosopher 4: 2 meals
```
