# 21 Copy on Write Memory Fork Simulator

## Description

Simulates the Virtual Memory Manager (VMM) and `fork()` system call implementation in operating systems using the Copy-on-Write (COW) mechanism. Models physical memory frame allocation with per-frame reference counts, multi-level page table entries (PTEs) with access permissions and COW flags, page fault interception, zero-allocation memory sharing across process hierarchies, and deferred frame duplication on demand.

## Features

- Physical memory manager with free frame pool and reference-counted physical frames
- Two-level page tables with `Present`, `Writable`, `COW`, `Accessed`, and `Dirty` status flags
- Instantaneous `fork()` execution: shares physical frames between parent and child with zero data duplication
- Write-protection trap: detects store instructions to write-protected pages and triggers kernel COW page fault handler
- Frame duplication logic: creates a private copy of the page frame only when multiple references exist
- Reference count optimization: promotes shared frames directly to writable without duplication when the reference count drops to 1
- Full memory cleanup and physical frame recycling upon process exit
- Embedded self-testing suite (`--test`)

## Tools Needed

- Python 3.8+ (no third-party dependencies required)

## How to Run

Run default fork and COW simulation:
```bash
python main.py
```

Run simulation with custom number of virtual pages:
```bash
python main.py --pages 5
```

Run test suite:
```bash
python main.py --test
```

## Usage / Examples

```text
$ python main.py
=================================================================
  Copy-on-Write (COW) Virtual Memory Fork Simulation
=================================================================

1. Parent (PID 1000) allocating 3 virtual pages and writing data...
   Physical frames in use: 3/32
   VPN 0 -> Physical Frame 0 (Writable=True, COW=False, Ref=1)
   VPN 1 -> Physical Frame 1 (Writable=True, COW=False, Ref=1)
   VPN 2 -> Physical Frame 2 (Writable=True, COW=False, Ref=1)

2. Executing fork() to spawn Child (PID 1001)...
   Physical frames in use after fork(): 3/32 (Zero new frames allocated!)
   VPN 0: Parent Frame 0 | Child Frame 0 | Frame RefCount = 2
   VPN 1: Parent Frame 1 | Child Frame 1 | Frame RefCount = 2
   VPN 2: Parent Frame 2 | Child Frame 2 | Frame RefCount = 2

3. Child modifying VPN 1 (triggers Copy-On-Write Page Fault)...
   Child Page Faults triggered: 1
   Physical frames in use: 4/32
   VPN 1: Parent Frame 1 (Data: PageData_01)
   VPN 1: Child  Frame 3 (Data: MODIFIED_BY_CHILD)

4. Terminating processes and reclaiming physical frames...
   Physical memory reclaimed: 32/32 frames available.
```
