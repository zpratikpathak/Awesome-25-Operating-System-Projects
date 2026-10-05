# 03 Page Replacement Algorithms

## Description

Simulates virtual memory page replacement policies: First-In First-Out (FIFO), Least Recently Used (LRU), Least Frequently Used (LFU), and Belady's Optimal algorithm. Measures page faults, page hits, hit ratio, and can display full frame state trace tables.

## Features

- Algorithms: FIFO, LRU, LFU (with arrival tiebreaker), Optimal (lookahead)
- Hit and miss metrics with percentage ratios
- Optional step-by-step frame state trace (`--trace`)
- Configurable page reference string and frame capacity
- Self-test suite (`--test`)

## Tools Needed

- Python 3.8+ (no third-party dependencies required)

## How to Run

Run comparison across all algorithms:
```bash
python main.py
```

Run specific algorithm with custom frames and reference stream:
```bash
python main.py --algo lru --frames 4 --pages "1,2,3,4,1,2,5,1,2,3,4,5"
```

View step-by-step frame trace:
```bash
python main.py --algo fifo --frames 3 --trace
```

Run test suite:
```bash
python main.py --test
```

## Usage / Examples

```text
$ python main.py --algo lru --frames 3 --trace
--- LRU (Frames: 3) ---
Total References : 20
Page Faults      : 12
Page Hits        : 8
Hit Ratio        : 40.00%
Miss Ratio       : 60.00%

Trace Table (LRU):
Ref | F0 | F1 | F2 | Status
---------------------------
 7  | 7  | -  | -  | MISS
 0  | 7  | 0  | -  | MISS
 1  | 7  | 0  | 1  | MISS
 2  | 0  | 1  | 2  | MISS
 0  | 1  | 2  | 0  | HIT 
...
```
