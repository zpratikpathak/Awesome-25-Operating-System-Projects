# 04 Producer Consumer Synchronization

## Description

Demonstrates process/thread synchronization and bounded buffer communication using POSIX-style counting Semaphores and Mutex Locks (`threading.Semaphore`, `threading.Lock`) alongside an alternative Condition variable implementation (`threading.Condition`).

## Features

- Bounded buffer with synchronized `put` and `get` operations
- Full mutual exclusion protecting critical section
- Empty and full counting semaphores preventing buffer overflow and underflow
- Graceful worker thread shutdown with drain logic
- Self-test suite verifying thread safety and data integrity without race conditions (`--test`)

## Tools Needed

- Python 3.8+ (no third-party dependencies required)

## How to Run

Run simulation:
```bash
python main.py
```

Run with custom producers/consumers:
```bash
python main.py --producers 3 --consumers 3 --items 15 --capacity 6
```

Run test suite:
```bash
python main.py --test
```

## Usage / Examples

```text
$ python main.py --producers 2 --consumers 2 --items 8 --capacity 4
Starting simulation: 2 Producers, 2 Consumers, Buffer Cap 4

Total Items Produced : 16
Total Items Consumed : 16
Items Match Exactly  : True
```
