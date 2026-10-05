# 09 Simple Command Line Shell

## Description

A minimal Unix-like command-line interpreter (REPL) implemented using Python's standard library. Supports interactive REPL input, built-in commands (`cd`, `pwd`, `history`, `help`, `exit`), multi-stage inter-process pipelines (`|`), and input/output stream redirection (`<`, `>`, `>>`).

## Features

- Interactive REPL loop with dynamic prompt showing current directory
- In-process builtins: `cd`, `pwd`, `help`, `history`, `exit`, `echo`
- Pipeline chaining (`cmd1 | cmd2 | cmd3`) via `subprocess.Popen` streams
- Standard I/O redirection: `<` (input from file), `>` (truncate write), `>>` (append write)
- Cross-platform support (Windows and POSIX)
- Automated self-test verifying builtins, redirection, and pipes (`--test`)

## Tools Needed

- Python 3.8+ (no third-party dependencies required)

## How to Run

Launch interactive shell:
```bash
python main.py
```

Execute single command string:
```bash
python main.py -c "echo Hello OS World"
```

Run test suite:
```bash
python main.py --test
```

## Usage / Examples

```text
$ python main.py
Welcome to MiniShell. Type 'help' or 'exit'.
minishell:09 Simple Command Line Shell$ echo "Process Scheduling" > test.txt
minishell:09 Simple Command Line Shell$ echo "Memory Allocation" >> test.txt
minishell:09 Simple Command Line Shell$ pwd
D:\Projects\Awesome-25-Operating-System-Projects\09 Simple Command Line Shell
minishell:09 Simple Command Line Shell$ history
   1  echo "Process Scheduling" > test.txt
   2  echo "Memory Allocation" >> test.txt
   3  pwd
   4  history
minishell:09 Simple Command Line Shell$ exit
```
