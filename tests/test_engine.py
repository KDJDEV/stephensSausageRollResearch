import json, random
from dataclasses import replace

import pytest

from sim.engine import Game, Level, Link, State, levelsDir, D, add
from sim.bridge import dispatch


def board(*links, player=(0, 0, 0, "E"), grills=(), walls=(), remove=(), skewer=False):
    terrain = [
        (x, y, 0)
        for x in range(7)
        for y in range(3)
        if (x, y, 0) not in grills and (x, y, 0) not in remove
    ]
    return Level(
        dict(
            name="Test",
            terrain=terrain,
            walls=walls,
            grills=grills,
            sausages=[dict(pos=l[:3], axis=l[3]) for l in links],
            player=dict(pos=player[:3], facing=player[3]),
            experimentalSkewer=skewer,
        )
    )


def testAxialSlideAndBurn():
    g = Game(board((2, 0, 0, "X"), grills=[(4, 0, 0), (5, 0, 0)]))
    assert g.step("E").sausages[0].heat == (0, 1, 0, 0)
    assert g.step("E").sausages[0].heat == (1, 2, 0, 0)
    burned = g.state
    assert burned.status == "burned" and g.step("S") == burned
    assert g.undo().status == "playing"
    assert g.step("E") == burned


def testTransverseRollAndHome():
    g = Game(board((2, 0, 0, "Y"), grills=[(x, y, 0) for x in (3, 4) for y in (0, 1)]))
    assert g.step("E").sausages[0].down == 1
    assert g.step("E").sausages[0].down == 0
    assert g.state.status == "playing"
    assert g.step("W").status == "playing"
    assert g.step("W").status == "won"
    assert g.undo().status == "playing"
    assert g.reset() == g.level.home and g.history == []


def testBodyPushBackward():
    g = Game(board((1, 0, 0, "Y"), player=(2, 0, 0, "E")))
    assert g.step("W").sausages[0].pos == (0, 0, 0)
    assert g.state.facing == "E"


def testCornerAndPostRebound():
    g = Game(board((1, 1, 0, "X")))
    assert g.step("S").sausages[0].pos == (1, 2, 0)
    g = Game(board((1, 1, 0, "X"), walls=[(0, 1, 0)]))
    s = g.step("S")
    assert s.pos == g.level.home.pos and s.facing == "E"
    assert s.sausages[0].pos == (1, 2, 0)
    assert len(g.history) == 1
    assert g.undo() == g.level.home


def testForkCannotPassThroughCorner():
    g = Game(board((4, 0, 0, "Y"), walls=[(1, 1, 0)]))
    assert g.step("S") == g.level.home


def testOneEndSupportAndWaterLoss():
    g = Game(board((2, 0, 0, "Y"), remove=[(3, 0, 0), (4, 0, 0), (4, 1, 0)]))
    assert g.step("E").status == "playing"
    assert g.step("E").status == "lost" and g.state.sausages[0].lost
    assert not g.undo().sausages[0].lost


def testParallelOverhangTravelsWithBase():
    # A single supported half still couples these parallel rollers.
    g = Game(board((2, 0, 0, "Y"), (2, 1, 1, "Y")))
    lower, upper = g.step("E").sausages
    assert lower.pos == (3, 0, 0) and upper.pos == (3, 1, 1) and upper.down == 1
    g.level.validate(g.state)


def testSimultaneousBranch():
    g = Game(board((2, 0, 0, "Y"), (3, 0, 0, "X"), (3, 1, 0, "X")))
    assert [b.pos[0] for b in g.step("E").sausages] == [3, 4, 4]
    g = Game(board((2, 0, 0, "Y"), (3, 0, 0, "X"), (3, 1, 0, "X"), walls=[(5, 1, 0)]))
    # The blocked branch pins the first sausage. None of the three rolls.
    pinned = g.step("E")
    assert pinned.sausages == g.level.home.sausages
    assert pinned.pos == (1, 0, 0) and pinned.skewered == 0
    assert g.undo() == g.level.home


def testSkewerLiftAndDescent():
    g = Game(Level.load(levelsDir / "lab-lift.json"))
    assert g.step("W").skewered == 0
    for d in "EEE":
        assert g.step(d).sausages[0].down == 0
    bottom = g.state
    assert g.step("N").pos == (5, 2, 1)
    assert g.state.facing == bottom.facing == "W" and g.state.skewered == 0
    assert g.state.sausages[0].pos == (4, 2, 1)
    assert g.state.sausages[0].heat == (1, 0, 0, 0)
    assert g.step("S").pos == bottom.pos
    assert g.state.sausages[0].pos == bottom.sausages[0].pos


def testPostReleasesFreeHalf():
    g = Game(board((2, 0, 0, "Y"), walls=[(3, 0, 0), (1, 1, 0)], skewer=True))
    assert g.step("E").skewered == 0
    assert g.step("W").skewered is None
    assert g.state == g.level.home


@pytest.mark.parametrize("heading", list(D))
@pytest.mark.parametrize("axis", ["X", "Y"])
def testSkewerSidestepsBothWaysWithoutRotating(heading, axis):
    # Use a clear board so a wall cannot accidentally make this test pass.
    level = board((5, 1, 0, "Y"), player=(3, 1, 0, heading), skewer=True)
    pos = level.home.fork
    if heading == "N" and axis == "Y":
        pos = (3, -1, 0)
    elif heading == "W" and axis == "X":
        pos = (1, 1, 0)
    food = Link(pos, axis, 1, (1, 0, 0, 1))
    held = replace(level.home, sausages=(food,), skewered=0)
    level.validate(held)
    for direction in ("EW" if heading in "NS" else "NS"):
        moved = level.step(held, direction)
        delta = D[direction]
        assert moved.pos == add(held.pos, delta)
        assert moved.fork == add(held.fork, delta)
        assert moved.facing == heading and moved.skewered == 0
        assert moved.sausages == (replace(food, pos=add(pos, delta)),)
        level.validate(moved)
        reverse = next(key for key in D if D[key] == tuple(-x for x in delta))
        assert level.step(moved, reverse) == held


def testSkewerSidestepPushesWithFreeEndOrStopsAtWall():
    # Eastward thrust pins the first link. A south step then contacts
    # the next link via the far end of the carried sausage.
    links = ((2, 0, 0, "X"), (3, 1, 0, "X"))
    game = Game(board(*links, walls=[(4, 0, 0)], skewer=True))
    held = game.step("E")
    after = game.step("S")
    assert after.pos == (1, 1, 0) and after.facing == "E"
    assert after.sausages == (Link((2, 1, 0), "X"), Link((3, 2, 0), "X", 1))
    assert game.undo() == held
    blocked = Game(board(*links, walls=[(4, 0, 0), (4, 2, 0)], skewer=True))
    assert blocked.step("E") == blocked.step("S") == held
    assert blocked.actions == ["E"]


def testSidestepOntoGrillPreservesDownFaceAndCooks():
    game = Game(Level.load(levelsDir / "lab-lift.json"))
    held = game.step("W")
    moved = game.step("N")
    assert moved.facing == "W" and moved.pos == (2, 2, 0)
    assert moved.sausages[0] == Link((1, 2, 0), "Y", 0, (1, 0, 0, 0))
    assert game.undo() == held


def testBlockedSidestepsAndTurningAfterRelease():
    game = Game(
        board((2, 0, 0, "Y"), walls=[(3, 0, 0), (1, 1, 0), (2, -1, 0)], skewer=True)
    )
    held = game.step("E")
    assert held.skewered == 0
    assert game.step("N") == game.step("S") == held
    assert game.actions == ["E"] and game.history == [game.level.home]
    assert game.step("W").skewered is None
    assert game.step("N").facing == "N"
    game.undo()
    assert game.undo() == held
    assert game.step("N") == held


def testWaterBlocksAndHeatRecoils():
    g = Game(board((4, 0, 0, "Y"), grills=[(1, 0, 0)]))
    assert g.step("E") == g.level.home
    g = Game(board((4, 0, 0, "Y"), remove=[(1, 0, 0)]))
    assert g.step("E") == g.level.home
    assert not g.history and not g.actions


def testSerialization():
    level = Level.load(levelsDir / "02-southjaunt.json")
    g = Game(level)
    state = g.replay("NSWWS")[-1]
    assert state.clone() == State.read(state.serialize())
    assert state is not state.clone()
    assert len(set([state, State.read(state.serialize()), level.home])) == 2
    assert g.replay("NSWWS")[-1] == state
    assert (
        dispatch(json.dumps(dict(level=level.data, state=state.toDict(), action="S")))
        == g.step("S").serialize()
    )


def testInvalidLevel():
    with pytest.raises(ValueError):
        board((0, 0, 0, "Y"))
    with pytest.raises(ValueError):
        board((2, 0, 1, "X"))
    with pytest.raises(ValueError):
        board((2, 0, 0, "Y"), (2, 1, 0, "X"))


@pytest.mark.parametrize(
    "path",
    sorted(levelsDir.glob("*.json"))
    + sorted((levelsDir.parent / "drafts").glob("*.json")),
    ids=lambda p: p.stem,
)
def testInvariants(path):
    level = Level.load(path)
    rng = random.Random(673)
    s = level.home
    for _ in range(300):
        action = rng.choice(list(D))
        t = level.step(s, action)
        assert t == level.step(s, action)
        level.validate(t)
        s = t if t.status == "playing" else level.home


def testParallelStackClearsTheForkTogether():
    g = Game(board((2, 0, 0, "Y"), (2, 0, 1, "Y")))
    assert g.step("E").sausages[1] == Link((3, 0, 1), "Y", 1)


def testHotTileRecoil():
    g = Game(board((2, 0, 0, "Y"), grills=[(1, 0, 0)]))
    s = g.step("E")
    assert s.pos == (0, 0, 0) and s.sausages[0].pos == (3, 0, 0)
    assert g.undo() == g.level.home


def testWretchSidestepsAndUndo():
    game = Game(Level.load(levelsDir.parent / "drafts/41-wretchs-retreat.json"))
    held = game.replay("WSWESNWWW")[-1]
    assert held.skewered == 1 and held.pos == (5, 3, 0)
    for action, y in [("S", 4), ("N", 2)]:
        moved = game.step(action)
        assert moved.pos == (5, y, 0) and moved.facing == "W"
        assert moved.sausages[1] == replace(held.sausages[1], pos=(3, y, 0))
        assert game.undo() == held


def testCarriedLinkBlockFeedbackIsBrowserOnly():
    level = board((2, 0, 0, "X"), walls=[(4, 0, 0), (3, 1, 0)], skewer=True)
    held = level.step(level.home, "E")
    assert held.skewered == 0
    doc = dict(level=level.data, state=held.toDict(), action="S")
    assert dispatch(json.dumps(doc)) == held.serialize()
    result = json.loads(dispatch(json.dumps(dict(doc, explain=True))))
    assert State.read(result["state"]) == held
    assert "Sausage" in result["reason"] and "(3, 1, 0)" in result["reason"]


@pytest.mark.parametrize("axis", ["X", "Y"])
def testGrillRecoilPinsDirectlyAndRestores(axis):
    g = Game(
        board(
            (2, 0, 0, axis), grills=[(1, 0, 0)], walls=[(4 if axis == "X" else 3, 0, 0)]
        )
    )
    t = g.step("E")
    assert t.pos == g.level.home.pos and t.facing == "E" and t.skewered == 0
    assert t.sausages[0] == Link((1, 0, 0), axis, 0, (1, 0, 0, 0))
    g.level.validate(t)
    assert len(g.history) == 1 and g.undo() == g.level.home
    assert g.replay("E")[-1] == t


def testSkeweredSausageCanCompleteBurnerRecoil():
    g = Game(board((2, 0, 0, "X"), grills=[(1, 0, 0)], walls=[(4, 0, 0)]))
    held = g.step("E")
    assert held.skewered == 0

    recoiled = g.step("E")

    assert recoiled.pos == held.pos and recoiled.skewered == held.skewered
    assert recoiled.status == "burned"
    assert recoiled.sausages[0] == replace(held.sausages[0], heat=(2, 0, 0, 0))


def testGrillRecoilExposesTransientOverheadLoad():
    level = board((4, 2, 0, "X"), grills=[(1, 0, 0)])
    state = replace(level.home, sausages=(Link((0, 0, 1), "X"),), head=0)
    level.validate(state)

    result = json.loads(
        dispatch(
            json.dumps(
                dict(level=level.data, state=state.toDict(), action="E", explain=True)
            )
        )
    )

    assert State.read(result["state"]) == state
    assert result["reason"] is None
    transient = State.read(result["recoil"][0])
    assert transient.pos == (1, 0, 0)
    assert transient.sausages[0].pos != state.sausages[0].pos


def testGrillPickupCanBurnOnRetraction():
    level = board((2, 0, 0, "Y"), grills=[(1, 0, 0)], walls=[(3, 0, 0)])
    ready = replace(level.home, sausages=(Link((2, 0, 0), "Y", 0, (1, 0, 0, 0)),))
    t = level.step(ready, "E")
    assert t.status == "burned" and t.pos == ready.pos and t.skewered == 0
    assert t.sausages[0].heat == (2, 0, 0, 0)
