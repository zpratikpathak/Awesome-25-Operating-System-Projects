"""CPU Cache Memory Simulator: L1/L2 Hierarchy, Associativity, Replacement, and Write Policies."""

import argparse
import math
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

# ponytail: MESI cache coherence bus snooping and non-inclusive victimization omitted; add when multi-core CPU SMP simulator needed.


@dataclass
class CacheLine:
    valid: bool = False
    tag: int = 0
    dirty: bool = False
    last_access: int = 0
    load_time: int = 0


@dataclass
class AccessResult:
    level: str
    hit: bool
    evicted: bool
    evicted_dirty: bool
    tag: int
    index: int
    offset: int


class CacheLevel:
    def __init__(
        self,
        name: str = "L1",
        size_bytes: int = 256,
        line_size: int = 16,
        associativity: int = 2,  # 1 = direct mapped, N = N-way, 0 = fully associative
        replacement: str = "lru",  # "lru" or "fifo"
        write_policy: str = "write_back",  # "write_back" or "write_through"
    ) -> None:
        self.name = name
        self.size_bytes = size_bytes
        self.line_size = line_size
        self.replacement = replacement
        self.write_policy = write_policy

        assert (line_size & (line_size - 1)) == 0, "line_size must be power of 2"
        self.num_lines = size_bytes // line_size

        if associativity == 0 or associativity >= self.num_lines:
            self.associativity = self.num_lines
            self.num_sets = 1
        else:
            self.associativity = associativity
            self.num_sets = self.num_lines // associativity

        self.offset_bits = int(math.log2(line_size))
        self.index_bits = int(math.log2(self.num_sets)) if self.num_sets > 1 else 0
        self.tag_bits = 32 - self.offset_bits - self.index_bits

        # sets[set_idx] = list of CacheLine
        self.sets: List[List[CacheLine]] = [
            [CacheLine() for _ in range(self.associativity)]
            for _ in range(self.num_sets)
        ]

        self.clock = 0
        self.hits = 0
        self.misses = 0
        self.evictions = 0
        self.writebacks = 0

    def parse_address(self, addr: int) -> Tuple[int, int, int]:
        offset_mask = (1 << self.offset_bits) - 1
        offset = addr & offset_mask

        if self.index_bits > 0:
            index_mask = (1 << self.index_bits) - 1
            index = (addr >> self.offset_bits) & index_mask
        else:
            index = 0

        tag = addr >> (self.offset_bits + self.index_bits)
        return tag, index, offset

    def access(self, addr: int, is_write: bool = False) -> AccessResult:
        self.clock += 1
        tag, index, offset = self.parse_address(addr)
        lines = self.sets[index]

        # 1. Look for hit
        for line in lines:
            if line.valid and line.tag == tag:
                self.hits += 1
                line.last_access = self.clock
                if is_write:
                    if self.write_policy == "write_back":
                        line.dirty = True
                    else:  # write_through
                        self.writebacks += 1
                return AccessResult(self.name, True, False, False, tag, index, offset)

        # 2. Cache Miss
        self.misses += 1

        # Look for free (invalid) line
        for line in lines:
            if not line.valid:
                line.valid = True
                line.tag = tag
                line.dirty = is_write and self.write_policy == "write_back"
                line.last_access = self.clock
                line.load_time = self.clock
                if is_write and self.write_policy == "write_through":
                    self.writebacks += 1
                return AccessResult(self.name, False, False, False, tag, index, offset)

        # 3. Eviction needed
        self.evictions += 1
        if self.replacement == "fifo":
            victim = min(lines, key=lambda l: l.load_time)
        else:  # LRU
            victim = min(lines, key=lambda l: l.last_access)

        evicted_dirty = victim.dirty
        if evicted_dirty and self.write_policy == "write_back":
            self.writebacks += 1

        victim.valid = True
        victim.tag = tag
        victim.dirty = is_write and self.write_policy == "write_back"
        victim.last_access = self.clock
        victim.load_time = self.clock
        if is_write and self.write_policy == "write_through":
            self.writebacks += 1

        return AccessResult(self.name, False, True, evicted_dirty, tag, index, offset)

    def stats(self) -> Dict[str, float]:
        total = self.hits + self.misses
        hit_rate = (self.hits / total * 100) if total > 0 else 0.0
        return {
            "name": self.name,
            "accesses": total,
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate_pct": round(hit_rate, 2),
            "evictions": self.evictions,
            "writebacks": self.writebacks,
        }


class MemoryHierarchy:
    """L1 Data Cache + optional L2 Unified Cache + Main Memory."""

    def __init__(self, l1: CacheLevel, l2: Optional[CacheLevel] = None) -> None:
        self.l1 = l1
        self.l2 = l2
        self.mem_reads = 0
        self.mem_writes = 0

    def access(self, addr: int, is_write: bool = False) -> Dict[str, Any]:
        res_l1 = self.l1.access(addr, is_write=is_write)
        res_l2: Optional[AccessResult] = None

        if res_l1.hit:
            return {"l1": res_l1, "l2": None, "hit": True}

        # L1 Miss -> Check L2 if present
        if self.l2:
            res_l2 = self.l2.access(addr, is_write=False)
            if not res_l2.hit:
                self.mem_reads += 1
            if res_l1.evicted_dirty:
                self.l2.access(addr, is_write=True)
        else:
            self.mem_reads += 1
            if res_l1.evicted_dirty:
                self.mem_writes += 1

        return {
            "l1": res_l1,
            "l2": res_l2,
            "hit": res_l1.hit or (res_l2.hit if res_l2 else False),
        }


def run_tests() -> None:
    # 1. Direct-Mapped Conflict Miss Test
    # Size 64B, line 16B -> 4 sets, 1-way
    c_dm = CacheLevel(name="L1-DM", size_bytes=64, line_size=16, associativity=1)
    # Addresses 0x00 and 0x40 map to same set index 0 (0x40 = 64 = 4 lines * 16)
    r1 = c_dm.access(0x00)
    assert not r1.hit  # Compulsory miss
    r2 = c_dm.access(0x00)
    assert r2.hit  # Hit

    r3 = c_dm.access(0x40)
    assert not r3.hit and r3.evicted  # Conflict miss, evicts 0x00

    r4 = c_dm.access(0x00)
    assert not r4.hit and r4.evicted  # Conflict miss again!

    # 2. 2-Way Set-Associative LRU Test
    # Size 64B, line 16B, assoc=2 -> 2 sets of 2 lines
    c_2way = CacheLevel(
        name="L1-2Way", size_bytes=64, line_size=16, associativity=2, replacement="lru"
    )
    # Addresses 0x00, 0x20, 0x40 map to set 0 (since index bits = 1)
    c_2way.access(0x00)  # set 0, way 0
    c_2way.access(0x20)  # set 0, way 1
    # Access 0x00 again to make it MRU
    hit_0 = c_2way.access(0x00)
    assert hit_0.hit

    # Now access 0x40: should evict 0x20 (LRU), keep 0x00
    r_third = c_2way.access(0x40)
    assert not r_third.hit and r_third.evicted

    # 0x00 should still hit
    assert c_2way.access(0x00).hit
    # 0x20 was evicted -> miss
    assert not c_2way.access(0x20).hit

    # 3. Write-Back vs Write-Through Test
    c_wb = CacheLevel(
        name="WB",
        size_bytes=32,
        line_size=16,
        associativity=1,
        write_policy="write_back",
    )
    c_wb.access(0x00, is_write=True)
    assert c_wb.writebacks == 0  # Dirty line in cache, no writeback yet
    c_wb.access(0x20, is_write=False)  # Causes eviction of dirty line
    assert c_wb.writebacks == 1

    # 4. Multi-Level Hierarchy Test
    l1 = CacheLevel(name="L1", size_bytes=32, line_size=16, associativity=1)
    l2 = CacheLevel(name="L2", size_bytes=128, line_size=16, associativity=2)
    hier = MemoryHierarchy(l1, l2)
    # First access to 0x10 -> L1 miss, L2 miss, Mem read
    res1 = hier.access(0x10)
    assert not res1["hit"]
    assert hier.mem_reads == 1

    # Second access to 0x10 -> L1 hit
    res2 = hier.access(0x10)
    assert res2["hit"]

    print("[PASS] CPU Cache Memory Simulator tests passed.")


def main() -> None:
    parser = argparse.ArgumentParser(description="CPU Cache Memory Simulator")
    parser.add_argument("--size", type=int, default=256, help="Cache size in bytes")
    parser.add_argument(
        "--line-size", type=int, default=16, help="Cache block/line size"
    )
    parser.add_argument(
        "--assoc", type=int, default=2, help="Associativity (1=DM, N=N-Way, 0=Fully)"
    )
    parser.add_argument(
        "--policy", choices=["write_back", "write_through"], default="write_back"
    )
    parser.add_argument("--replacement", choices=["lru", "fifo"], default="lru")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()

    if args.test:
        run_tests()
        return

    cache = CacheLevel(
        name="L1-Data",
        size_bytes=args.size,
        line_size=args.line_size,
        associativity=args.assoc,
        replacement=args.replacement,
        write_policy=args.policy,
    )

    print("=== CPU Cache Configuration ===")
    print(
        f"Size: {cache.size_bytes}B | Line Size: {cache.line_size}B | Sets: {cache.num_sets} | Assoc: {cache.associativity}-Way"
    )
    print(
        f"Address breakdown (32-bit): Tag={cache.tag_bits}b, Index={cache.index_bits}b, Offset={cache.offset_bits}b\n"
    )

    # Sample memory access trace (reads and writes)
    trace = [
        (0x0000, False),  # Read
        (0x0004, False),  # Read (spatial locality hit)
        (0x0010, False),  # Read (different line)
        (0x0100, True),  # Write
        (0x0000, False),  # Read
        (0x0100, False),  # Read (hit)
        (0x0200, False),  # Read
        (0x0000, True),  # Write
    ]

    print("Executing Memory Access Trace:")
    for addr, is_write in trace:
        op = "WRITE" if is_write else "READ "
        res = cache.access(addr, is_write=is_write)
        status = (
            "HIT "
            if res.hit
            else ("MISS (Evict Dirty)" if res.evicted_dirty else "MISS")
        )
        print(
            f"[{op}] Addr: 0x{addr:04X} -> Set: {res.index:2d}, Tag: 0x{res.tag:04X} [{status}]"
        )

    print("\nFinal Cache Statistics:")
    for k, v in cache.stats().items():
        print(f"  {k:<15}: {v}")


if __name__ == "__main__":
    main()
