# 08 Disk Scheduling Algorithms

## Description

Simulates hard disk arm scheduling policies: First-Come First-Served (FCFS), Shortest Seek Time First (SSTF), SCAN (Elevator), Circular SCAN (C-SCAN), LOOK, and Circular LOOK (C-LOOK). Computes total head movement and displays full seek sequences.

## Features

- Six standard disk scheduling algorithms: FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK
- Configurable disk boundaries, initial head position, and arm scan direction (`up` / `down`)
- Total cylinder seek distance comparison table
- Self-test suite matching textbook reference calculations (`--test`)

## Tools Needed

- Python 3.8+ (no third-party dependencies required)

## How to Run

Run comparison across all algorithms:
```bash
python main.py
```

Run with custom parameters:
```bash
python main.py --head 100 --requests "55,58,39,18,90,160,150,38,184" --direction down
```

Run test suite:
```bash
python main.py --test
```

## Usage / Examples

```text
$ python main.py
Disk Requests: [98, 183, 37, 122, 14, 124, 65, 67]
Initial Head : 53, Disk Size: 0..199, Direction: up

Algorithm  | Total Seek   | Seek Sequence
----------------------------------------------------------------------
FCFS       | 640          | 53 -> 98 -> 183 -> 37 -> 122 -> 14 -> 124 -> 65 -> 67
SSTF       | 236          | 53 -> 65 -> 67 -> 37 -> 14 -> 98 -> 122 -> 124 -> 183
SCAN       | 331          | 53 -> 65 -> 67 -> 98 -> 122 -> 124 -> 183 -> 199 -> 37 -> 14
C-SCAN     | 382          | 53 -> 65 -> 67 -> 98 -> 122 -> 124 -> 183 -> 199 -> 0 -> 14 -> 37
LOOK       | 299          | 53 -> 65 -> 67 -> 98 -> 122 -> 124 -> 183 -> 37 -> 14
C-LOOK     | 322          | 53 -> 65 -> 67 -> 98 -> 122 -> 124 -> 183 -> 14 -> 37
```
