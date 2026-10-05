"""Microkernel Message Passing (IPC) Core with Capability Tokens and Service Daemons."""

import argparse
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple

# ponytail: zero-copy page remapping and hardware privilege ring trap gates omitted; add when gigabyte throughput and hardware virtualization needed.


class ThreadState(Enum):
    READY = "Ready"
    BLOCKED_SEND = "Blocked_Send"
    BLOCKED_RECV = "Blocked_Recv"
    BLOCKED_REPLY = "Blocked_Reply"


@dataclass
class Capability:
    token_id: str
    target_tid: int
    rights: Set[str] = field(default_factory=lambda: {"send", "call"})


@dataclass
class Message:
    sender_tid: int
    dest_tid: int
    msg_type: str
    payload: Any
    reply_expected: bool = False


class Microkernel:
    """Minimal Microkernel core: IPC rendezvous, capability validation, and thread scheduling."""

    def __init__(self):
        self.threads: Dict[int, ThreadState] = {}
        # Thread ID -> list of Capabilities held
        self.capabilities: Dict[int, Dict[str, Capability]] = {}
        # Thread ID -> incoming message queue
        self.mailboxes: Dict[int, List[Message]] = {}
        # Thread ID -> pending reply buffer
        self.reply_buffers: Dict[int, Any] = {}
        self.current_tid = 0
        self.context_switches = 0

    def register_thread(self, tid: int) -> None:
        self.threads[tid] = ThreadState.READY
        self.capabilities[tid] = {}
        self.mailboxes[tid] = []

    def grant_capability(self, owner_tid: int, cap: Capability) -> None:
        self.capabilities[owner_tid][cap.token_id] = cap

    def switch_context(self, next_tid: int) -> None:
        if self.current_tid != next_tid:
            self.context_switches += 1
            self.current_tid = next_tid

    def ipc_send(
        self, sender_tid: int, token_id: str, dest_tid: int, msg_type: str, payload: Any
    ) -> bool:
        """Asynchronous message dispatch guarded by capability token."""
        # Validate capability
        caps = self.capabilities.get(sender_tid, {})
        cap = caps.get(token_id)
        if not cap or cap.target_tid != dest_tid or "send" not in cap.rights:
            raise PermissionError(
                f"Security Fault: Thread {sender_tid} lacks 'send' capability for target {dest_tid}"
            )

        msg = Message(
            sender_tid=sender_tid,
            dest_tid=dest_tid,
            msg_type=msg_type,
            payload=payload,
            reply_expected=False,
        )
        self.mailboxes[dest_tid].append(msg)
        if self.threads.get(dest_tid) == ThreadState.BLOCKED_RECV:
            self.threads[dest_tid] = ThreadState.READY
        return True

    def ipc_call(
        self, sender_tid: int, token_id: str, dest_tid: int, msg_type: str, payload: Any
    ) -> Any:
        """Synchronous atomic Call: send request and block until receiver replies."""
        caps = self.capabilities.get(sender_tid, {})
        cap = caps.get(token_id)
        if not cap or cap.target_tid != dest_tid or "call" not in cap.rights:
            raise PermissionError(
                f"Security Fault: Thread {sender_tid} lacks 'call' capability for target {dest_tid}"
            )

        msg = Message(
            sender_tid=sender_tid,
            dest_tid=dest_tid,
            msg_type=msg_type,
            payload=payload,
            reply_expected=True,
        )
        self.mailboxes[dest_tid].append(msg)
        self.threads[sender_tid] = ThreadState.BLOCKED_REPLY

        # Context switch to server daemon
        self.switch_context(dest_tid)
        return msg

    def ipc_reply(self, server_tid: int, client_tid: int, reply_data: Any) -> None:
        """Server replies to blocked client, waking it up."""
        self.reply_buffers[client_tid] = reply_data
        self.threads[client_tid] = ThreadState.READY
        self.switch_context(client_tid)

    def ipc_receive(self, tid: int) -> Optional[Message]:
        if self.mailboxes[tid]:
            return self.mailboxes[tid].pop(0)
        self.threads[tid] = ThreadState.BLOCKED_RECV
        return None


# =============================================================================
# User-Space Service Daemons (Running outside kernel mode)
# =============================================================================
class FileSystemServer:
    """User-space VFS service daemon (TID 10)."""

    def __init__(self, tid: int = 10):
        self.tid = tid
        self.files: Dict[str, bytes] = {}

    def handle_request(self, kernel: Microkernel, msg: Message) -> None:
        op = msg.msg_type
        reply = None
        if op == "FS_WRITE":
            filename, data = msg.payload
            self.files[filename] = data
            reply = {"status": "OK", "bytes_written": len(data)}
        elif op == "FS_READ":
            filename = msg.payload
            data = self.files.get(filename)
            reply = (
                {"status": "OK", "data": data}
                if data is not None
                else {"status": "ERR_NOT_FOUND"}
            )

        if msg.reply_expected:
            kernel.ipc_reply(self.tid, msg.sender_tid, reply)


class MemoryServer:
    """User-space Physical Memory & Paging service daemon (TID 20)."""

    def __init__(self, tid: int = 20):
        self.tid = tid
        self.allocated_pages: Dict[int, List[int]] = {}  # tid -> list of page frames

    def handle_request(self, kernel: Microkernel, msg: Message) -> None:
        op = msg.msg_type
        reply = None
        if op == "MEM_ALLOC":
            num_pages = msg.payload
            frames = list(
                range(
                    len(self.allocated_pages) * 10,
                    len(self.allocated_pages) * 10 + num_pages,
                )
            )
            self.allocated_pages[msg.sender_tid] = frames
            reply = {"status": "OK", "frames": frames}

        if msg.reply_expected:
            kernel.ipc_reply(self.tid, msg.sender_tid, reply)


def run_tests() -> None:
    kernel = Microkernel()
    fs_server = FileSystemServer(tid=10)
    mem_server = MemoryServer(tid=20)
    client_tid = 100

    kernel.register_thread(fs_server.tid)
    kernel.register_thread(mem_server.tid)
    kernel.register_thread(client_tid)

    # Test 1: Capability check rejection
    unauthorized_token = "invalid_cap"
    try:
        kernel.ipc_call(
            client_tid,
            unauthorized_token,
            fs_server.tid,
            "FS_WRITE",
            ("test.txt", b"data"),
        )
        assert False, "Should have failed without capability token"
    except PermissionError:
        pass  # Expected

    # Grant Capabilities to client
    fs_cap = Capability(
        token_id="cap_fs", target_tid=fs_server.tid, rights={"send", "call"}
    )
    mem_cap = Capability(
        token_id="cap_mem", target_tid=mem_server.tid, rights={"send", "call"}
    )
    kernel.grant_capability(client_tid, fs_cap)
    kernel.grant_capability(client_tid, mem_cap)

    # Test 2: Synchronous IPC Call to FileSystemServer
    req1 = kernel.ipc_call(
        client_tid,
        "cap_fs",
        fs_server.tid,
        "FS_WRITE",
        ("notes.txt", b"Microkernel rocks!"),
    )
    assert (
        kernel.threads[client_tid] == ThreadState.BLOCKED_REPLY
    ), "Client must block on ipc_call"

    # Server processes message
    msg = kernel.ipc_receive(fs_server.tid)
    assert msg is not None and msg.msg_type == "FS_WRITE"
    fs_server.handle_request(kernel, msg)

    # Verify Client unblocked and reply received
    assert (
        kernel.threads[client_tid] == ThreadState.READY
    ), "Client must wake up after ipc_reply"
    reply = kernel.reply_buffers[client_tid]
    assert reply["status"] == "OK" and reply["bytes_written"] == 18

    # Test 3: Read back file via IPC
    kernel.ipc_call(client_tid, "cap_fs", fs_server.tid, "FS_READ", "notes.txt")
    msg2 = kernel.ipc_receive(fs_server.tid)
    fs_server.handle_request(kernel, msg2)
    assert kernel.reply_buffers[client_tid]["data"] == b"Microkernel rocks!"

    # Test 4: MemoryServer allocation
    kernel.ipc_call(client_tid, "cap_mem", mem_server.tid, "MEM_ALLOC", 4)
    msg3 = kernel.ipc_receive(mem_server.tid)
    mem_server.handle_request(kernel, msg3)
    assert len(kernel.reply_buffers[client_tid]["frames"]) == 4

    # Test 5: Verify context switch counter
    assert kernel.context_switches >= 3, "Context switch count should be at least 3"

    print("[PASS] Microkernel Message Passing Core tests passed.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Microkernel Message Passing Core Simulator"
    )
    parser.add_argument("--test", action="store_true", help="Run automated test suite")
    args = parser.parse_args()

    if args.test:
        run_tests()
        return

    print("=================================================================")
    print("  Microkernel Message Passing (IPC) Core & User Daemons")
    print("=================================================================\n")

    kernel = Microkernel()
    fs_server = FileSystemServer(tid=10)
    mem_server = MemoryServer(tid=20)
    client_tid = 100

    kernel.register_thread(fs_server.tid)
    kernel.register_thread(mem_server.tid)
    kernel.register_thread(client_tid)

    # Setup capabilities
    kernel.grant_capability(
        client_tid, Capability("fs_token", fs_server.tid, {"send", "call"})
    )
    kernel.grant_capability(
        client_tid, Capability("mem_token", mem_server.tid, {"send", "call"})
    )

    print(
        f"1. Registered Threads: FS Server (TID {fs_server.tid}), Mem Server (TID {mem_server.tid}), Client (TID {client_tid})"
    )
    print("2. Granted IPC capability tokens to Client.")

    print(
        "\n3. Client issuing synchronous ipc_call() to FileSystemServer [FS_WRITE]..."
    )
    kernel.ipc_call(
        client_tid,
        "fs_token",
        fs_server.tid,
        "FS_WRITE",
        ("report.pdf", b"%PDF-1.4 Microkernel Data"),
    )
    req = kernel.ipc_receive(fs_server.tid)
    fs_server.handle_request(kernel, req)
    print(f"   Server replied: {kernel.reply_buffers[client_tid]}")

    print("\n4. Client issuing synchronous ipc_call() to MemoryServer [MEM_ALLOC]...")
    kernel.ipc_call(client_tid, "mem_token", mem_server.tid, "MEM_ALLOC", 2)
    req2 = kernel.ipc_receive(mem_server.tid)
    mem_server.handle_request(kernel, req2)
    print(f"   Server replied: {kernel.reply_buffers[client_tid]}")

    print(f"\nTotal Microkernel Context Switches: {kernel.context_switches}")


if __name__ == "__main__":
    main()
