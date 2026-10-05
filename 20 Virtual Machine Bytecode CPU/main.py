"""Virtual Machine Bytecode CPU: 8 Registers, Stack, RAM, Assembler, and Bytecode Interpreter."""

import argparse
import struct
from typing import Dict, List, Tuple

# ponytail: floating-point unit and pipelining omitted; add when scientific computing and superscalar execution needed.

OPCODES = {
    "NOP": 0x00,
    "HLT": 0x01,
    "MOVI": 0x02,  # MOVI Rd, imm32
    "MOV": 0x03,  # MOV Rd, Rs
    "ADD": 0x04,  # ADD Rd, Rs
    "SUB": 0x05,  # SUB Rd, Rs
    "MUL": 0x06,  # MUL Rd, Rs
    "DIV": 0x07,  # DIV Rd, Rs
    "MOD": 0x08,  # MOD Rd, Rs
    "AND": 0x09,  # AND Rd, Rs
    "OR": 0x0A,  # OR Rd, Rs
    "XOR": 0x0B,  # XOR Rd, Rs
    "NOT": 0x0C,  # NOT Rd
    "SHL": 0x0D,  # SHL Rd, imm8
    "SHR": 0x0E,  # SHR Rd, imm8
    "CMP": 0x0F,  # CMP R1, R2
    "JMP": 0x10,  # JMP addr32
    "JZ": 0x11,  # JZ addr32
    "JNZ": 0x12,  # JNZ addr32
    "JG": 0x13,  # JG addr32
    "JL": 0x14,  # JL addr32
    "PUSH": 0x15,  # PUSH Rs
    "POP": 0x16,  # POP Rd
    "CALL": 0x17,  # CALL addr32
    "RET": 0x18,  # RET
    "LOAD": 0x19,  # LOAD Rd, [Rs]
    "STORE": 0x1A,  # STORE [Rd], Rs
    "PRINT_INT": 0x1B,  # PRINT_INT Rs
    "PRINT_CHAR": 0x1C,  # PRINT_CHAR Rs
}

OPCODE_NAMES = {v: k for k, v in OPCODES.items()}


class Assembler:
    """Two-pass assembler for custom register VM bytecode."""

    def __init__(self):
        self.labels: Dict[str, int] = {}

    def parse_reg(self, token: str) -> int:
        token = token.strip().upper()
        if not (token.startswith("R") and token[1:].isdigit()):
            raise ValueError(f"Invalid register name: {token}")
        reg_num = int(token[1:])
        if not (0 <= reg_num <= 7):
            raise ValueError(f"Register index out of range (R0-R7): {token}")
        return reg_num

    def parse_imm(self, token: str) -> int:
        token = token.strip()
        if token.startswith("0x") or token.startswith("0X"):
            return int(token, 16)
        return int(token)

    def assemble(self, source: str) -> bytes:
        lines = [line.split(";")[0].strip() for line in source.splitlines()]
        lines = [line for line in lines if line]

        # Pass 1: Label discovery and address calculation
        self.labels.clear()
        address = 0
        instructions = []

        for line in lines:
            if line.endswith(":"):
                label_name = line[:-1].strip()
                self.labels[label_name] = address
                continue
            if ":" in line:
                label_part, inst_part = line.split(":", 1)
                self.labels[label_part.strip()] = address
                line = inst_part.strip()
                if not line:
                    continue

            parts = [p.strip() for p in line.replace(",", " ").split() if p.strip()]
            op = parts[0].upper()
            instructions.append((address, op, parts[1:]))

            # Calculate size
            if op in ("NOP", "HLT", "RET"):
                address += 1
            elif op in ("PUSH", "POP", "NOT", "PRINT_INT", "PRINT_CHAR"):
                address += 2  # opcode + 1 reg
            elif op in (
                "MOV",
                "ADD",
                "SUB",
                "MUL",
                "DIV",
                "MOD",
                "AND",
                "OR",
                "XOR",
                "CMP",
                "LOAD",
                "STORE",
            ):
                address += 3  # opcode + 2 regs
            elif op in ("SHL", "SHR"):
                address += 3  # opcode + 1 reg + imm8
            elif op == "MOVI":
                address += 6  # opcode + reg + int32
            elif op in ("JMP", "JZ", "JNZ", "JG", "JL", "CALL"):
                address += 5  # opcode + addr32
            else:
                raise ValueError(f"Unknown instruction: {op}")

        # Pass 2: Binary code generation
        bytecode = bytearray()
        for addr, op, args in instructions:
            opcode_val = OPCODES[op]
            bytecode.append(opcode_val)

            if op in ("NOP", "HLT", "RET"):
                pass
            elif op in ("PUSH", "POP", "NOT", "PRINT_INT", "PRINT_CHAR"):
                bytecode.append(self.parse_reg(args[0]))
            elif op in (
                "MOV",
                "ADD",
                "SUB",
                "MUL",
                "DIV",
                "MOD",
                "AND",
                "OR",
                "XOR",
                "CMP",
            ):
                bytecode.append(self.parse_reg(args[0]))
                bytecode.append(self.parse_reg(args[1]))
            elif op == "LOAD":
                # LOAD Rd, [Rs]
                reg_d = self.parse_reg(args[0])
                reg_s = self.parse_reg(args[1].replace("[", "").replace("]", ""))
                bytecode.append(reg_d)
                bytecode.append(reg_s)
            elif op == "STORE":
                # STORE [Rd], Rs
                reg_d = self.parse_reg(args[0].replace("[", "").replace("]", ""))
                reg_s = self.parse_reg(args[1])
                bytecode.append(reg_d)
                bytecode.append(reg_s)
            elif op in ("SHL", "SHR"):
                bytecode.append(self.parse_reg(args[0]))
                bytecode.append(self.parse_imm(args[1]) & 0xFF)
            elif op == "MOVI":
                bytecode.append(self.parse_reg(args[0]))
                val = self.parse_imm(args[1])
                bytecode.extend(struct.pack("<i", val))
            elif op in ("JMP", "JZ", "JNZ", "JG", "JL", "CALL"):
                target = args[0]
                target_addr = (
                    self.labels[target]
                    if target in self.labels
                    else self.parse_imm(target)
                )
                bytecode.extend(struct.pack("<I", target_addr))

        return bytes(bytecode)


class VirtualCPU:
    """32-bit register-based virtual CPU machine with 64KB RAM."""

    def __init__(self, ram_size: int = 65536):
        self.ram = bytearray(ram_size)
        self.regs = [0] * 8  # R0 - R7
        self.pc = 0
        self.sp = ram_size - 4  # Stack grows down from 0xFFFC
        self.flags = {"Z": 0, "N": 0, "C": 0, "O": 0}
        self.halted = False
        self.cycles = 0
        self.output: List[str] = []

    def reset(self) -> None:
        self.regs = [0] * 8
        self.pc = 0
        self.sp = len(self.ram) - 4
        self.flags = {"Z": 0, "N": 0, "C": 0, "O": 0}
        self.halted = False
        self.cycles = 0
        self.output.clear()

    def load_program(self, bytecode: bytes, offset: int = 0) -> None:
        self.reset()
        self.ram[offset : offset + len(bytecode)] = bytecode
        self.pc = offset

    def read32(self, addr: int) -> int:
        return struct.unpack("<i", self.ram[addr : addr + 4])[0]

    def write32(self, addr: int, val: int) -> None:
        self.ram[addr : addr + 4] = struct.pack("<i", val)

    def step(self) -> bool:
        if self.halted or self.pc >= len(self.ram):
            return False

        op = self.ram[self.pc]
        self.pc += 1
        self.cycles += 1

        if op == OPCODES["NOP"]:
            pass
        elif op == OPCODES["HLT"]:
            self.halted = True
            return False
        elif op == OPCODES["MOVI"]:
            reg = self.ram[self.pc]
            val = struct.unpack("<i", self.ram[self.pc + 1 : self.pc + 5])[0]
            self.regs[reg] = val
            self.pc += 5
        elif op == OPCODES["MOV"]:
            rd, rs = self.ram[self.pc], self.ram[self.pc + 1]
            self.regs[rd] = self.regs[rs]
            self.pc += 2
        elif op == OPCODES["ADD"]:
            rd, rs = self.ram[self.pc], self.ram[self.pc + 1]
            res = self.regs[rd] + self.regs[rs]
            self.regs[rd] = res & 0xFFFFFFFF if res >= 0 else -((-res) & 0x7FFFFFFF)
            self._update_flags(self.regs[rd])
            self.pc += 2
        elif op == OPCODES["SUB"]:
            rd, rs = self.ram[self.pc], self.ram[self.pc + 1]
            res = self.regs[rd] - self.regs[rs]
            self.regs[rd] = res
            self._update_flags(self.regs[rd])
            self.pc += 2
        elif op == OPCODES["MUL"]:
            rd, rs = self.ram[self.pc], self.ram[self.pc + 1]
            self.regs[rd] = (self.regs[rd] * self.regs[rs]) & 0xFFFFFFFF
            self._update_flags(self.regs[rd])
            self.pc += 2
        elif op == OPCODES["DIV"]:
            rd, rs = self.ram[self.pc], self.ram[self.pc + 1]
            if self.regs[rs] == 0:
                raise ZeroDivisionError(
                    f"Virtual CPU division by zero at PC=0x{self.pc - 1:04X}"
                )
            self.regs[rd] = int(self.regs[rd] / self.regs[rs])
            self._update_flags(self.regs[rd])
            self.pc += 2
        elif op == OPCODES["MOD"]:
            rd, rs = self.ram[self.pc], self.ram[self.pc + 1]
            self.regs[rd] = self.regs[rd] % self.regs[rs]
            self.pc += 2
        elif op == OPCODES["AND"]:
            rd, rs = self.ram[self.pc], self.ram[self.pc + 1]
            self.regs[rd] = self.regs[rd] & self.regs[rs]
            self._update_flags(self.regs[rd])
            self.pc += 2
        elif op == OPCODES["OR"]:
            rd, rs = self.ram[self.pc], self.ram[self.pc + 1]
            self.regs[rd] = self.regs[rd] | self.regs[rs]
            self._update_flags(self.regs[rd])
            self.pc += 2
        elif op == OPCODES["XOR"]:
            rd, rs = self.ram[self.pc], self.ram[self.pc + 1]
            self.regs[rd] = self.regs[rd] ^ self.regs[rs]
            self._update_flags(self.regs[rd])
            self.pc += 2
        elif op == OPCODES["NOT"]:
            rd = self.ram[self.pc]
            self.regs[rd] = ~self.regs[rd]
            self._update_flags(self.regs[rd])
            self.pc += 1
        elif op == OPCODES["SHL"]:
            rd = self.ram[self.pc]
            shift = self.ram[self.pc + 1]
            self.regs[rd] = (self.regs[rd] << shift) & 0xFFFFFFFF
            self._update_flags(self.regs[rd])
            self.pc += 2
        elif op == OPCODES["SHR"]:
            rd = self.ram[self.pc]
            shift = self.ram[self.pc + 1]
            self.regs[rd] = (self.regs[rd] >> shift) & 0xFFFFFFFF
            self._update_flags(self.regs[rd])
            self.pc += 2
        elif op == OPCODES["CMP"]:
            r1, r2 = self.ram[self.pc], self.ram[self.pc + 1]
            diff = self.regs[r1] - self.regs[r2]
            self._update_flags(diff)
            self.pc += 2
        elif op == OPCODES["JMP"]:
            addr = struct.unpack("<I", self.ram[self.pc : self.pc + 4])[0]
            self.pc = addr
        elif op == OPCODES["JZ"]:
            addr = struct.unpack("<I", self.ram[self.pc : self.pc + 4])[0]
            self.pc = addr if self.flags["Z"] == 1 else self.pc + 4
        elif op == OPCODES["JNZ"]:
            addr = struct.unpack("<I", self.ram[self.pc : self.pc + 4])[0]
            self.pc = addr if self.flags["Z"] == 0 else self.pc + 4
        elif op == OPCODES["JG"]:
            addr = struct.unpack("<I", self.ram[self.pc : self.pc + 4])[0]
            self.pc = (
                addr if (self.flags["Z"] == 0 and self.flags["N"] == 0) else self.pc + 4
            )
        elif op == OPCODES["JL"]:
            addr = struct.unpack("<I", self.ram[self.pc : self.pc + 4])[0]
            self.pc = addr if self.flags["N"] == 1 else self.pc + 4
        elif op == OPCODES["PUSH"]:
            rs = self.ram[self.pc]
            self.write32(self.sp, self.regs[rs])
            self.sp -= 4
            self.pc += 1
        elif op == OPCODES["POP"]:
            rd = self.ram[self.pc]
            self.sp += 4
            self.regs[rd] = self.read32(self.sp)
            self.pc += 1
        elif op == OPCODES["CALL"]:
            target_addr = struct.unpack("<I", self.ram[self.pc : self.pc + 4])[0]
            ret_addr = self.pc + 4
            self.write32(self.sp, ret_addr)
            self.sp -= 4
            self.pc = target_addr
        elif op == OPCODES["RET"]:
            self.sp += 4
            self.pc = self.read32(self.sp)
        elif op == OPCODES["LOAD"]:
            rd, rs = self.ram[self.pc], self.ram[self.pc + 1]
            mem_addr = self.regs[rs]
            self.regs[rd] = self.read32(mem_addr)
            self.pc += 2
        elif op == OPCODES["STORE"]:
            rd, rs = self.ram[self.pc], self.ram[self.pc + 1]
            mem_addr = self.regs[rd]
            self.write32(mem_addr, self.regs[rs])
            self.pc += 2
        elif op == OPCODES["PRINT_INT"]:
            rs = self.ram[self.pc]
            val = str(self.regs[rs])
            self.output.append(val)
            self.pc += 1
        elif op == OPCODES["PRINT_CHAR"]:
            rs = self.ram[self.pc]
            char = chr(self.regs[rs] & 0xFF)
            self.output.append(char)
            self.pc += 1
        else:
            raise RuntimeError(
                f"Illegal instruction 0x{op:02X} at PC=0x{self.pc - 1:04X}"
            )

        return True

    def run(self, max_cycles: int = 100000) -> None:
        while not self.halted and self.cycles < max_cycles:
            self.step()

    def _update_flags(self, result: int) -> None:
        self.flags["Z"] = 1 if result == 0 else 0
        self.flags["N"] = 1 if result < 0 else 0


FACTORIAL_ASM = """
; Calculate Factorial of 5 (5! = 120)
    MOVI R0, 5        ; N = 5
    MOVI R1, 1        ; Result = 1
    MOVI R2, 1        ; Decrement step

loop:
    CMP R0, R2
    JL done           ; if R0 < 1 goto done
    MUL R1, R0        ; Result *= R0
    SUB R0, R2        ; R0 -= 1
    JMP loop

done:
    PRINT_INT R1      ; Output 120
    HLT
"""

FIBONACCI_ASM = """
; Calculate 7th Fibonacci number (0, 1, 1, 2, 3, 5, 8, 13)
    MOVI R0, 7        ; count = 7
    MOVI R1, 0        ; a = 0
    MOVI R2, 1        ; b = 1
    MOVI R4, 1        ; step = 1

fib_loop:
    CMP R0, R4
    JL fib_done
    MOV R3, R1
    ADD R3, R2        ; next = a + b
    MOV R1, R2        ; a = b
    MOV R2, R3        ; b = next
    SUB R0, R4        ; count -= 1
    JMP fib_loop

fib_done:
    PRINT_INT R1      ; Output 13
    HLT
"""


def run_tests() -> None:
    asm = Assembler()
    cpu = VirtualCPU()

    # Test 1: Arithmetic & MOVI
    code = asm.assemble("""
        MOVI R0, 20
        MOVI R1, 5
        ADD R0, R1
        HLT
    """)
    cpu.load_program(code)
    cpu.run()
    assert cpu.regs[0] == 25, "ADD failed"

    # Test 2: Factorial Program
    fact_code = asm.assemble(FACTORIAL_ASM)
    cpu.load_program(fact_code)
    cpu.run()
    assert cpu.regs[1] == 120, "Factorial result incorrect"
    assert cpu.output == ["120"], "Factorial output incorrect"

    # Test 3: Fibonacci Program
    fib_code = asm.assemble(FIBONACCI_ASM)
    cpu.load_program(fib_code)
    cpu.run()
    assert cpu.regs[1] == 13, "Fibonacci result incorrect"

    # Test 4: Subroutine Call and Stack
    sub_code = asm.assemble("""
        MOVI R0, 10
        CALL double_r0
        HLT
    double_r0:
        ADD R0, R0
        RET
    """)
    cpu.load_program(sub_code)
    cpu.run()
    assert cpu.regs[0] == 20, "CALL / RET failed"

    # Test 5: RAM Store & Load
    mem_code = asm.assemble("""
        MOVI R0, 0x1000   ; address
        MOVI R1, 9999     ; value
        STORE [R0], R1
        LOAD R2, [R0]
        HLT
    """)
    cpu.load_program(mem_code)
    cpu.run()
    assert cpu.regs[2] == 9999, "LOAD/STORE failed"

    print("[PASS] Virtual Machine Bytecode CPU tests passed.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Virtual Machine Bytecode CPU Simulator"
    )
    parser.add_argument("--test", action="store_true", help="Run automated test suite")
    parser.add_argument(
        "--program", choices=["factorial", "fibonacci"], default="factorial"
    )
    args = parser.parse_args()

    if args.test:
        run_tests()
        return

    asm = Assembler()
    cpu = VirtualCPU()

    src = FACTORIAL_ASM if args.program == "factorial" else FIBONACCI_ASM
    print(f"--- Assembling {args.program.upper()} program ---")
    bytecode = asm.assemble(src)
    print(f"Bytecode size: {len(bytecode)} bytes")
    print(f"Hex: {' '.join(f'{b:02X}' for b in bytecode[:32])}...")

    cpu.load_program(bytecode)
    cpu.run()

    print("\n--- Execution Finished ---")
    print(f"Cycles executed: {cpu.cycles}")
    print(
        f"Registers: R0={cpu.regs[0]}, R1={cpu.regs[1]}, R2={cpu.regs[2]}, R3={cpu.regs[3]}"
    )
    print(f"Flags: Z={cpu.flags['Z']} N={cpu.flags['N']}")
    print(f"Output: {''.join(cpu.output)}")


if __name__ == "__main__":
    main()
