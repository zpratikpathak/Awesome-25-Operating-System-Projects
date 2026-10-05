# 02 Paging and Memory Allocation

## Description

Simulates fundamental operating system memory management schemes: contiguous variable-partition allocation (First-Fit, Best-Fit, Worst-Fit) with adjacent block coalescing, and non-contiguous paging with page table address translation.

## Features

- Three allocation strategies: First-Fit, Best-Fit, Worst-Fit
- Block splitting upon allocation and merging (coalescing) upon deallocation
- Page table address translation mapping logical addresses `(page, offset)` to physical frame addresses
- Page fault detection on unmapped addresses
- Self-test suite (`--test`)

## Tools Needed

- Python 3.8+ (no third-party dependencies required)

## How to Run

Run simulation:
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
=== Contiguous Allocation Demo (Best-Fit) ===
Initial Blocks:
Index   Size      Status    PID       
--------------------------------------
0       100       FREE      -         
1       500       FREE      -         
...

Allocated P1 (212 KB): Success
...

=== Paging Address Translation Demo ===
Logical: 100    -> Page: 0, Offset: 100  -> Frame: 3, Physical: 12388
Logical: 4100   -> Page: 1, Offset: 4    -> Frame: 7, Physical: 28676
Logical: 8500   -> Page: 2, Offset: 308  -> Frame: 1, Physical: 4404
Logical: 13000  -> Page fault: page 3 not mapped
```
