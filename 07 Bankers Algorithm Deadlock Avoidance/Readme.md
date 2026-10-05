# 07 Bankers Algorithm Deadlock Avoidance

## Description

Implements Edsger Dijkstra's Banker's Algorithm for deadlock avoidance in multi-resource systems. Includes the complete Safety Algorithm to find safe execution paths and the Resource-Request Algorithm with automatic state rollback on unsafe transitions.

## Features

- Multi-instance resource accounting across $N$ processes and $M$ resource types
- Safety Algorithm: detects deadlocks and finds valid safe execution sequence
- Resource-Request Algorithm: validates requests against `Need` and `Available` vectors, performs hypothetical allocation, and safely rolls back if unsafe
- Matrix state display showing Available vector, Allocation matrix, Maximum claim matrix, and Need matrix
- Automated unit test suite (`--test`)

## Tools Needed

- Python 3.8+ (no third-party dependencies required)

## How to Run

Run interactive simulation:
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
Initial System State:

Available: [3, 3, 2]
PID    | Allocation   | Max          | Need        
----------------------------------------------------
P0     |  0  1  0     |  7  5  3     |  7  4  3    
P1     |  2  0  0     |  3  2  2     |  1  2  2    
P2     |  3  0  2     |  9  0  2     |  6  0  0    
P3     |  2  1  1     |  2  2  2     |  0  1  1    
P4     |  0  0  2     |  4  3  3     |  4  3  1    

Safety check: SAFE
Safe sequence: P1 -> P3 -> P4 -> P0 -> P2

--- Testing Request: P1 requests [1, 0, 2] ---
Request granted to P1. System in safe state.
New safe sequence: P1 -> P3 -> P4 -> P0 -> P2
```
