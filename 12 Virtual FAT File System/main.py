"""Virtual FAT File System simulation with cluster chaining and defragmentation."""

import argparse
import json
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

# ponytail: LFN checksum and journaled transaction log omitted; add when crash-consistency needed.

FAT_FREE = 0x0000
FAT_BAD = 0xFFF7
FAT_EOF = 0xFFFF


@dataclass
class DirEntry:
    name: str
    is_dir: bool
    first_cluster: int
    size: int


class VirtualFATFileSystem:
    def __init__(self, total_clusters: int = 64, cluster_size: int = 64) -> None:
        assert total_clusters >= 8, "Minimum 8 clusters required"
        self.total_clusters = total_clusters
        self.cluster_size = cluster_size

        self.fat: List[int] = [FAT_FREE] * total_clusters
        self.data_blocks: bytearray = bytearray(total_clusters * cluster_size)

        # Cluster 0 is reserved (superblock / volume metadata)
        # Cluster 1 is reserved for root directory
        self.fat[0] = FAT_EOF
        self.fat[1] = FAT_EOF

        # In-memory index of directory entries per directory cluster
        # cluster_id -> list of DirEntry
        self.dirs: Dict[int, List[DirEntry]] = {1: []}

    def _alloc_cluster(self) -> int:
        for idx in range(2, self.total_clusters):
            if self.fat[idx] == FAT_FREE:
                self.fat[idx] = FAT_EOF
                return idx
        raise IOError("Disk full: no free clusters available")

    def _free_chain(self, start_cluster: int) -> None:
        curr = start_cluster
        while curr != FAT_EOF and curr != FAT_FREE:
            nxt = self.fat[curr]
            self.fat[curr] = FAT_FREE
            # Zero out block data
            start_offset = curr * self.cluster_size
            self.data_blocks[start_offset : start_offset + self.cluster_size] = (
                b"\x00" * self.cluster_size
            )
            curr = nxt

    def _resolve_path(self, path: str) -> Tuple[int, str]:
        parts = [p for p in path.strip("/").split("/") if p]
        if not parts:
            return 1, ""
        parent_cluster = 1
        for part in parts[:-1]:
            entries = self.dirs.get(parent_cluster, [])
            found = next((e for e in entries if e.name == part and e.is_dir), None)
            if not found:
                raise FileNotFoundError(f"Directory component not found: {part}")
            parent_cluster = found.first_cluster
        return parent_cluster, parts[-1]

    def mkdir(self, path: str) -> None:
        parent_cluster, dirname = self._resolve_path(path)
        if not dirname:
            raise ValueError("Invalid directory name")
        entries = self.dirs.setdefault(parent_cluster, [])
        if any(e.name == dirname for e in entries):
            raise FileExistsError(f"Entry {dirname} already exists")

        new_cluster = self._alloc_cluster()
        self.dirs[new_cluster] = []
        entries.append(
            DirEntry(name=dirname, is_dir=True, first_cluster=new_cluster, size=0)
        )

    def write_file(self, path: str, data: bytes) -> None:
        parent_cluster, filename = self._resolve_path(path)
        if not filename:
            raise ValueError("Invalid file name")

        entries = self.dirs.setdefault(parent_cluster, [])
        existing = next((e for e in entries if e.name == filename), None)
        if existing:
            if existing.is_dir:
                raise IsADirectoryError(f"{filename} is a directory")
            self._free_chain(existing.first_cluster)
            entries.remove(existing)

        needed_clusters = max(
            1, (len(data) + self.cluster_size - 1) // self.cluster_size
        )
        chain: List[int] = []
        try:
            for _ in range(needed_clusters):
                chain.append(self._alloc_cluster())
        except IOError:
            for c in chain:
                self.fat[c] = FAT_FREE
            raise

        for i in range(len(chain) - 1):
            self.fat[chain[i]] = chain[i + 1]
        self.fat[chain[-1]] = FAT_EOF

        # Write data to blocks
        for i, c_idx in enumerate(chain):
            chunk = data[i * self.cluster_size : (i + 1) * self.cluster_size]
            offset = c_idx * self.cluster_size
            self.data_blocks[offset : offset + len(chunk)] = chunk

        entries.append(
            DirEntry(
                name=filename, is_dir=False, first_cluster=chain[0], size=len(data)
            )
        )

    def read_file(self, path: str) -> bytes:
        parent_cluster, filename = self._resolve_path(path)
        entries = self.dirs.get(parent_cluster, [])
        entry = next((e for e in entries if e.name == filename), None)
        if not entry:
            raise FileNotFoundError(f"File not found: {path}")
        if entry.is_dir:
            raise IsADirectoryError(f"{path} is a directory")

        out = bytearray()
        curr = entry.first_cluster
        while curr != FAT_EOF and curr != FAT_FREE:
            offset = curr * self.cluster_size
            out.extend(self.data_blocks[offset : offset + self.cluster_size])
            curr = self.fat[curr]
        return bytes(out[: entry.size])

    def delete(self, path: str) -> None:
        parent_cluster, name = self._resolve_path(path)
        entries = self.dirs.get(parent_cluster, [])
        entry = next((e for e in entries if e.name == name), None)
        if not entry:
            raise FileNotFoundError(f"Path not found: {path}")

        if entry.is_dir:
            dir_entries = self.dirs.get(entry.first_cluster, [])
            if dir_entries:
                raise OSError(f"Directory not empty: {path}")
            self.dirs.pop(entry.first_cluster, None)

        self._free_chain(entry.first_cluster)
        entries.remove(entry)

    def list_dir(self, path: str = "/") -> List[DirEntry]:
        if path in ("", "/"):
            return list(self.dirs.get(1, []))
        parent_cluster, name = self._resolve_path(path)
        entries = self.dirs.get(parent_cluster, [])
        entry = next((e for e in entries if e.name == name and e.is_dir), None)
        if not entry:
            raise NotADirectoryError(f"Directory not found: {path}")
        return list(self.dirs.get(entry.first_cluster, []))

    def fragmentation_metrics(self) -> Dict[str, float]:
        total_transitions = 0
        fragmented_transitions = 0

        # Scan all file cluster chains
        for dir_cluster, entries in self.dirs.items():
            for e in entries:
                if not e.is_dir and e.first_cluster > 1:
                    curr = e.first_cluster
                    while self.fat[curr] != FAT_EOF and self.fat[curr] != FAT_FREE:
                        nxt = self.fat[curr]
                        total_transitions += 1
                        if nxt != curr + 1:
                            fragmented_transitions += 1
                        curr = nxt

        frag_ratio = (
            (fragmented_transitions / total_transitions)
            if total_transitions > 0
            else 0.0
        )
        free_clusters = sum(1 for c in self.fat[2:] if c == FAT_FREE)
        used_clusters = self.total_clusters - free_clusters - 2

        return {
            "total_clusters": self.total_clusters,
            "used_clusters": used_clusters,
            "free_clusters": free_clusters,
            "cluster_transitions": total_transitions,
            "non_contiguous_jumps": fragmented_transitions,
            "fragmentation_ratio": round(frag_ratio, 4),
        }

    def defragment(self) -> None:
        # Collect all files and their contents
        all_files: List[Tuple[int, DirEntry, bytes]] = []
        for dir_cluster, entries in self.dirs.items():
            for e in entries:
                if not e.is_dir and e.size > 0:
                    data = self.read_file_by_entry(e)
                    all_files.append((dir_cluster, e, data))

        # Reset FAT data clusters (2..end)
        for idx in range(2, self.total_clusters):
            self.fat[idx] = FAT_FREE
            offset = idx * self.cluster_size
            self.data_blocks[offset : offset + self.cluster_size] = (
                b"\x00" * self.cluster_size
            )

        # Sequentially pack files into clusters
        next_alloc = 2
        for dir_cluster, entry, data in all_files:
            needed = max(1, (len(data) + self.cluster_size - 1) // self.cluster_size)
            first_c = next_alloc
            entry.first_cluster = first_c

            for i in range(needed):
                c = next_alloc + i
                chunk = data[i * self.cluster_size : (i + 1) * self.cluster_size]
                offset = c * self.cluster_size
                self.data_blocks[offset : offset + len(chunk)] = chunk
                if i < needed - 1:
                    self.fat[c] = c + 1
                else:
                    self.fat[c] = FAT_EOF

            next_alloc += needed

    def read_file_by_entry(self, entry: DirEntry) -> bytes:
        out = bytearray()
        curr = entry.first_cluster
        while curr != FAT_EOF and curr != FAT_FREE:
            offset = curr * self.cluster_size
            out.extend(self.data_blocks[offset : offset + self.cluster_size])
            curr = self.fat[curr]
        return bytes(out[: entry.size])


def run_tests() -> None:
    fs = VirtualFATFileSystem(total_clusters=32, cluster_size=32)

    # 1. Directory and file creation
    fs.mkdir("/system")
    fs.write_file("/system/kernel.bin", b"OS-KERNEL-V1" * 4)  # 48 bytes -> 2 clusters
    read_back = fs.read_file("/system/kernel.bin")
    assert read_back == b"OS-KERNEL-V1" * 4, "File content mismatch"

    # 2. Check cluster chain
    entries = fs.list_dir("/system")
    kentry = next(e for e in entries if e.name == "kernel.bin")
    c1 = kentry.first_cluster
    c2 = fs.fat[c1]
    assert c2 != FAT_EOF
    assert fs.fat[c2] == FAT_EOF

    # 3. Create filler files to induce fragmentation
    fs.write_file("/f1.txt", b"A" * 32)
    fs.write_file("/f2.txt", b"B" * 32)
    fs.write_file("/f3.txt", b"C" * 32)

    # Delete f2.txt leaving a hole
    fs.delete("/f2.txt")
    assert fs.fat[c2 + 2] == FAT_FREE or any(fs.fat[i] == FAT_FREE for i in range(2, 8))

    # Allocate f4 spanning the hole and next free cluster (fragmentation)
    fs.write_file("/f4.bin", b"D" * 64)
    m = fs.fragmentation_metrics()
    assert m["cluster_transitions"] > 0

    # 4. Defragment
    fs.defragment()
    assert fs.read_file("/system/kernel.bin") == b"OS-KERNEL-V1" * 4
    assert fs.read_file("/f4.bin") == b"D" * 64
    m_after = fs.fragmentation_metrics()
    assert m_after["non_contiguous_jumps"] == 0
    assert m_after["fragmentation_ratio"] == 0.0

    # 5. Delete file and rmdir
    fs.delete("/system/kernel.bin")
    fs.delete("/system")
    remaining = [e.name for e in fs.list_dir("/")]
    assert "system" not in remaining
    assert "f1.txt" in remaining
    assert "f4.bin" in remaining
    assert "f3.txt" in remaining

    print("[PASS] Virtual FAT File System tests passed.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Virtual FAT File System Simulator")
    parser.add_argument("--clusters", type=int, default=64)
    parser.add_argument("--cluster-size", type=int, default=64)
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()

    if args.test:
        run_tests()
        return

    fs = VirtualFATFileSystem(
        total_clusters=args.clusters, cluster_size=args.cluster_size
    )
    print("=== Virtual FAT File System Initialized ===")
    fs.mkdir("/etc")
    fs.write_file("/etc/hosts", b"127.0.0.1 localhost\n192.168.1.1 gateway")
    fs.write_file("/readme.txt", b"Virtual FAT file system running in memory.")

    print("\nRoot Directory Listing:")
    for item in fs.list_dir("/"):
        t = "DIR " if item.is_dir else "FILE"
        print(f"[{t}] {item.name:<15} Size: {item.size}B Cluster: {item.first_cluster}")

    print("\nMetrics:", json.dumps(fs.fragmentation_metrics(), indent=2))
    print("\nReading /etc/hosts:")
    print(fs.read_file("/etc/hosts").decode("utf-8"))


if __name__ == "__main__":
    main()
