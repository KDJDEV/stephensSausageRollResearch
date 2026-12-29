"""Regression coverage for recording-derived layouts and movement rules."""
import json
import pytest

from sim.catalogue import campaignPaths
from sim.engine import Level, levelsDir

paths = {int(path.name[:2]): path for path in campaignPaths()}


@pytest.mark.parametrize("number", [20, 28, 29, 30, 32, 36, 38, 39, 41, 42, 45, 47, 48, 49, 51, 53, 54, 55, 56, 57, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71])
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
        assert state.status == ("won" if step == len(actions) else "playing"), step
