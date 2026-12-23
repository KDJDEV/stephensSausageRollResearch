"""Check for a winning state on five boards without full run comparisons.
This offline diagnostic reads the level files only. It doesn't record paths.
"""
from pathlib import Path
import heapq
import itertools
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sim.engine import D, Level
from sim.catalogue import campaignPaths
from tools.reachability import check


def distance(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def checkLarge(level, depthWeight, limit=650000):
    """Use a stronger search bias for large boards. No optimality guarantee."""
    def score(state):
        remaining = [s for s in state.sausages if sum(s.heat) < 4]
        if not remaining:
            return 3 * distance(state.pos, level.home.pos) - 240
        approach = min(distance(state.pos, s.pos) for s in remaining)
        gaps = sum(min(distance(p, s.pos) for p in level.grills) for s in remaining)
        cooked = sum(sum(s.heat) for s in state.sausages)
        return 2 * gaps + approach - 9 * cooked

    queue = [(0, 0, 0, level.home)]
    seen = {level.home}
    ids = itertools.count()
    while queue and len(seen) < limit:
        _, _, depth, state = heapq.heappop(queue)
        for action in D:
            child = level.step(state, action)
            if child in seen:
                continue
            if child.status == "won":
                return depth + 1, len(seen)
            if child.status != "playing":
                continue
            seen.add(child)
            rank = score(child) + depthWeight * depth
            heapq.heappush(queue, (rank, next(ids), depth + 1, child))
    return None, len(seen)


if __name__ == "__main__":
    paths = campaignPaths()
    for order in [18, 21, 22, 23, 26]:
        level = Level.load(paths[order-1])
        if order in (18, 21):
            length, visited = check(level, 140000)
        else:
            length, visited = checkLarge(level, .06 if order == 22 else .003)
        print(level.name, length, "steps,", visited, "states seen before win" if length
              else "states seen without a win", flush=True)
        if length is None:
            sys.exit("Win unconfirmed within budget")
