"""Standalone verification only. Returns a length, never exports a solution."""

from pathlib import Path
import heapq, itertools, sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sim.engine import D, Level, levelsDir


def check(level, limit=350000):
    # Prioritize heat for this smoke test. Neither Gym nor the simulator
    # imports this checker. The reported length is not a shortest path.
    queue = [(0, 0, level.home, 0)]
    seen = {level.home}
    ids = itertools.count()
    while queue and len(seen) < limit:
        _, _, s, n = heapq.heappop(queue)
        for action in D:
            after = level.step(s, action)
            if after in seen:
                continue
            if after.status == "won":
                return n + 1, len(seen)
            if after.status != "playing":
                continue
            seen.add(after)
            heat = sum(sum(b.heat) for b in after.sausages)
            heapq.heappush(queue, (n - heat * 22, next(ids), after, n + 1))
    return None, len(seen)


if __name__ == "__main__":
    failed = []
    for path in sorted(levelsDir.glob("[0-9][0-9]-*.json")):
        level = Level.load(path)
        length, count = check(level)
        if length is None:
            failed.append(path.name)
        print(
            f'{level.name:22} {count:8} states   {length or "no witness"}', flush=True
        )
    if failed:
        sys.exit("Reachability unconfirmed for " + ", ".join(failed))
