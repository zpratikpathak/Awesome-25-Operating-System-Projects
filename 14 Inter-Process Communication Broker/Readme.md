# 14 Inter-Process Communication Broker

## Description

Simulates core Operating System IPC (Inter-Process Communication) paradigms: Priority-ordered Message Queues, framed duplex Streaming Pipes, Condition-Variable synchronized Shared Memory Ring Buffers, and a Topic Pub/Sub routing broker.

## Features

- Priority Message Queue with heap-based ordering and wait/notify synchronization
- Framed Pipe Channel using 4-byte length-prefix streaming protocol with buffer capacity limits
- Shared Memory Ring Buffer with concurrent reader/writer synchronization via condition variables
- Pub/Sub IPC broker supporting topic routing and wildcard subscribers
- Embedded assertion self-test suite (`--test`)

## Tools Needed

- Python 3.8+ (Standard Library only)

## How to Run

Run Pub/Sub broker demo:
```bash
python main.py --demo pubsub
```

Run Message Queue or Pipe demo:
```bash
python main.py --demo queue
python main.py --demo pipe
python main.py --demo shm
```

Run test suite:
```bash
python main.py --test
```

## Usage / Examples

```text
$ python main.py --demo pubsub
=== IPC Broker Demo: PUBSUB ===
[Sub 1] sensors/temperature -> 24.5°C
[Sub 2] Alert check: 24.5°C
[Audit Log] event on sensors/temperature
[Audit Log] event on system/status
```
