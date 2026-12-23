"""Frame-linked layout regressions. The annotations are readings of the video."""

import csv
from dataclasses import replace
import json
import pytest
from sim.catalogue import campaignPaths
from sim.engine import D, Level, levelsDir
from serve import catalogue

root = levelsDir.parent
paths = campaignPaths(3)
data = catalogue()


def board(n):
    return Level.load(paths[n - 27])


@pytest.mark.parametrize("n,frame,pose,counts,links", [
    (27, 512, (0,0,0,"E"), (48,4,1), [(1,-3,0,"Y"), (2,-3,0,"Y"), (6,-4,1,"Y")]),
    (28, 1256, (0,0,0,"N"), (74,4,0), [(-4,0,z,"Y") for z in range(3)]),
    (29, 2307, (2,10,0,"N"), (166,8,5), [(1,2,0,"X"), (1,6,0,"Y")]),
    (30, 3565, (0,0,0,"N"), (77,3,5), [(1,-3,0,"Y"), (1,-1,0,"Y"), (4,1,1,"X")]),
    (31, 4971, (8,4,0,"E"), (139,7,2), [(1,2,1,"Y"), (2,2,1,"Y"), (1,1,1,"X")]),
    (32, 5931, (2,5,2,"E"), (41,8,2), [(1,2,2,"X"), (1,3,2,"Y"), (2,3,2,"Y")]),
    (33, 6651, (4,3,1,"S"), (67,8,0), [(3,2,1,"Y"), (8,1,1,"X")]),
    (34, 7258, (3,5,0,"E"), (76,4,1), [(5,1,0,"X"), (8,1,0,"Y")]),
    (35, 7975, (7,6,1,"S"), (77,6,1), [(5,5,1,"Y"), (5,4,1,"X")]),
    (36, 8671, (4,1,1,"E"), (82,4,1), [(4,2,0,"X"), (4,3,0,"Y"), (5,3,0,"Y")]),
    (37, 9781, (9,4,1,"W"), (49,18,0), [(6,1,1,"X"), (8,1,1,"X"), (6,2,1,"X"),
                                        (6,3,1,"X"), (8,3,1,"X")]),
    (38, 10530, (3,4,0,"W"), (68,4,4), [(0,-1,2,"X"), (3,2,0,"X"), (8,-1,2,"X")]),
    (39, 11803, (3,2,2,"N"), (65,7,1), [(4,1,2,"Y"), (4,0,2,"X")]),
    (40, 12448, (16,3,0,"N"), (103,28,4), [(14,2,z,"Y") for z in range(7)]),
])
def testOpening(n, frame, pose, counts, links):
    level = board(n)
    info = json.loads(paths[n - 27].read_text())
    ref = data["refs"][n - 1]
    assert info == data["levels"][n - 1]
    assert info["review"] == ("replay" if n == 28 else "layout") and not info.get("partial")
    assert info["hdOpening"] == frame == round(info["sourceSeconds"] * 30) - 19287
    assert ref["hdStart"] == round(ref["clipSeconds"] * 30) - 19287
    assert ref["hdSize"] == [960, 540]
    assert ref["frames"][0] == info["sourceSeconds"]
    assert frame < min(info["hdFrames"])
    assert max(info["hdFrames"]) < ref["hdStart"] + ref["frameCount"]
    assert all(round(t * 30) - 19287 in info["hdFrames"]
               for t in [*ref["frames"][1:], ref["revealSeconds"]])
    assert (*level.home.pos, level.home.facing) == pose
    assert [(*s.pos, s.axis) for s in level.home.sausages] == links
    assert (len(level.heights), len(level.grills), len(info["ladders"])) == counts
    assert all(tuple(p) in level.grills for p in info.get("crossBars", []))
    assert all(p in info["terrain"] for p in info.get("planks", []))
    for action in D:
        level.validate(level.step(level.home, action))


def testClipCoverage():
    with (root / "docs/world3-video.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert [int(r["order"]) for r in rows] == list(range(27, 41))
    assert sum(int(r["frames"]) for r in rows) == 9479
    for row in rows:
        ref = data["refs"][int(row["order"]) - 1]
        assert int(row["first"]) == ref["hdStart"]
        assert int(row["last"]) - int(row["first"]) + 1 == ref["frameCount"]


def testNorthLaddersAndGaps():
    assert board(29).ladders[(6,1,0), D["S"]] == (6,2,2)
    assert (5,5) not in board(29).heights
    assert (3,-3) not in board(30).heights
    assert board(30).ladders[(5,-6,0), D["S"]] == (5,-5,2)
    assert (13,3) not in board(31).heights
    assert (16,3) not in board(31).heights
    assert (16,4,0) in board(31).surfaces - board(31).grills


def testCliffAndPitHeights():
    assert board(32).ladders[(1,6,0), D["N"]] == (1,5,2)
    assert board(32).ladders[(4,5,0), D["W"]] == (3,5,2)
    assert board(33).grills == {(x,y,1) for x in (2,3) for y in (6,7)} | {
        (x,y,0) for x in (5,6) for y in (4,5)}


def testSouthEdges():
    assert (3,7,0) in board(34).surfaces - board(34).grills
    assert board(35).ladders[(4,7,0), D["E"]] == (5,7,1)
    assert {(7,-3,1), (8,-3,1)} <= board(35).grills
    assert board(36).ladders[(4,2,0), D["N"]] == board(36).home.pos
    assert board(37).grills == {(x,y,0) for x in range(-2,4) for y in range(1,4)}
    assert {p for p in board(37).surfaces if p[0] == 4} == {(4,2,1)}


def testTerraceAndHorizon():
    assert board(38).ladders[(2,2,0), D["N"]] == (2,1,1)
    assert (6,2,0) in board(38).walls
    horizon = board(39)
    assert horizon.ladders[(1,4,0), D["W"]] == (0,4,2)
    assert {p for p in horizon.grills if p[0] > 2} == {(13,3,0),(13,4,0),(14,4,0)}
    for x in range(6,12):
        assert (x,3+x%2) not in horizon.heights
        assert (x,4-x%2) in horizon.heights


def testWorld3Corrections():
    escarpment = board(29)
    for x in (5,6):
        assert escarpment.heights[x,14] == 1 and escarpment.solid((x,14,0))
    assert board(30).home.sausages[2].cells() == ((4,1,1),(5,1,1))
    head = board(35)
    assert head.heights[4,3] == 1 and not head.solid((4,3,1))
    assert head.walls == {(7,-1,1)}
    assert board(40).walls == {(0,4,0),(0,4,1),(2,6,0),(4,-2,1),(4,-1,1),(4,0,1)}


@pytest.mark.parametrize("x,facing,anchor", [(2,"E",2),(7,"W",6)])
def testTerraceHangingLadders(x, facing, anchor):
    level = board(38)
    low, base, top = (x,0,0), (x,0,1), (x,-1,2)
    assert low in level.surfaces and not level.solid(low)
    assert (low,D["N"]) not in level.ladders
    assert level.ladders[base,D["N"]] == top
    assert level.ladders[top,D["S"]] == base
    grounded = replace(level.home, pos=low, facing=facing)
    level.validate(grounded)
    assert level.step(grounded, "N") == grounded
    above = replace(grounded, pos=top)
    level.validate(above)
    assert level.step(above, "S") == above
    links = list(grounded.sausages)
    links[1] = replace(links[1], pos=(anchor,0,0))
    riding = replace(grounded, pos=base, sausages=tuple(links))
    level.validate(riding)
    assert riding.riding == 1
    climbed = level.step(riding, "N")
    level.validate(climbed)
    assert climbed.pos == top and climbed.sausages == riding.sausages
    assert level.step(climbed, "S") == riding


def testColdFingerClearance():
    level = board(28)
    bend = {(-7,0,1), (-7,0,2), (-6,0,2)}
    assert set(map(tuple, level.data["stoneWalls"])) == bend <= level.walls
    assert level.heights[-7,0] == 1 and level.heights[-6,0] == 0
    for z in range(4):
        assert level.solid((-7,0,z)) == (z < 3)
        assert level.solid((-6,0,z)) == (z == 2)
        assert not level.solid((-6,1,z))


def testColdFingerHeadCatch():
    # W3 HD 1286–1304. Body pushes from the east, then turns south.
    level = board(28)
    state = level.home
    for action in "SEWWWW":
        state = level.step(state, action)
        level.validate(state)
    assert [b.pos for b in state.sausages] == [(-5,0,z) for z in range(3)]
    caught = level.step(state, "W")
    level.validate(caught)
    assert (caught.pos, caught.facing, caught.head) == ((-5,1,0), "E", 2)
    assert [b.pos for b in caught.sausages] == [(-6,0,0), (-6,0,1), (-5,0,1)]
    turned = level.step(caught, "S")
    level.validate(turned)
    assert turned.head == 2 and turned.facing == "S"
    assert turned.sausages[2].cells() == ((-5,1,1), (-4,1,1))
    assert turned.sausages[:2] == caught.sausages[:2]


def testGateOverhang():
    level = board(40)
    for y in range(-2,1):
        assert (4,y,0) in level.grills and not level.solid((4,y,0))
        assert level.solid((4,y,1))
        assert not level.solid((4,y,2)) and level.support((4,y,2), set())
    # Walk on the shelf, then push a sausage below it in an isolated test.
    top = replace(level.home, pos=(5,-1,2), facing="W")
    level.validate(top)
    assert level.step(top, "W").pos == (4,-1,2)
    data = dict(level.data)
    path = [[1,-1,0],[2,-1,0]]
    data["terrain"] = data["terrain"] + path
    data["grills"] = [p for p in data["grills"] if p not in path]
    level = Level(data)
    links = tuple(replace(level.home.sausages[i],pos=(3,-1,i)) for i in range(1))
    probe = replace(level.home,pos=(1,-1,0),facing="E",sausages=links+level.home.sausages[:6])
    level.validate(probe)
    result = level.step(probe,"E")
    level.validate(result)
    assert result.sausages[0].pos == (4,-1,0)
    assert sum(result.sausages[0].heat) == 2
    across = replace(result.sausages[0], pos=(3,0,0), axis="X")
    level.validate(replace(result, sausages=(across,)+result.sausages[1:]))
