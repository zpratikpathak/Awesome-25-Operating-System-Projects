# 06 Readers Writers Problem

## Description

Simulates the classic Readers-Writers synchronization problem. Compares the reader-preference locking scheme (which can starve writers under heavy read traffic) against the writer-fair / turnstile locking scheme (which guarantees bounded wait time and prevents writer starvation).

## Features

- Reader-preference lock implementation
- Writer-fair turnstile lock implementation
- Concurrency monitoring: tracks maximum concurrent readers and detects mutual exclusion violations
- Fully thread-safe state inspection
- Automated verification tests asserting zero race conditions and correct atomic increments (`--test`)

## Tools Needed

- Python 3.8+ (no third-party dependencies required)

## How to Run

Run fair lock simulation:
```bash
python main.py --mode fair
```

Run reader-preference simulation:
```bash
python main.py --mode reader-preference
```

Run custom thread configuration:
```bash
python main.py --readers 8 --writers 3 --ops 10
```

Run test suite:
```bash
python main.py --test
```

## Usage / Examples

```text
$ python main.py --mode fair --readers 5 --writers 2 --ops 5
Starting Readers-Writers Simulation (fair mode)
Readers: 5, Writers: 2, Operations each: 5

Results:
Final Shared Value         : 10 (Expected 10)
Total Successful Reads     : 25
Max Concurrent Readers     : 3
Mutual Exclusion Violations: 0
```
