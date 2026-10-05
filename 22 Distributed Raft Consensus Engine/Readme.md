# 22 Distributed Raft Consensus Engine

## Description

Simulates the Raft Distributed Consensus Protocol used by modern distributed databases (such as etcd and CockroachDB) for fault-tolerant state machine replication. Models node states (`Follower`, `Candidate`, `Leader`), randomized election timeouts, heartbeat intervals, term increments, log replication RPCs (`AppendEntries`), voting logic (`RequestVote`), commit index advances via majority quorums, state machine application, and network partitions with split-brain prevention and log reconciliation upon healing.

## Features

- Complete Raft state lifecycle: Follower, Candidate, and Leader transitions
- Randomized election timers preventing split-vote deadlocks
- Strict term monotonicity and candidate log up-to-date checks
- Multi-node log replication with `prevLogIndex` and `prevLogTerm` consistency verification
- Majority quorum commit index calculation ($N > \frac{\text{peers} + 1}{2}$)
- Key-Value state machine execution (`SET`, `DEL`)
- Network partition engine simulating isolated network segments and asymmetric message drops
- Partition healing and uncommitted log entry rollback / synchronization
- Embedded self-testing suite (`--test`)

## Tools Needed

- Python 3.8+ (no third-party dependencies required)

## How to Run

Run default 5-node cluster simulation:
```bash
python main.py
```

Run simulation with custom node count:
```bash
python main.py --nodes 7
```

Run test suite:
```bash
python main.py --test
```

## Usage / Examples

```text
$ python main.py
=================================================================
  Raft Consensus Engine (5-Node Cluster Simulation)
=================================================================

1. Running election phase...
   Elected Leader: N1 at Term 1
   - N1: Role=Leader    | Term=1 | CommitIdx=0
   - N2: Role=Follower  | Term=1 | CommitIdx=0
   - N3: Role=Follower  | Term=1 | CommitIdx=0
   - N4: Role=Follower  | Term=1 | CommitIdx=0
   - N5: Role=Follower  | Term=1 | CommitIdx=0

2. Replicating commands (SET x=42, SET y=100)...
   Leader Commit Index: 2
   - N1: StateMachine={'x': 42, 'y': 100} | LogEntries=2
   - N2: StateMachine={'x': 42, 'y': 100} | LogEntries=2
   - N3: StateMachine={'x': 42, 'y': 100} | LogEntries=2
   - N4: StateMachine={'x': 42, 'y': 100} | LogEntries=2
   - N5: StateMachine={'x': 42, 'y': 100} | LogEntries=2
```
