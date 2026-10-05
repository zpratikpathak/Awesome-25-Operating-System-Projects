"""Inter-Process Communication Broker: Message Queues, Framed Streaming Pipes, and Shared Memory."""

import argparse
import heapq
import struct
import threading
import time
from typing import Any, Callable, Dict, List, Optional

# ponytail: mmap POSIX shm_open and kernel futex primitives omitted; add when crossing native OS process boundary.


class PriorityMessageQueue:
    def __init__(self) -> None:
        self._heap: List[tuple] = []
        self._seq = 0
        self._lock = threading.Lock()
        self._not_empty = threading.Condition(self._lock)

    def send(self, payload: Any, priority: int = 10) -> None:
        with self._not_empty:
            heapq.heappush(self._heap, (priority, self._seq, payload))
            self._seq += 1
            self._not_empty.notify()

    def recv(self, timeout: Optional[float] = None) -> Optional[Any]:
        with self._not_empty:
            if not self._heap:
                if not self._not_empty.wait(timeout=timeout):
                    return None
            if self._heap:
                _, _, item = heapq.heappop(self._heap)
                return item
            return None

    def size(self) -> int:
        with self._lock:
            return len(self._heap)


class PipeChannel:
    """Emulated OS duplex pipe stream with 4-byte length-prefixed framing."""

    def __init__(self, capacity: int = 1024) -> None:
        self.capacity = capacity
        self.buffer = bytearray()
        self.lock = threading.Lock()
        self.cond = threading.Condition(self.lock)
        self.closed = False

    def write_frame(self, data: bytes) -> None:
        frame = struct.pack(">I", len(data)) + data
        with self.cond:
            while len(self.buffer) + len(frame) > self.capacity and not self.closed:
                self.cond.wait()
            if self.closed:
                raise BrokenPipeError("Pipe channel closed")
            self.buffer.extend(frame)
            self.cond.notify_all()

    def read_frame(self, timeout: Optional[float] = 2.0) -> Optional[bytes]:
        with self.cond:
            start_t = time.time()
            while len(self.buffer) < 4 and not self.closed:
                rem = timeout - (time.time() - start_t) if timeout else None
                if rem is not None and rem <= 0:
                    return None
                if not self.cond.wait(timeout=rem):
                    return None
            if len(self.buffer) < 4:
                return None

            length = struct.unpack(">I", self.buffer[:4])[0]
            total_needed = 4 + length
            while len(self.buffer) < total_needed and not self.closed:
                rem = timeout - (time.time() - start_t) if timeout else None
                if rem is not None and rem <= 0:
                    return None
                if not self.cond.wait(timeout=rem):
                    return None
            if len(self.buffer) < total_needed:
                return None

            payload = bytes(self.buffer[4:total_needed])
            del self.buffer[:total_needed]
            self.cond.notify_all()
            return payload

    def close(self) -> None:
        with self.cond:
            self.closed = True
            self.cond.notify_all()


class SharedMemoryRingBuffer:
    """Simulated shared memory circular buffer with mutex and condition variable sync."""

    def __init__(self, capacity: int = 256) -> None:
        self.capacity = capacity
        self.buf = bytearray(capacity)
        self.head = 0  # read ptr
        self.tail = 0  # write ptr
        self.count = 0  # bytes in buf
        self.lock = threading.Lock()
        self.cv = threading.Condition(self.lock)

    def write(self, data: bytes, timeout: Optional[float] = 2.0) -> int:
        written = 0
        end_time = time.time() + (timeout or 0)
        with self.cv:
            for b in data:
                while self.count == self.capacity:
                    rem = end_time - time.time() if timeout else None
                    if rem is not None and rem <= 0:
                        return written
                    if not self.cv.wait(timeout=rem):
                        return written
                self.buf[self.tail] = b
                self.tail = (self.tail + 1) % self.capacity
                self.count += 1
                written += 1
                self.cv.notify_all()
        return written

    def read(self, max_bytes: int, timeout: Optional[float] = 2.0) -> bytes:
        out = bytearray()
        end_time = time.time() + (timeout or 0)
        with self.cv:
            while self.count == 0:
                rem = end_time - time.time() if timeout else None
                if rem is not None and rem <= 0:
                    return bytes(out)
                if not self.cv.wait(timeout=rem):
                    return bytes(out)
            to_read = min(max_bytes, self.count)
            for _ in range(to_read):
                out.append(self.buf[self.head])
                self.head = (self.head + 1) % self.capacity
                self.count -= 1
            self.cv.notify_all()
        return bytes(out)


class IpcBroker:
    """Central IPC router supporting Topic Queues and Pub/Sub."""

    def __init__(self) -> None:
        self.queues: Dict[str, PriorityMessageQueue] = {}
        self.subscribers: Dict[str, List[Callable[[str, Any], None]]] = {}
        self.lock = threading.Lock()

    def get_queue(self, name: str) -> PriorityMessageQueue:
        with self.lock:
            if name not in self.queues:
                self.queues[name] = PriorityMessageQueue()
            return self.queues[name]

    def subscribe(self, topic: str, callback: Callable[[str, Any], None]) -> None:
        with self.lock:
            self.subscribers.setdefault(topic, []).append(callback)

    def publish(self, topic: str, message: Any) -> int:
        with self.lock:
            targets = list(self.subscribers.get(topic, []))
            wildcards = list(self.subscribers.get("*", []))
        total_delivered = 0
        for cb in targets + wildcards:
            cb(topic, message)
            total_delivered += 1
        return total_delivered


def run_tests() -> None:
    # 1. Test Priority Message Queue
    pmq = PriorityMessageQueue()
    pmq.send("low-priority", priority=20)
    pmq.send("high-priority", priority=1)
    pmq.send("mid-priority", priority=10)

    assert pmq.recv() == "high-priority"
    assert pmq.recv() == "mid-priority"
    assert pmq.recv() == "low-priority"
    assert pmq.size() == 0

    # 2. Test Pipe Streaming Channel with length-prefix framing
    pipe = PipeChannel(capacity=256)
    pipe.write_frame(b"FRAME-1")
    pipe.write_frame(b"FRAME-2-LONGER-MESSAGE")
    f1 = pipe.read_frame()
    f2 = pipe.read_frame()
    assert f1 == b"FRAME-1"
    assert f2 == b"FRAME-2-LONGER-MESSAGE"

    # 3. Test Shared Memory Ring Buffer
    shm = SharedMemoryRingBuffer(capacity=16)
    res = []

    def producer() -> None:
        for i in range(5):
            shm.write(f"MSG{i}:".encode("ascii"))

    def consumer() -> None:
        collected = bytearray()
        while len(collected) < 25:
            chunk = shm.read(5, timeout=1.0)
            if not chunk:
                break
            collected.extend(chunk)
        res.append(bytes(collected))

    t_prod = threading.Thread(target=producer)
    t_cons = threading.Thread(target=consumer)
    t_cons.start()
    t_prod.start()
    t_prod.join()
    t_cons.join()
    assert res[0] == b"MSG0:MSG1:MSG2:MSG3:MSG4:", f"SHM mismatch: {res[0]}"

    # 4. Test Pub/Sub Broker
    broker = IpcBroker()
    received = []
    broker.subscribe("telemetry.cpu", lambda topic, msg: received.append((topic, msg)))
    broker.subscribe("*", lambda topic, msg: received.append(("all", msg)))

    delivered = broker.publish("telemetry.cpu", {"usage": 45.2})
    assert delivered == 2
    assert len(received) == 2
    assert received[0][1]["usage"] == 45.2

    print("[PASS] Inter-Process Communication Broker tests passed.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Inter-Process Communication Broker")
    parser.add_argument(
        "--demo", choices=["queue", "pipe", "shm", "pubsub"], default="pubsub"
    )
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()

    if args.test:
        run_tests()
        return

    print(f"=== IPC Broker Demo: {args.demo.upper()} ===")
    if args.demo == "pubsub":
        broker = IpcBroker()
        broker.subscribe(
            "sensors/temperature", lambda t, m: print(f"[Sub 1] {t} -> {m}°C")
        )
        broker.subscribe(
            "sensors/temperature", lambda t, m: print(f"[Sub 2] Alert check: {m}°C")
        )
        broker.subscribe("*", lambda t, m: print(f"[Audit Log] event on {t}"))

        broker.publish("sensors/temperature", 24.5)
        broker.publish("system/status", "OK")
    elif args.demo == "queue":
        q = PriorityMessageQueue()
        q.send("Task Normal", priority=10)
        q.send("CRITICAL INTERRUPT", priority=1)
        q.send("Background Cleanup", priority=50)
        print("Popping in priority order:")
        while q.size() > 0:
            print(" -", q.recv())
    elif args.demo == "pipe":
        p = PipeChannel()
        p.write_frame(b"Packet A: HEADER")
        p.write_frame(b"Packet B: PAYLOAD DATA")
        print("Frame 1:", p.read_frame())
        print("Frame 2:", p.read_frame())
    else:  # shm
        shm = SharedMemoryRingBuffer(capacity=32)
        shm.write(b"Kernel-Shared-Buffer")
        print("Read from SHM:", shm.read(20).decode("ascii"))


if __name__ == "__main__":
    main()
