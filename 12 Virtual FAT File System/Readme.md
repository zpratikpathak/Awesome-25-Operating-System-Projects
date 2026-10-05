# 12 Virtual FAT File System

## Description

Simulates an in-memory Virtual FAT (File Allocation Table) file system architecture. Manages cluster allocation chains, hierarchical directories, file CRUD operations, disk block metrics, and disk defragmentation.

## Features

- Virtual disk block storage partitioned into reserved sectors, FAT table, and data clusters
- Multi-cluster linked list chaining with `FAT_EOF` termination
- Hierarchical directories (`mkdir`, directory clustering)
- File write, read, delete, and directory removal
- Disk fragmentation calculation (non-contiguous jump ratio)
- Automated defragmentation algorithm (re-chains files into contiguous clusters)
- Self-test assertion suite (`--test`)

## Tools Needed

- Python 3.8+ (Standard Library only)

## How to Run

Run default FAT simulation:
```bash
python main.py
```

Run with custom cluster geometry:
```bash
python main.py --clusters 128 --cluster-size 128
```

Run test suite:
```bash
python main.py --test
```

## Usage / Examples

```text
$ python main.py
=== Virtual FAT File System Initialized ===

Root Directory Listing:
[DIR ] etc             Size: 0B Cluster: 2
[FILE] readme.txt      Size: 42B Cluster: 4

Metrics: {
  "total_clusters": 64,
  "used_clusters": 3,
  "free_clusters": 59,
  "cluster_transitions": 0,
  "non_contiguous_jumps": 0,
  "fragmentation_ratio": 0.0
}

Reading /etc/hosts:
127.0.0.1 localhost
192.168.1.1 gateway
```
