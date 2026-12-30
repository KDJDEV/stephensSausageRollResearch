"""Regression coverage for recording-derived layouts and movement rules."""
import csv
import json
import pytest

from sim.catalogue import campaignPaths
from sim.engine import Level, levelsDir

paths = {int(path.name[:2]): path for path in campaignPaths()}


@pytest.mark.parametrize("number", sorted(paths))
def test_tas_win(number):
    path = paths[number]
    replay = levelsDir.parent / "results" / "tas_results" / ("tas-" + path.name)
    if not replay.exists():
        pytest.skip("Run tools/importTas.py to generate the TAS inputs")
    actions = json.loads(replay.read_text(encoding="utf8"))["actions"]
    level = Level.load(path)
    state = level.home
    for step, action in enumerate(actions, 1):
        before = state
        recoil = []
        state = level.step(state, action, trace=recoil)
        assert state != before or recoil, step
        level.validate(state)
        if number == 86 and step in (385, len(actions)):
            # The bottom table straddles the shore. The rear wall stops
            # the other seven in the same column as the base moves on.
            stack = sorted(state.platforms, key=lambda deck: deck.cells[0][2])
            assert all(not deck.sunk for deck in stack)
            assert stack[0].cells[0] == (-2, -21, 2)
            assert [deck.cells[0] for deck in stack[1:]] == [
                (-2, -22, z) for z in range(4, 17, 2)
            ]
        assert state.status == ("won" if step == len(actions) else "playing"), step


def test_timed_inputs():
    root = levelsDir.parent
    timings = (root / "TASInputs" / "timings.txt").read_text().splitlines()
    timeline = "".join(row.split()[2][0] for row in timings)
    with (root / "docs" / "tas-counts.csv").open(newline="") as stream:
        for path, row in zip(paths.values(), csv.DictReader(stream), strict=True):
            assert row["level"] == path.name
            replay = root / "results" / "tas_results" / ("tas-" + path.name)
            moves = json.loads(replay.read_text(encoding="utf8"))["actions"]
            assert len(moves) == int(row["puzzle_moves"])
            start = timeline.index(moves)
            opener = 2 if start and timeline[start - 1] == "U" else 0
            assert len(moves) + opener == int(row["timed_inputs"]), path.name
