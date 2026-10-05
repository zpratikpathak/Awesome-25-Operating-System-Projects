"""Memory Allocation (First-Fit, Best-Fit, Worst-Fit) and Paging Address Translation."""

import argparse
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

# ponytail: multi-level page tables and TLB cache omitted; add when 64-bit sparse memory needed.


@dataclass
class Block:
    id: int
    size: int
    free: bool = True
    pid: Optional[str] = None


def allocate_first_fit(blocks: List[Block], pid: str, size: int) -> bool:
    for b in blocks:
        if b.free and b.size >= size:
            rem = b.size - size
            b.free = False
            b.pid = pid
            b.size = size
            if rem > 0:
                new_b = Block(id=len(blocks), size=rem, free=True)
                idx = blocks.index(b)
                blocks.insert(idx + 1, new_b)
            return True
    return False


def allocate_best_fit(blocks: List[Block], pid: str, size: int) -> bool:
    candidates = [(i, b) for i, b in enumerate(blocks) if b.free and b.size >= size]
    if not candidates:
        return False
    candidates.sort(key=lambda item: item[1].size)
    idx, target = candidates[0]
    rem = target.size - size
    target.free = False
    target.pid = pid
    target.size = size
    if rem > 0:
        blocks.insert(idx + 1, Block(id=len(blocks), size=rem, free=True))
    return True


def allocate_worst_fit(blocks: List[Block], pid: str, size: int) -> bool:
    candidates = [(i, b) for i, b in enumerate(blocks) if b.free and b.size >= size]
    if not candidates:
        return False
    candidates.sort(key=lambda item: item[1].size, reverse=True)
    idx, target = candidates[0]
    rem = target.size - size
    target.free = False
    target.pid = pid
    target.size = size
    if rem > 0:
        blocks.insert(idx + 1, Block(id=len(blocks), size=rem, free=True))
    return True


def deallocate(blocks: List[Block], pid: str) -> bool:
    found = False
    for b in blocks:
        if b.pid == pid:
            b.free = True
            b.pid = None
            found = True
    # Coalesce adjacent free blocks
    i = 0
    while i < len(blocks) - 1:
        if blocks[i].free and blocks[i + 1].free:
            blocks[i].size += blocks[i + 1].size
            blocks.pop(i + 1)
        else:
            i += 1
    return found


class PageTable:
    def __init__(self, page_size: int = 1024):
        self.page_size = page_size
        self.table: Dict[int, int] = {}  # page -> frame

    def map_page(self, page_num: int, frame_num: int) -> None:
        self.table[page_num] = frame_num

    def unmap_page(self, page_num: int) -> None:
        self.table.pop(page_num, None)

    def translate(self, logical_addr: int) -> Tuple[int, int, int]:
        """Translates logical address to (page_num, offset, physical_address). Raises PageFault if unmapped."""
        page_num = logical_addr // self.page_size
        offset = logical_addr % self.page_size
        if page_num not in self.table:
            raise KeyError(f"Page fault: page {page_num} not mapped")
        frame_num = self.table[page_num]
        physical_addr = (frame_num * self.page_size) + offset
        return page_num, offset, physical_addr


def print_memory(blocks: List[Block]) -> None:
    print(f"\n{'Index':<8}{'Size':<10}{'Status':<10}{'PID':<10}")
    print("-" * 38)
    for idx, b in enumerate(blocks):
        status = "FREE" if b.free else "ALLOC"
        pid = b.pid if b.pid else "-"
        print(f"{idx:<8}{b.size:<10}{status:<10}{pid:<10}")


def run_tests() -> None:
    # Test First-Fit
    b1 = [Block(0, 100), Block(1, 500), Block(2, 200)]
    assert allocate_first_fit(b1, "P1", 150)
    assert b1[1].pid == "P1" and b1[1].size == 150
    assert b1[2].size == 350 and b1[2].free

    # Test Best-Fit
    b2 = [Block(0, 100), Block(1, 500), Block(2, 200)]
    assert allocate_best_fit(b2, "P1", 150)
    assert b2[2].pid == "P1" and b2[2].size == 150

    # Test Worst-Fit
    b3 = [Block(0, 100), Block(1, 500), Block(2, 200)]
    assert allocate_worst_fit(b3, "P1", 150)
    assert b3[1].pid == "P1" and b3[1].size == 150

    # Test Deallocate & Coalesce
    deallocate(b1, "P1")
    # All blocks are now free and coalesce into single 800-unit block
    assert len(b1) == 1
    assert b1[0].size == 800 and b1[0].free

    # Test Paging
    pt = PageTable(page_size=1024)
    pt.map_page(0, 5)
    pt.map_page(1, 2)
    p, off, phys = pt.translate(1050)
    assert p == 1
    assert off == 26
    assert phys == 2 * 1024 + 26
    print("[PASS] Paging and Memory Allocation tests passed.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Paging & Memory Allocation Simulator")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()

    if args.test:
        run_tests()
        return

    print("=== Contiguous Allocation Demo (Best-Fit) ===")
    blocks = [Block(0, 100), Block(1, 500), Block(2, 200), Block(3, 300), Block(4, 600)]
    print("Initial Blocks:")
    print_memory(blocks)

    for pid, sz in [("P1", 212), ("P2", 417), ("P3", 112), ("P4", 426)]:
        res = allocate_best_fit(blocks, pid, sz)
        print(f"\nAllocated {pid} ({sz} KB): {'Success' if res else 'Failed'}")
    print_memory(blocks)

    print("\nDeallocating P2...")
    deallocate(blocks, "P2")
    print_memory(blocks)

    print("\n=== Paging Address Translation Demo ===")
    pt = PageTable(page_size=4096)
    pt.map_page(0, 3)
    pt.map_page(1, 7)
    pt.map_page(2, 1)

    addresses = [100, 4100, 8500, 13000]
    for la in addresses:
        try:
            p, off, pa = pt.translate(la)
            print(
                f"Logical: {la:<6} -> Page: {p}, Offset: {off:<4} -> Frame: {pt.table[p]}, Physical: {pa}"
            )
        except KeyError as e:
            print(f"Logical: {la:<6} -> {e}")


if __name__ == "__main__":
    main()
