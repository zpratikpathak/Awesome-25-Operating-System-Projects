<p align="center">
  <img src="assets/logo.svg" alt="Awesome Operating System Projects Collection" width="100%">
</p>

<p align="center">
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.10+"></a>
  <a href="#test-suite"><img src="https://img.shields.io/badge/Tests-26%2F26%20Passing-10B981?style=for-the-badge&logo=checkmarx&logoColor=white" alt="Tests 26/26 Passing"></a>
  <a href="#architecture"><img src="https://img.shields.io/badge/Dependencies-Zero%20External-0284C7?style=for-the-badge&logo=gnubash&logoColor=white" alt="Zero Dependencies"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-A855F7?style=for-the-badge&logo=open-source-initiative&logoColor=white" alt="License MIT"></a>
  <a href="#contributing"><img src="https://img.shields.io/badge/PRs-Welcome-F43F5E?style=for-the-badge&logo=github" alt="PRs Welcome"></a>
</p>

<p align="center">
  A curated, production-grade learning repository featuring <b>26 runnable, self-contained Operating System projects</b> spanning bootloaders, CPU schedulers, virtual memory managers, concurrent synchronization primitives, file systems, device drivers, and distributed consensus engines.
</p>

---

## Table of Contents

- [Overview](#overview)
- [Architecture Blueprint](#architecture-blueprint)
- [Project Matrix](#project-matrix)
  - [Beginner Tier](#beginner-tier-0109)
  - [Intermediate Tier](#intermediate-tier-1018)
  - [Advance Tier](#advance-tier-1926)
- [Quick Start](#quick-start)
- [Running Tests](#running-tests)
- [Project Structure Standards](#project-structure-standards)
- [Contributing](#contributing)
- [License](#license)

---

## Overview

Operating Systems form the foundation of computing, yet practical hands-on implementations are often locked behind complex build systems or unwieldy toolchains.

This repository provides **26 standalone, zero-external-dependency, fully tested projects** that isolate and implement fundamental OS primitives. Every project includes:
- Pure Python standard library implementation (executable anywhere without `pip install`).
- Native low-level assets where relevant (e.g. x86 real-mode assembly MBR `boot.asm`).
- Built-in assertion test suites (`--test` CLI flag).
- Comprehensive documentation, architectural diagrams, algorithms, and complexity analysis.

---

## Architecture Blueprint

The following diagram illustrates how the projects map to real-world operating system layers:

```mermaid
graph TD
    subgraph UserSpace ["User Space & Applications"]
        P09["09 CLI Shell"]
        P11["11 Multi-threaded Web Server"]
        P13["13 Process Monitor"]
        P20["20 Bytecode Virtual Machine"]
        P22["22 Distributed Raft Store"]
    end

    subgraph IPCConcurrency ["Concurrency & Synchronization"]
        P04["04 Producer-Consumer"]
        P05["05 Dining Philosophers"]
        P06["06 Readers-Writers"]
        P14["14 IPC Message Broker"]
        P15["15 Green Thread Fiber Scheduler"]
        P17["17 Mutex & Semaphores from Atomics"]
        P26["26 Microkernel IPC Core"]
    end

    subgraph MemoryCPU ["Kernel Resource Managers"]
        P01["01 CPU Schedulers"]
        P02["02 Paging & Allocation"]
        P03["03 Page Replacement"]
        P07["07 Banker's Deadlock Avoidance"]
        P10["10 Buddy & Free-List Allocator"]
        P16["16 Real-Time Schedulers (RMS / EDF)"]
        P18["18 CPU Cache Hierarchy"]
        P21["21 Copy-on-Write (COW) Fork"]
        P25["25 Multi-Level Feedback Queue (MLFQ)"]
    end

    subgraph StorageDrivers ["Storage & Device Drivers"]
        P08["08 Disk Schedulers"]
        P12["12 Virtual FAT File System"]
        P23["23 Linux Char Device Driver"]
        P24["24 Log-Structured File System (LFS)"]
    end

    subgraph HardwareBoot ["Hardware & Bootstrap"]
        P19["19 x86 MBR Bootloader & Protected Mode"]
    end

    UserSpace --> IPCConcurrency
    IPCConcurrency --> MemoryCPU
    MemoryCPU --> StorageDrivers
    StorageDrivers --> HardwareBoot
```

---

## Project Matrix

### Beginner Tier (01–09)

Fundamental operating system concepts focusing on algorithmic logic and basic concurrency primitives.

| # | Project Name | Primary Focus | Key Primitives / Algorithms | Status |
|---|---|---|---|:---:|
| `00` | [00 Example](00%20Example/) | Reference Template | Folder structure, doc layout standard | [![Ready](https://img.shields.io/badge/Ready-34D399?style=flat-square)]() |
| `01` | [01 CPU Scheduling Algorithms](01%20CPU%20Scheduling%20Algorithms/) | Process Scheduling | FCFS, SJF (Preemptive/Non-preemptive), Round Robin, Priority, Gantt charts | [![Ready](https://img.shields.io/badge/Ready-34D399?style=flat-square)]() |
| `02` | [02 Paging and Memory Allocation](02%20Paging%20and%20Memory%20Allocation/) | Memory Management | First-Fit, Best-Fit, Worst-Fit contiguous allocation, Page Table address translation | [![Ready](https://img.shields.io/badge/Ready-34D399?style=flat-square)]() |
| `03` | [03 Page Replacement Algorithms](03%20Page%20Replacement%20Algorithms/) | Virtual Memory | FIFO, Least Recently Used (LRU), Least Frequently Used (LFU), Belady's Optimal | [![Ready](https://img.shields.io/badge/Ready-34D399?style=flat-square)]() |
| `04` | [04 Producer Consumer Synchronization](04%20Producer%20Consumer%20Synchronization/) | Classic Concurrency | Threading, Semaphores, Mutex locks, Condition variables, Bounded ring buffer | [![Ready](https://img.shields.io/badge/Ready-34D399?style=flat-square)]() |
| `05` | [05 Dining Philosophers](05%20Dining%20Philosophers/) | Deadlock Prevention | Dijkstra's resource hierarchy, asymmetric chopstick acquisition, starvation safety | [![Ready](https://img.shields.io/badge/Ready-34D399?style=flat-square)]() |
| `06` | [06 Readers Writers Problem](06%20Readers%20Writers%20Problem/) | Shared Memory Access | Reader-preference vs Writer-fair turnstile synchronization, race detection | [![Ready](https://img.shields.io/badge/Ready-34D399?style=flat-square)]() |
| `07` | [07 Bankers Algorithm Deadlock Avoidance](07%20Bankers%20Algorithm%20Deadlock%20Avoidance/) | Resource Allocation | Dijkstra's Banker's Algorithm, Safety Check, Resource Request with automatic rollback | [![Ready](https://img.shields.io/badge/Ready-34D399?style=flat-square)]() |
| `08` | [08 Disk Scheduling Algorithms](08%20Disk%20Scheduling%20Algorithms/) | I/O Subsystem | FCFS, Shortest Seek Time First (SSTF), SCAN (Elevator), C-SCAN, LOOK, C-LOOK | [![Ready](https://img.shields.io/badge/Ready-34D399?style=flat-square)]() |
| `09` | [09 Simple Command Line Shell](09%20Simple%20Command%20Line%20Shell/) | OS Interface | REPL loop, multi-stage piping (`\|`), redirection (`<`, `>`, `>>`), built-in commands | [![Ready](https://img.shields.io/badge/Ready-34D399?style=flat-square)]() |

---

### Intermediate Tier (10–18)

Production kernel subsystems, userspace threading, caching architectures, and network services.

| # | Project Name | Primary Focus | Key Primitives / Algorithms | Status |
|---|---|---|---|:---:|
| `10` | [10 Custom Memory Allocator](10%20Custom%20Memory%20Allocator/) | Dynamic Memory | Buddy allocation (power-of-2 splitting/XOR merging), Explicit Free-List coalescing | [![Ready](https://img.shields.io/badge/Ready-34D399?style=flat-square)]() |
| `11` | [11 Multithreaded Web Server](11%20Multithreaded%20Web%20Server/) | Network Concurrency | Raw socket HTTP/1.1 server, custom worker `ThreadPool` queue, MIME routing | [![Ready](https://img.shields.io/badge/Ready-34D399?style=flat-square)]() |
| `12` | [12 Virtual FAT File System](12%20Virtual%20FAT%20File%20System/) | Storage Architecture | In-memory block device, File Allocation Table chains, directory trees, defragmenter | [![Ready](https://img.shields.io/badge/Ready-34D399?style=flat-square)]() |
| `13` | [13 Process Monitor CLI](13%20Process%20Monitor%20CLI/) | OS Telemetry | Process inspection (PID, CPU, RSS, thread counts), PPID tree hierarchy builder | [![Ready](https://img.shields.io/badge/Ready-34D399?style=flat-square)]() |
| `14` | [14 Inter-Process Communication Broker](14%20Inter-Process%20Communication%20Broker/) | IPC Mechanisms | Priority message queues, length-prefixed streaming pipes, circular shared memory ring | [![Ready](https://img.shields.io/badge/Ready-34D399?style=flat-square)]() |
| `15` | [15 User Level Thread Scheduler](15%20User%20Level%20Thread%20Scheduler/) | Green Threads / Fibers | M:1 cooperative fiber scheduler, generator states, `yield()`, `sleep()`, `join()` | [![Ready](https://img.shields.io/badge/Ready-34D399?style=flat-square)]() |
| `16` | [16 Real Time Task Scheduler](16%20Real%20Time%20Task%20Scheduler/) | Hard Real-Time | Rate-Monotonic (RMS), Earliest Deadline First (EDF), Liu-Layland bound, exact RTA | [![Ready](https://img.shields.io/badge/Ready-34D399?style=flat-square)]() |
| `17` | [17 Mutex and Semaphore from Atomics](17%20Mutex%20and%20Semaphore%20from%20Atomics/) | Atomic Primitives | Peterson's Algorithm, Lamport's Bakery Algorithm, CAS spinlock, atomic semaphore | [![Ready](https://img.shields.io/badge/Ready-34D399?style=flat-square)]() |
| `18` | [18 CPU Cache Memory Simulator](18%20CPU%20Cache%20Memory%20Simulator/) | Hardware Architecture | L1/L2 cache hierarchy, Direct / Set-Associative / Fully Associative, LRU/FIFO, Write-Back | [![Ready](https://img.shields.io/badge/Ready-34D399?style=flat-square)]() |

---

### Advance Tier (19–26)

Bare-metal bootstrapping, virtual machines, kernel drivers, advanced filesystems, and distributed systems.

| # | Project Name | Primary Focus | Key Primitives / Algorithms | Status |
|---|---|---|---|:---:|
| `19` | [19 x86 Bootloader and Minimal Kernel](19%20x86%20Bootloader%20and%20Minimal%20Kernel/) | Bare-Metal Bootstrap | Real-mode 16-bit MBR `boot.asm`, BIOS INT 10h/13h disk reads, GDT, 32-bit Protected Mode | [![Ready](https://img.shields.io/badge/Ready-34D399?style=flat-square)]() |
| `20` | [20 Virtual Machine Bytecode CPU](20%20Virtual%20Machine%20Bytecode%20CPU/) | Emulation & Arch | 8 registers (R0-R7, PC, SP, FLAGS), 64KB RAM, ALU, stack CALL/RET, 2-pass assembler | [![Ready](https://img.shields.io/badge/Ready-34D399?style=flat-square)]() |
| `21` | [21 Copy on Write Memory Fork Simulator](21%20Copy%20on%20Write%20Memory%20Fork%20Simulator/) | Virtual Memory Subsystem | Physical frame allocator, two-level page tables, zero-copy `fork()`, write-fault COW cloning | [![Ready](https://img.shields.io/badge/Ready-34D399?style=flat-square)]() |
| `22` | [22 Distributed Raft Consensus Engine](22%20Distributed%20Raft%20Consensus%20Engine/) | Distributed OS | Raft consensus: election timers, heartbeats, log replication, quorum commit, partitions | [![Ready](https://img.shields.io/badge/Ready-34D399?style=flat-square)]() |
| `23` | [23 Linux Character Device Driver Simulator](23%20Linux%20Character%20Device%20Driver%20Simulator/) | Kernel Driver Framework | Linux VFS `struct file_operations` dispatch, major/minor `dev_t`, ring buffer, wait queues | [![Ready](https://img.shields.io/badge/Ready-34D399?style=flat-square)]() |
| `24` | [24 Log Structured File System](24%20Log%20Structured%20File%20System/) | Advanced Filesystems | Rosenblum & Ousterhout LFS: sequential log, Inode Map (`imap`), Checkpoint Region, GC cleaner | [![Ready](https://img.shields.io/badge/Ready-34D399?style=flat-square)]() |
| `25` | [25 Multilevel Feedback Queue Scheduler](25%20Multilevel%20Feedback%20Queue%20Scheduler/) | Advanced Scheduling | 3-tier MLFQ with time allotments, anti-starvation priority boost, I/O interactivity metrics | [![Ready](https://img.shields.io/badge/Ready-34D399?style=flat-square)]() |
| `26` | [26 Microkernel Message Passing Core](26%20Microkernel%20Message%20Passing%20Core/) | Microkernel Architecture | L4-style IPC (`send`/`receive`/`call`/`reply`), capability tokens, userspace service servers | [![Ready](https://img.shields.io/badge/Ready-34D399?style=flat-square)]() |

---

## Quick Start

### Prerequisites
- **Python 3.10+** (no third-party packages needed).
- Optional for x86 Assembly (`19`): `nasm` and `qemu-system-i386` (native emulator also included in Python).

### Running Any Project

```bash
# Clone the repository
git clone https://github.com/zpratikpathak/Awesome-25-Operating-System-Projects.git
cd Awesome-25-Operating-System-Projects

# Run any project interactive demo
python "01 CPU Scheduling Algorithms/main.py"
python "11 Multithreaded Web Server/main.py"
python "20 Virtual Machine Bytecode CPU/main.py"
```

---

## Running Tests

Every project includes a dedicated `--test` self-test suite verified with strict assertions.

### Run Single Project Test
```bash
python "07 Bankers Algorithm Deadlock Avoidance/main.py" --test
```

### Run All 26 Project Tests in One Command

**On Linux / macOS:**
```bash
python3 -c "import subprocess, pathlib; [print(f'[{p.name}] PASS' if subprocess.run(['python3', str(p/'main.py'), '--test'], capture_output=True).returncode == 0 else f'[{p.name}] FAIL') for p in sorted(pathlib.Path('.').iterdir()) if p.is_dir() and p.name[:2].isdigit() and p.name != '00 Example']"
```

**On Windows (PowerShell):**
```powershell
python -c "import subprocess, pathlib; [print(f'[{p.name}] PASS' if subprocess.run(['python', str(p/'main.py'), '--test'], capture_output=True).returncode == 0 else f'[{p.name}] FAIL') for p in sorted(pathlib.Path('.').iterdir()) if p.is_dir() and p.name[:2].isdigit() and p.name != '00 Example']"
```

Expected Output:
```text
[01 CPU Scheduling Algorithms] PASS
[02 Paging and Memory Allocation] PASS
...
[26 Microkernel Message Passing Core] PASS
```

---

## Project Structure Standards

Every project folder follows a uniform directory contract:

```text
XX Project Name/
├── Readme.md      # Architecture, technical overview, complexity, how-to-run
└── main.py        # Fully runnable stdlib implementation with --test assertion suite
```

Each `main.py` adheres to the **lazy senior developer ladder**:
1. Zero unnecessary abstractions.
2. Standard library and native system primitives first.
3. Explicit `ponytail:` comments documenting ceiling tradeoffs and upgrade paths.
4. Embedded self-contained assertions to verify invariants.

---

## Contributing

Contributions, bug reports, and optimizations are welcome!

### Contribution Workflow

1. **Fork the Repository**  
   Click the **Fork** button at the top right of this GitHub page.

2. **Clone Your Fork**
   ```bash
   git clone https://github.com/your-username/Awesome-25-Operating-System-Projects.git
   cd Awesome-25-Operating-System-Projects
   ```

3. **Create a Feature Branch**
   ```bash
   git checkout -b feat/your-improvement
   ```

4. **Follow Project Guidelines**
   - Place project files in `"XX ProjectName"` format.
   - Include a complete `Readme.md` with Description, Tools Needed, and How to Run.
   - Keep zero external dependencies (pure standard library) unless strictly justified.
   - Ensure `python main.py --test` passes with clean exits.

5. **Commit with Conventional Commits**
   ```bash
   git commit -m "feat(scheduler): add dynamic aging to priority scheduler"
   ```

6. **Push and Open a Pull Request**
   ```bash
   git push origin feat/your-improvement
   ```
   Open a PR against the `main` or `home` branch describing your changes.

---

## License

Distributed under the **MIT License**. See [`LICENSE`](LICENSE) for details.

---

<p align="center">
  <b>Star this repository</b> if you find it helpful for learning Operating Systems!
</p>
