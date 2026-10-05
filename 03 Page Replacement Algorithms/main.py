"""Page Replacement Algorithms simulator: FIFO, LRU, LFU, Optimal."""

import argparse
from collections import OrderedDict, defaultdict
from dataclasses import dataclass
from typing import List, Tuple

# ponytail: Clock / second-chance algorithm omitted; add when hardware reference-bit simulation needed.


@dataclass
class SimResult:
    algorithm: str
    frames_count: int
    references: List[int]
    faults: int
    hits: int
    history: List[Tuple[int, bool, List[int]]]  # (page, is_hit, current_frames)

    @property
    def hit_ratio(self) -> float:
        total = self.faults + self.hits
        return (self.hits / total) if total else 0.0

    @property
    def miss_ratio(self) -> float:
        return 1.0 - self.hit_ratio


def run_fifo(pages: List[int], frames_count: int) -> SimResult:
    frames: List[int] = []
    faults = 0
    hits = 0
    history = []

    for p in pages:
        if p in frames:
            hits += 1
            history.append((p, True, list(frames)))
        else:
            faults += 1
            if len(frames) < frames_count:
                frames.append(p)
            else:
                frames.pop(0)
                frames.append(p)
            history.append((p, False, list(frames)))
    return SimResult("FIFO", frames_count, pages, faults, hits, history)


def run_lru(pages: List[int], frames_count: int) -> SimResult:
    # OrderedDict maintains LRU order: least recent at front, most recent at back
    cache: OrderedDict[int, None] = OrderedDict()
    faults = 0
    hits = 0
    history = []

    for p in pages:
        if p in cache:
            hits += 1
            cache.move_to_end(p)
            history.append((p, True, list(cache.keys())))
        else:
            faults += 1
            if len(cache) >= frames_count:
                cache.popitem(last=False)
            cache[p] = None
            history.append((p, False, list(cache.keys())))
    return SimResult("LRU", frames_count, pages, faults, hits, history)


def run_lfu(pages: List[int], frames_count: int) -> SimResult:
    # Tracks frequency and arrival order for tiebreak
    frames: List[int] = []
    freq: defaultdict[int, int] = defaultdict(int)
    arrival: dict[int, int] = {}
    time = 0
    faults = 0
    hits = 0
    history = []

    for p in pages:
        time += 1
        freq[p] += 1
        if p in frames:
            hits += 1
            history.append((p, True, list(frames)))
        else:
            faults += 1
            if len(frames) < frames_count:
                frames.append(p)
                arrival[p] = time
            else:
                # Evict minimum freq; break ties with earliest arrival
                victim = min(frames, key=lambda x: (freq[x], arrival[x]))
                frames.remove(victim)
                frames.append(p)
                arrival[p] = time
            history.append((p, False, list(frames)))
    return SimResult("LFU", frames_count, pages, faults, hits, history)


def run_optimal(pages: List[int], frames_count: int) -> SimResult:
    frames: List[int] = []
    faults = 0
    hits = 0
    history = []

    for idx, p in enumerate(pages):
        if p in frames:
            hits += 1
            history.append((p, True, list(frames)))
        else:
            faults += 1
            if len(frames) < frames_count:
                frames.append(p)
            else:
                future = pages[idx + 1 :]
                furthest_page = None
                furthest_idx = -1
                for f in frames:
                    if f not in future:
                        furthest_page = f
                        break
                    next_use = future.index(f)
                    if next_use > furthest_idx:
                        furthest_idx = next_use
                        furthest_page = f
                frames.remove(furthest_page)
                frames.append(p)
            history.append((p, False, list(frames)))
    return SimResult("Optimal", frames_count, pages, faults, hits, history)


def print_summary(res: SimResult) -> None:
    print(f"\n--- {res.algorithm} (Frames: {res.frames_count}) ---")
    print(f"Total References : {len(res.references)}")
    print(f"Page Faults      : {res.faults}")
    print(f"Page Hits        : {res.hits}")
    print(f"Hit Ratio        : {res.hit_ratio * 100:.2f}%")
    print(f"Miss Ratio       : {res.miss_ratio * 100:.2f}%")


def print_trace(res: SimResult) -> None:
    print(f"\nTrace Table ({res.algorithm}):")
    print("Ref | " + " | ".join(f"F{i}" for i in range(res.frames_count)) + " | Status")
    print("-" * (6 + res.frames_count * 5 + 9))
    for p, is_hit, f_state in res.history:
        padded = [
            str(f_state[i]) if i < len(f_state) else "-"
            for i in range(res.frames_count)
        ]
        status = "HIT " if is_hit else "MISS"
        print(f" {p:<2} | " + " | ".join(f"{v:<2}" for v in padded) + f" | {status}")


def run_tests() -> None:
    # Standard textbook sequence: 7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1
    stream = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]
    fifo_res = run_fifo(stream, 3)
    assert fifo_res.faults == 15, f"Expected 15 FIFO faults, got {fifo_res.faults}"

    lru_res = run_lru(stream, 3)
    assert lru_res.faults == 12, f"Expected 12 LRU faults, got {lru_res.faults}"

    opt_res = run_optimal(stream, 3)
    assert opt_res.faults == 9, f"Expected 9 Optimal faults, got {opt_res.faults}"

    lfu_res = run_lfu([1, 2, 3, 4, 2, 1, 5], 3)
    assert lfu_res.faults == 6, f"LFU fault count unexpected: {lfu_res.faults}"

    print("[PASS] Page Replacement tests passed.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Page Replacement Simulator")
    parser.add_argument(
        "--algo", choices=["fifo", "lru", "lfu", "opt", "all"], default="all"
    )
    parser.add_argument("--frames", type=int, default=3)
    parser.add_argument(
        "--pages", type=str, default="7,0,1,2,0,3,0,4,2,3,0,3,2,1,2,0,1,7,0,1"
    )
    parser.add_argument("--trace", action="store_true")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()

    if args.test:
        run_tests()
        return

    pages = [int(x.strip()) for x in args.pages.split(",")]
    algos = {
        "fifo": run_fifo,
        "lru": run_lru,
        "lfu": run_lfu,
        "opt": run_optimal,
    }

    selected = algos.keys() if args.algo == "all" else [args.algo]
    for name in selected:
        res = algos[name](pages, args.frames)
        print_summary(res)
        if args.trace:
            print_trace(res)


if __name__ == "__main__":
    main()
