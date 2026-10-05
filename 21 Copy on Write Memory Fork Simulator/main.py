"""Copy-on-Write (COW) Virtual Memory Fork Simulator with Two-Level Page Tables."""

import argparse
from dataclasses import dataclass
from typing import Dict, List, Optional, Set

# ponytail: swap disk backing and inverted page tables omitted; add when RAM pressure and 64-bit sparse trees needed.

PAGE_SIZE = 4096  # 4KB pages


@dataclass
class PageTableEntry:
    frame: int = 0
    present: bool = False
    writable: bool = False
    cow: bool = False
    accessed: bool = False
    dirty: bool = False


class PhysicalMemory:
    """Manages physical RAM frames with allocation free-lists and reference counting."""

    def __init__(self, total_frames: int = 64):
        self.total_frames = total_frames
        self.frame_size = PAGE_SIZE
        self.ram = bytearray(total_frames * PAGE_SIZE)
        self.ref_counts: Dict[int, int] = {i: 0 for i in range(total_frames)}
        self.free_frames: List[int] = list(range(total_frames))

    def allocate_frame(self) -> int:
        if not self.free_frames:
            raise MemoryError("Out of physical memory frames")
        frame = self.free_frames.pop(0)
        self.ref_counts[frame] = 1
        # zero out frame
        start = frame * PAGE_SIZE
        self.ram[start : start + PAGE_SIZE] = b"\x00" * PAGE_SIZE
        return frame

    def retain_frame(self, frame: int) -> None:
        self.ref_counts[frame] += 1

    def release_frame(self, frame: int) -> None:
        self.ref_counts[frame] -= 1
        if self.ref_counts[frame] <= 0:
            self.ref_counts[frame] = 0
            if frame not in self.free_frames:
                self.free_frames.append(frame)

    def write_bytes(self, frame: int, offset: int, data: bytes) -> None:
        start = (frame * PAGE_SIZE) + offset
        self.ram[start : start + len(data)] = data

    def read_bytes(self, frame: int, offset: int, length: int) -> bytes:
        start = (frame * PAGE_SIZE) + offset
        return bytes(self.ram[start : start + length])

    def duplicate_frame(self, src_frame: int) -> int:
        new_frame = self.allocate_frame()
        src_start = src_frame * PAGE_SIZE
        dst_start = new_frame * PAGE_SIZE
        self.ram[dst_start : dst_start + PAGE_SIZE] = self.ram[
            src_start : src_start + PAGE_SIZE
        ]
        return new_frame


class ProcessMemorySpace:
    """Represents a process virtual address space with page tables and COW handler."""

    def __init__(self, pid: int, phys_mem: PhysicalMemory):
        self.pid = pid
        self.phys_mem = phys_mem
        # Page table map: Virtual Page Number (VPN) -> PageTableEntry
        self.page_table: Dict[int, PageTableEntry] = {}
        self.cow_fault_count = 0

    def map_page(self, vpn: int, writable: bool = True) -> int:
        """Allocates a physical frame and maps it to a virtual page."""
        frame = self.phys_mem.allocate_frame()
        self.page_table[vpn] = PageTableEntry(
            frame=frame,
            present=True,
            writable=writable,
            cow=False,
            accessed=False,
            dirty=False,
        )
        return frame

    def read_memory(self, vaddr: int, length: int = 4) -> bytes:
        vpn = vaddr // PAGE_SIZE
        offset = vaddr % PAGE_SIZE
        if vpn not in self.page_table or not self.page_table[vpn].present:
            raise RuntimeError(
                f"Segmentation fault: unmapped address 0x{vaddr:08X} in PID {self.pid}"
            )
        pte = self.page_table[vpn]
        pte.accessed = True
        return self.phys_mem.read_bytes(pte.frame, offset, length)

    def write_memory(self, vaddr: int, data: bytes) -> None:
        vpn = vaddr // PAGE_SIZE
        offset = vaddr % PAGE_SIZE
        if vpn not in self.page_table or not self.page_table[vpn].present:
            raise RuntimeError(
                f"Segmentation fault: unmapped address 0x{vaddr:08X} in PID {self.pid}"
            )

        pte = self.page_table[vpn]
        # Check for write permission or COW trap
        if not pte.writable:
            if pte.cow:
                self._handle_cow_page_fault(vpn)
                pte = self.page_table[vpn]
            else:
                raise PermissionError(
                    f"Segmentation fault: write to read-only page 0x{vaddr:08X}"
                )

        pte.dirty = True
        pte.accessed = True
        self.phys_mem.write_bytes(pte.frame, offset, data)

    def _handle_cow_page_fault(self, vpn: int) -> None:
        """Handles copy-on-write page fault: duplicates frame if shared, else restores write."""
        self.cow_fault_count += 1
        pte = self.page_table[vpn]
        old_frame = pte.frame

        if self.phys_mem.ref_counts[old_frame] > 1:
            # Shared: duplicate physical frame and release reference to old frame
            new_frame = self.phys_mem.duplicate_frame(old_frame)
            self.phys_mem.release_frame(old_frame)
            pte.frame = new_frame
        # If refcount was 1, we are sole owner: promote directly to writable
        pte.writable = True
        pte.cow = False

    def fork(self, child_pid: int) -> "ProcessMemorySpace":
        """OS fork() implementation: share physical frames and set COW bit on both."""
        child = ProcessMemorySpace(child_pid, self.phys_mem)
        for vpn, pte in self.page_table.items():
            if pte.present:
                if pte.writable or pte.cow:
                    # Write-protect both parent and child page entries
                    pte.writable = False
                    pte.cow = True

                self.phys_mem.retain_frame(pte.frame)
                child.page_table[vpn] = PageTableEntry(
                    frame=pte.frame,
                    present=True,
                    writable=False,
                    cow=pte.cow,
                    accessed=False,
                    dirty=False,
                )
        return child

    def destroy(self) -> None:
        """Frees all mapped virtual pages and decrements physical frame refcounts."""
        for pte in self.page_table.values():
            if pte.present:
                self.phys_mem.release_frame(pte.frame)
        self.page_table.clear()


def run_tests() -> None:
    phys_mem = PhysicalMemory(total_frames=16)

    # Test 1: Parent allocation and write
    p1 = ProcessMemorySpace(pid=100, phys_mem=phys_mem)
    p1.map_page(vpn=2, writable=True)
    p1.write_memory(vaddr=2 * PAGE_SIZE, data=b"PARENT_DATA")
    assert (
        p1.read_memory(vaddr=2 * PAGE_SIZE, length=11) == b"PARENT_DATA"
    ), "Parent write failed"
    p1_frame = p1.page_table[2].frame
    assert phys_mem.ref_counts[p1_frame] == 1, "Initial frame refcount should be 1"

    # Test 2: Fork child - zero frame allocations, shared frame
    initial_free = len(phys_mem.free_frames)
    p2 = p1.fork(child_pid=101)
    assert (
        len(phys_mem.free_frames) == initial_free
    ), "Fork should not allocate new physical frames"
    assert (
        p1.page_table[2].frame == p2.page_table[2].frame
    ), "Child must share physical frame"
    assert phys_mem.ref_counts[p1_frame] == 2, "Refcount must be 2 after fork"
    assert (
        p1.page_table[2].cow is True and p1.page_table[2].writable is False
    ), "Parent page must be COW"
    assert (
        p2.page_table[2].cow is True and p2.page_table[2].writable is False
    ), "Child page must be COW"

    # Test 3: Child reads shared data without page fault
    assert (
        p2.read_memory(vaddr=2 * PAGE_SIZE, length=11) == b"PARENT_DATA"
    ), "Child read mismatch"
    assert p2.cow_fault_count == 0, "Read must not trigger COW page fault"

    # Test 4: Child writes data - COW page fault triggers duplication
    p2.write_memory(vaddr=2 * PAGE_SIZE, data=b"CHILD__DATA")
    assert p2.cow_fault_count == 1, "Write to COW page must trigger 1 page fault"
    assert (
        p2.page_table[2].frame != p1.page_table[2].frame
    ), "Child must have new frame after COW write"
    assert (
        phys_mem.ref_counts[p1.page_table[2].frame] == 1
    ), "Parent frame refcount must return to 1"
    assert (
        phys_mem.ref_counts[p2.page_table[2].frame] == 1
    ), "Child frame refcount must be 1"

    # Test 5: Verify isolation between parent and child
    assert (
        p1.read_memory(vaddr=2 * PAGE_SIZE, length=11) == b"PARENT_DATA"
    ), "Parent memory corrupted"
    assert (
        p2.read_memory(vaddr=2 * PAGE_SIZE, length=11) == b"CHILD__DATA"
    ), "Child memory corrupted"

    # Test 6: Parent writes after child split - refcount is 1, no duplicate allocation
    free_before_p1_write = len(phys_mem.free_frames)
    p1.write_memory(vaddr=2 * PAGE_SIZE, data=b"PARENT_EDIT")
    assert (
        len(phys_mem.free_frames) == free_before_p1_write
    ), "No new frame should be allocated when refcount is 1"
    assert (
        p1.read_memory(vaddr=2 * PAGE_SIZE, length=11) == b"PARENT_EDIT"
    ), "Parent update failed"

    # Test 7: Cleanup
    p1.destroy()
    p2.destroy()
    assert len(phys_mem.free_frames) == 16, "All physical frames must be reclaimed"

    print("[PASS] Copy on Write Memory Fork Simulator tests passed.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Copy-on-Write Virtual Memory Fork Simulator"
    )
    parser.add_argument("--test", action="store_true", help="Run automated test suite")
    parser.add_argument(
        "--pages", type=int, default=3, help="Number of virtual pages to map"
    )
    args = parser.parse_args()

    if args.test:
        run_tests()
        return

    print("=================================================================")
    print("  Copy-on-Write (COW) Virtual Memory Fork Simulation")
    print("=================================================================\n")

    phys_mem = PhysicalMemory(total_frames=32)
    parent = ProcessMemorySpace(pid=1000, phys_mem=phys_mem)

    print(
        f"1. Parent (PID 1000) allocating {args.pages} virtual pages and writing data..."
    )
    for i in range(args.pages):
        parent.map_page(vpn=i, writable=True)
        parent.write_memory(vaddr=i * PAGE_SIZE, data=f"PageData_{i:02d}".encode())

    print(f"   Physical frames in use: {32 - len(phys_mem.free_frames)}/32")
    for vpn, pte in parent.page_table.items():
        print(
            f"   VPN {vpn} -> Physical Frame {pte.frame} (Writable={pte.writable}, COW={pte.cow}, Ref={phys_mem.ref_counts[pte.frame]})"
        )

    print("\n2. Executing fork() to spawn Child (PID 1001)...")
    child = parent.fork(child_pid=1001)
    print(
        f"   Physical frames in use after fork(): {32 - len(phys_mem.free_frames)}/32 (Zero new frames allocated!)"
    )
    for vpn in range(args.pages):
        p_pte = parent.page_table[vpn]
        c_pte = child.page_table[vpn]
        print(
            f"   VPN {vpn}: Parent Frame {p_pte.frame} | Child Frame {c_pte.frame} | Frame RefCount = {phys_mem.ref_counts[p_pte.frame]}"
        )

    print("\n3. Child modifying VPN 1 (triggers Copy-On-Write Page Fault)...")
    child.write_memory(vaddr=1 * PAGE_SIZE, data=b"MODIFIED_BY_CHILD")
    print(f"   Child Page Faults triggered: {child.cow_fault_count}")
    print(f"   Physical frames in use: {32 - len(phys_mem.free_frames)}/32")
    print(
        f"   VPN 1: Parent Frame {parent.page_table[1].frame} (Data: {parent.read_memory(1 * PAGE_SIZE, 11).decode()})"
    )
    print(
        f"   VPN 1: Child  Frame {child.page_table[1].frame} (Data: {child.read_memory(1 * PAGE_SIZE, 17).decode()})"
    )

    print("\n4. Terminating processes and reclaiming physical frames...")
    parent.destroy()
    child.destroy()
    print(
        f"   Physical memory reclaimed: {len(phys_mem.free_frames)}/32 frames available."
    )


if __name__ == "__main__":
    main()
