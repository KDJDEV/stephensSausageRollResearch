"""Movie-derived positions and separate unit tests for inferred rigid supports."""

from dataclasses import replace
from pathlib import Path
import json
import pytest
from sim.engine import Level, Link, Game, State, D
from sim.env import GrillEnv
from sim.replay import run
from sim.catalogue import campaignPaths

root = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("file", ["great-tower", "sea-dragon", "wobblecliff"])
def testMotionCheckpoints(file):
    path = root / "replays" / (file + ".json")
    states = list(run(path))
    assert all(a != b for a, b in zip(states, states[1:]))
    for move, time, pos, facing, *anchors in json.loads(path.read_text())[
        "checkpoints"
    ]:
        s = states[move]
        assert (s.pos, s.facing) == (tuple(pos), facing), time
        assert [list(b.pos) for b in s.sausages] == anchors, time
        assert s.status == "playing"


def testSplitWithoutCascadingAcceleration():
    g = Game(Level.load(campaignPaths()[19]))
    before = g.state
    first = g.step("N")
    second = g.step("W")
    for i, (a, b, c) in enumerate(
        zip(before.sausages, first.sausages, second.sausages)
    ):
        travel = 1 if i < 2 else 2
        assert a.pos[0] - b.pos[0] == b.pos[0] - c.pos[0] == travel
        assert b.pos[2] == a.pos[2] and c.pos[2] == b.pos[2] - (i >= 2)
        assert b.down == int(i < 2) and c.down == 0
    assert g.undo() == first and g.undo() == before


def testSeaDragonTransfer():
    start, end = run(root / "replays/sea-dragon.json")
    a, b = start.platforms[0], end.platforms[0]
    assert b == a.moved((-2, 0, 0)) and len(b.hot) == 4
    assert start.sausages[0].pos == (-2, -3, 0)
    assert end.sausages[1].pos == (-4, -3, 0)
    assert (-2, -3, 1) in a.blocks and (-4, -3, 1) in b.blocks
    assert all(
        x.down != y.down and x.heat == y.heat
        for x, y in zip(start.sausages, end.sausages)
    )
    assert State.read(end.serialize()) == end
    level = Level.load(campaignPaths()[59])
    level.validate(end)
    env = GrillEnv(levels=[level])
    obs, _ = env.reset()
    rows = obs["entities"]
    assert sum(rows[:, 0] == 13) == len(a.blocks)
    assert sum(rows[rows[:, 0] == 10, 7]) == 4


def testIndependentTables():
    g = Game(Level.load(campaignPaths()[85]))
    a = g.state
    b = g.replay("EWWWWWSN")[-1]
    assert b.platforms[0] == a.platforms[0].moved(D["N"])
    assert b.platforms[1:] == a.platforms[1:]
    assert b.sausages[1] == a.sausages[1].moved(D["N"])
    assert len(b.platforms) == 8
    assert g.undo().platforms == a.platforms


def rig(wall=False):
    return Level(
        dict(
            name="Two-piece rig",
            terrain=[[x, 0, 0] for x in range(7)],
            grills=[],
            player=dict(pos=[0, 0, 0], facing="E"),
            walls=[[5, 0, 0]] if wall else [],
            platforms=[
                dict(
                    kind="floating",
                    rigid=True,
                    cells=[[2, 0, 1], [2, 1, 0], [2, 2, 0]],
                    blocks=[[2, 0, 0]],
                    hot=[[2, 1, 0]],
                    rung=[2, 0, 1],
                    direction="N",
                ),
                dict(
                    kind="floating",
                    rigid=True,
                    cells=[[3, 0, 1], [4, 0, 1]],
                    blocks=[[3, 0, 0], [4, 0, 0]],
                ),
            ],
            sausages=[dict(axis="Y", pos=[2, 1, 0], heat=[1, 0, 0, 0])],
        )
    )


def testTransmittedPushAndCookedCargo():
    b = rig()
    s = b.step(b.home, "E")
    b.validate(s)
    assert s.pos == (1, 0, 0)
    assert all(k == j.moved(D["E"]) for j, k in zip(b.home.platforms, s.platforms))
    assert s.sausages[0] == Link((3, 1, 0), "Y", heat=(1, 0, 0, 0))
    assert s.status == "playing"


def testBlockedLastPartRollsEverythingBack():
    b = rig(True)
    assert b.step(b.home, "E") == b.home


def testRejectSeparatedGrillOrPost():
    b = rig()
    deck = b.home.platforms[0]
    for broken in [replace(deck, blocks=((5, 0, 0),)), replace(deck, hot=())]:
        with pytest.raises(ValueError):
            b.validate(replace(b.home, platforms=(broken, b.home.platforms[1])))


def testClips():
    for ref in json.loads((root / "reference/index.json").read_text())[16:]:
        assert ref["clipSeconds"] <= ref["titleSeconds"] and ref["clipDuration"] >= 4
        assert (root / "reference" / f"{ref['order']}.webm").read_bytes()[
            :4
        ] == bytes.fromhex("1a45dfa3")


def testExposedDeckUnderbelly():
    b = Level(
        dict(
            name="Canopy",
            terrain=[[x, 0, 0] for x in range(7)],
            grills=[],
            player=dict(pos=[0, 0, 0], facing="E"),
            platforms=[dict(kind="floating", rigid=True, cells=[[2, 1, 1], [2, 2, 1]])],
            sausages=[dict(axis="Y", pos=[2, 0, 0])],
        )
    )
    s = b.step(b.home, "E")
    assert s.sausages[0].pos == (3, 0, 0)
    assert s.platforms[0].cells == ((4, 1, 1), (4, 2, 1))
    b.validate(s)
