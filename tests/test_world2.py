"""World 2 reconstruction landmarks. The coordinates record the current reading
of the movie. These checks catch drift, not every possible transcription error.
"""

import json
from dataclasses import replace

import pytest

from serve import catalogue
from sim.catalogue import campaignPaths
from sim.engine import D, Level, Game, levelsDir

paths = campaignPaths(2)
data = catalogue()
root = levelsDir.parent


def board(n):
    return Level.load(paths[n - 17])


@pytest.mark.parametrize("n,frame,count,pose", [
    (17, 153, 103, (0, 0, "E")), (18, 1420, 77, (0, 7, "N")),
    (19, 2205, 37, (6, 0, "S")), (20, 3012, 237, (0, 0, "E")),
    (21, 4692, 55, (0, 0, "S")), (22, 5427, 27, (0, 0, "E")),
    (23, 6399, 88, (0, 0, "E")), (24, 7584, 43, (1, 0, "E")),
    (25, 8427, 23, (3, 2, "E")), (26, 9072, 65, (2, 10, "E")),
])
def testHdOpening(n, frame, count, pose):
    level = board(n)
    info = json.loads(paths[n - 17].read_text())
    ref = data["refs"][n-1]
    assert info["hdOpening"] == frame == round(30 * info["sourceSeconds"]) - 9261
    assert [*level.home.pos, level.home.facing] == [*pose[:2], 0, pose[-1]]
    assert len(level.heights) == count == len(info["terrain"]) + len(info["grills"])
    assert ref["hdSize"] == [960, 540]
    assert ref["hdStart"] == round(ref["clipSeconds"] * 30) - 9261
    assert ref["frames"][0] == info["sourceSeconds"]
    assert info["hdFrames"] == sorted(set(info["hdFrames"]))
    assert all(frame < j < ref["hdStart"] + ref["frameCount"] for j in info["hdFrames"])
    assert all(p in info["terrain"] for p in info.get("planks", []))
    assert all(p in info["grills"] for p in info.get("crossBars", []))
    assert all(tuple(o["pos"]) in level.walls for o in info.get("railWalls", []))


def testEmersonElbow():
    level = board(17)
    assert {(5,-6,0), (7,-6,0), (5,-4,0)} <= level.walls
    assert level.heights[-1,-4] == 1
    assert all(k not in level.heights for k in [(6,-6), (-5,-3), (-4,-3), (3,1)])
    game = Game(level)
    path = root / "replays/emerson-jetty.json"
    game.replay(json.loads(path.read_text())["actions"][:77])
    start = game.state
    assert game.step("E").sausages[0].pos == (6,-5,0)
    assert game.undo() == start


def testJettyFlowerBlock():
    level = board(17)
    assert level.data["flowers"] == [[-1,-4,1]]
    assert level.solid((-1,-4,0)) and not level.solid((-1,-4,1))
    assert (-1,-4,1) in level.surfaces
    assert all(level.heights[p] == 0 for p in [(-2,-4),(-1,-5),(-1,-3)])
    assert (0,-4) not in level.heights
    steps = json.loads((root / "replays/emerson-jetty.json").read_text())["actions"]
    game = Game(level)
    game.replay(steps[:7])
    beside = game.state
    assert beside.pos == (-2,-4,0) and game.step("E") == beside
    assert game.step("N").pos == (-2,-5,0)
    game.replay(steps[:39])
    pinned = game.state
    assert pinned.skewered == 0 and pinned.sausages[0].pos == (-2,-5,0)
    released = game.step("S")
    assert released.pos == (-2,-3,0)
    assert released.skewered is None and released.sausages == pinned.sausages
    assert game.undo() == pinned
    # A flat flower bed would incorrectly let the sausage follow the fork.
    flat = [[x,y,0 if (x,y) == (-1,-4) else z] for x,y,z in level.data["terrain"]]
    control = Level(dict(level.data, terrain=flat, flowers=[]))
    assert control.step(pinned, "S").sausages[0].pos == (-2,-4,0)


def testSadFarmPassage():
    level = board(18)
    assert {tuple(o["pos"]) for o in level.data["railWalls"]} == level.walls
    assert all(o["axis"] == "Y" for o in level.data["railWalls"])
    assert [x for x in range(3,6) if not level.solid((x,2,0))] == [4]
    assert all((4,y,0) in level.surfaces - level.walls for y in range(7))
    # Keep the corridor open in both directions with the fork extended.
    south = replace(level.home, pos=(4,1,0), facing="S")
    north = replace(level.home, pos=(4,5,0), facing="N")
    for start, direction, dy in [(south,"S",1), (north,"N",-1)]:
        current = start
        level.validate(current)
        for step in range(1,5):
            current = level.step(current, direction)
            assert current.pos == (4,start.pos[1] + step * dy,0)
            level.validate(current)
    steps = json.loads((root / "replays/sad-farm.json").read_text())["actions"]
    states = [level.home, *Game(level).replay(steps)]
    assert states[8].sausages[0].cells() == ((3,3,0),(3,4,0))
    assert states[10].sausages[0].cells() == ((4,3,0),(4,4,0))
    assert states[10].skewered == 0 and level.step(states[10],"E") == states[10]
    assert states[11].pos == (3,4,0) and states[11].skewered == 0
    assert level.step(states[11], "N") == states[10]
    assert states[12].skewered is None and states[12].pos == (2,4,0)


def testSadFarmGap():
    level = board(18)
    assert level.walls == {(3,y,0) for y in [0,1,2,5,6]} | {(5,y,0) for y in [2,3,4]}
    assert all((3,y,0) in level.surfaces - level.walls for y in (3,4))


def testCoveShore():
    level = board(19)
    assert level.grills == {(5,0,0),(5,1,0)}
    assert level.walls == {(2,0,0)}
    assert [min(x for x,y,z in level.surfaces if y==i) for i in range(6)] == [0,0,0,3,4,4]


def testTowerBanksAndStack():
    level = board(20)
    assert len(level.home.sausages) == 8
    assert [s.axis for s in level.home.sausages] == list("YYXXYYXX")
    assert [s.pos[2] for s in level.home.sausages] == [0,0,1,1,2,2,3,3]
    assert all((x,y,0) in level.surfaces for x in range(-7,7) for y in range(-7,7))
    assert level.ladders[(-7,0,0), D["W"]] == (-8,0,1)
    assert level.ladders[(0,-7,0), D["N"]] == (0,-8,1)
    assert {(-9,-3,1),(-9,0,1),(-5,-9,1),(-2,-9,1)} <= level.surfaces
    assert len(level.grills) == 24
    for i in (-4,-1):
        assert (-8,i) not in level.heights and (i,-8) not in level.heights
        for z,k in enumerate((-9,-11)):
            assert {(k,i,z),(k,i-1,z),(k-1,i-1,z)} <= level.grills
            assert {(i,k,z),(i+1,k,z),(i+1,k-1,z)} <= level.grills


def testPaddockSideRails():
    level = board(21)
    assert {(4,-3,1),(-5,0,1),(4,0,1)} <= level.surfaces
    assert len(level.walls) == 12
    assert {(x,y,0) for x in (-5,4) for y in (-2,-1)} <= level.walls
    assert [s.pos for s in level.home.sausages] == [(-1,-2,0),(-1,-1,0)]
    assert level.home.sausages[1].cells()[1] == (0,-1,0)
    assert all(s.axis == "X" for s in level.home.sausages)


def testHorizonBackLane():
    level = board(22)
    assert level.walls == {(-3,-2,0), (-3,1,0), (0,-2,0)}
    assert (0,-3,0) in level.surfaces - level.walls


def testBarrowNotchAndOpening():
    level = board(23)
    assert {(x,y) for x,y,z in level.surfaces if z} == {
        (3,0), (4,0), (5,0), (6,0), (4,-1), (5,-1), (6,-1)}
    assert (3,1) not in level.heights and (6,1) not in level.heights
    assert level.heights[12,0] == 0 and (11,0,0) in level.walls
    # HD 6428 and 6436 show Stephen passing through the low northwest notch.
    game = Game(level)
    game.replay("SNWEEE")
    assert game.state.pos == (3,-1,0)
    game.replay("SNWEEENNWEEEEEEES")
    assert game.state.pos == (10,-2,0)
    assert [s.pos for s in game.state.sausages] == [(8,0,0), (8,1,0)]


def testRoughReturn():
    level = board(24)
    assert {(x,y) for x,y,z in level.surfaces if z} == {(5,1),(6,1),(7,1),(7,2),(7,3)}
    assert not level.fences
    assert level.grills == {(6,2,0),(6,3,0)}
    assert level.home.pos[0] == level.home.sausages[1].pos[0] == 1


def testFallowHole():
    level = board(25)
    assert level.home.sausages[0].cells() == ((1,0,0),(1,1,0))
    assert (1,1) not in level.heights and (1,0) in level.heights


def testTwistyLoop():
    level = board(26)
    assert level.walls == {(1,7,0),(2,8,0),(3,9,0),(4,3,0),(5,2,0),(6,1,0),(7,11,0)}
    assert level.grills == {(8,1,0),(9,1,0),(8,2,0),(9,2,0),(8,4,0),(8,5,0),(9,5,0)}
    assert all((x,13,0) in level.surfaces for x in range(5,9))
    assert (8,3,0) in level.surfaces and (9,4) not in level.heights
    assert [(s.pos,s.axis) for s in level.home.sausages] == [((3,12,0),"X"), ((5,10,0),"Y")]
