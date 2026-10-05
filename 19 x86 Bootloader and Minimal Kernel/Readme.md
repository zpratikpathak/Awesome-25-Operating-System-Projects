# 19 x86 Bootloader and Minimal Kernel

## Description

Simulates an x86 bootloader and minimal 32-bit operating system kernel from bare metal. Features genuine NASM assembly source code (`boot.asm`) for a 512-byte Master Boot Record (MBR) and an x86 Real-Mode / Protected-Mode machine emulator (`main.py`). The bootloader initializes segments, invokes ROM BIOS interrupts for teletype console output (INT 10h) and disk sector loading (INT 13h), configures the Global Descriptor Table (GDT), enables the A20 line, flips the Protection Enable (PE) bit in CR0, performs a far jump into 32-bit Protected Mode, and passes control to a kernel that writes directly to the memory-mapped VGA text video buffer at `0x000B8000`.

## Features

- Real-Mode 16-bit segmented memory addressing ($(\text{CS} \times 16) + \text{IP}$)
- Standard ROM BIOS interrupt services:
  - `INT 0x10, AH=0x0E`: Teletype character output
  - `INT 0x13, AH=0x02`: Disk sector read into memory (`ES:BX`)
- Global Descriptor Table (GDT) flat-memory model configuration (Code & Data descriptors)
- Hardware control register emulation (`CR0.PE` protected mode toggle)
- Memory-mapped VGA Text Mode buffer (`0x000B8000`) color character rendering
- Companion NASM assembly file `boot.asm` with 510-byte padding and `0xAA55` boot signature
- Embedded self-testing suite (`--test`)

## Tools Needed

- Python 3.8+ (no third-party dependencies required)
- Optional: NASM and QEMU (`qemu-system-i386`) for assembling and testing `boot.asm` on physical/virtual hardware

## How to Run

Run bootloader simulation:
```bash
python main.py
```

Run simulation with full CPU instruction trace:
```bash
python main.py --trace
```

Run test suite:
```bash
python main.py --test
```

Optional: Assemble `boot.asm` with NASM and test with QEMU:
```bash
nasm -f bin boot.asm -o boot.bin
qemu-system-i386 -drive format=raw,file=boot.bin
```

## Usage / Examples

```text
$ python main.py
=================================================================
  x86 Bootloader and Minimal 32-bit Protected Mode Kernel
=================================================================

--- [BIOS TTY Console (16-bit Real Mode)] ---
[MBR] Real Mode 16-bit BIOS active...
[MBR] Loaded sector 2 to 0x8000. Switching to Protected Mode...

--- [VGA Text Video Buffer (0x000B8000, 32-bit Protected Mode)] ---
+----------------------------------------------------------------------+
| Minimal x86 32-bit Protected Mode Kernel Online! [VGA @ 0xB8000]     |
+----------------------------------------------------------------------+

--- [CPU State] ---
Mode: 32-bit Protected Mode (CR0.PE=1)
EIP: 0x00008000 | ESP: 0x00090000 | CR0: 0x00000001
CS: 0x0008 | DS: 0x0010 | SS: 0x0010
```
