"""Check TAS replays using the viewer's rules for accepting moves."""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from sim.bridge import viewState
from sim.catalogue import campaignPaths
from sim.engine import Level


def replay(level, actions):
    state = level.home
    for i, action in enumerate(actions, 1):
        messages, recoil = [], []
        before = state
        if action not in "NESW":
            status, reason = "invalid", "Unknown direction"
        elif state.status == "won":
            status, reason = "extra", f"Already won on move {i - 1}"
        else:
            state = level.step(before, action, feedback=messages, trace=recoil)
            status = state.status
            if state == before and not recoil:
                status = "blocked"
                reason = messages[0] if messages else "No change after contact with the grill"
            elif status == "lost":
                reason = ("Player fell" if viewState(level, state)["playerLost"]
                          else "Sausage lost")
            elif status == "burned":
                reason = "Sausage burned"
            else:
                continue
        return dict(status=status, move=i, action=action, reason=reason,
                    before=before.toDict(), after=viewState(level, state))
    if state.status == "won":
        return dict(status="won")
    cooked = sum(h == 1 for link in state.sausages for h in link.heat)
    total = 4 * len(state.sausages)
    return dict(status="unfinished", after=state.toDict(),
                reason=f"Inputs ended with {cooked}/{total} sides cooked, puzzle still active")


def check(path, folder):
    source = folder / ("tas-" + path.name)
    row = dict(level=path.name, replay=source.name)
    if not source.is_file():
        return dict(row, status="missing", reason=source.name)
    try:
        doc = json.loads(source.read_text(encoding="utf8"))
        if doc["level"] != path.name or not isinstance(doc["actions"], str):
            raise ValueError("Expected matching level and an actions string")
    except (ValueError, KeyError, TypeError) as exc:
        return dict(row, status="invalid", reason=str(exc))
    actions = doc["actions"]
    return dict(row, total=len(actions), **replay(Level.load(path), actions))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--level", type=int, help="Only check this campaign number")
    parser.add_argument("--results", type=Path, default=root / "results/tas_results")
    parser.add_argument("--json", type=Path, help="Save detailed results with failure states")
    args = parser.parse_args()
    paths = [p for p in campaignPaths()
             if args.level is None or int(p.name[:2]) == args.level]
    if not paths:
        parser.error("Unknown campaign number")
    rows = [check(path, args.results) for path in paths]
    for row in rows:
        total = row.get("total", "-")
        step = f"{row.get('move', total)}/{total} {row.get('action', '')}"
        print(f"{row['level'][:-5]:26} {row['status']:10} {step:10} {row.get('reason', '')}".rstrip())
    counts = Counter(row["status"] for row in rows)
    print(f"\n{len(rows)} levels | " + " | ".join(f"{n} {s}" for s, n in counts.items()))
    if args.json:
        args.json.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
