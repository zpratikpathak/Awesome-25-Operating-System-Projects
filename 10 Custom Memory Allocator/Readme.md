# 10 Custom Memory Allocator

## Description

Simulates memory management sub-systems: Buddy Memory Allocation and Explicit Free-List allocation with immediate bidirectional coalescing. Computes internal and external fragmentation metrics.

## Features

- Buddy Allocation with recursive power-of-two block splitting and buddy XOR bitwise address coalescing
- Explicit Free-List allocator with first-fit / best-fit allocation policies
- Immediate forward and backward free-block coalescing on `free()`
- Internal and external fragmentation metric tracking
- Built-in assertion test suite (`--test`)

## Tools Needed

- Python 3.8+ (Standard Library only)

## How to Run

Run Buddy Allocator demo:
```bash
python main.py --allocator buddy --size 1024
```

Run Explicit Free-List demo:
```bash
python main.py --allocator freelist --size 1024
```

Run test suite:
```bash
python main.py --test
```

## Usage / Examples

```text
$ python main.py --allocator buddy --size 1024
=== Allocator Simulation: BUDDY (Total Size: 1024B) ===
Allocated 100B -> Addr: 0
Allocated 240B -> Addr: 256
Allocated 60B -> Addr: 128
Metrics: {'total_bytes': 1024, 'allocated_bytes': 400, 'free_bytes': 576, 'internal_fragmentation_bytes': 48, 'external_fragmentation_ratio': 0.11111111111111116, 'allocated_block_count': 3}
Freeing block at addr 0
Metrics after free: {'total_bytes': 1024, 'allocated_bytes': 300, 'free_bytes': 704, 'internal_fragmentation_bytes': 20, 'external_fragmentation_ratio': 0.2727272727272727, 'allocated_block_count': 2}
```
