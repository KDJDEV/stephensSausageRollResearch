"""Convert numbered demos into puzzle-only replays in video chapter order."""

import json
from pathlib import Path
import re
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from sim.catalogue import campaignPaths

inputs = root / "TASInputs"
# Chapter number -> demo. These permutations each give exact simulator wins.
overrides = {4: "1-8", 5: "1-4", 6: "1-7", 7: "1-5", 8: "1-6",
             23: "2-10", 24: "2-7", 26: "2-8"}


def readMoves(path):
    keys = dict(North="N", South="S", East="E", West="W", Undo="U")
    return "".join(keys[line] for line in path.read_text().splitlines())


def puzzle(demo, timeline, frames):
    moves = readMoves(inputs / (demo + ".dem"))
    # The timing run used different solutions for three puzzles. Locate its
    # exit by the shared travel suffix when the opening doesn't match.
    start = timeline.find(moves[:20])
    if start < 0:
        anchor = timeline.index(moves[-24:])
        start = timeline.rindex("U", 0, anchor) - 1
    end = next(i for i in range(start + 1, len(frames))
               if frames[i] - frames[i - 1] > 90)
    # The published input totals identify the timed versions of these
    # three puzzles. The numbered demos contain different solutions.
    reference = {"2-4": 238, "3-2": 138, "5-7": 189}
    if demo in reference:
        if end - start != reference[demo]:
            raise ValueError(f"Unexpected timing interval for {demo}")
        moves = timeline[start:end]
    elif timeline.startswith(moves[:end-start], start) and end-start <= len(moves):
        moves = moves[:end-start]
    else:
        # Match the start of overworld travel without borrowing any inputs.
        cut = moves.rindex(timeline[end:end+12])
        if not timeline.startswith(moves[cut:], end):
            raise ValueError(f"Unmatched travel in {demo}")
        moves = moves[:cut]
    if moves[1:2] == "U":
        moves = moves[2:]
    if not moves or "U" in moves:
        raise ValueError(f"Unexpected inputs in {demo}")
    return moves


def main():
    chapters = re.findall(r"^\d+:\d+\s+(.+)$",
                          (inputs / "videoOrder.txt").read_text(encoding="utf-8-sig"), re.M)
    demos = sorted((p.stem for p in inputs.glob("*.dem")
                    if re.fullmatch(r"\d+-[1-9]\d*", p.stem)),
                   key=lambda name: tuple(map(int, name.split("-"))))
    rows = [line.split() for line in (inputs / "timings.txt").read_text().splitlines()]
    timeline = "".join(row[2][0] for row in rows)
    frames = [int(row[1]) for row in rows]
    output = root / "results/tas_results"
    records = {}
    for i, (name, path, default) in enumerate(zip(chapters, campaignPaths(), demos, strict=True), 1):
        if re.sub("[^a-z]", "", name.lower()) != path.stem[3:].replace("-", ""):
            raise ValueError(f"Chapter {name} does not match {path.name}")
        demo = overrides.get(i, default)
        records[demo] = dict(level=path.name, actions=puzzle(demo, timeline, frames))
    if set(records) != set(demos):
        raise ValueError("Each numbered demo must be used exactly once")
    output.mkdir(parents=True, exist_ok=True)
    for doc in records.values():
        (output / ("tas-" + doc["level"])).write_text(json.dumps(doc) + "\n", encoding="utf8")
    print(f"Imported {len(records)} replays")


if __name__ == "__main__":
    main()
