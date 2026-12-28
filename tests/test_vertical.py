"""Directed mechanics fixtures. Inputs here are synthetic unless marked otherwise."""

import json
from dataclasses import replace
import pytest
from sim.engine import D, Level, Game, State, Link, Fork, add, levelsDir
from sim.env import GrillEnv, directions


def lab(name):
    return Level.load(levelsDir / ("lab-" + name + ".json"))


def arena(player, links, *, heights=None, walls=(), holes=(), **data):
    grid = {(x, y): 0 for x in range(8) for y in range(6)}
    grid.update(heights or {})
    return Level(
        dict(
            name="Probe",
            player=dict(pos=player[:3], facing=player[3]),
            sausages=[dict(pos=b[:3], axis=b[3]) for b in links],
            terrain=[[x, y, h] for (x, y), h in grid.items() if (x, y) not in holes],
            grills=[],
            walls=walls,
            **data
        )
    )


@pytest.mark.parametrize(
    "axis,heading,keys",
    [("Y", "E", "WE"), ("Y", "W", "WE"), ("X", "N", "NS"), ("X", "S", "NS")],
)
@pytest.mark.parametrize("half", [0, 1])
def testOppositeRoll(axis, heading, keys, half):
    x, y = 3 + half * (axis == "X"), 2 + half * (axis == "Y")
    level = arena((x, y, 1, heading), [(3, 2, 0, axis)])
    for key in keys:
        t = level.step(level.home, key)
        assert t.pos == add(level.home.pos, D[key], -1) and t.facing == heading
        assert t.sausages[0].cells()[half] == add(t.pos, (0, 0, -1))
        assert t.sausages[0].down == 1 and t.riding == 0
        assert level.step(t, next(k for k in keys if k != key)) == level.home


def testTurnAndWalkAlongLength():
    g = Game(lab("barrel-crossing"))
    assert g.step("N").pos == g.level.home.pos
    assert g.step("N").pos == (3, 1, 1)
    assert g.step("N").pos == (3, 0, 1) and g.state.riding is None
    assert g.state.sausages == g.level.home.sausages
    assert g.step("S").riding == 0


def testBlockedRollStepsOffAcrossStationaryLinks():
    # Local geometry at the exit in Cold Jag. The third link jams on a post.
    l = arena(
        (2, 2, 1, "W"),
        [(1, 1, 0, "Y"), (2, 1, 0, "Y"), (3, 0, 0, "Y")],
        heights={(0, 2): 1},
        walls=[(4, 0, 0)],
    )
    g = Game(l)
    assert g.step("W").riding == 0
    assert g.step("W").pos == (0, 2, 1) and g.state.riding is None
    assert g.state.sausages == l.home.sausages


def testStepOffRequiresFootingAndClearance():
    l = arena((3, 2, 1, "E"), [(3, 1, 0, "Y")], walls=[(2, 1, 0)])
    assert l.step(l.home, "E") == l.home
    l = arena((3, 2, 1, "E"), [(3, 1, 0, "Y")], walls=[(2, 1, 0)], heights={(4, 2): 1})
    assert l.step(l.home, "E").pos == (4, 2, 1)


def testRiderPushesNeighbour():
    g = Game(arena((3, 2, 1, "E"), [(3, 1, 0, "Y"), (2, 1, 0, "Y")]))
    t = g.step("E")
    assert [b.pos for b in t.sausages] == [(2, 1, 0), (1, 1, 0)]
    assert t.pos == (2, 2, 1) and all(b.down == 1 for b in t.sausages)


def testRiderCooksAndBurns():
    g = Game(lab("barrel-crossing"))
    assert g.step("W").sausages[0].heat == (0, 0, 1, 1)
    assert g.step("W").status == "won"
    g.undo()
    g.step("E")
    assert g.step("W").status == "burned"


def testRollIntoWaterAndUndo():
    g = Game(arena((3, 2, 1, "E"), [(3, 1, 0, "Y")], holes=[(2, 1), (2, 2)]))
    s = g.step("E")
    assert s.status == "lost" and s.sausages[0].lost
    g.level.validate(s)
    assert g.undo() == g.level.home


def testBackwardsDropLosesForkOnLip():
    g = Game(lab("fork-drop"))
    t = g.step("E")
    assert t.pos == (3, 2, 1) and t.facing == "E" and t.riding == 0
    assert t.looseFork == Fork((4, 2, 2), "E") and t.fork is None
    g.level.validate(t)
    assert State.read(t.serialize()) == t
    assert g.undo() == g.level.home


def testShallowDropAndForkImpact():
    for blocked in [False, True]:
        l = arena(
            (4, 2, 2, "W"),
            [(4, 1, 1, "Y")],
            heights={(4, 1): 1, (4, 2): 1},
            walls=[(2, 2, 1)] if blocked else [],
        )
        t = l.step(l.home, "E")
        assert t.pos == (3, 2, 1)
        assert bool(t.looseFork) == blocked
        l.validate(t)


def testLooseForkRetrievePushAndWalkOver():
    obj = dict(pos=[2, 1, 0], facing="E")
    l = arena((1, 1, 0, "E"), [(5, 1, 0, "Y")], looseFork=obj)
    assert l.home.fork == (2, 1, 0) and l.home.looseFork is None
    assert l.step(l.home, "E").pos == (2, 1, 0)
    l = arena((1, 1, 0, "W"), [(5, 1, 0, "Y")], looseFork=obj)
    assert l.step(l.home, "E").looseFork.pos == (3, 1, 0)
    l = arena((1, 1, 1, "E"), [(5, 1, 0, "Y")], heights={(1, 1): 1}, looseFork=obj)
    assert l.step(l.home, "E").pos == (2, 1, 1)


def testRemoteSkewerThenReequip():
    g = Game(
        arena(
            (1, 1, 0, "W"),
            [(3, 1, 0, "Y")],
            walls=[(4, 1, 0)],
            looseFork=dict(pos=[2, 1, 0], facing="E"),
        )
    )
    assert g.step("E").looseFork.pinned == 0
    for a in "NE":
        g.step(a)
    assert g.state.looseFork is None and g.state.skewered == 0


def testStackTravelAndFixedSupport():
    g = Game(lab("stack-rollers"))
    a, b, *_ = g.step("E").sausages
    assert a.pos == (3, 0, 0) and b.pos == (3, 0, 1) and a.down == b.down == 1
    g = Game(arena((0, 2, 0, "E"), [(2, 2, 0, "Y"), (2, 2, 1, "X")]))
    t = g.step("E")
    assert t.sausages[1].pos == (4, 2, 0)
    g = Game(
        arena((0, 2, 0, "E"), [(2, 2, 0, "Y"), (2, 2, 1, "X")], heights={(3, 2): 1})
    )
    # A fixed support blocks moving east. Push west in a second fixture.
    assert g.step("E").skewered == 0
    l = arena((3, 3, 0, "E"), [(2, 2, 0, "Y"), (2, 2, 1, "X")], heights={(3, 2): 1})
    assert l.step(l.home, "W").sausages[1] == l.home.sausages[1]


def testHeadPivotAndWalkUnder():
    g = Game(lab("head-carry"))
    assert g.step("S").sausages[0].axis == "Y"
    assert g.step("E").sausages[0].axis == "X"
    before = g.state
    t = g.step("E")
    assert t.pos == (3,2,0) and t.head == 0
    assert t.sausages == before.sausages
    t = g.step("E")
    assert t.pos == (4,2,0) and t.head is None
    assert t.sausages[0].pos == (2,2,0)
    assert g.undo().sausages == before.sausages


@pytest.mark.parametrize("head", [None, 0])
def testSweepUnderSharedLoad(head):
    level = arena((3, 3, 0, "S"), [(3, 3, 1, "X"), (4, 3, 0, "Y")], head=head)
    turned = level.step(level.home, "E")
    level.validate(turned)
    assert turned.facing == "E" and turned.head == 0
    assert turned.sausages[0] == level.home.sausages[0]
    assert turned.sausages[1] == replace(level.home.sausages[1], pos=(5, 3, 0), down=1)


@pytest.mark.parametrize(
    "direction, expected",
    [("E", Link((-2, 0, 3), "Y", 1)), ("W", Link((-4, 1, 3), "Y", 1))],
)
def testTurnRotatesForkSupportedSausage(direction, expected):
    level = Level.load(levelsDir / "42-toads-folly.json")
    state = replace(
        level.home,
        pos=(-3, 1, 2),
        facing="S",
        sausages=(
            Link((-3, 2, 3), "X", 1),
            level.home.sausages[1],
            level.home.sausages[2],
        ),
    )
    level.validate(state)
    turned = level.step(state, direction)
    level.validate(turned)
    assert turned.sausages[0] == expected


@pytest.mark.parametrize("rise, height", [(1, 1), (3, 3), (3, 2)])
def testClimbLiftsOverhang(rise, height):
    level = arena(
        (3, 3, 0, "E"), [(3, 3, height, "Y")],
        heights={(3, 2): rise, (3, 4): height},
        ladders=[dict(pos=(3, 3, 0), dir="N", rise=rise)],
    )
    game = Game(level)
    top = game.step("N")
    level.validate(top)
    assert top.pos == (3, 2, rise) and top.head == 0
    assert top.sausages[0] == replace(level.home.sausages[0], pos=(3, 2, rise + 1))
    assert game.undo() == level.home


def testClimbLiftsSausageSpanningLandingAndShaft():
    level = arena(
        (3, 3, 0, "E"), [(3, 2, 1, "Y")],
        heights={(3, 2): 1},
        ladders=[dict(pos=(3, 3, 0), dir="N")],
    )
    top = level.step(level.home, "N")
    level.validate(top)
    assert top.head == 0 and top.sausages[0].pos == (3, 1, 2)


def testClimbPicksUpSausageOnLanding():
    level = arena(
        (3, 3, 0, "E"), [(2, 2, 1, "X")],
        heights={(2, 2): 1, (3, 2): 1},
        ladders=[dict(pos=(3, 3, 0), dir="N")],
    )
    top = level.step(level.home, "N")
    level.validate(top)
    assert top.pos == (3, 2, 1) and top.head == 0
    assert top.sausages[0].pos == (2, 2, 2)


def testSausageOnForkEdgeFollowsPlayer():
    level = arena(
        (3, 3, 1, "E"), [(4, 3, 2, "X")],
        heights={(3, 3): 1, (4, 3): 1},
    )
    moved = level.step(level.home, "E")
    level.validate(moved)
    assert moved.pos == (4, 3, 1)
    assert moved.sausages[0].pos == (5, 3, 2)


def testClimbPicksUpSausageOnForkLanding():
    level = arena(
        (3, 3, 0, "E"), [(4, 2, 1, "X")],
        heights={(3, 2): 1, (4, 2): 1},
        ladders=[dict(pos=(3, 3, 0), dir="N")],
    )
    top = level.step(level.home, "N")
    level.validate(top)
    assert top.pos == (3, 2, 1) and top.head is None
    assert top.sausages[0].pos == (4, 2, 2)


def testClimbPreservesForkContactHalfWhenSausageSpansLanding():
    level = arena(
        (3, 3, 0, "E"), [(3, 2, 1, "X")],
        heights={(3, 2): 1, (4, 2): 1},
        ladders=[dict(pos=(3, 3, 0), dir="N")],
    )
    top = level.step(level.home, "N")
    level.validate(top)
    sausage = top.sausages[0]
    assert top.head is None
    assert sausage.cells()[1] == (4, 2, 2)
    assert top.fork == (4, 2, 1)


def testClimbCarriesForkLoadWithOtherHalfSupported():
    # The fork-contact half is suspended while the far half rests on terrain.
    level = arena(
        (3, 3, 0, "E"), [(4, 3, 1, "X")],
        heights={(3, 2): 1},
        ladders=[dict(pos=(3, 3, 0), dir="N")],
    )
    top = level.step(level.home, "N")
    level.validate(top)
    assert top.pos == (3, 2, 1)
    assert top.sausages[0].pos == (4, 2, 2)


@pytest.mark.parametrize(
    "wall, heights, sausage",
    [
        ((3, 4, 2), {(3, 2): 2, (3, 4): 1}, (3, 4, 1)),
        ((3, 2, 3), {(3, 2): 2, (3, 4): 1, (4, 4): 3}, (4, 3, 3)),
    ],
)
def testBlockedLadderPickupPushesSausageAside(wall, heights, sausage):
    level = arena(
        (3, 3, 0, "E"), [(3, 3, 1, "Y")],
        heights=heights, walls=[wall],
        ladders=[dict(pos=(3, 3, 0), dir="N", rise=2)],
    )
    top = level.step(level.home, "N")
    level.validate(top)
    assert top.pos == (3, 2, 2) and top.head is None
    assert top.sausages[0].pos == sausage


def testBlockedLadderPickupStillNeedsAnEscapeSquare():
    level = arena(
        (3, 3, 0, "E"), [(3, 3, 1, "Y")],
        heights={(3, 2): 2, (3, 4): 1},
        walls=[(3, 4, 2), (3, 5, 1), (4, 3, 1), (2, 3, 1)],
        ladders=[dict(pos=(3, 3, 0), dir="N", rise=2)],
    )
    assert level.step(level.home, "N") == level.home


def testBlockedLadderPickupCanRouteLoadAroundAnObstruction():
    level = arena(
        (3, 3, 0, "E"), [(3, 3, 1, "Y")],
        heights={(3, 2): 2, (3, 4): 1, (4, 4): 1},
        walls=[(3, 4, 2), (3, 5, 1), (2, 3, 1), (3, 1, 1), (5, 3, 1)],
        ladders=[dict(pos=(3, 3, 0), dir="N", rise=2)],
    )
    top = level.step(level.home, "N")
    level.validate(top)
    assert top.pos == (3, 2, 2) and top.head is None
    assert top.sausages[0].pos == (4, 4, 1)


def testToadsFollyClimbLiftsOverhangAgainstPillar():
    level = Level.load(levelsDir / "42-toads-folly.json")
    state = replace(
        level.home,
        pos=(-2, 0, 0),
        facing="S",
        sausages=(
            Link((-3, 0, 2), "X", 1),
            Link((2, 3, 1), "X"),
            Link((2, -3, 2), "X"),
        ),
    )
    level.validate(state)
    top = level.step(state, "W")
    level.validate(top)
    # World 4, 49s. The pillar stops the horizontal shift, but the
    # projecting link comes back down on the player's head.
    assert top.pos == (-3, 0, 2) and top.head == 0
    assert top.sausages[0].pos == (-3, 0, 3)
    back = level.step(top, "E")
    level.validate(back)
    assert back.head == 0 and back.sausages[0].pos == (-2, 0, 1)


def testLadderOntoSausage():
    g = Game(
        arena((3, 3, 0, "W"), [(3, 1, 0, "Y")], ladders=[dict(pos=[3, 3, 0], dir="N")])
    )
    assert g.step("N").riding == 0
    assert g.step("S") == g.level.home


def testPlatformPushAndSink():
    g = Game(lab("floating-dock"))
    assert g.step("E").platforms[0].cells[0] == (3, 1, 1)
    l = arena(
        (0, 2, 0, "E"),
        [(5, 0, 0, "Y")],
        holes=[(1, 2)],
        platforms=[dict(kind="fragile", cells=[[1, 2, 0]])],
    )
    t = l.step(l.home, "E")
    assert t.platforms[0].sunk and t.status == "lost"


def testGymRestoresDrop():
    env = GrillEnv(levels=[lab("fork-drop")])
    env.reset(seed=11)
    obs, *_ = env.step(directions.index("E"))
    assert 8 in obs["entities"][:, 0]
    snap = json.loads(json.dumps(env.getState()))
    env.reset()
    env.setState(snap)
    assert env.current.looseFork and env.current.riding == 0


def testForwardRideRetainsUnobstructedFork():
    l = arena((4, 2, 3, "W"), [(4, 1, 2, "Y")], heights={(4, 1): 2, (4, 2): 2})
    t = l.step(l.home, "E")
    assert t.pos == (3, 2, 1) and t.facing == "W" and t.riding == 0
    assert t.looseFork is None and t.fork == (2, 2, 1)
    l.validate(t)


def testSausageStrippedByAnotherPinnedLink():
    g = Game(
        arena(
            (0, 1, 0, "E"),
            [(2, 1, 0, "Y"), (1, 2, 0, "Y")],
            walls=[[3, 1, 0], [0, 2, 0]],
        )
    )
    assert g.step("E").skewered == 0
    assert g.step("W") == g.level.home


def testCatchAndCarryFallingSausage():
    g = Game(arena((1, 1, 0, "E"), [(3, 1, 0, "Y"), (2, 1, 1, "X")], walls=[[4, 1, 1]]))
    s = g.step("E")
    assert s.head == 1 and s.sausages[1].pos == (2, 1, 1)
    t = g.step("W")
    assert t.head == 1 and t.sausages[1].pos == (1, 1, 1)
    g.level.validate(t)


def testBracedPlatformAndLadderPull():
    deck = dict(kind="fragile", cells=[[2, 1, 1], [3, 1, 1]])
    l = arena((1, 1, 1, "E"), [(3, 1, 0, "Y")], heights={(1, 1): 1}, platforms=[deck])
    t = l.step(l.home, "E")
    assert t.pos == (2, 1, 1) and not t.platforms[0].sunk
    assert l.step(t, "E").riding is None
    l.validate(t)
    g = Game(lab("floating-dock"))
    assert g.step("E").platforms[0].rung == (3, 1, 1)
    # A stationary ladder at arm's length. Pull it back one tile.
    l = arena(
        (1, 1, 0, "E"),
        [(6, 1, 0, "Y")],
        platforms=[dict(deck, kind="floating", rung=[2, 1, 1], direction="W")],
    )
    t = l.step(l.home, "W")
    assert t.platforms[0].rung == (1, 1, 1) and t.pos == (0, 1, 0)
    assert l.step(t, "E") == t
    assert l.step(replace(t, facing="W"), "E") == replace(t, facing="W")
    assert l.step(replace(t, facing="N"), "E").pos == (1, 1, 1)


def testSinkingSuspendedDeck():
    l = arena(
        (1, 1, 0, "E"),
        [(6, 1, 0, "Y")],
        platforms=[dict(kind="suspended", cells=[[4, 3, 1]])],
    )
    assert l.step(l.home, "W").platforms[0].sunk


def testBlockedLedgePreservesHeadLoad():
    l = arena((2, 2, 1, "E"), [(2, 2, 2, "Y")], heights={(2, 2): 1}, head=0)
    t = l.step(l.home, "E")
    assert t == l.home and t.head == 0
    l.validate(t)


def testGymEncodesPlatformAndHead():
    env = GrillEnv(levels=[lab("floating-dock"), lab("head-carry")])
    obs, _ = env.reset()
    assert env.observation_space.contains(obs)
    decks = obs["entities"][obs["entities"][:, 0] == 10]
    assert len(decks) == 4 and decks[0, 11] == directions.index("W") + 1
    obs, _ = env.reset(options={"level": 1})
    assert env.observation_space.contains(obs)
    assert 9 in obs["entities"][:, 0]


@pytest.mark.parametrize("up", list(D))
def testLadderApproaches(up):
    base = (3, 2, 0)
    high = add(add(base, D[up]), (0, 0, 1))
    for facing in D:
        # A suspended ladder exit avoids a wall hiding the facing check.
        l = arena(
            (*base, facing),
            [(6, 1, 0, "Y")],
            ladders=[dict(pos=base, dir=up)],
            platforms=[dict(kind="floating", cells=[high])],
        )
        t = l.step(l.home, up)
        if D[up][0] * D[facing][0] + D[up][1] * D[facing][1]:
            assert t == l.home
        else:
            assert t.pos == high and t.facing == facing


def testBackwardsClimbWithSkeweredLink():
    level = arena(
        (2, 2, 0, "E"),
        [(4, 2, 0, "Y")],
        walls=[(5, 2, 0)],
        heights={(2, 2): 0},
        ladders=[dict(pos=(3, 2, 0), dir="W")],
        platforms=[dict(kind="floating", cells=[[2, 2, 1]])],
    )
    game = Game(level)
    held = game.step("E")
    assert held.skewered == 0
    assert game.step("W") == held and game.actions == ["E"]


def testForklessClimbAndDescent():
    l = arena(
        (1, 1, 0, "E"),
        [(5, 1, 0, "Y")],
        heights={(2, 1): 1},
        ladders=[dict(pos=[1, 1, 0], dir="E")],
        looseFork=dict(pos=[6, 1, 0], facing="E"),
    )
    t = l.step(l.home, "E")
    assert t.pos == (2, 1, 1) and l.step(t, "W") == l.home
    backward = replace(l.home, facing="W")
    assert l.step(backward, "E") == backward


@pytest.mark.parametrize("direction", D)
def testApproachHandleAllHeadings(direction):
    d = D[direction]
    pos = (3, 2, 0)
    fork = add(pos, d, 2)
    g = Game(
        arena(
            (*pos, direction),
            [(0, 4, 0, "X")],
            looseFork=dict(pos=fork, facing=direction),
        )
    )
    initial = g.state
    s = g.step(direction)
    assert s.pos == add(pos, d) and s.fork == fork and s.looseFork is None
    assert g.actions == [direction] and g.undo() == initial


@pytest.mark.parametrize("direction", D)
def testApproachProngsPushesFork(direction):
    d = D[direction]
    heading = next(k for k, v in D.items() if v == tuple(-x for x in d))
    fork = (3, 2, 0)
    g = Game(
        arena(
            (*add(fork, d), heading),
            [(0, 4, 0, "X")],
            looseFork=dict(pos=fork, facing=direction),
        )
    )
    s = g.step(heading)
    assert s.pos == fork and s.looseFork == Fork(add(fork, d, -1), direction)


def testTurnToHandleReattachesPinnedLinkAndAllowsCrabWalk():
    g = Game(
        arena(
            (1, 2, 0, "N"),
            [(2, 2, 0, "Y")],
            looseFork=dict(pos=[2, 2, 0], facing="E", pinned=0),
        )
    )
    t = g.step("E")
    assert t.pos == (1, 2, 0) and t.skewered == 0 and t.looseFork is None
    assert g.step("N").sausages[0].pos == (2, 1, 0)
    assert g.state.facing == "E"
    assert g.undo() == t and g.undo() == g.level.home


@pytest.mark.parametrize("height", [1, 2, 3])
@pytest.mark.parametrize("heading", ["E", "W"])
def testWalkingOffLedgeBlockedEitherWay(height, heading):
    g = Game(arena((3, 2, height, heading), [(6, 2, 0, "Y")], heights={(3, 2): height}))
    for d in ["E", "W"]:
        assert g.step(d) == g.level.home
    assert not g.history


def testWaterBlocksBeforePushingAndForkCanOverhang():
    g = Game(arena((1, 2, 0, "E"), [(4, 2, 0, "Y")], holes=[(3, 2), (5, 2), (5, 3)]))
    s = g.step("E")
    assert s.pos == (2, 2, 0) and s.fork == (3, 2, 0)
    assert g.step("E") == s and g.actions == ["E"]
    assert g.undo() == g.level.home


def testNoPickupThroughFence():
    b = arena(
        (1, 2, 0, "N"),
        [(5, 1, 0, "Y")],
        looseFork=dict(pos=[2, 2, 0], facing="E"),
        fences=[dict(pos=[1, 2, 0], dir="E")],
    )
    assert b.step(b.home, "E").looseFork == b.home.looseFork


def testGymWaterIsNonterminalAndDoesNotCountAsMove():
    b = arena((1, 2, 0, "E"), [(5, 1, 0, "Y")], holes=[(2, 2)])
    env = GrillEnv(levels=[b])
    env.reset(seed=3)
    _, _, done, timeout, _ = env.step(directions.index("E"))
    assert not done and not timeout and env.current == b.home
    assert env.steps == 1 and env.moves == 0


@pytest.mark.parametrize("key,x", [("E",4),("W",2)])
@pytest.mark.parametrize("obstruction", ["wall","sausage","clear"])
def testHeadSweepCorner(key, x, obstruction):
    # Both the start and the final position are clear. Only the diagonal
    # occupied by the free end during the quarter turn varies.
    links = [(3,2,1,"Y")]
    if obstruction == "sausage":
        links.extend([(x,1,0,"Y"),(x,1,1,"Y")])
    level = arena((3,3,0,"N"), links, head=0,
                  walls=[(x,2,1)] if obstruction=="wall" else [])
    t = level.step(level.home,key)
    level.validate(t)
    if obstruction == "clear":
        assert t.facing == key and t.head == 0
        assert t.sausages[0].axis == "X"
    else:
        assert t.facing == key and t.pos == level.home.pos
        assert t.head == 0 and t.sausages[0] == level.home.sausages[0]
        if obstruction == "sausage":
            assert [b.pos for b in t.sausages[1:]] == [(2*x-3,1,z) for z in (0,1)]


@pytest.mark.parametrize("order", [(0,1,2), (2,1,0), (1,0,2)])
def testHeadPushTransfersSupport(order):
    items = [(4,1,0,"Y"),(4,1,1,"Y"),(3,2,1,"Y")]
    level = arena((3,3,0,"E"), [items[j] for j in order], head=order.index(2))
    t = level.step(level.home, "E")
    level.validate(t)
    assert t.head is None and t.pos == (4,3,0)
    bottom, middle, load = [t.sausages[order.index(j)] for j in range(3)]
    assert bottom.pos == (4,1,0)
    assert (middle.pos,middle.down) == ((5,1,0),1)
    assert (load.pos,load.down) == ((4,2,1),0)
    assert level.step(t,"S").sausages == t.sausages


@pytest.mark.parametrize("key,x", [("E",4),("W",2)])
def testHeadBlockedAtPivotDestination(key, x):
    level = arena((3,3,0,"N"), [(3,2,1,"Y")], head=0, walls=[(x,3,1)])
    s = level.step(level.home,key)
    assert s == replace(level.home, facing=key)
    level.validate(s)
    # A separate wall at fork height still stops Stephen.
    low = arena((3,3,0,"N"), [(3,2,1,"Y")], head=0, walls=[(x,3,1),(x,3,0)])
    assert low.step(low.home,key) == low.home


def testBlockedOverheadCrosswiseWalkDropsInPlace():
    level = arena((3,3,0,"E"), [(3,2,1,"Y")], head=0, walls=[(4,2,1)])
    t = level.step(level.home,"E")
    level.validate(t)
    assert t.pos == (4,3,0) and t.head is None
    assert t.sausages[0] == replace(level.home.sausages[0], pos=(3,2,0))
