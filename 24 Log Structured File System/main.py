"""Log-Structured File System (LFS): Inode Map, Checkpoint Region, Cleaner, Roll-Forward Recovery."""

import argparse
import json
import time
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional, Tuple

# ponytail: double indirect blocks and threading locks omitted; add when multi-gigabyte files and concurrent I/O needed.

BLOCK_SIZE = 512
BLOCKS_PER_SEGMENT = 8
SEGMENT_SIZE = BLOCK_SIZE * BLOCKS_PER_SEGMENT
TOTAL_SEGMENTS = 16


@dataclass
class Inode:
    inumber: int
    size: int
    block_ptrs: List[int]  # List of physical block addresses
    version: int = 1


class LogStructuredFS:
    """Emulates Rosenblum & Ousterhout style Log-Structured File System."""

    def __init__(self, total_segments: int = TOTAL_SEGMENTS):
        self.total_segments = total_segments
        # Disk represented as array of blocks: disk[block_id] = bytes
        self.disk: Dict[int, bytearray] = {
            i: bytearray(BLOCK_SIZE) for i in range(total_segments * BLOCKS_PER_SEGMENT)
        }

        # Segment 0 is reserved for Checkpoint Region (CR)
        self.cr_block = 0
        self.current_segment = 1
        self.current_offset = 0  # Block offset within current segment

        # Inode Map: inumber -> physical block address of Inode
        self.imap: Dict[int, int] = {}

        # Segment Summary Table: segment_id -> {block_offset: (inumber, file_offset)}
        self.segment_summary: Dict[int, Dict[int, Tuple[int, int]]] = {
            i: {} for i in range(total_segments)
        }
        self.free_segments: List[int] = list(range(2, total_segments))

    def _get_phys_block(self, seg: int, offset: int) -> int:
        return (seg * BLOCKS_PER_SEGMENT) + offset

    def _allocate_log_block(self) -> int:
        if self.current_offset >= BLOCKS_PER_SEGMENT:
            # Need next free segment
            if not self.free_segments:
                raise IOError(
                    "No space left on device: all segments full, cleaner required"
                )
            self.current_segment = self.free_segments.pop(0)
            self.current_offset = 0

        phys_addr = self._get_phys_block(self.current_segment, self.current_offset)
        self.current_offset += 1
        return phys_addr

    def write_file(self, inumber: int, data: bytes) -> None:
        """Sequential log append: write data blocks, write inode, update imap."""
        # Calculate number of blocks
        num_blocks = (len(data) + BLOCK_SIZE - 1) // BLOCK_SIZE
        if num_blocks == 0:
            num_blocks = 1

        allocated_ptrs = []
        for b_idx in range(num_blocks):
            chunk = data[b_idx * BLOCK_SIZE : (b_idx + 1) * BLOCK_SIZE]
            phys_addr = self._allocate_log_block()
            # Store data
            padded = bytearray(BLOCK_SIZE)
            padded[: len(chunk)] = chunk
            self.disk[phys_addr] = padded

            # Update segment summary
            seg = phys_addr // BLOCKS_PER_SEGMENT
            off = phys_addr % BLOCKS_PER_SEGMENT
            self.segment_summary[seg][off] = (inumber, b_idx)
            allocated_ptrs.append(phys_addr)

        # Write new Inode to log
        old_version = 0
        if inumber in self.imap:
            old_inode = self._read_inode(inumber)
            if old_inode:
                old_version = old_inode.version

        new_inode = Inode(
            inumber=inumber,
            size=len(data),
            block_ptrs=allocated_ptrs,
            version=old_version + 1,
        )
        inode_phys = self._allocate_log_block()
        inode_bytes = json.dumps(asdict(new_inode)).encode()
        padded_inode = bytearray(BLOCK_SIZE)
        padded_inode[: len(inode_bytes)] = inode_bytes
        self.disk[inode_phys] = padded_inode

        seg = inode_phys // BLOCKS_PER_SEGMENT
        off = inode_phys % BLOCKS_PER_SEGMENT
        self.segment_summary[seg][off] = (inumber, -1)  # -1 denotes Inode block

        # Update in-memory Inode Map
        self.imap[inumber] = inode_phys

    def _read_inode(self, inumber: int) -> Optional[Inode]:
        if inumber not in self.imap:
            return None
        inode_phys = self.imap[inumber]
        raw = bytes(self.disk[inode_phys]).split(b"\x00")[0].decode()
        data = json.loads(raw)
        return Inode(**data)

    def read_file(self, inumber: int) -> bytes:
        inode = self._read_inode(inumber)
        if not inode:
            raise FileNotFoundError(f"Inode {inumber} does not exist")

        chunks = []
        for ptr in inode.block_ptrs:
            chunks.append(bytes(self.disk[ptr]))
        all_data = b"".join(chunks)
        return all_data[: inode.size]

    def checkpoint(self) -> None:
        """Flushes Checkpoint Region (CR) containing Inode Map to segment 0."""
        cr_data = {
            "imap": self.imap,
            "current_segment": self.current_segment,
            "current_offset": self.current_offset,
            "free_segments": self.free_segments,
            "timestamp": time.time(),
        }
        raw = json.dumps(cr_data).encode()
        padded = bytearray(BLOCK_SIZE)
        padded[: len(raw)] = raw
        self.disk[self.cr_block] = padded

    def clean_segments(self, threshold_liveness: float = 0.5) -> int:
        """Segment Cleaner / Garbage Collector: compacts live blocks and reclaims dead segments."""
        cleaned_count = 0

        # Scan active segments (skip CR segment 0 and current active writing segment)
        active_segs = [
            s
            for s in range(1, self.total_segments)
            if s != self.current_segment and s not in self.free_segments
        ]

        for seg in active_segs:
            summary = self.segment_summary.get(seg, {})
            if not summary:
                continue

            # Identify live blocks
            live_blocks: List[Tuple[int, int, int]] = (
                []
            )  # (offset, inumber, file_offset)
            for off, (inumber, f_off) in summary.items():
                phys = self._get_phys_block(seg, off)
                if inumber not in self.imap:
                    continue

                if f_off == -1:
                    # Inode block: live if imap points to this address
                    if self.imap[inumber] == phys:
                        live_blocks.append((off, inumber, f_off))
                else:
                    # Data block: live if inode's block_ptrs[f_off] matches phys
                    inode = self._read_inode(inumber)
                    if (
                        inode
                        and f_off < len(inode.block_ptrs)
                        and inode.block_ptrs[f_off] == phys
                    ):
                        live_blocks.append((off, inumber, f_off))

            liveness = len(live_blocks) / BLOCKS_PER_SEGMENT
            if liveness <= threshold_liveness:
                # Reclaim segment: copy live blocks to log head
                for off, inumber, f_off in live_blocks:
                    old_phys = self._get_phys_block(seg, off)
                    data = bytes(self.disk[old_phys])

                    new_phys = self._allocate_log_block()
                    self.disk[new_phys] = bytearray(data)

                    new_seg = new_phys // BLOCKS_PER_SEGMENT
                    new_off = new_phys % BLOCKS_PER_SEGMENT
                    self.segment_summary[new_seg][new_off] = (inumber, f_off)

                    if f_off == -1:
                        self.imap[inumber] = new_phys
                    else:
                        inode = self._read_inode(inumber)
                        if inode:
                            inode.block_ptrs[f_off] = new_phys
                            # Write updated inode to log
                            in_phys = self._allocate_log_block()
                            in_bytes = json.dumps(asdict(inode)).encode()
                            p_in = bytearray(BLOCK_SIZE)
                            p_in[: len(in_bytes)] = in_bytes
                            self.disk[in_phys] = p_in
                            self.imap[inumber] = in_phys

                # Segment is now clean: clear summary and add to free list
                self.segment_summary[seg].clear()
                self.free_segments.append(seg)
                cleaned_count += 1

        return cleaned_count

    def recover_from_crash(self) -> None:
        """Recovers filesystem state from Checkpoint Region and rolls forward."""
        raw = bytes(self.disk[self.cr_block]).split(b"\x00")[0].decode()
        if not raw:
            return
        cr_data = json.loads(raw)
        self.imap = {int(k): v for k, v in cr_data["imap"].items()}
        self.free_segments = cr_data["free_segments"]
        last_seg = cr_data["current_segment"]
        last_off = cr_data["current_offset"]

        # Roll-forward: scan from checkpoint head to end of segment
        for s in range(last_seg, self.total_segments):
            start_off = last_off if s == last_seg else 0
            for off in range(start_off, BLOCKS_PER_SEGMENT):
                phys = self._get_phys_block(s, off)
                chunk = bytes(self.disk[phys]).split(b"\x00")[0]
                if not chunk:
                    break
                try:
                    meta = json.loads(chunk.decode())
                    if "inumber" in meta and "block_ptrs" in meta:
                        # Uncheckpointed Inode discovered! Roll forward imap
                        self.imap[meta["inumber"]] = phys
                except Exception:
                    pass  # Data block


def run_tests() -> None:
    fs = LogStructuredFS(total_segments=8)

    # Test 1: Sequential file creation and read
    fs.write_file(inumber=1, data=b"LFS_DATA_FILE_1")
    assert fs.read_file(1) == b"LFS_DATA_FILE_1", "Read file 1 failed"

    # Test 2: In-place overwrite causes append and creates dead blocks
    fs.write_file(inumber=2, data=b"OLD_CONTENT_FILE_2")
    fs.write_file(inumber=2, data=b"NEW_UPDATED_FILE_2")
    assert fs.read_file(2) == b"NEW_UPDATED_FILE_2", "Updated file content mismatch"

    # Test 3: Checkpoint Region flush
    fs.checkpoint()
    raw_cr = bytes(fs.disk[0]).split(b"\x00")[0].decode()
    assert "imap" in raw_cr, "Checkpoint Region missing imap"

    # Test 4: Segment Cleaner / Garbage Collection
    initial_free = len(fs.free_segments)
    cleaned = fs.clean_segments(threshold_liveness=0.8)
    assert fs.read_file(1) == b"LFS_DATA_FILE_1", "File 1 corrupted after GC"
    assert fs.read_file(2) == b"NEW_UPDATED_FILE_2", "File 2 corrupted after GC"

    # Test 5: Crash recovery and Roll-Forward
    fs.checkpoint()
    # Write file 3 AFTER checkpoint
    fs.write_file(inumber=3, data=b"UNCHECKPOINTED_WRITE")
    # Simulate crash: reset in-memory imap to empty and recover
    fs.imap.clear()
    fs.recover_from_crash()
    assert (
        fs.read_file(3) == b"UNCHECKPOINTED_WRITE"
    ), "Roll-forward failed to recover uncheckpointed write"
    assert fs.read_file(1) == b"LFS_DATA_FILE_1", "Recovered state corrupted file 1"

    print("[PASS] Log Structured File System tests passed.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Log-Structured File System Simulator")
    parser.add_argument("--test", action="store_true", help="Run automated test suite")
    parser.add_argument(
        "--clean", action="store_true", help="Trigger segment cleaner GC pass"
    )
    args = parser.parse_args()

    if args.test:
        run_tests()
        return

    print("=================================================================")
    print("  Log-Structured File System (LFS) Simulation")
    print("=================================================================\n")

    fs = LogStructuredFS(total_segments=8)

    print("1. Writing files sequentially to log head...")
    fs.write_file(1, b"Hello from LFS file 1!")
    fs.write_file(2, b"Second file stream block...")
    print(f"   Current Segment: {fs.current_segment} | Offset: {fs.current_offset}")
    print(f"   Inode Map: {fs.imap}")

    print("\n2. Overwriting File 1 (appends new blocks, obsoletes old blocks)...")
    fs.write_file(1, b"Updated Hello from LFS file 1 with new data!")
    print(f"   File 1 content: {fs.read_file(1).decode()}")
    print(f"   Inode Map updated: {fs.imap}")

    print("\n3. Writing Checkpoint Region (CR)...")
    fs.checkpoint()
    print("   CR flushed to Segment 0.")

    if args.clean:
        print("\n4. Triggering Segment Cleaner / Garbage Collection...")
        cleaned = fs.clean_segments(threshold_liveness=0.8)
        print(f"   Segments reclaimed: {cleaned}")
        print(f"   Free segments: {fs.free_segments}")


if __name__ == "__main__":
    main()
