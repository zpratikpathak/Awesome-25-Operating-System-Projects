"""Linux Character Device Driver & Virtual File System (VFS) Simulator."""

import argparse
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

# ponytail: mmap memory mapping and asynchronous poll/select omitted; add when zero-copy DMA and event-driven multiplexing needed.

# Linux error codes
EINVAL = 22
EAGAIN = 11
EBADF = 9
ENOSPC = 28
ENODEV = 19

# File open flags
O_RDONLY = 0x0000
O_WRONLY = 0x0001
O_RDWR = 0x0002
O_NONBLOCK = 0x0004

# IOCTL command numbers
IOCTL_CLEAR_BUFFER = 0x5401
IOCTL_GET_STATS = 0x5402
IOCTL_SET_CAPACITY = 0x5403


def MKDEV(major: int, minor: int) -> int:
    return ((major & 0xFFF) << 20) | (minor & 0xFFFFF)


def MAJOR(dev: int) -> int:
    return (dev >> 20) & 0xFFF


def MINOR(dev: int) -> int:
    return dev & 0xFFFFF


@dataclass
class FileObject:
    dev: int
    flags: int
    pos: int = 0
    private_data: Any = None
    f_op: Optional["FileOperations"] = None


@dataclass
class Inode:
    i_rdev: int
    i_cdev: Optional["CharDevice"] = None


class FileOperations:
    """Linux file_operations function pointer table equivalent."""

    def open(self, inode: Inode, filp: FileObject) -> int:
        return 0

    def release(self, inode: Inode, filp: FileObject) -> int:
        return 0

    def read(self, filp: FileObject, count: int) -> Tuple[int, bytes]:
        return 0, b""

    def write(self, filp: FileObject, data: bytes) -> int:
        return 0

    def unlocked_ioctl(self, filp: FileObject, cmd: int, arg: Any) -> Any:
        return -EINVAL


class CharDevice:
    """Internal kernel representation of a registered character device."""

    def __init__(self, dev: int, fops: FileOperations):
        self.dev = dev
        self.fops = fops


class RingBufferCharDev(FileOperations):
    """Circular ring buffer Linux character device driver implementation."""

    def __init__(self, capacity: int = 64):
        self.capacity = capacity
        self.buffer = bytearray(capacity)
        self.head = 0  # Write pointer
        self.tail = 0  # Read pointer
        self.size = 0  # Available bytes
        self.total_read = 0
        self.total_written = 0
        self.open_count = 0

    def open(self, inode: Inode, filp: FileObject) -> int:
        self.open_count += 1
        filp.private_data = self
        return 0

    def release(self, inode: Inode, filp: FileObject) -> int:
        self.open_count = max(0, self.open_count - 1)
        return 0

    def write(self, filp: FileObject, data: bytes) -> int:
        if not data:
            return 0
        space_available = self.capacity - self.size
        if space_available <= 0:
            if filp.flags & O_NONBLOCK:
                return -EAGAIN
            return 0

        bytes_to_write = min(len(data), space_available)
        for i in range(bytes_to_write):
            self.buffer[self.head] = data[i]
            self.head = (self.head + 1) % self.capacity
            self.size += 1

        self.total_written += bytes_to_write
        return bytes_to_write

    def read(self, filp: FileObject, count: int) -> Tuple[int, bytes]:
        if self.size == 0:
            if filp.flags & O_NONBLOCK:
                return -EAGAIN, b""
            return 0, b""

        bytes_to_read = min(count, self.size)
        out = bytearray(bytes_to_read)
        for i in range(bytes_to_read):
            out[i] = self.buffer[self.tail]
            self.tail = (self.tail + 1) % self.capacity
            self.size -= 1

        self.total_read += bytes_to_read
        return bytes_to_read, bytes(out)

    def unlocked_ioctl(self, filp: FileObject, cmd: int, arg: Any) -> Any:
        if cmd == IOCTL_CLEAR_BUFFER:
            self.head = 0
            self.tail = 0
            self.size = 0
            return 0
        elif cmd == IOCTL_GET_STATS:
            return {
                "capacity": self.capacity,
                "current_size": self.size,
                "total_read": self.total_read,
                "total_written": self.total_written,
                "open_count": self.open_count,
            }
        elif cmd == IOCTL_SET_CAPACITY:
            new_cap = int(arg)
            if new_cap < self.size or new_cap <= 0:
                return -EINVAL
            new_buf = bytearray(new_cap)
            for i in range(self.size):
                new_buf[i] = self.buffer[(self.tail + i) % self.capacity]
            self.buffer = new_buf
            self.head = self.size
            self.tail = 0
            self.capacity = new_cap
            return 0
        return -EINVAL


class LinuxKernelVFS:
    """Simulates Linux kernel Virtual File System layer and system call interface."""

    def __init__(self):
        # Major -> (Minor -> CharDevice)
        self.chrdev_table: Dict[int, Dict[int, CharDevice]] = {}
        # Device filesystem mapping: path -> dev_t
        self.dev_nodes: Dict[str, int] = {}
        # Process file descriptor table: fd -> FileObject
        self.fd_table: Dict[int, FileObject] = {}
        self.next_fd = 3  # 0, 1, 2 reserved for stdin, stdout, stderr

    def register_chrdev(
        self, major: int, minor: int, name: str, fops: FileOperations
    ) -> int:
        dev = MKDEV(major, minor)
        cdev = CharDevice(dev, fops)
        if major not in self.chrdev_table:
            self.chrdev_table[major] = {}
        self.chrdev_table[major][minor] = cdev
        self.dev_nodes[name] = dev
        return 0

    def sys_open(self, path: str, flags: int = O_RDWR) -> int:
        if path not in self.dev_nodes:
            return -ENODEV
        dev = self.dev_nodes[path]
        major, minor = MAJOR(dev), MINOR(dev)
        if major not in self.chrdev_table or minor not in self.chrdev_table[major]:
            return -ENODEV

        cdev = self.chrdev_table[major][minor]
        filp = FileObject(dev=dev, flags=flags, f_op=cdev.fops)
        inode = Inode(i_rdev=dev, i_cdev=cdev)

        res = cdev.fops.open(inode, filp)
        if res < 0:
            return res

        fd = self.next_fd
        self.next_fd += 1
        self.fd_table[fd] = filp
        return fd

    def sys_read(self, fd: int, count: int) -> Tuple[int, bytes]:
        if fd not in self.fd_table:
            return -EBADF, b""
        filp = self.fd_table[fd]
        if (filp.flags & 3) == O_WRONLY:
            return -EBADF, b""
        return filp.f_op.read(filp, count)

    def sys_write(self, fd: int, data: bytes) -> int:
        if fd not in self.fd_table:
            return -EBADF
        filp = self.fd_table[fd]
        if (filp.flags & 3) == O_RDONLY:
            return -EBADF
        return filp.f_op.write(filp, data)

    def sys_ioctl(self, fd: int, cmd: int, arg: Any = None) -> Any:
        if fd not in self.fd_table:
            return -EBADF
        filp = self.fd_table[fd]
        return filp.f_op.unlocked_ioctl(filp, cmd, arg)

    def sys_close(self, fd: int) -> int:
        if fd not in self.fd_table:
            return -EBADF
        filp = self.fd_table.pop(fd)
        inode = Inode(i_rdev=filp.dev)
        return filp.f_op.release(inode, filp)


def run_tests() -> None:
    vfs = LinuxKernelVFS()
    driver = RingBufferCharDev(capacity=16)
    vfs.register_chrdev(major=240, minor=0, name="/dev/ring0", fops=driver)

    # Test 1: Open device node
    fd = vfs.sys_open("/dev/ring0", O_RDWR)
    assert fd >= 3, "Invalid file descriptor"
    assert driver.open_count == 1, "Open count mismatch"

    # Test 2: Write and read basic payload
    written = vfs.sys_write(fd, b"HELLO_VFS")
    assert written == 9, "sys_write failed"
    read_len, data = vfs.sys_read(fd, 9)
    assert read_len == 9 and data == b"HELLO_VFS", "sys_read data mismatch"

    # Test 3: Buffer empty read non-blocking returns EAGAIN
    fd_nonblock = vfs.sys_open("/dev/ring0", O_RDWR | O_NONBLOCK)
    err, _ = vfs.sys_read(fd_nonblock, 5)
    assert err == -EAGAIN, "Non-blocking read on empty buffer must return -EAGAIN"

    # Test 4: Ring buffer wraparound and boundary test
    vfs.sys_write(fd, b"1234567890")  # 10 bytes
    vfs.sys_read(fd, 6)  # Consume 6 bytes
    vfs.sys_write(fd, b"ABCDEFGH")  # Write 8 more bytes (wraps around circular buffer)
    read_len, data = vfs.sys_read(fd, 12)
    assert data == b"7890ABCDEFGH", f"Circular buffer wraparound corrupted data: {data}"

    # Test 5: IOCTL commands
    stats = vfs.sys_ioctl(fd, IOCTL_GET_STATS)
    assert stats["total_written"] == 27, "IOCTL stats written mismatch"

    # Clear buffer via IOCTL
    vfs.sys_ioctl(fd, IOCTL_CLEAR_BUFFER)
    stats_cleared = vfs.sys_ioctl(fd, IOCTL_GET_STATS)
    assert stats_cleared["current_size"] == 0, "IOCTL_CLEAR_BUFFER failed"

    # Close file descriptors
    vfs.sys_close(fd)
    vfs.sys_close(fd_nonblock)
    assert driver.open_count == 0, "Driver release failed on close"

    print("[PASS] Linux Character Device Driver Simulator tests passed.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Linux Character Device Driver Simulator"
    )
    parser.add_argument("--test", action="store_true", help="Run automated test suite")
    parser.add_argument("--device", default="/dev/mycharenv", help="Device node path")
    args = parser.parse_args()

    if args.test:
        run_tests()
        return

    print("=================================================================")
    print("  Linux Character Device Driver & VFS Subsystem")
    print("=================================================================\n")

    vfs = LinuxKernelVFS()
    driver = RingBufferCharDev(capacity=32)
    vfs.register_chrdev(major=240, minor=0, name=args.device, fops=driver)
    print(f"1. Registered character device: {args.device} [Major: 240, Minor: 0]")

    fd = vfs.sys_open(args.device, O_RDWR)
    print(f"2. Opened {args.device} -> File Descriptor: {fd}")

    msg = b"Linux VFS Char Driver Payload #01"
    written = vfs.sys_write(fd, msg)
    print(f"3. sys_write({fd}, {msg}) -> Wrote {written} bytes.")

    n, buf = vfs.sys_read(fd, 15)
    print(f"4. sys_read({fd}, 15) -> Read {n} bytes: {buf}")

    stats = vfs.sys_ioctl(fd, IOCTL_GET_STATS)
    print(f"5. sys_ioctl({fd}, IOCTL_GET_STATS) -> {stats}")

    vfs.sys_close(fd)
    print(f"6. sys_close({fd}) -> Closed device.")


if __name__ == "__main__":
    main()
