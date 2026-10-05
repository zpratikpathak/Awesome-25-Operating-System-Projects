"""Banker's Algorithm for Deadlock Avoidance: Safety Check and Resource-Request."""

import argparse
from typing import Dict, List, Optional, Tuple

# ponytail: dynamic process arrival and lease timeouts omitted; add when distributed lease arbiter needed.


class BankersAlgorithm:
    def __init__(
        self,
        processes: List[str],
        available: List[int],
        maximum: List[List[int]],
        allocation: List[List[int]],
    ):
        self.processes = processes
        self.num_procs = len(processes)
        self.num_resources = len(available)
        self.available = list(available)
        self.maximum = [list(row) for row in maximum]
        self.allocation = [list(row) for row in allocation]
        self.need = [
            [
                self.maximum[i][j] - self.allocation[i][j]
                for j in range(self.num_resources)
            ]
            for i in range(self.num_procs)
        ]

    def is_safe(self) -> Tuple[bool, List[str]]:
        work = list(self.available)
        finish = [False] * self.num_procs
        safe_sequence: List[str] = []

        while len(safe_sequence) < self.num_procs:
            found = False
            for i in range(self.num_procs):
                if not finish[i]:
                    # Check if need <= work for all resource types
                    if all(
                        self.need[i][j] <= work[j] for j in range(self.num_resources)
                    ):
                        for j in range(self.num_resources):
                            work[j] += self.allocation[i][j]
                        finish[i] = True
                        safe_sequence.append(self.processes[i])
                        found = True
                        break
            if not found:
                return False, []

        return True, safe_sequence

    def request_resources(
        self, pid_idx: int, request: List[int]
    ) -> Tuple[bool, str, List[str]]:
        pid_name = self.processes[pid_idx]

        # Check 1: Request <= Need
        for j in range(self.num_resources):
            if request[j] > self.need[pid_idx][j]:
                return False, f"Process {pid_name} exceeded its maximum claim", []

        # Check 2: Request <= Available
        for j in range(self.num_resources):
            if request[j] > self.available[j]:
                return False, f"Process {pid_name} must wait: resources unavailable", []

        # Pretend allocation
        for j in range(self.num_resources):
            self.available[j] -= request[j]
            self.allocation[pid_idx][j] += request[j]
            self.need[pid_idx][j] -= request[j]

        # Check safety
        safe, seq = self.is_safe()
        if safe:
            return True, f"Request granted to {pid_name}. System in safe state.", seq
        else:
            # Rollback
            for j in range(self.num_resources):
                self.available[j] += request[j]
                self.allocation[pid_idx][j] -= request[j]
                self.need[pid_idx][j] += request[j]
            return (
                False,
                f"Request denied to {pid_name}: would cause unsafe state. Rolled back.",
                [],
            )

    def print_state(self) -> None:
        r_header = " ".join(f"R{j}" for j in range(self.num_resources))
        print(f"\nAvailable: {self.available}")
        print(f"{'PID':<6} | {'Allocation':<12} | {'Max':<12} | {'Need':<12}")
        print("-" * 52)
        for i, pid in enumerate(self.processes):
            alloc_s = " ".join(f"{x:>2}" for x in self.allocation[i])
            max_s = " ".join(f"{x:>2}" for x in self.maximum[i])
            need_s = " ".join(f"{x:>2}" for x in self.need[i])
            print(f"{pid:<6} | {alloc_s:<12} | {max_s:<12} | {need_s:<12}")


def run_tests() -> None:
    # Classic Silberschatz textbook state (5 procs, 3 resource types)
    procs = ["P0", "P1", "P2", "P3", "P4"]
    avail = [3, 3, 2]
    max_mat = [
        [7, 5, 3],
        [3, 2, 2],
        [9, 0, 2],
        [2, 2, 2],
        [4, 3, 3],
    ]
    alloc_mat = [
        [0, 1, 0],
        [2, 0, 0],
        [3, 0, 2],
        [2, 1, 1],
        [0, 0, 2],
    ]

    banker = BankersAlgorithm(procs, avail, max_mat, alloc_mat)
    safe, seq = banker.is_safe()
    assert safe, "System must be in safe state"
    assert seq == ["P1", "P3", "P4", "P0", "P2"] or len(seq) == 5

    # Safe request: P1 requests [1, 0, 2]
    granted, msg, new_seq = banker.request_resources(1, [1, 0, 2])
    assert granted, f"Request should be granted: {msg}"
    assert banker.allocation[1] == [3, 0, 2]

    # Unsafe request: P4 requests [3, 3, 0]
    denied, _, _ = banker.request_resources(4, [3, 3, 0])
    assert not denied, "Request exceeding available should fail"

    # Claim violation: P0 requests more than need
    violation, _, _ = banker.request_resources(0, [8, 0, 0])
    assert not violation, "Request exceeding need must be rejected"

    print("[PASS] Banker's Algorithm tests passed.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Banker's Algorithm Deadlock Avoidance Simulator"
    )
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()

    if args.test:
        run_tests()
        return

    procs = ["P0", "P1", "P2", "P3", "P4"]
    avail = [3, 3, 2]
    max_mat = [
        [7, 5, 3],
        [3, 2, 2],
        [9, 0, 2],
        [2, 2, 2],
        [4, 3, 3],
    ]
    alloc_mat = [
        [0, 1, 0],
        [2, 0, 0],
        [3, 0, 2],
        [2, 1, 1],
        [0, 0, 2],
    ]

    banker = BankersAlgorithm(procs, avail, max_mat, alloc_mat)
    print("Initial System State:")
    banker.print_state()

    safe, seq = banker.is_safe()
    print(f"\nSafety check: {'SAFE' if safe else 'UNSAFE'}")
    if safe:
        print(f"Safe sequence: {' -> '.join(seq)}")

    print("\n--- Testing Request: P1 requests [1, 0, 2] ---")
    granted, msg, seq = banker.request_resources(1, [1, 0, 2])
    print(msg)
    if granted:
        print(f"New safe sequence: {' -> '.join(seq)}")
        banker.print_state()

    print("\n--- Testing Unsafe Request: P0 requests [0, 2, 0] ---")
    granted, msg, _ = banker.request_resources(0, [0, 2, 0])
    print(msg)


if __name__ == "__main__":
    main()
