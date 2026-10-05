"""Custom Memory Allocator: Buddy Allocation & Explicit Free-List with Coalescing."""

import argparse
import math
from typing import Dict, List, Optional, Set, Tuple

# ponytail: mmap syscall backing and thread locks omitted; add when OS kernel interface needed.


class BuddyAllocator:
    def __init__(self, total_size: int = 1024, min_block_size: int = 16) -> None:
        assert (total_size & (total_size - 1)) == 0, "total_size must be power of 2"
        assert (
            min_block_size & (min_block_size - 1)
        ) == 0, "min_block_size must be power of 2"
        assert min_block_size <= total_size, "min_block_size cannot exceed total_size"

        self.total_size = total_size
        self.min_block_size = min_block_size
        self.min_order = int(math.log2(min_block_size))
        self.max_order = int(math.log2(total_size))

        self.free_lists: Dict[int, Set[int]] = {
            i: set() for i in range(self.min_order, self.max_order + 1)
        }
        self.free_lists[self.max_order].add(0)

        # addr -> (order, requested_size)
        self.allocated_blocks: Dict[int, Tuple[int, int]] = {}

    def _size_to_order(self, size: int) -> int:
        req = max(size, self.min_block_size)
        return max(self.min_order, math.ceil(math.log2(req)))

    def allocate(self, size: int) -> Optional[int]:
        if size <= 0:
            return None
        target_order = self._size_to_order(size)
        if target_order > self.max_order:
            return None

        # Find smallest available block with order >= target_order
        found_order = -1
        for ord_idx in range(target_order, self.max_order + 1):
            if self.free_lists[ord_idx]:
                found_order = ord_idx
                break
        if found_order == -1:
            return None

        # Pop address
        block_addr = sorted(self.free_lists[found_order])[0]
        self.free_lists[found_order].remove(block_addr)

        # Split down to target_order
        while found_order > target_order:
            found_order -= 1
            buddy_addr = block_addr + (1 << found_order)
            self.free_lists[found_order].add(buddy_addr)

        self.allocated_blocks[block_addr] = (target_order, size)
        return block_addr

    def free(self, addr: int) -> bool:
        if addr not in self.allocated_blocks:
            return False

        order, _ = self.allocated_blocks.pop(addr)
        curr_addr = addr

        # Coalesce with buddy if buddy is free
        while order < self.max_order:
            buddy_addr = curr_addr ^ (1 << order)
            if buddy_addr in self.free_lists[order]:
                self.free_lists[order].remove(buddy_addr)
                curr_addr = min(curr_addr, buddy_addr)
                order += 1
            else:
                break

        self.free_lists[order].add(curr_addr)
        return True

    def metrics(self) -> Dict[str, float]:
        allocated_bytes = sum(size for _, size in self.allocated_blocks.values())
        payload_bytes = sum((1 << order) for order, _ in self.allocated_blocks.values())
        internal_frag = payload_bytes - allocated_bytes

        total_free = sum(
            len(addrs) * (1 << ord_idx) for ord_idx, addrs in self.free_lists.items()
        )
        max_free_block = 0
        for ord_idx, addrs in self.free_lists.items():
            if addrs:
                max_free_block = max(max_free_block, 1 << ord_idx)

        external_frag = 0.0
        if total_free > 0:
            external_frag = 1.0 - (max_free_block / total_free)

        return {
            "total_bytes": self.total_size,
            "allocated_bytes": allocated_bytes,
            "free_bytes": total_free,
            "internal_fragmentation_bytes": internal_frag,
            "external_fragmentation_ratio": external_frag,
            "allocated_block_count": len(self.allocated_blocks),
        }


class FreeBlock:
    def __init__(self, addr: int, size: int) -> None:
        self.addr = addr
        self.size = size
        self.prev: Optional["FreeBlock"] = None
        self.next: Optional["FreeBlock"] = None


class ExplicitFreeListAllocator:
    def __init__(self, total_size: int = 1024, min_alloc_size: int = 16) -> None:
        self.total_size = total_size
        self.min_alloc_size = min_alloc_size

        # Head of free list
        self.head: Optional[FreeBlock] = FreeBlock(0, total_size)
        # addr -> (block_size, requested_size)
        self.allocated: Dict[int, Tuple[int, int]] = {}

    def allocate(self, size: int, policy: str = "first_fit") -> Optional[int]:
        if size <= 0:
            return None
        actual_size = max(size, self.min_alloc_size)

        curr = self.head
        chosen: Optional[FreeBlock] = None

        if policy == "best_fit":
            best_diff = float("inf")
            while curr:
                if curr.size >= actual_size and (curr.size - actual_size) < best_diff:
                    best_diff = curr.size - actual_size
                    chosen = curr
                curr = curr.next
        else:  # first_fit
            while curr:
                if curr.size >= actual_size:
                    chosen = curr
                    break
                curr = curr.next

        if not chosen:
            return None

        addr = chosen.addr
        rem_size = chosen.size - actual_size

        if rem_size >= self.min_alloc_size:
            # Split block
            chosen.addr += actual_size
            chosen.size = rem_size
        else:
            # Consume whole block
            actual_size = chosen.size
            if chosen.prev:
                chosen.prev.next = chosen.next
            if chosen.next:
                chosen.next.prev = chosen.prev
            if chosen == self.head:
                self.head = chosen.next

        self.allocated[addr] = (actual_size, size)
        return addr

    def free(self, addr: int) -> bool:
        if addr not in self.allocated:
            return False

        block_size, _ = self.allocated.pop(addr)
        new_block = FreeBlock(addr, block_size)

        if not self.head:
            self.head = new_block
            return True

        # Insert sorted by address
        if addr < self.head.addr:
            new_block.next = self.head
            self.head.prev = new_block
            self.head = new_block
        else:
            curr = self.head
            while curr.next and curr.next.addr < addr:
                curr = curr.next
            new_block.next = curr.next
            if curr.next:
                curr.next.prev = new_block
            curr.next = new_block
            new_block.prev = curr

        # Coalesce forward and backward
        self._coalesce(new_block)
        return True

    def _coalesce(self, block: FreeBlock) -> None:
        # Merge with next
        if block.next and (block.addr + block.size == block.next.addr):
            block.size += block.next.size
            block.next = block.next.next
            if block.next:
                block.next.prev = block

        # Merge with prev
        if block.prev and (block.prev.addr + block.prev.size == block.addr):
            block.prev.size += block.size
            block.prev.next = block.next
            if block.next:
                block.next.prev = block.prev

    def metrics(self) -> Dict[str, float]:
        allocated_bytes = sum(size for _, size in self.allocated.values())
        payload_bytes = sum(bsize for bsize, _ in self.allocated.values())
        internal_frag = payload_bytes - allocated_bytes

        total_free = 0
        max_free = 0
        curr = self.head
        while curr:
            total_free += curr.size
            if curr.size > max_free:
                max_free = curr.size
            curr = curr.next

        external_frag = 0.0
        if total_free > 0:
            external_frag = 1.0 - (max_free / total_free)

        return {
            "total_bytes": self.total_size,
            "allocated_bytes": allocated_bytes,
            "free_bytes": total_free,
            "internal_fragmentation_bytes": internal_frag,
            "external_fragmentation_ratio": external_frag,
            "allocated_block_count": len(self.allocated),
        }


def run_tests() -> None:
    # 1. Buddy Allocator Tests
    buddy = BuddyAllocator(total_size=512, min_block_size=32)
    a1 = buddy.allocate(50)  # needs 64 bytes
    assert a1 == 0, f"Expected addr 0, got {a1}"
    assert buddy.allocated_blocks[a1][0] == 6  # 2^6 = 64

    a2 = buddy.allocate(100)  # needs 128 bytes
    assert a2 == 128, f"Expected addr 128, got {a2}"

    a3 = buddy.allocate(30)  # needs 32 bytes
    assert a3 == 64, f"Expected addr 64, got {a3}"

    m = buddy.metrics()
    assert m["allocated_bytes"] == 180
    assert m["internal_fragmentation_bytes"] == (64 - 50) + (128 - 100) + (32 - 30)

    # Free in reverse order and verify buddy coalesce
    assert buddy.free(a3) is True
    assert buddy.free(a1) is True
    assert buddy.free(a2) is True
    assert len(buddy.allocated_blocks) == 0
    assert buddy.free_lists[buddy.max_order] == {
        0
    }, "Buddy failed to coalesce back to total_size"

    # 2. Explicit Free-List Tests
    efl = ExplicitFreeListAllocator(total_size=512, min_alloc_size=16)
    b1 = efl.allocate(60)  # 60
    b2 = efl.allocate(100)  # 100
    b3 = efl.allocate(40)  # 40
    assert b1 == 0
    assert b2 == 60
    assert b3 == 160

    # Free middle block (b2) -> creates hole
    assert efl.free(b2) is True
    m_hole = efl.metrics()
    assert m_hole["external_fragmentation_ratio"] > 0.0

    # Free left (b1) and right (b3) -> must coalesce into single free block
    assert efl.free(b1) is True
    assert efl.free(b3) is True
    assert efl.head is not None
    assert efl.head.addr == 0 and efl.head.size == 512 and efl.head.next is None

    print("[PASS] Custom Memory Allocator tests passed.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Custom Memory Allocator (Buddy & Explicit Free-List)"
    )
    parser.add_argument("--allocator", choices=["buddy", "freelist"], default="buddy")
    parser.add_argument("--size", type=int, default=1024)
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()

    if args.test:
        run_tests()
        return

    print(
        f"=== Allocator Simulation: {args.allocator.upper()} (Total Size: {args.size}B) ==="
    )
    if args.allocator == "buddy":
        alloc = BuddyAllocator(total_size=args.size, min_block_size=16)
        ops = [("alloc", 100), ("alloc", 240), ("alloc", 60)]
        addrs = []
        for op, sz in ops:
            addr = alloc.allocate(sz)
            addrs.append(addr)
            print(f"Allocated {sz}B -> Addr: {addr}")
        print("Metrics:", alloc.metrics())
        print("Freeing block at addr", addrs[0])
        alloc.free(addrs[0])
        print("Metrics after free:", alloc.metrics())
    else:
        alloc = ExplicitFreeListAllocator(total_size=args.size, min_alloc_size=16)
        a1 = alloc.allocate(120)
        a2 = alloc.allocate(250)
        print(f"Allocated 120B -> Addr {a1}, 250B -> Addr {a2}")
        print("Metrics:", alloc.metrics())
        alloc.free(a1)
        print(f"Freed Addr {a1}, Metrics:", alloc.metrics())


if __name__ == "__main__":
    main()
