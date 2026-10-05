# 26 Microkernel Message Passing Core

## Description

Simulates a high-performance capability-based microkernel core inspired by the L4 and Mach operating system designs. Delegates traditional kernel responsibilities (such as file systems and virtual memory management) into isolated user-space service daemons. The kernel provides thread lifecycle tracking, synchronous and asynchronous Inter-Process Communication (IPC) primitives (`ipc_send`, `ipc_receive`, `ipc_call`, `ipc_reply`), capability token authorization checks, and CPU context switching accounting.

## Features

- Microkernel IPC primitives:
  - `ipc_call`: Atomic synchronous request-and-reply rendezvous
  - `ipc_reply`: Unblocks client threads waiting on server responses
  - `ipc_send` & `ipc_receive`: Asynchronous buffered message dispatch
- Capability-based security model: restricts IPC destinations and permitted system actions (`send`, `call`, `grant`)
- Isolated user-space system daemons:
  - `FileSystemServer`: handles file CRUD operations over IPC
  - `MemoryServer`: manages physical memory frame allocation
- Thread execution state tracking: `READY`, `BLOCKED_SEND`, `BLOCKED_RECV`, `BLOCKED_REPLY`
- Kernel CPU context switch metrics and message flow tracing
- Embedded self-testing suite (`--test`)

## Tools Needed

- Python 3.8+ (no third-party dependencies required)

## How to Run

Run default microkernel IPC simulation:
```bash
python main.py
```

Run test suite:
```bash
python main.py --test
```

## Usage / Examples

```text
$ python main.py
=================================================================
  Microkernel Message Passing (IPC) Core & User Daemons
=================================================================

1. Registered Threads: FS Server (TID 10), Mem Server (TID 20), Client (TID 100)
2. Granted IPC capability tokens to Client.

3. Client issuing synchronous ipc_call() to FileSystemServer [FS_WRITE]...
   Server replied: {'status': 'OK', 'bytes_written': 25}

4. Client issuing synchronous ipc_call() to MemoryServer [MEM_ALLOC]...
   Server replied: {'status': 'OK', 'frames': [0, 1]}

Total Microkernel Context Switches: 3
```
