# 24 Log Structured File System

## Description

Simulates a Log-Structured File System (LFS) based on the foundational Rosenblum and Ousterhout architecture. Eliminates random disk write latency by buffering all data modifications, inodes, and metadata updates sequentially at the head of a continuous append-only log. Implements an Inode Map (`imap`) for floating inode location resolution, Checkpoint Regions (`CR`) for persistent metadata anchor points, Segment Cleaner garbage collection for stale block reclamation and live block compaction, and crash recovery with log roll-forward.

## Features

- Pure sequential log append writes for both data and metadata blocks
- Inode Map (`imap`) resolving floating dynamic inode disk positions
- Fixed disk Checkpoint Region (CR) recording imap segments, timestamp, and free lists
- Segment Summary tracking identifying file ownership and logical block offsets
- Segment Cleaner / Garbage Collector calculating block liveness ratios and compacting live blocks
- Crash recovery subsystem restoring checkpoint state and rolling forward uncommitted writes
- Block-level virtual disk abstraction with segment fragmentation monitoring
- Embedded self-testing suite (`--test`)

## Tools Needed

- Python 3.8+ (no third-party dependencies required)

## How to Run

Run default sequential write and checkpoint simulation:
```bash
python main.py
```

Run simulation with segment garbage collection pass:
```bash
python main.py --clean
```

Run test suite:
```bash
python main.py --test
```

## Usage / Examples

```text
$ python main.py --clean
=================================================================
  Log-Structured File System (LFS) Simulation
=================================================================

1. Writing files sequentially to log head...
   Current Segment: 1 | Offset: 4
   Inode Map: {1: 1, 2: 3}

2. Overwriting File 1 (appends new blocks, obsoletes old blocks)...
   File 1 content: Updated Hello from LFS file 1 with new data!
   Inode Map updated: {1: 5, 2: 3}

3. Writing Checkpoint Region (CR)...
   CR flushed to Segment 0.

4. Triggering Segment Cleaner / Garbage Collection...
   Segments reclaimed: 0
   Free segments: [2, 3, 4, 5, 6, 7]
```
