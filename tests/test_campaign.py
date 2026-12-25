"""Opening positions, source alignment, curriculum and boundary interactions."""

import csv
import json
import pytest
from serve import catalogue
from sim.catalogue import campaignPaths
from sim.engine import D, Game, Level, State, levelsDir
from sim.env import GrillEnv

root = levelsDir.parent


def testMovieIndex():
    data = catalogue()
    assert len(data["refs"]) == len(campaignPaths()) == 86
    assert [len(campaignPaths(w)) for w in range(1, 8)] == [16, 10, 14, 6, 13, 15, 12]
    assert len(set(campaignPaths())) == 86
    assert data["levels"][86]["partial"]
    with (root / "docs/grillLab-timestamps.csv").open(encoding="utf-8-sig") as src:
        rows = list(csv.DictReader(src))
    assert len(rows) == 86
    previous = 0
    for i, (level, ref, row) in enumerate(zip(data["levels"], data["refs"], rows), 1):
        assert level["name"] == ref["name"] == row["name"]
        assert level["world"] == ref["world"] == int(row["world"])
        assert i == level["order"] == ref["order"] == int(row["order"])
        assert not level.get("partial")
        if 17 <= i <= 46:
            assert row["levelFile"].startswith("levels/")
            assert not level.get("draft") and level["review"] != "draft"
        assert level["review"] == row["evidence"] and level["uncertainty"]
        assert json.loads((root / row["levelFile"]).read_text()) == level
        assert previous < ref["titleSeconds"] == float(row["titleSeconds"])
        previous = ref["titleSeconds"]
        assert len(ref["frames"]) == 4
        for k in range(4):
            assert (root / f"reference/{i}-{k}.jpg").stat().st_size > 1000
    for replay in data["replays"]:
        for move, *_ in replay["checkpoints"]:
            assert (
                root / f'reference/{replay["order"]}-step{move}.jpg'
            ).stat().st_size > 1000
    assert data["refs"][65]["name"] == "Sty"
    assert data["refs"][-1]["name"] == "God Pillar"


def testOpenings():
    for path in campaignPaths():
        board = Level.load(path)
        states = [board.step(board.home, a) for a in D]
        assert any(s != board.home and s.status == "playing" for s in states), path.name
        for s in states:
            board.validate(s)
            assert State.read(s.serialize()) == s


@pytest.mark.parametrize("kind", ["flat", "entities"])
def testCurriculum(kind):
    env = GrillEnv(levels=campaignPaths(), observation=kind)
    default_levels = GrillEnv().levels
    assert [l.name for l in default_levels] == [l.name for l in env.levels[:46]]
    assert [l.data["world"] for l in default_levels[-6:]] == [4] * 6
    assert all(not l.data.get("draft") for l in default_levels)
    kinds = set()
    for i in range(86):
        obs, _ = env.reset(seed=4, options={"level": i})
        assert env.observation_space.contains(obs)
        if kind == "entities":
            kinds.update(obs["entities"][:, 0])
        snap = env.getState()
        assert env.observation_space.contains(env.step(0)[0])
        env.setState(snap)
        assert env.current == env.levels[i].home
    if kind == "entities":
        assert {4, 11, 12}.issubset(kinds)
    env.close()


def setupBoard(**fields):
    board = dict(
        name="Boundary",
        player=dict(pos=[1, 1, 0], facing="E"),
        terrain=[[x, y, 0] for x in range(6) for y in range(4)],
        grills=[],
        sausages=[dict(pos=[4, 2, 0], axis="Y")],
    )
    return Level(dict(board, **fields))


@pytest.mark.parametrize("x,d", [(2, "E"), (3, "W")])
def testFenceBlocksBothWays(x, d):
    b = setupBoard(fences=[dict(pos=[x, 1, 0], dir=d)])
    assert b.step(b.home, "E") == b.home
    assert b.step(b.home, "W").pos == (0, 1, 0)


def testFenceSweepRollback():
    # The first leg would move the link. The return leg hits a fence.
    b = setupBoard(
        fences=[dict(pos=[1, 2, 0], dir="E")], sausages=[dict(pos=[2, 2, 0], axis="X")]
    )
    assert b.step(b.home, "S") == b.home


def testNoStraddlingFence():
    with pytest.raises(ValueError, match="fence"):
        setupBoard(fences=[dict(pos=[4, 2, 0], dir="S")])
    b = setupBoard(fences=[dict(pos=[1, 1, 0], dir="S")])
    assert b.step(b.home, "S") == b.home


def testFencePinsSausage():
    b = setupBoard(
        fences=[dict(pos=[3, 2, 0], dir="E")], sausages=[dict(pos=[3, 1, 0], axis="Y")]
    )
    s = b.step(b.home, "E")
    assert s.skewered == 0 and s.sausages == b.home.sausages


def tall(rise=3, walls=()):
    return setupBoard(
        terrain=[[x, y, 3 if y == 0 else 0] for x in range(6) for y in range(4)],
        ladders=[dict(pos=[1, 1, 0], dir="N", rise=rise)],
        walls=walls,
    )


def testLadderRise():
    g = Game(tall())
    assert g.step("N").pos == (1, 0, 3)
    assert g.step("S") == g.level.home
    assert g.undo().fork == (2, 0, 3)


@pytest.mark.parametrize("x", [1, 2])
def testLadderShaft(x):
    b = tall(walls=[(x, 1, 2)])
    assert b.step(b.home, "N") == b.home


@pytest.mark.parametrize("rise", [0, -1, True, 1.5, 65])
def testInvalidLadder(rise):
    with pytest.raises(ValueError, match="rise"):
        tall(rise)


def testSeparateDock():
    from dataclasses import replace

    b = setupBoard(
        goal=dict(
            returnHome=True, requireFacing=True, dock=dict(pos=[2, 1, 0], facing="W")
        )
    )
    s = replace(b.home, sausages=(replace(b.home.sausages[0], heat=(1,) * 4),))
    g = Game(b)
    g.state = s
    assert g.step("E").status == "playing"
    assert g.step("W").status == "playing"
    assert g.step("E").status == "playing"
    assert g.step("N").status == "playing"
    assert g.step("W").status == "won"
    assert g.undo().status == "playing"
    env = GrillEnv(levels=[b])
    obs, _ = env.reset()
    assert list(next(r for r in obs["entities"] if r[0] == 5)[:5]) == [5, 2, 1, 0, 3]


def testLandsEndClimbs():
    from dataclasses import replace

    b = Level.load(root / "drafts/51-lands-end.json")
    # Isolate the observed return route after cooking. This is a fixture,
    # not a replay of the preceding moves.
    g = Game(b)
    g.state = replace(
        b.home,
        pos=(7, 2, 0),
        facing="S",
        sausages=(replace(b.home.sausages[0], pos=(3, 5, 0), heat=(1,) * 4),),
    )
    b.validate(g.state)
    assert g.step("E").pos == (8, 2, 2)
    assert g.step("S").pos == (8, 3, 2)
    assert g.step("W").facing == "W"
    assert g.step("E").pos == (9, 3, 2)
    assert g.step("S").facing == "S"
    assert g.step("E").pos == (10, 3, 3)
    g.step("N")
    assert g.step("N").pos == b.dockPos
    assert g.step("W").status == "won"
