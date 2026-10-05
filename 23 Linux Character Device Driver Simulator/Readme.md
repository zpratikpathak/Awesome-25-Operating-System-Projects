# 23 Linux Character Device Driver Simulator

## Description

Simulates the Linux kernel Virtual File System (VFS) architecture and character device driver subsystem. Models device numbers (`dev_t`) with major/minor encoding, `struct file_operations` dispatch tables (`open`, `release`, `read`, `write`, `unlocked_ioctl`), kernel circular ring buffer buffering, non-blocking I/O semantics (`O_NONBLOCK`, `EAGAIN`), hardware control calls (`ioctl`), and process file descriptor tables.

## Features

- Linux character device registration: `register_chrdev`, `dev_t` major/minor number encoding
- `struct file_operations` function table mapping kernel actions to driver methods
- Circular ring buffer data structure handling stream I/O and boundary wraparounds
- System call layer emulation: `sys_open`, `sys_read`, `sys_write`, `sys_ioctl`, `sys_close`
- Non-blocking I/O mode returning POSIX `-EAGAIN` when resources are unavailable
- `ioctl` interface support: query internal buffer statistics (`IOCTL_GET_STATS`), purge buffers (`IOCTL_CLEAR_BUFFER`), and resize buffer capacity (`IOCTL_SET_CAPACITY`)
- Process file descriptor lifecycle tracking and reference counting
- Embedded self-testing suite (`--test`)

## Tools Needed

- Python 3.8+ (no third-party dependencies required)

## How to Run

Run default character device simulation:
```bash
python main.py
```

Run simulation on custom device node:
```bash
python main.py --device /dev/mycharenv
```

Run test suite:
```bash
python main.py --test
```

## Usage / Examples

```text
$ python main.py
=================================================================
  Linux Character Device Driver & VFS Subsystem
=================================================================

1. Registered character device: /dev/mycharenv [Major: 240, Minor: 0]
2. Opened /dev/mycharenv -> File Descriptor: 3
3. sys_write(3, b'Linux VFS Char Driver Payload #01') -> Wrote 32 bytes.
4. sys_read(3, 15) -> Read 15 bytes: b'Linux VFS Char '
5. sys_ioctl(3, IOCTL_GET_STATS) -> {'capacity': 32, 'current_size': 17, 'total_read': 15, 'total_written': 32, 'open_count': 1}
6. sys_close(3) -> Closed device.
```
