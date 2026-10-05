# 18 CPU Cache Memory Simulator

## Description

Simulates modern CPU cache memory subsystems across single- and multi-level (L1/L2) hierarchies. Supports Direct-Mapped, N-Way Set-Associative, and Fully Associative organizations with configurable line replacement policies (LRU, FIFO) and memory write strategies (Write-Back, Write-Through).

## Features

- Configurable cache geometry: total size, cache block line size, and associativity
- 32-bit memory address decoder extracting Tag, Set Index, and Block Offset bitfields
- Multiple mapping organizations: Direct-Mapped ($1$-way), $N$-Way Set-Associative, and Fully Associative
- Replacement policies: Least Recently Used (LRU) and First-In First-Out (FIFO)
- Write policies: Write-Back with dirty bit tracking vs Write-Through
- Multi-level hierarchy simulation (L1 miss handling delegating to L2 cache and main memory)
- Performance metrics: cache hits, misses, hit rate %, line evictions, writeback traffic
- Built-in test suite verifying cache conflict misses and replacement dynamics (`--test`)

## Tools Needed

- Python 3.8+ (Standard Library only)

## How to Run

Run default 2-Way Set-Associative Write-Back cache simulation:
```bash
python main.py
```

Run Direct-Mapped cache with Write-Through:
```bash
python main.py --assoc 1 --policy write_through
```

Run Fully Associative cache with FIFO replacement:
```bash
python main.py --assoc 0 --replacement fifo
```

Run test suite:
```bash
python main.py --test
```

## Usage / Examples

```text
$ python main.py
=== CPU Cache Configuration ===
Size: 256B | Line Size: 16B | Sets: 8 | Assoc: 2-Way
Address breakdown (32-bit): Tag=25b, Index=3b, Offset=4b

Executing Memory Access Trace:
[READ ] Addr: 0x0000 -> Set:  0, Tag: 0x0000 [MISS]
[READ ] Addr: 0x0004 -> Set:  0, Tag: 0x0000 [HIT ]
[READ ] Addr: 0x0010 -> Set:  1, Tag: 0x0000 [MISS]
[WRITE] Addr: 0x0100 -> Set:  0, Tag: 0x0002 [MISS]
[READ ] Addr: 0x0000 -> Set:  0, Tag: 0x0000 [HIT ]
[READ ] Addr: 0x0100 -> Set:  0, Tag: 0x0002 [HIT ]
[READ ] Addr: 0x0200 -> Set:  0, Tag: 0x0004 [MISS]
[WRITE] Addr: 0x0000 -> Set:  0, Tag: 0x0000 [HIT ]

Final Cache Statistics:
  name           : L1-Data
  accesses       : 8
  hits           : 4
  misses         : 4
  hit_rate_pct   : 50.0
  evictions      : 1
  writebacks     : 0
```
