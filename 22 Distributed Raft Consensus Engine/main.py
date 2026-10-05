"""Distributed Raft Consensus Protocol Simulator: Leader Election, Log Replication, Partitions."""

import argparse
import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple

# ponytail: log compaction snapshots and dynamic membership changes omitted; add when disk bounds and cluster scaling needed.


class NodeRole(Enum):
    FOLLOWER = "Follower"
    CANDIDATE = "Candidate"
    LEADER = "Leader"


@dataclass
class LogEntry:
    index: int
    term: int
    command: str  # "SET", "DEL"
    key: str
    value: Any


@dataclass
class RequestVoteArgs:
    term: int
    candidate_id: str
    last_log_index: int
    last_log_term: int


@dataclass
class RequestVoteReply:
    term: int
    vote_granted: bool


@dataclass
class AppendEntriesArgs:
    term: int
    leader_id: str
    prev_log_index: int
    prev_log_term: int
    entries: List[LogEntry]
    leader_commit: int


@dataclass
class AppendEntriesReply:
    term: int
    success: bool
    match_index: int


class RaftNode:
    """Implements core Raft consensus state machine logic for a single node."""

    def __init__(self, node_id: str, peers: List[str]):
        self.node_id = node_id
        self.peers = peers
        self.role = NodeRole.FOLLOWER

        # Persistent state on all servers
        self.current_term = 0
        self.voted_for: Optional[str] = None
        self.log: List[LogEntry] = (
            []
        )  # 0-indexed internally, index attribute is 1-based

        # Volatile state on all servers
        self.commit_index = 0
        self.last_applied = 0
        self.state_machine: Dict[str, Any] = {}

        # Volatile state on leaders
        self.next_index: Dict[str, int] = {}
        self.match_index: Dict[str, int] = {}

        # Election & Heartbeat Timers
        self.election_timeout = random.randint(15, 30)
        self.time_since_heartbeat = 0
        self.heartbeat_interval = 5

        self.votes_received: Set[str] = set()

    def last_log_index(self) -> int:
        return len(self.log)

    def last_log_term(self) -> int:
        return self.log[-1].term if self.log else 0

    def tick(self, network: "ClusterNetwork") -> None:
        self.time_since_heartbeat += 1

        if self.role == NodeRole.LEADER:
            if self.time_since_heartbeat >= self.heartbeat_interval:
                self.time_since_heartbeat = 0
                self.broadcast_append_entries(network)
        else:
            if self.time_since_heartbeat >= self.election_timeout:
                self.start_election(network)

    def start_election(self, network: "ClusterNetwork") -> None:
        self.role = NodeRole.CANDIDATE
        self.current_term += 1
        self.voted_for = self.node_id
        self.votes_received = {self.node_id}
        self.time_since_heartbeat = 0
        self.election_timeout = random.randint(15, 30)

        # Broadcast RequestVote RPCs
        args = RequestVoteArgs(
            term=self.current_term,
            candidate_id=self.node_id,
            last_log_index=self.last_log_index(),
            last_log_term=self.last_log_term(),
        )
        for peer in self.peers:
            network.send_message(self.node_id, peer, "RequestVote", args)

    def handle_request_vote(
        self, sender: str, args: RequestVoteArgs
    ) -> RequestVoteReply:
        if args.term > self.current_term:
            self.current_term = args.term
            self.role = NodeRole.FOLLOWER
            self.voted_for = None

        vote_granted = False
        if args.term == self.current_term:
            if self.voted_for is None or self.voted_for == args.candidate_id:
                # Raft election safety rule: candidate log is at least as up-to-date as receiver
                my_last_term = self.last_log_term()
                my_last_idx = self.last_log_index()
                candidate_up_to_date = args.last_log_term > my_last_term or (
                    args.last_log_term == my_last_term
                    and args.last_log_index >= my_last_idx
                )
                if candidate_up_to_date:
                    vote_granted = True
                    self.voted_for = args.candidate_id
                    self.time_since_heartbeat = 0

        return RequestVoteReply(term=self.current_term, vote_granted=vote_granted)

    def handle_request_vote_reply(self, sender: str, reply: RequestVoteReply) -> None:
        if reply.term > self.current_term:
            self.current_term = reply.term
            self.role = NodeRole.FOLLOWER
            self.voted_for = None
            return

        if (
            self.role == NodeRole.CANDIDATE
            and reply.term == self.current_term
            and reply.vote_granted
        ):
            self.votes_received.add(sender)
            # Majority check
            if len(self.votes_received) > (len(self.peers) + 1) // 2:
                self.role = NodeRole.LEADER
                self.next_index = {
                    peer: self.last_log_index() + 1 for peer in self.peers
                }
                self.match_index = {peer: 0 for peer in self.peers}
                self.time_since_heartbeat = (
                    self.heartbeat_interval
                )  # Trigger immediate heartbeat

    def broadcast_append_entries(self, network: "ClusterNetwork") -> None:
        for peer in self.peers:
            prev_idx = self.next_index.get(peer, self.last_log_index() + 1) - 1
            prev_term = (
                self.log[prev_idx - 1].term
                if (prev_idx > 0 and prev_idx <= len(self.log))
                else 0
            )
            entries_to_send = self.log[prev_idx:]

            args = AppendEntriesArgs(
                term=self.current_term,
                leader_id=self.node_id,
                prev_log_index=prev_idx,
                prev_log_term=prev_term,
                entries=entries_to_send,
                leader_commit=self.commit_index,
            )
            network.send_message(self.node_id, peer, "AppendEntries", args)

    def handle_append_entries(
        self, sender: str, args: AppendEntriesArgs
    ) -> AppendEntriesReply:
        if args.term > self.current_term:
            self.current_term = args.term
            self.role = NodeRole.FOLLOWER
            self.voted_for = None

        if args.term < self.current_term:
            return AppendEntriesReply(
                term=self.current_term, success=False, match_index=self.last_log_index()
            )

        # Valid heartbeat from current leader
        self.role = NodeRole.FOLLOWER
        self.time_since_heartbeat = 0

        # Reply false if log doesn't contain an entry at prev_log_index matching prev_log_term
        if args.prev_log_index > 0:
            if args.prev_log_index > len(self.log):
                return AppendEntriesReply(
                    term=self.current_term,
                    success=False,
                    match_index=self.last_log_index(),
                )
            if self.log[args.prev_log_index - 1].term != args.prev_log_term:
                # Remove conflicting entry and all following
                self.log = self.log[: args.prev_log_index - 1]
                return AppendEntriesReply(
                    term=self.current_term,
                    success=False,
                    match_index=self.last_log_index(),
                )

        # Append new entries
        for i, entry in enumerate(args.entries):
            idx = args.prev_log_index + 1 + i
            if idx <= len(self.log):
                if self.log[idx - 1].term != entry.term:
                    self.log = self.log[: idx - 1]
                    self.log.append(entry)
            else:
                self.log.append(entry)

        # Update commitIndex
        if args.leader_commit > self.commit_index:
            self.commit_index = min(args.leader_commit, self.last_log_index())
            self.apply_log_entries()

        return AppendEntriesReply(
            term=self.current_term, success=True, match_index=self.last_log_index()
        )

    def handle_append_entries_reply(
        self, sender: str, reply: AppendEntriesReply
    ) -> None:
        if reply.term > self.current_term:
            self.current_term = reply.term
            self.role = NodeRole.FOLLOWER
            self.voted_for = None
            return

        if self.role == NodeRole.LEADER and reply.term == self.current_term:
            if reply.success:
                self.next_index[sender] = reply.match_index + 1
                self.match_index[sender] = reply.match_index
                self.check_and_update_commit_index()
            else:
                # Decrement next_index and retry next tick
                self.next_index[sender] = max(1, self.next_index[sender] - 1)

    def check_and_update_commit_index(self) -> None:
        # If there exists an N > commitIndex, a majority of matchIndex[i] >= N, and log[N].term == currentTerm
        for n in range(self.last_log_index(), self.commit_index, -1):
            if self.log[n - 1].term == self.current_term:
                count = 1  # Leader has the entry
                for peer in self.peers:
                    if self.match_index.get(peer, 0) >= n:
                        count += 1
                if count > (len(self.peers) + 1) // 2:
                    self.commit_index = n
                    self.apply_log_entries()
                    break

    def apply_log_entries(self) -> None:
        while self.last_applied < self.commit_index:
            self.last_applied += 1
            entry = self.log[self.last_applied - 1]
            if entry.command == "SET":
                self.state_machine[entry.key] = entry.value
            elif entry.command == "DEL":
                self.state_machine.pop(entry.key, None)

    def propose_command(self, command: str, key: str, value: Any) -> bool:
        if self.role != NodeRole.LEADER:
            return False
        entry = LogEntry(
            index=self.last_log_index() + 1,
            term=self.current_term,
            command=command,
            key=key,
            value=value,
        )
        self.log.append(entry)
        return True


class ClusterNetwork:
    """Simulates communication network with packet routing and network partitions."""

    def __init__(self, nodes: Dict[str, RaftNode]):
        self.nodes = nodes
        self.partitions: List[Set[str]] = [
            set(nodes.keys())
        ]  # Default: 1 partition containing all nodes
        self.msg_queue: List[Tuple[str, str, str, Any]] = []

    def set_partitions(self, partitions: List[Set[str]]) -> None:
        self.partitions = partitions

    def can_communicate(self, src: str, dst: str) -> bool:
        for part in self.partitions:
            if src in part and dst in part:
                return True
        return False

    def send_message(self, src: str, dst: str, msg_type: str, payload: Any) -> None:
        if self.can_communicate(src, dst):
            self.msg_queue.append((src, dst, msg_type, payload))

    def step(self) -> None:
        # Deliver pending messages
        current_queue = list(self.msg_queue)
        self.msg_queue.clear()

        for src, dst, msg_type, payload in current_queue:
            if not self.can_communicate(src, dst):
                continue
            target_node = self.nodes.get(dst)
            if not target_node:
                continue

            if msg_type == "RequestVote":
                reply = target_node.handle_request_vote(src, payload)
                self.send_message(dst, src, "RequestVoteReply", reply)
            elif msg_type == "RequestVoteReply":
                target_node.handle_request_vote_reply(src, payload)
            elif msg_type == "AppendEntries":
                reply = target_node.handle_append_entries(src, payload)
                self.send_message(dst, src, "AppendEntriesReply", reply)
            elif msg_type == "AppendEntriesReply":
                target_node.handle_append_entries_reply(src, payload)

        # Advance node clock ticks
        for node in self.nodes.values():
            node.tick(self)


def run_tests() -> None:
    node_ids = ["node1", "node2", "node3", "node4", "node5"]
    nodes = {nid: RaftNode(nid, [p for p in node_ids if p != nid]) for nid in node_ids}
    network = ClusterNetwork(nodes)

    # Test 1: Leader Election
    for _ in range(50):
        network.step()
        leaders = [n for n in nodes.values() if n.role == NodeRole.LEADER]
        if len(leaders) == 1:
            break

    leaders = [n for n in nodes.values() if n.role == NodeRole.LEADER]
    assert len(leaders) == 1, "Expected exactly 1 leader elected"
    leader = leaders[0]
    assert leader.current_term >= 1, "Leader must be at term >= 1"

    # Test 2: Log Replication & State Machine Application
    leader.propose_command("SET", "alpha", 123)
    for _ in range(30):
        network.step()

    for node in nodes.values():
        assert (
            node.state_machine.get("alpha") == 123
        ), f"Node {node.node_id} state machine missing committed key"
        assert (
            node.commit_index >= 1
        ), f"Node {node.node_id} failed to advance commitIndex"

    # Test 3: Network Partition: Minority {N1, N2} vs Majority {N3, N4, N5}
    part_minority = {"node1", "node2"}
    part_majority = {"node3", "node4", "node5"}
    network.set_partitions([part_minority, part_majority])

    # Run steps to stabilize partition
    for _ in range(60):
        network.step()

    maj_leaders = [
        nodes[nid] for nid in part_majority if nodes[nid].role == NodeRole.LEADER
    ]
    assert len(maj_leaders) == 1, "Majority partition must elect a leader"
    maj_leader = maj_leaders[0]

    # Propose in majority partition
    maj_leader.propose_command("SET", "beta", 999)
    for _ in range(30):
        network.step()

    for nid in part_majority:
        assert (
            nodes[nid].state_machine.get("beta") == 999
        ), f"Majority node {nid} failed to commit"

    # Test 4: Heal Partition and verify reconciliation
    network.set_partitions([set(node_ids)])
    for _ in range(60):
        network.step()

    for node in nodes.values():
        assert node.state_machine.get("alpha") == 123, f"Node {node.node_id} lost alpha"
        assert (
            node.state_machine.get("beta") == 999
        ), f"Node {node.node_id} failed to reconcile beta"

    print("[PASS] Distributed Raft Consensus Engine tests passed.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Distributed Raft Consensus Simulator")
    parser.add_argument("--test", action="store_true", help="Run automated test suite")
    parser.add_argument(
        "--nodes", type=int, default=5, help="Number of nodes in cluster"
    )
    args = parser.parse_args()

    if args.test:
        run_tests()
        return

    node_ids = [f"N{i+1}" for i in range(args.nodes)]
    nodes = {nid: RaftNode(nid, [p for p in node_ids if p != nid]) for nid in node_ids}
    network = ClusterNetwork(nodes)

    print("=================================================================")
    print(f"  Raft Consensus Engine ({args.nodes}-Node Cluster Simulation)")
    print("=================================================================\n")

    print("1. Running election phase...")
    for _ in range(40):
        network.step()
        leaders = [n for n in nodes.values() if n.role == NodeRole.LEADER]
        if leaders:
            break

    leaders = [n for n in nodes.values() if n.role == NodeRole.LEADER]
    leader = leaders[0] if leaders else None
    print(
        f"   Elected Leader: {leader.node_id if leader else 'None'} at Term {leader.current_term if leader else 0}"
    )
    for nid, node in nodes.items():
        print(
            f"   - {nid}: Role={node.role.value:<9} | Term={node.current_term} | CommitIdx={node.commit_index}"
        )

    if leader:
        print("\n2. Replicating commands (SET x=42, SET y=100)...")
        leader.propose_command("SET", "x", 42)
        leader.propose_command("SET", "y", 100)
        for _ in range(25):
            network.step()

        print(f"   Leader Commit Index: {leader.commit_index}")
        for nid, node in nodes.items():
            print(
                f"   - {nid}: StateMachine={node.state_machine} | LogEntries={len(node.log)}"
            )


if __name__ == "__main__":
    main()
