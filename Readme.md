# Awesome 25+ projects using Operating System
I have curated a list of 25+ Operating System projects for beginners with source code. Feel free to play with these projects and improve your skills.

Don't forget to give a 🌟 to the repo

If you want to contribute. [Click here to know How to contribute](#Contributing).

# Projects
## Beginner
- [00 Example](00%20Example/) - Example Project for reference.
- [01 CPU Scheduling Algorithms](01%20CPU%20Scheduling%20Algorithms/) - FCFS, SJF, Round Robin, and Priority scheduling with ASCII Gantt charts.
- [02 Paging and Memory Allocation](02%20Paging%20and%20Memory%20Allocation/) - First-Fit, Best-Fit, Worst-Fit contiguous memory allocation and paging address translation.
- [03 Page Replacement Algorithms](03%20Page%20Replacement%20Algorithms/) - FIFO, LRU, LFU, and Optimal page replacement simulation with hit/miss metrics.
- [04 Producer Consumer Synchronization](04%20Producer%20Consumer%20Synchronization/) - Thread synchronization with semaphores, mutex locks, condition variables, and graceful shutdown.
- [05 Dining Philosophers](05%20Dining%20Philosophers/) - Concurrency deadlock prevention using Dijkstra's resource hierarchy.
- [06 Readers Writers Problem](06%20Readers%20Writers%20Problem/) - Reader-preference and writer-fair synchronization using turnstile locks.
- [07 Bankers Algorithm Deadlock Avoidance](07%20Bankers%20Algorithm%20Deadlock%20Avoidance/) - Safety check and resource-request deadlock avoidance algorithms.
- [08 Disk Scheduling Algorithms](08%20Disk%20Scheduling%20Algorithms/) - FCFS, SSTF, SCAN, C-SCAN, LOOK, and C-LOOK cylinder seek simulators.
- [09 Simple Command Line Shell](09%20Simple%20Command%20Line%20Shell/) - Interactive REPL shell with built-in commands, multi-stage pipes, and file I/O redirection.

## Intermediate
- [10 Custom Memory Allocator](10%20Custom%20Memory%20Allocator/) - Buddy memory allocation and explicit free-list with coalescing and fragmentation analysis.
- [11 Multithreaded Web Server](11%20Multithreaded%20Web%20Server/) - HTTP/1.1 server using socket stdlib, custom worker ThreadPool queue, and MIME types.
- [12 Virtual FAT File System](12%20Virtual%20FAT%20File%20System/) - Virtual disk cluster storage with FAT chains, directories, file CRUD, and defragmentation.
- [13 Process Monitor CLI](13%20Process%20Monitor%20CLI/) - Cross-platform process inspector for CPU, memory, thread counts, and process tree hierarchy.
- [14 Inter-Process Communication Broker](14%20Inter-Process%20Communication%20Broker/) - Priority message queues, length-prefixed streaming pipes, and synchronized shared memory.
- [15 User Level Thread Scheduler](15%20User%20Level%20Thread%20Scheduler/) - Cooperative green thread / fiber scheduler with yield, sleep, and join primitives.
- [16 Real Time Task Scheduler](16%20Real%20Time%20Task%20Scheduler/) - Rate-Monotonic (RMS) & Earliest Deadline First (EDF) schedulability bounds, RTA, and Gantt charts.
- [17 Mutex and Semaphore from Atomics](17%20Mutex%20and%20Semaphore%20from%20Atomics/) - Peterson's Algorithm, Lamport's Bakery Algorithm, CAS spinlock, and atomic counting semaphore.
- [18 CPU Cache Memory Simulator](18%20CPU%20Cache%20Memory%20Simulator/) - L1/L2 cache hierarchy with direct, set-associative, fully-associative mappings, LRU/FIFO, and write-back.


## Advance
- [19 x86 Bootloader and Minimal Kernel](19%20x86%20Bootloader%20and%20Minimal%20Kernel/) - Real-mode MBR bootloader, BIOS interrupts (INT 10h/13h), GDT, 32-bit protected mode switch, and VGA text buffer.
- [20 Virtual Machine Bytecode CPU](20%20Virtual%20Machine%20Bytecode%20CPU/) - Register-based virtual CPU (R0-R7, PC, SP, FLAGS, RAM, ALU, stack), two-pass assembler, and bytecode runner.
- [21 Copy on Write Memory Fork Simulator](21%20Copy%20on%20Write%20Memory%20Fork%20Simulator/) - Two-level page tables, fork() physical frame sharing, write-protection bit, and COW page fault handler with ref-counting.
- [22 Distributed Raft Consensus Engine](22%20Distributed%20Raft%20Consensus%20Engine/) - Raft consensus protocol with leader election, heartbeat timers, log replication, commit quorum, and network partition recovery.
- [23 Linux Character Device Driver Simulator](23%20Linux%20Character%20Device%20Driver%20Simulator/) - Linux VFS file_operations dispatch, major/minor device numbers, circular ring buffer, wait queues, and ioctl.
- [24 Log Structured File System](24%20Log%20Structured%20File%20System/) - Rosenblum & Ousterhout LFS with append-only log writes, Inode Map (imap), Checkpoint Region, segment cleaner GC, and roll-forward recovery.
- [25 Multilevel Feedback Queue Scheduler](25%20Multilevel%20Feedback%20Queue%20Scheduler/) - 3-tier MLFQ with variable time quantums, allotment demotion, starvation prevention priority boost, and I/O interactivity metrics.
- [26 Microkernel Message Passing Core](26%20Microkernel%20Message%20Passing%20Core/) - L4-style microkernel IPC core (send/receive/call/reply), capability security tokens, and user-space service daemons.


# Contributing

Thank you for considering contributing to this repo Please follow these steps to contribute:

## Fork this Repository

- Click the "Fork" button at the top right of the page.

## Clone the Repository

1. Open your terminal.
2. Clone your forked repository:

    ```sh
    git clone https://github.com/your-username/your-repo.git
    ```

3. Navigate to the cloned repository:

    ```sh
    cd your-repo
    ```

## Make Changes

1. Add your project folder, name it as "ProjectNo ProjectName" (example: 00 Example)

    Note: Every Project folder should have a **Readme.md** file. This Readme.md file should describe about the project and include section like *Project Description, Tools needed and How to run.*
2. Add your Project information in this Readme.md file, see above for example.
3. Stage your changes:

    ```sh
    git add .
    ```

4. Commit your changes with a descriptive commit message:

    ```sh
    git commit -m "Description of your changes"
    ```

## Push to Your Branch

1. Push your changes to your forked repository:

    ```sh
    git push origin your-branch-name
    ```

## Create a Pull Request

1. Navigate to your forked repository on GitHub.
2. Click the "Compare & pull request" button.
3. Provide a descriptive title and detailed description of your changes.
4. Click "Create pull request".

## Code Review

1. Your pull request will be reviewed by the maintainers.
2. You may be asked to make changes; if so, make the changes and push them to your branch.
3. Once your changes are approved, they will be merged into the main repository.

Thank you for your contribution!