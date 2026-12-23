"""Exercise the same JSON view for live moves, replay and initial state."""

import json
import pytest
from sim.bridge import dispatch
from sim.engine import Level, State


def move(board, key):
    level = Level(board)
    request = dict(level=board, state=level.home.toDict(), action=key)
    replay = json.loads(dispatch(json.dumps(request)))
    live = json.loads(dispatch(json.dumps(dict(request, explain=True))))["state"]
    assert replay == live
    assert State.read(live) == level.step(level.home, key)
    return live


@pytest.mark.parametrize("onDeck", [True, False])
def testLostSausageLeavesPlayerStanding(onDeck):
    board = dict(
        name="Bank",
        terrain=[[0, 0, 0], [2, 0, 0]],
        grills=[],
        player=dict(pos=[0, 0, 0], facing="E"),
        sausages=[dict(pos=[2, 0, 0], axis="Y")],
    )
    if onDeck:
        board["platforms"] = [dict(kind="floating", cells=[[1, 0, 0]])]
    else:
        board["terrain"].append([1, 0, 0])
    result = move(board, "E")
    assert result["status"] == "lost" and result["sausages"][0]["lost"]
    assert result["pos"] == [1, 0, 0] and result["playerLost"] is False


def testRiderAndSausageFallTogether():
    board = dict(
        name="Roll off",
        terrain=[[0, 0, 0]],
        grills=[],
        player=dict(pos=[0, 0, 1], facing="E"),
        sausages=[dict(pos=[0, 0, 0], axis="Y")],
    )
    result = move(board, "E")
    assert result["status"] == "lost" and result["sausages"][0]["lost"]
    assert result["playerLost"] is True


def testSinkingPlatformDropsOnlyPlayer():
    board = dict(
        name="Island",
        world=7,
        terrain=[[3, 0, 0]],
        grills=[],
        platforms=[dict(kind="floating", rigid=True, cells=[[0, 0, 0]])],
        player=dict(pos=[0, 0, 0], facing="E"),
        sausages=[dict(pos=[3, 0, 0], axis="Y")],
    )
    result = json.loads(dispatch(json.dumps(dict(level=board))))
    assert result["playerLost"] and result["platforms"][0]["sunk"]
    assert not result["sausages"][0]["lost"]
