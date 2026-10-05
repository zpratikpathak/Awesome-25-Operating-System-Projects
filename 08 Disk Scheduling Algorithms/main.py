"""Disk Scheduling Simulator: FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK."""

import argparse
from typing import List, Tuple

# ponytail: rotational latency and rotational positioning optimization omitted; add when HDD geometry modeled.


def calc_head_movement(seq: List[int]) -> int:
    return sum(abs(seq[i] - seq[i - 1]) for i in range(1, len(seq)))


def schedule_fcfs(requests: List[int], initial_head: int) -> Tuple[List[int], int]:
    seq = [initial_head] + list(requests)
    return seq, calc_head_movement(seq)


def schedule_sstf(requests: List[int], initial_head: int) -> Tuple[List[int], int]:
    pending = list(requests)
    curr = initial_head
    seq = [curr]
    while pending:
        closest = min(pending, key=lambda x: abs(x - curr))
        seq.append(closest)
        pending.remove(closest)
        curr = closest
    return seq, calc_head_movement(seq)


def schedule_scan(
    requests: List[int], initial_head: int, disk_size: int = 200, direction: str = "up"
) -> Tuple[List[int], int]:
    left = sorted([r for r in requests if r < initial_head], reverse=True)
    right = sorted([r for r in requests if r >= initial_head])
    seq = [initial_head]

    if direction == "up":
        seq.extend(right)
        if left:
            seq.append(disk_size - 1)
            seq.extend(left)
    else:
        seq.extend(left)
        if right:
            seq.append(0)
            seq.extend(right)
    return seq, calc_head_movement(seq)


def schedule_cscan(
    requests: List[int], initial_head: int, disk_size: int = 200, direction: str = "up"
) -> Tuple[List[int], int]:
    left = sorted([r for r in requests if r < initial_head])
    right = sorted([r for r in requests if r >= initial_head])
    seq = [initial_head]

    if direction == "up":
        seq.extend(right)
        if left:
            seq.append(disk_size - 1)
            seq.append(0)
            seq.extend(left)
    else:
        left.reverse()
        seq.extend(left)
        if right:
            seq.append(0)
            seq.append(disk_size - 1)
            right.reverse()
            seq.extend(right)
    return seq, calc_head_movement(seq)


def schedule_look(
    requests: List[int], initial_head: int, direction: str = "up"
) -> Tuple[List[int], int]:
    left = sorted([r for r in requests if r < initial_head], reverse=True)
    right = sorted([r for r in requests if r >= initial_head])
    seq = [initial_head]

    if direction == "up":
        seq.extend(right)
        seq.extend(left)
    else:
        seq.extend(left)
        seq.extend(sorted(right))
    return seq, calc_head_movement(seq)


def schedule_clook(
    requests: List[int], initial_head: int, direction: str = "up"
) -> Tuple[List[int], int]:
    left = sorted([r for r in requests if r < initial_head])
    right = sorted([r for r in requests if r >= initial_head])
    seq = [initial_head]

    if direction == "up":
        seq.extend(right)
        seq.extend(left)
    else:
        left.reverse()
        seq.extend(left)
        seq.extend(reversed(right))
    return seq, calc_head_movement(seq)


def run_tests() -> None:
    # Classic textbook sequence
    stream = [98, 183, 37, 122, 14, 124, 65, 67]
    head = 53
    disk = 200

    _, fcfs_mv = schedule_fcfs(stream, head)
    assert fcfs_mv == 640, f"Expected 640 FCFS, got {fcfs_mv}"

    _, sstf_mv = schedule_sstf(stream, head)
    assert sstf_mv == 236, f"Expected 236 SSTF, got {sstf_mv}"

    _, scan_mv = schedule_scan(stream, head, disk, direction="up")
    assert scan_mv == 331, f"Expected 331 SCAN, got {scan_mv}"

    _, cscan_mv = schedule_cscan(stream, head, disk, direction="up")
    assert cscan_mv == 382, f"Expected 382 C-SCAN, got {cscan_mv}"

    _, look_mv = schedule_look(stream, head, direction="up")
    assert look_mv == 299, f"Expected 299 LOOK, got {look_mv}"

    _, clook_mv = schedule_clook(stream, head, direction="up")
    assert clook_mv == 322, f"Expected 322 C-LOOK, got {clook_mv}"

    print("[PASS] Disk Scheduling tests passed.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Disk Scheduling Algorithms Simulator")
    parser.add_argument("--head", type=int, default=53)
    parser.add_argument("--requests", type=str, default="98,183,37,122,14,124,65,67")
    parser.add_argument("--disk", type=int, default=200)
    parser.add_argument("--direction", choices=["up", "down"], default="up")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()

    if args.test:
        run_tests()
        return

    requests = [int(x.strip()) for x in args.requests.split(",")]
    algorithms = [
        ("FCFS", lambda: schedule_fcfs(requests, args.head)),
        ("SSTF", lambda: schedule_sstf(requests, args.head)),
        ("SCAN", lambda: schedule_scan(requests, args.head, args.disk, args.direction)),
        (
            "C-SCAN",
            lambda: schedule_cscan(requests, args.head, args.disk, args.direction),
        ),
        ("LOOK", lambda: schedule_look(requests, args.head, args.direction)),
        ("C-LOOK", lambda: schedule_clook(requests, args.head, args.direction)),
    ]

    print(f"Disk Requests: {requests}")
    print(
        f"Initial Head : {args.head}, Disk Size: 0..{args.disk - 1}, Direction: {args.direction}\n"
    )
    print(f"{'Algorithm':<10} | {'Total Seek':<12} | Seek Sequence")
    print("-" * 70)
    for name, fn in algorithms:
        seq, movement = fn()
        seq_str = " -> ".join(map(str, seq))
        print(f"{name:<10} | {movement:<12} | {seq_str}")


if __name__ == "__main__":
    main()
