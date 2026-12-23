"""Bounded reachability checks for reconstructed boards. Never called by Gym."""

import sys, itertools, heapq, argparse, json
from pathlib import Path
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sim.engine import Level, D
from sim.catalogue import campaignPaths


def search(params):
    path, cap, mode = params
    board = Level.load(path)
    best = 0

    def distance(a, b):
        return abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])

    @lru_cache(maxsize=8192)
    def near(p):
        return min(distance(p, q) for q in board.grills)

    def score(s, depth):
        nonlocal best
        done = 0
        dist = 0
        targets = []
        for b in s.sausages:
            heat = sum(b.heat)
            done += heat
            if heat != 4:
                for p in b.cells():
                    dist += near(p)
                    targets.append(distance(p, s.pos))
        best = max(best, done)
        if not targets:
            return -5000 + distance(s.pos, board.dockPos) * 6 + depth * 0.35
        if mode == 1:
            return depth - done * 30
        return depth * 0.25 - done * 60 + dist * 3 + min(targets) * 2

    seen = {board.home}
    q = [(0, 0, 0, board.home)]
    keys = itertools.count()

    def report(result, length=None):
        return dict(
            order=board.data["order"],
            name=board.name,
            result=result,
            states=len(seen),
            length=length,
            mostCooked=best,
            total=4 * len(board.home.sausages),
        )

    while q and len(seen) < cap:
        _, _, depth, state = heapq.heappop(q)
        for action in D:
            s = board.step(state, action)
            if s.status == "won":
                best = 4 * len(board.home.sausages)
                return report("won", depth + 1)
            if s.status != "playing" or s in seen:
                continue
            seen.add(s)
            heapq.heappush(q, (score(s, depth + 1), next(keys), depth + 1, s))
    return report("limit" if q else "exhausted")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=18000)
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--mode", type=int, default=0)
    parser.add_argument("orders", nargs="*", type=int)
    args = parser.parse_args()
    paths = [
        p
        for p in campaignPaths()[16:]
        if not args.orders or int(p.name[:2]) in args.orders
    ]
    with ProcessPoolExecutor(max_workers=args.jobs) as workers:
        for record in workers.map(search, [(p, args.limit, args.mode) for p in paths]):
            print(json.dumps(record), flush=True)
