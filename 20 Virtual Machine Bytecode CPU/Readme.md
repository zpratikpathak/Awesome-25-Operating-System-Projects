# 20 Virtual Machine Bytecode CPU

## Description

Simulates a 32-bit register-based virtual CPU architecture with 64KB RAM, an arithmetic logic unit (ALU), hardware stack, two-pass assembly compiler, and bytecode execution engine. Emulates general registers (R0-R7), special registers (Program Counter `PC`, Stack Pointer `SP`), condition flags (`Z`, `N`, `C`, `O`), subroutine calls with stack frames, memory load/store operations, and formatted I/O instructions.

## Features

- 8 general-purpose 32-bit registers (R0-R7)
- Dedicated Program Counter (PC) and Stack Pointer (SP)
- 64KB linear addressable RAM with stack growth from high to low memory
- ALU operations: ADD, SUB, MUL, DIV, MOD, AND, OR, XOR, NOT, SHL, SHR, CMP
- Control flow: Unconditional JMP, conditional branches (JZ, JNZ, JG, JL), and subroutine CALL / RET
- Two-pass assembler resolving symbolic labels and generating compact binary bytecode
- Self-contained demo assembly scripts (Factorial, Fibonacci, Recursion)
- Embedded self-testing suite (`--test`)

## Tools Needed

- Python 3.8+ (no third-party dependencies required)

## How to Run

Run factorial demo program:
```bash
python main.py --program factorial
```

Run Fibonacci sequence demo:
```bash
python main.py --program fibonacci
```

Run test suite:
```bash
python main.py --test
```

## Usage / Examples

```text
$ python main.py --program factorial
--- Assembling FACTORIAL program ---
Bytecode size: 36 bytes
Hex: 02 00 05 00 00 00 02 01 01 00 00 00 02 02 01 00...

--- Execution Finished ---
Cycles executed: 25
Registers: R0=0, R1=120, R2=1, R3=0
Flags: Z=0 N=1
Output: 120
```
