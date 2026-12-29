"""Single-agent MCTS over the deterministic kernel, checked through GrillEnv.

Duplicate detection: every physical State is stored once. The search tree is a
spanning tree of the state graph, so a transposition is never expanded twice.
All discovered edges are kept, and the reported solution is the shortest path
through them (not necessarily the shortest path in the puzzle).

Pruning (sound, no solvable branch is removed):
  * moves that leave the state unchanged
  * burned or lost successors
  * exhausted subtrees: nodes with no unexpanded descendant left

Two modes:
  uct     textbook baseline. Sparse win reward and random rollouts.
  guided  no rollouts. Children are scored by a level-independent heuristic
          plus a count-based novelty bonus.

Independent root searches can run in parallel with --workers.

Usage:  python -m sim.mcts --worlds 1 2 --mode guided --workers 4
"""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import gc
import json
import math
import multiprocessing
import random
import time
from collections import deque
from pathlib import Path

from .catalogue import campaignPaths
from .engine import D, Level
from .env import GrillEnv
from .tas import tasInputs

actions = tuple(D)  # N, E, S, W: the same order as GrillEnv's action space
_parallelStopEvent = None


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


class Heuristic:
    """Value in [0, 1] from the state and the board. No replay or level names."""

    def __init__(self, level):
        self.level = level
        self.grills = frozenset(level.grills)
        self.near = {}

    def grillDistance(self, p, grills):
        key = p[:2], grills
        if key not in self.near:
            self.near[key] = min(
                (manhattan(p, g) for g in grills), default=math.inf
            )
        return self.near[key]

    def __call__(self, s):
        cooked, gap, approach, todo = 0, 0.0, 99, 0
        grills = self.grills | frozenset(
            p for platform in s.platforms if not platform.sunk for p in platform.hot
        )
        for b in s.sausages:
            done = sum(b.heat)
            cooked += done
            if done < 4:
                todo += 1
                a, c = b.cells()
                gap += math.exp(
                    -(self.grillDistance(a, grills) + self.grillDistance(c, grills))
                    / 8
                )
                approach = min(approach, manhattan(s.pos, a), manhattan(s.pos, c))
        if not todo:
            home = manhattan(s.pos, self.level.dockPos)
            return 0.85 + 0.14 * math.exp(-home / 6)
        return (
            0.65 * cooked / (4 * len(s.sausages))
            + 0.12 * gap / todo
            + 0.08 * math.exp(-approach / 4)
        )


class Node:
    __slots__ = ("state", "parent", "action", "kids", "edges", "n", "total", "best", "dead")

    def __init__(self, state, parent=None, action=None, value=0.0):
        self.state, self.parent, self.action = state, parent, action
        self.kids = None  # None until expanded
        self.edges = ()  # every (action, node) successor, duplicates included
        self.n, self.total, self.best = 1, value, value
        self.dead = False


class MCTS:
    def __init__(self, level, mode="guided", seed=0, c=None, rollout=40, novelty=0.3):
        if mode not in ("uct", "guided"):
            raise ValueError("mode must be uct or guided")
        self.level, self.mode = level, mode
        self.rng = random.Random(seed)
        self.c = c if c is not None else (1.4 if mode == "uct" else 0.15)
        self.rollout, self.novelty = rollout, novelty
        self.h = Heuristic(level)
        self.counts = {}
        self.root = Node(level.home)
        self.table = {level.home: self.root}
        self.goals = {}  # winning state -> node
        self.pruned = dict(noop=0, fatal=0, duplicate=0, exhausted=0)
        self.iterations = 0

    def select(self):
        node = self.root
        while node.kids is not None:
            log = math.log(node.n)
            best, choice = -1e18, None
            for kid in node.kids:
                if kid.dead:
                    continue
                q = kid.total / kid.n
                if self.mode == "guided":
                    q = 0.5 * q + 0.5 * kid.best
                score = q + self.c * math.sqrt(log / kid.n) + 1e-9 * self.rng.random()
                if score > best:
                    best, choice = score, kid
            node = choice
        return node

    def evaluate(self, state):
        if self.mode == "uct":
            return 0.0  # the rollout from the parent supplies the signal
        key = state.sausages
        seen = self.counts.get(key, 0)
        self.counts[key] = seen + 1
        return self.h(state) + self.novelty / math.sqrt(1 + seen)

    def simulate(self, state):
        step = self.level.step
        for _ in range(self.rollout):
            state = step(state, self.rng.choice(actions))
            if state.status != "playing":
                return float(state.status == "won")
        return 0.0

    def expand(self, node):
        node.kids, edges = [], []
        for a in actions:
            after = self.level.step(node.state, a)
            if after == node.state:
                self.pruned["noop"] += 1
                continue
            if after.status in ("burned", "lost"):
                self.pruned["fatal"] += 1
                continue
            known = self.table.get(after)
            if known is not None:
                self.pruned["duplicate"] += 1
                edges.append((a, known))
                continue
            won = after.status == "won"
            child = Node(after, node, a, 1.0 if won else self.evaluate(after))
            self.table[after] = child
            edges.append((a, child))
            if won:
                child.dead = True
                self.goals[after] = child
            else:
                node.kids.append(child)
        node.edges = tuple(edges)

    def backup(self, node, value):
        while node is not None:
            node.n += 1
            node.total += value
            node.best = max(node.best, value)
            node = node.parent

    def close(self, node):
        while node is not None and all(k.dead for k in node.kids):
            node.dead = True
            self.pruned["exhausted"] += 1
            node = node.parent

    def iterate(self):
        self.iterations += 1
        leaf = self.select()
        self.expand(leaf)
        won = any(n.state.status == "won" for _, n in leaf.edges)
        if won:
            value = 1.0
        elif self.mode == "uct":
            value = self.simulate(leaf.state)
        else:
            value = max((k.best for k in leaf.kids), default=0.0)
        self.backup(leaf, value)
        self.close(leaf)

    def shortest(self, target=None):
        """Shortest discovered route to target, or to any win if none is given."""
        back = {self.root: None}
        queue = deque([self.root])
        while queue:
            node = queue.popleft()
            for a, child in node.edges:
                if child in back:
                    continue
                back[child] = node, a
                if child is target if target else child.state.status == "won":
                    path = []
                    while back[child]:
                        child, a = back[child]
                        path.append(a)
                    return "".join(reversed(path))
                queue.append(child)
        return None

    def search(self, maxStates=300_000, maxSeconds=240.0, stopEvent=None):
        """Stop at the first win, a proof of no win, or a budget."""
        start = time.perf_counter()
        while (
            not self.goals
            and not self.root.dead
            and (stopEvent is None or not stopEvent.is_set())
        ):
            self.iterate()
            if len(self.table) >= maxStates:
                break
            if not self.iterations % 256:
                elapsed = time.perf_counter() - start
                if not self.iterations % 8192:
                    print(
                        f"  {self.level.name}: {len(self.table):,} states, {elapsed:.0f}s",
                        flush=True,
                    )
                if elapsed > maxSeconds:
                    break
        first = None
        if self.goals:
            node, path = next(iter(self.goals.values())), []
            while node.parent is not None:
                path.append(node.action)
                node = node.parent
            first = "".join(reversed(path))
        outcome = "won" if first else "exhausted" if self.root.dead else "budget"
        def progress(s):
            return sum(sum(b.heat) for b in s.sausages), self.h(s)

        closest = max(self.table, key=progress)
        cooked = progress(closest)[0]
        return dict(
            outcome=outcome,
            actions=self.shortest() if first else None,
            partial=None if first else self.shortest(self.table[closest]),
            firstPathLength=len(first) if first else None,
            states=len(self.table),
            iterations=self.iterations,
            bestCooked=f"{cooked}/{4 * len(self.level.home.sausages)}",
            seconds=round(time.perf_counter() - start, 2),
            pruned=self.pruned,
        )


def _initParallelWorker(stopEvent):
    global _parallelStopEvent
    _parallelStopEvent = stopEvent


def _parallelWorker(payload):
    data, mode, seed, c, rollout, novelty, maxStates, maxSeconds = payload
    solver = MCTS(
        Level(data), mode=mode, seed=seed, c=c, rollout=rollout, novelty=novelty
    )
    result = solver.search(maxStates, maxSeconds, stopEvent=_parallelStopEvent)
    if result["actions"] and verify(solver.level, result["actions"]):
        _parallelStopEvent.set()
    return seed, result


def parallelSearch(
    level,
    mode="guided",
    workers=2,
    seed=0,
    c=None,
    rollout=40,
    novelty=0.3,
    maxStates=300_000,
    maxSeconds=240.0,
):
    """Run independent root searches; aggregate work and return the best result.

    Each worker gets its own tree and seed. A found win signals other workers
    to stop; reported state and iteration totals sum worker-local work, including
    states duplicated between trees.
    """
    if type(workers) is not int or workers < 1:
        raise ValueError("workers must be a positive integer")
    if workers == 1:
        return MCTS(
            level, mode=mode, seed=seed, c=c, rollout=rollout, novelty=novelty
        ).search(maxStates, maxSeconds)

    start = time.perf_counter()
    context = multiprocessing.get_context()
    stopEvent = context.Event()
    payloads = [
        (
            level.data,
            mode,
            seed + i,
            c,
            rollout,
            novelty,
            maxStates,
            maxSeconds,
        )
        for i in range(workers)
    ]
    with ProcessPoolExecutor(
        max_workers=workers,
        mp_context=context,
        initializer=_initParallelWorker,
        initargs=(stopEvent,),
    ) as pool:
        futures = [pool.submit(_parallelWorker, payload) for payload in payloads]
        completed = [future.result() for future in as_completed(futures)]

    winners = [
        (workerSeed, result)
        for workerSeed, result in completed
        if result["actions"] and verify(level, result["actions"])
    ]
    if winners:
        workerSeed, best = min(
            winners, key=lambda item: (len(item[1]["actions"]), item[0])
        )
        outcome = "won"
    else:
        def score(item):
            result = item[1]
            cooked, total = map(int, result["bestCooked"].split("/"))
            return cooked / total, result["states"], item[0]

        workerSeed, best = max(completed, key=score)
        outcome = (
            "exhausted"
            if all(result["outcome"] == "exhausted" for _, result in completed)
            else "budget"
        )

    pruned = {
        key: sum(result["pruned"][key] for _, result in completed)
        for key in best["pruned"]
    }
    actionsFound = best["actions"] if winners else None
    combined = dict(
        outcome=outcome,
        actions=actionsFound,
        partial=None if winners else best["partial"],
        firstPathLength=len(actionsFound) if actionsFound else None,
        states=sum(result["states"] for _, result in completed),
        iterations=sum(result["iterations"] for _, result in completed),
        bestCooked=best["bestCooked"],
        seconds=round(time.perf_counter() - start, 2),
        pruned=pruned,
        workers=workers,
    )
    if winners:
        combined["verified"] = True
    return combined


def bfs(level, maxStates=2_000_000, maxSeconds=120.0):
    """Exhaustive reference: shortest route, if it fits in budget."""
    start = time.perf_counter()
    lastReport = 0.0
    parents = {level.home: None}
    frontier, depth = [level.home], 0
    while frontier:
        depth += 1
        following = []
        for i, s in enumerate(frontier):
            for a in actions:
                after = level.step(s, a)
                if after.status == "won":
                    route = [a]
                    current = s
                    while parents[current] is not None:
                        current, previousAction = parents[current]
                        route.append(previousAction)
                    route.reverse()
                    return dict(
                        optimal=depth,
                        actions="".join(route),
                        states=len(parents),
                        seconds=round(time.perf_counter() - start, 2),
                    )
                if after.status != "playing" or after in parents:
                    continue
                parents[after] = (s, a)
                following.append(after)
            if len(parents) >= maxStates:
                # Every depth below this one was checked completely.
                return dict(
                    optimal=None,
                    actions=None,
                    atLeast=depth,
                    states=len(parents),
                    seconds=round(time.perf_counter() - start, 2),
                )
            if not i % 512:
                elapsed = time.perf_counter() - start
                if elapsed - lastReport >= 10.0:
                    print(
                        f"  {level.name}: depth {depth}, {len(parents):,} states, "
                        f"{len(frontier):,} in frontier, {elapsed:.1f}s",
                        flush=True,
                    )
                    lastReport = elapsed
                if elapsed > maxSeconds:
                    return dict(
                        optimal=None,
                        actions=None,
                        atLeast=depth,
                        states=len(parents),
                        seconds=round(elapsed, 2),
                    )
        frontier = following
    return dict(
        optimal=None,
        actions=None,
        unsolvable=True,
        states=len(parents),
        seconds=round(time.perf_counter() - start, 2),
    )


def verify(path, sequence):
    """Replay through the public Gymnasium interface."""
    env = GrillEnv(levels=[path], maxSteps=len(sequence) + 1)
    env.reset(seed=0)
    for i, a in enumerate(sequence):
        _, reward, terminated, truncated, info = env.step(actions.index(a))
        if terminated or truncated:
            break
    env.close()
    return (
        i == len(sequence) - 1
        and reward == 1.0
        and info["episode"]["outcome"] == "won"
        and info["episode"]["moves"] == len(sequence)
    )


def compare(log, worlds, orders=None):
    """Print logged move counts beside the TAS input counts."""
    if not log.exists():
        return
    rows = [json.loads(x) for x in log.read_text().splitlines()]
    print(f"\n{'level':26}{'TAS':>5}{'found':>7}{'diff':>6}")
    for r in sorted(rows, key=lambda r: r["order"]):
        if r["world"] not in worlds or (orders and r["order"] not in orders):
            continue
        tas = tasInputs.get(r["name"])
        found = r.get("moves", r.get("optimal"))
        diff = f"{found - tas:+d}" if found and tas else ""
        label = f"{r['order']:2} {r['name']}"
        print(f"{label:26}{tas or '-':>5}{found or '-':>7}{diff:>6}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--worlds", type=int, nargs="+", default=[1, 2])
    parser.add_argument("--orders", type=int, nargs="+", help="only these level numbers")
    parser.add_argument("--mode", choices=("uct", "guided", "bfs"), default="guided")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--workers", type=int, default=1, help="independent parallel search trees")
    parser.add_argument("--max-states", type=int, default=300_000)
    parser.add_argument("--seconds", type=float, default=240.0)
    parser.add_argument("--out", default="results/mcts_results")
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers must be positive")
    if args.mode == "bfs" and args.workers != 1:
        parser.error("--workers is only supported for UCT and guided MCTS")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    workerTag = f"-workers{args.workers}" if args.workers > 1 else ""
    runTag = f"{args.mode}-seed{args.seed}{workerTag}"
    log = out / f"{runTag}.jsonl"
    for world in args.worlds:
        for path in campaignPaths(world):
            order = int(path.name[:2])
            if args.orders and order not in args.orders:
                continue
            replayPath = out / f"{runTag}-{path.stem}.json"
            if replayPath.exists():
                continue
            level = Level.load(path)
            if args.mode == "bfs":
                result = bfs(level, args.max_states, args.seconds)
            elif args.workers > 1:
                result = parallelSearch(
                    level,
                    mode=args.mode,
                    workers=args.workers,
                    seed=args.seed,
                    maxStates=args.max_states,
                    maxSeconds=args.seconds,
                )
            else:
                solver = MCTS(level, args.mode, args.seed)
                result = solver.search(args.max_states, args.seconds)
                del solver
            if result.get("actions"):
                result["moves"] = len(result["actions"])
                result["verified"] = verify(path, result["actions"])
                replay = dict(
                    level=path.name,
                    actions=result["actions"],
                    seconds=result["seconds"],
                )
                replayPath.write_text(json.dumps(replay))
            elif args.mode != "bfs" and result["partial"]:  # closest approach, not a solution
                replay = dict(
                    level=path.name,
                    actions=result["partial"],
                    cooked=result["bestCooked"],
                    seconds=result["seconds"],
                )
                name = f"{runTag}-{path.stem}-partial.json"
                (out / name).write_text(json.dumps(replay))
            row = dict(world=world, order=order, file=path.name, name=level.name, tas=tasInputs.get(level.name), **result)
            rows = []
            if log.exists():
                for line in log.read_text().splitlines():
                    previous = json.loads(line)
                    if previous.get("file") != path.name:
                        rows.append(previous)
            rows.append(row)
            log.write_text("\n".join(json.dumps(item) for item in rows) + "\n")
            brief = {k: v for k, v in row.items() if k not in ("actions", "partial", "pruned", "file")}
            print(brief, flush=True)
            gc.collect()
    compare(log, args.worlds, args.orders)


if __name__ == "__main__":
    main()