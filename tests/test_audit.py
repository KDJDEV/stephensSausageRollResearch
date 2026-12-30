"""Reconstruction regressions. Geometry assertions preserve estimates, not ground truth."""

import csv
from dataclasses import replace
import pytest
from serve import catalogue
from sim.catalogue import campaignPaths
from sim.engine import D, Game, Level, State, levelsDir
from sim.replay import run

root = levelsDir.parent
paths = campaignPaths()


def board(n):
    return Level.load(paths[n - 1])


def testRunIndex():
    data = catalogue()
    with (root / "docs/audit16.csv").open(encoding="utf-8-sig") as src:
        rows = list(csv.DictReader(src))
    assert len(rows) == 70
    previous = 0
    frameCount = 0
    for order, row in enumerate(rows, 17):
        ref = data["refs"][order - 1]
        level = data["levels"][order - 1]
        assert order == ref["order"] == int(row["order"]) == level["order"]
        assert row["name"] == ref["name"] == level["name"]
        assert int(row["world"]) == ref["world"] == level["world"]
        assert row["note"] == level["uncertainty"]
        assert row["review"] == level["review"]
        assert int(row["rollers"]) == len(level["sausages"])
        assert int(row["groups"]) == len(level.get("platforms", []))
        fmt = lambda p: "/".join(map(str, p))
        assert (
            row["player"]
            == fmt(level["player"]["pos"]) + " " + level["player"]["facing"]
        )
        assert row["initialRollers"] == " | ".join(
            fmt(s["pos"]) + " " + s["axis"] for s in level["sausages"]
        )
        start, end = int(row["startFrame"]), int(row["endFrameInclusive"])
        assert (
            start
            == round(ref["clipSeconds"] * 30)
            == round(float(row["clipSeconds"]) * 30)
        )
        assert round(float(row["clipEndSeconds"]) * 30) == end
        assert (
            previous
            < start
            <= round(level["sourceSeconds"] * 30)
            < round(ref["revealSeconds"] * 30)
            < end
        )
        assert float(row["laterView"]) == ref["revealSeconds"]
        assert (
            end - start + 1
            == ref["frameCount"]
            == int(row["frameCount"])
            == round(30 * ref["clipDuration"])
        )
        assert (root / f"reference/{order}.webm").stat().st_size > 1000
        previous = end
        frameCount += ref["frameCount"]
    assert frameCount == 66611
    assert {r["name"] for r in rows if r["changedFields"] == "retained"} == set()
    assert all((r["changedFields"] == "outside pass") == (int(r["world"]) > 3) for r in rows)


def testFixedLadderLandings():
    for path in paths[16:]:
        level = Level.load(path)
        for (base, direction), top in level.ladders.items():
            suspended = {
                38: {(2, 0, 1), (7, 0, 1)},
                48: {(14, 4, 1)},
                52: {(5, 4, 1)},
                72: {(0, 9, 1)},
            }.get(level.data["order"], set())
            assert {base, top} <= (level.surfaces | suspended) - level.walls, (path, base, top)


@pytest.mark.parametrize(
    "n,count", [(62, 4), (67, 3), (74, 3), (79, 2), (80, 4), (82, 3), (85, 4)]
)
def testLaterReveals(n, count):
    assert len(board(n).home.sausages) == count


def testToadsFollyPostSupports():
    level = board(42)
    assert level.home.facing == "N"
    for link, height in zip(level.home.sausages[1:], (1, 2), strict=True):
        x, y, z = link.pos
        assert z == height
        assert (x + 1, y, z - 1) in level.walls
        assert not level.solid((x, y, z - 1))


def testSkeletonGrillAfterSmokeClears():
    assert board(49).grills == {(3, 3, 0), (3, 4, 0), (2, 5, 0)}


def testBabyRockRidge():
    level = board(58)
    assert level.ladders[(2, 0, 0), D["E"]] == (3, 0, 2)
    assert level.ladders[(3, 0, 2), D["E"]] == (4, 0, 3)
    assert level.home.pos == (6, 5, 0)


def testDrumlinStagger():
    links = board(55).home.sausages
    assert all(s.axis == "Y" for s in links)
    assert [s.pos for s in links] == [(5, 1, 0), (6, 2, 0), (7, 1, 0)]


def testColdGateWestReturn():
    level = board(40)
    assert level.ladders[(1, 6, 0), D["N"]] == (1, 5, 1)
    assert all((x, 7, 0) in level.surfaces for x in range(1, 13))
    assert {(8, 1, 7), (9, -2, 7), (8, -2, 7)} <= level.surfaces
    for base, direction, top in [((7,1,1), "E", (8,1,7)), ((9,-1,1), "N", (9,-2,7))]:
        assert level.ladders[base,D[direction]] == top


def testMovingLadders():
    dam = board(71).home.platforms[0]
    assert dam.rung == (1, -3, 2) and dam.direction == "S"
    assert dam.moved(D["E"]).rung == (2, -3, 2)
    ladder, stone = board(74).home.platforms
    assert ladder.rung == (-3, 1, 3) and stone.rung is None
    assert stone.blocks == ((-2, 1, 3),)
    assert stone.blocks[0] in ladder.cells


def testGodPillarPitch():
    level = board(86)
    holes = set()
    expected = set()
    for cx in (-7, 7):
        for cy in (-1, -6, -11, -16):
            square = {
                (x, y) for x in range(cx - 1, cx + 2) for y in range(cy - 1, cy + 2)
            }
            holes.update(square)
            expected.add(frozenset((x, y, 2) for x, y in square))
    assert {frozenset(deck.cells) for deck in level.home.platforms} == expected
    assert not any((x, y) in holes for x, y, z in level.surfaces)
    assert all(
        (x, y, 0) in level.surfaces for x in (-7, 7) for y in (-3, -4, -8, -9, -13, -14)
    )
    assert len(level.home.sausages) == 9


def testTreeCrossing():
    # An independent movement probe, not a transcription of the movie.
    # Exercise a free roller in an open-bottom variant. The draft itself
    # has a floor at the contact point and now slides just one square.
    data = board(79).data
    data["platforms"][0]["cells"].remove([-3, -3, 0])
    data["platforms"][0]["blocks"].remove([-3, -3, -1])
    game = Game(Level(data))
    for action in "NNNNWWWS":
        before = game.state
        after = game.step(action)
        assert after != before and after.status == "playing"
        assert after.platforms[0].sunk == (action == "S")
        game.level.validate(after)
    assert after.pos == (-2, -4, 0)
    assert after.platforms[0] == replace(game.level.home.platforms[0].moved((0, 2, 0)), sunk=True)


def testWobblecliffContacts():
    level = board(84)
    states = list(run(root / "replays/wobblecliff.json"))
    base, arm, panel, grill = level.home.platforms
    assert set(base.cells) & set(arm.blocks) == {(3, -1, 2)}
    assert len(states) == 41
    for index, s in enumerate(states):
        level.validate(s)
        assert State.read(s.serialize()) == s
        drop = -int(index >= 2)
        west = -int(index >= 19)
        assert s.platforms[0] == base.moved((west, 0, drop))
        assert s.platforms[1] == arm.moved((-int(11 <= index < 23), 0, drop))
        displacement = int(index >= 34) + int(index >= 35)
        assert s.platforms[2] == panel.moved((west - displacement, 0, drop))
        assert s.platforms[3] == grill.moved((west, 0, drop))
        assert s.sausages[0].pos == ((-1, 0, 0) if index < 11 else (-2, 0, 0))
        assert s.sausages[0].down == 0


def testSolidOverlapRemainsInvalid():
    level = board(84)
    base, arm, panel, grill = level.home.platforms
    # Translate the high panel until its solid base penetrates the gray arm.
    broken = replace(level.home, platforms=(base, arm, panel.moved((0, 3, 0)), grill))
    with pytest.raises(ValueError, match="collision"):
        level.validate(broken)


def testGodPillarLadderFaces():
    level = board(86)
    for deck in level.home.platforms:
        x, y, z = deck.cells[0]
        for offset in [(0, 0, 0), (2, -3, 6)]:
            moved = deck.moved(offset)
            expected = {
                ((x + col + offset[0], y + row + offset[1], z + offset[2]), face)
                for col in (0, 2) for row, face in [(0, "N"), (2, "S")]
            }
            assert set(moved.ladders()) == expected
            for top, face in expected:
                low = moved.ladderBase(top, face)
                assert top[2] - low[2] == 2
    assert State.read(level.home.serialize()) == level.home


@pytest.mark.parametrize("face,action", [("N", "S"), ("S", "N")])
@pytest.mark.parametrize("column", [0, 1, 2])
def testGodPillarClimbBothWays(face, action, column):
    level = board(86)
    deck = level.home.platforms[0]
    top = (-8 + column, -2 if face == "N" else 0, 2)
    low = deck.ladderBase(top, face)
    # Even from a roller, the middle opening has no ladder.
    links = level.home.sausages
    if column == 1:
        roller = replace(links[0], axis="X", pos=(low[0], low[1], 0))
        links = (roller,) + links[1:]
    start = replace(level.home, pos=low, facing="W", sausages=links)
    level.validate(start)
    climbed = level.step(start, action)
    if column == 1:
        assert climbed.pos == low
        return
    assert climbed.pos == top
    level.validate(climbed)
    assert level.step(climbed, face) == start
