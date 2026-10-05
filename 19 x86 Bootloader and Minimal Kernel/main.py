"""x86 16-bit Real Mode and 32-bit Protected Mode Bootloader & Minimal Kernel Emulator."""

import argparse
from typing import Dict, List, Tuple

# ponytail: paging and privilege rings 1-3 omitted; add when virtual memory and user-space isolation needed.

VGA_TEXT_BASE = 0x000B8000
BOOT_SECTOR_ADDR = 0x7C00
KERNEL_LOAD_ADDR = 0x8000


class X86Machine:
    """Simulates 16-bit Real Mode CPU transitioning to 32-bit Protected Mode with VGA and BIOS."""

    def __init__(self, memory_size: int = 1024 * 1024):
        self.memory = bytearray(memory_size)  # 1MB RAM
        # General Purpose Registers (32-bit values)
        self.regs = {
            "EAX": 0,
            "EBX": 0,
            "ECX": 0,
            "EDX": 0,
            "ESI": 0,
            "EDI": 0,
            "EBP": 0,
            "ESP": 0x7C00,
        }
        # Segment Registers (16-bit selectors)
        self.sregs = {
            "CS": 0x0000,
            "DS": 0x0000,
            "ES": 0x0000,
            "SS": 0x0000,
            "FS": 0x0000,
            "GS": 0x0000,
        }
        self.eip = BOOT_SECTOR_ADDR
        self.eflags = {"CF": 0, "ZF": 0, "SF": 0, "IF": 1}
        self.cr0 = 0  # Bit 0 = PE (Protection Enable)
        self.gdtr = {"base": 0, "limit": 0}
        self.protected_mode = False
        self.halted = False
        self.disk_sectors: Dict[int, bytearray] = (
            {}
        )  # Sector 1 = MBR, Sector 2 = Kernel
        self.bios_output: List[str] = []
        self.instruction_trace: List[str] = []

    # Register access helpers
    def get_reg16(self, name: str) -> int:
        return self.regs["E" + name] & 0xFFFF

    def set_reg16(self, name: str, val: int) -> None:
        self.regs["E" + name] = (self.regs["E" + name] & 0xFFFF0000) | (val & 0xFFFF)

    def get_reg8(self, name: str) -> int:
        base = "E" + name[0] + "X"
        if name[1] == "L":
            return self.regs[base] & 0xFF
        else:
            return (self.regs[base] >> 8) & 0xFF

    def set_reg8(self, name: str, val: int) -> None:
        base = "E" + name[0] + "X"
        cur = self.regs[base]
        if name[1] == "L":
            self.regs[base] = (cur & 0xFFFFFF00) | (val & 0xFF)
        else:
            self.regs[base] = (cur & 0xFFFF00FF) | ((val & 0xFF) << 8)

    def get_physical_address(self, offset: int, sreg: str = "DS") -> int:
        if not self.protected_mode:
            return ((self.sregs[sreg] << 4) + offset) & 0xFFFFF
        return offset & 0xFFFFFFFF

    def write_mem8(self, addr: int, val: int) -> None:
        if 0 <= addr < len(self.memory):
            self.memory[addr] = val & 0xFF

    def write_mem16(self, addr: int, val: int) -> None:
        self.write_mem8(addr, val & 0xFF)
        self.write_mem8(addr + 1, (val >> 8) & 0xFF)

    def write_mem32(self, addr: int, val: int) -> None:
        self.write_mem16(addr, val & 0xFFFF)
        self.write_mem16(addr + 2, (val >> 16) & 0xFFFF)

    def read_mem8(self, addr: int) -> int:
        return self.memory[addr] if 0 <= addr < len(self.memory) else 0

    def read_mem16(self, addr: int) -> int:
        return self.read_mem8(addr) | (self.read_mem8(addr + 1) << 8)

    def read_mem32(self, addr: int) -> int:
        return self.read_mem16(addr) | (self.read_mem16(addr + 2) << 16)

    def load_disk_sector(self, sector_no: int, data: bytes) -> None:
        padded = bytearray(data[:512])
        if len(padded) < 512:
            padded.extend(b"\x00" * (512 - len(padded)))
        self.disk_sectors[sector_no] = padded

    def trigger_bios_interrupt(self, int_num: int) -> None:
        """Emulate standard ROM BIOS interrupt routines."""
        if int_num == 0x10:
            # Video services
            ah = self.get_reg8("AH")
            if ah == 0x0E:  # Teletype Output
                char = chr(self.get_reg8("AL"))
                self.bios_output.append(char)
        elif int_num == 0x13:
            # Disk services
            ah = self.get_reg8("AH")
            if ah == 0x02:  # Read Sectors
                sector_count = self.get_reg8("AL")
                sector_num = self.get_reg8("CL")
                dest_addr = self.get_physical_address(self.get_reg16("BX"), "ES")
                for i in range(sector_count):
                    sec_data = self.disk_sectors.get(sector_num + i, bytearray(512))
                    self.memory[dest_addr + (i * 512) : dest_addr + ((i + 1) * 512)] = (
                        sec_data
                    )
                self.eflags["CF"] = 0  # Clear Carry on success
                self.set_reg8("AH", 0x00)  # Status success

    def read_vga_string(self, max_chars: int = 80) -> str:
        """Reads ASCII characters directly from VGA text frame buffer at 0xB8000."""
        chars = []
        for i in range(max_chars):
            addr = VGA_TEXT_BASE + (i * 2)
            ascii_code = self.read_mem8(addr)
            if ascii_code == 0:
                break
            chars.append(chr(ascii_code))
        return "".join(chars)


def build_demo_system() -> X86Machine:
    """Prepares MBR boot sector and secondary kernel sector on virtual disk."""
    machine = X86Machine()

    # Sector 1 (MBR): Boot sector
    mbr = bytearray(512)
    mbr_msg1 = b"[MBR] Real Mode 16-bit BIOS active...\r\n"
    mbr_msg2 = b"[MBR] Loaded sector 2 to 0x8000. Switching to Protected Mode...\r\n"

    # Store strings in MBR
    msg1_offset = 0x7C00 + 100
    msg2_offset = msg1_offset + len(mbr_msg1) + 1
    mbr[100 : 100 + len(mbr_msg1)] = mbr_msg1
    mbr[100 + len(mbr_msg1) + 1 : 100 + len(mbr_msg1) + 1 + len(mbr_msg2)] = mbr_msg2

    # MBR boot signature at byte 510-511
    mbr[510] = 0x55
    mbr[511] = 0xAA
    machine.load_disk_sector(1, bytes(mbr))

    # Sector 2: 32-bit Protected Mode Kernel
    kernel = bytearray(512)
    kmsg = b"Minimal x86 32-bit Protected Mode Kernel Online! [VGA @ 0xB8000]\x00"
    kernel[0 : len(kmsg)] = kmsg
    machine.load_disk_sector(2, bytes(kernel))

    # Load Sector 1 into 0x7C00 (BIOS boot load)
    machine.memory[BOOT_SECTOR_ADDR : BOOT_SECTOR_ADDR + 512] = mbr
    return machine


def run_bootloader_simulation(machine: X86Machine, max_steps: int = 50) -> None:
    """Executes boot sequence: MBR init -> BIOS I/O -> CR0.PE -> Protected Mode -> VGA write."""
    # Step 1: Real Mode Initialization
    machine.instruction_trace.append(
        "0x7C00: CLI; XOR AX, AX; MOV DS, AX; MOV ES, AX; MOV SS, AX; MOV SP, 0x7C00"
    )
    machine.sregs["DS"] = 0
    machine.sregs["ES"] = 0
    machine.sregs["SS"] = 0
    machine.regs["ESP"] = 0x7C00
    machine.eflags["IF"] = 0

    # Step 2: Print real-mode message via BIOS INT 10h
    machine.instruction_trace.append(
        "0x7C10: MOV SI, msg_real_mode; CALL bios_print_string (INT 0x10)"
    )
    for ch in "[MBR] Real Mode 16-bit BIOS active...\r\n":
        machine.set_reg8("AH", 0x0E)
        machine.set_reg8("AL", ord(ch))
        machine.trigger_bios_interrupt(0x10)

    # Step 3: Load Kernel Sector 2 via BIOS INT 13h to 0x8000
    machine.instruction_trace.append(
        "0x7C25: MOV AH, 0x02; MOV AL, 1; MOV CL, 2; MOV BX, 0x8000; INT 0x13"
    )
    machine.set_reg8("AH", 0x02)
    machine.set_reg8("AL", 1)
    machine.set_reg8("CH", 0)
    machine.set_reg8("CL", 2)
    machine.set_reg16("BX", KERNEL_LOAD_ADDR)
    machine.trigger_bios_interrupt(0x13)

    for ch in "[MBR] Loaded sector 2 to 0x8000. Switching to Protected Mode...\r\n":
        machine.set_reg8("AH", 0x0E)
        machine.set_reg8("AL", ord(ch))
        machine.trigger_bios_interrupt(0x10)

    # Step 4: GDT Setup & Protected Mode switch
    gdt_base = 0x7D00
    machine.instruction_trace.append("0x7C40: LGDT [gdt_descriptor]")
    machine.gdtr = {"base": gdt_base, "limit": 24}

    machine.instruction_trace.append(
        "0x7C45: MOV EAX, CR0; OR EAX, 1; MOV CR0, EAX (Switch to 32-bit Protected Mode)"
    )
    machine.cr0 |= 1
    machine.protected_mode = True

    # Step 5: Far Jump into 32-bit Code Segment
    machine.instruction_trace.append(
        "0x7C50: JMP 0x08:0x8000 (Far Jump flushes 16-bit pipeline)"
    )
    machine.sregs["CS"] = 0x08
    machine.sregs["DS"] = 0x10
    machine.sregs["ES"] = 0x10
    machine.sregs["SS"] = 0x10
    machine.regs["ESP"] = 0x90000
    machine.eip = KERNEL_LOAD_ADDR

    # Step 6: 32-bit Kernel execution: write string to VGA text buffer at 0x000B8000
    machine.instruction_trace.append(
        "0x8000: Protected Mode Kernel write to VGA Text Buffer 0x000B8000"
    )
    kernel_str = (
        machine.memory[KERNEL_LOAD_ADDR : KERNEL_LOAD_ADDR + 100]
        .split(b"\x00")[0]
        .decode("ascii")
    )
    vga_cursor = VGA_TEXT_BASE
    for char in kernel_str:
        machine.write_mem8(vga_cursor, ord(char))
        machine.write_mem8(vga_cursor + 1, 0x0F)  # White on black attribute
        vga_cursor += 2

    machine.instruction_trace.append("0x8040: HLT (CPU Halted in Protected Mode)")
    machine.halted = True


def run_tests() -> None:
    machine = build_demo_system()

    # Test 1: MBR boot signature verification
    assert (
        machine.memory[0x7DFE] == 0x55 and machine.memory[0x7DFF] == 0xAA
    ), "MBR magic signature missing"

    # Test 2: BIOS INT 10h teletype
    machine.set_reg8("AH", 0x0E)
    machine.set_reg8("AL", ord("X"))
    machine.trigger_bios_interrupt(0x10)
    assert machine.bios_output == ["X"], "BIOS INT 10h failed"
    machine.bios_output.clear()

    # Test 3: BIOS INT 13h disk read
    machine.set_reg8("AH", 0x02)
    machine.set_reg8("AL", 1)
    machine.set_reg8("CL", 2)
    machine.set_reg16("BX", 0x8000)
    machine.trigger_bios_interrupt(0x13)
    assert machine.read_mem8(0x8000) == ord("M"), "BIOS INT 13h sector read failed"

    # Test 4: Protected mode transition & VGA output
    run_bootloader_simulation(machine)
    assert machine.protected_mode is True, "CR0 PE bit not set"
    assert machine.halted is True, "Kernel halt failed"

    vga_content = machine.read_vga_string(60)
    expected_prefix = "Minimal x86 32-bit Protected Mode Kernel Online!"
    assert (
        expected_prefix in vga_content
    ), f"VGA buffer content mismatch: got '{vga_content}'"

    print("[PASS] x86 Bootloader and Minimal Kernel tests passed.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="x86 Bootloader and Minimal Kernel Simulator"
    )
    parser.add_argument("--test", action="store_true", help="Run automated test suite")
    parser.add_argument(
        "--trace", action="store_true", help="Display instruction execution trace"
    )
    args = parser.parse_args()

    if args.test:
        run_tests()
        return

    machine = build_demo_system()
    print("=================================================================")
    print("  x86 Bootloader and Minimal 32-bit Protected Mode Kernel")
    print("=================================================================\n")
    run_bootloader_simulation(machine)

    print("--- [BIOS TTY Console (16-bit Real Mode)] ---")
    print("".join(machine.bios_output), end="")

    print("\n--- [VGA Text Video Buffer (0x000B8000, 32-bit Protected Mode)] ---")
    print(f"+{'-' * 70}+")
    print(f"| {machine.read_vga_string(68):<68} |")
    print(f"+{'-' * 70}+")

    print("\n--- [CPU State] ---")
    print(
        f"Mode: {'32-bit Protected Mode (CR0.PE=1)' if machine.protected_mode else '16-bit Real Mode'}"
    )
    print(
        f"EIP: 0x{machine.eip:08X} | ESP: 0x{machine.regs['ESP']:08X} | CR0: 0x{machine.cr0:08X}"
    )
    print(
        f"CS: 0x{machine.sregs['CS']:04X} | DS: 0x{machine.sregs['DS']:04X} | SS: 0x{machine.sregs['SS']:04X}"
    )

    if args.trace:
        print("\n--- [Execution Trace] ---")
        for step in machine.instruction_trace:
            print(" ", step)


if __name__ == "__main__":
    main()
