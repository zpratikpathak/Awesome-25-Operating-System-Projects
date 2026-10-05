# 13 Process Monitor CLI

## Description

A pure standard library cross-platform process monitoring tool. Collects PID, PPID, process name, thread count, memory working set, and renders tabular inspection or a process hierarchy tree.

## Features

- Pure Python standard library (no `psutil` or external dependencies needed)
- Cross-platform process telemetry (Windows PowerShell/WMI and POSIX `/proc` / `ps` inspection)
- Process tree hierarchy constructor linking child processes to parent PIDs
- Multi-column tabular view with sorting (`--sort mem|cpu|threads|pid`)
- System-wide summary metrics (total process count, thread count, total tracked memory)
- Built-in test suite with synthetic tree assertion and live probe (`--test`)

## Tools Needed

- Python 3.8+ (Standard Library only)

## How to Run

Display process table (sorted by memory):
```bash
python main.py
```

Sort by thread count or PID:
```bash
python main.py --sort threads --limit 15
python main.py --sort pid
```

Render process tree hierarchy:
```bash
python main.py --tree
```

Run test suite:
```bash
python main.py --test
```

## Usage / Examples

```text
$ python main.py --limit 5
=== Process Monitor (Platform: Windows) ===
Total Processes: 284 | Total Threads: 3951 | Tracked Memory: 24150.4 MB

PID     PPID    NAME                        THREADS   MEM (MB)    STATUS    
----------------------------------------------------------------------------
18244   12100   msedge.exe                  38        485.2       RUNNING   
11928   1104    Code.exe                    24        340.6       RUNNING   
4200    1104    Code.exe                    29        280.1       RUNNING   
...
```
