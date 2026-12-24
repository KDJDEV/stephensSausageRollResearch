"""Shared fork and roller support. Coordinates inferred from the supplied image."""
from dataclasses import replace

import pytest
from sim.engine import D, Game, Level, Link, add, levelsDir
from sim.env import GrillEnv, directions


def testEscarpmentForkCarry():
    level = Level.load(levelsDir / "29-cold-escarpment.json")
    pose = Level.load(levelsDir.parent / "docs/fork-carry.json").home
    level.validate(pose)
    assert pose.fork == (10,12,0)
    result = level.step(pose, "W")
    assert result.pos == (10,12,0) and result.fork == (9,12,0)
    upper, lower = result.sausages
    assert upper.cells() == ((8,12,1),(9,12,1))
    assert lower.cells() == ((8,11,0),(8,12,0))
    assert upper.down == 0 and lower.down == 1
    assert result.skewered is None and result.head is None
    level.validate(result)
    env = GrillEnv(levels=[level])
    env.reset()
    saved = env.getState()
    saved["state"] = pose.toDict()
    env.setState(saved)
    env.step(directions.index("W"))
    assert env.current == result
    env.close()


@pytest.mark.parametrize("key", D)
@pytest.mark.parametrize("reverseOrder", [False, True])
def testForkCarry(key, reverseOrder):
    d = D[key]
    base = (4,4,0)
    tip = add(base,d,-1)
    upper = (*min(base,tip)[:2],1)
    links = [dict(pos=base,axis="Y" if d[0] else "X"),
             dict(pos=upper,axis="X" if d[0] else "Y",down=1,heat=[1,0,0,1])]
    if reverseOrder:
        links.reverse()
    game = Game(Level(dict(name="Fork support", player=dict(pos=add(tip,d,-1),facing=key),
                           terrain=[(x,y,0) for x in range(9) for y in range(9)],
                           grills=[], sausages=links)))
    start = game.state
    for distance in (1,2,3):
        state = game.step(key)
        top, bottom = state.sausages if reverseOrder else state.sausages[::-1]
        assert top == Link(add(upper,d,distance),top.axis,1,(1,0,0,1))
        assert add(state.fork,(0,0,1)) in top.cells()
        assert bottom.pos == add(base,d,distance) and bottom.down == distance % 2
        game.level.validate(state)
    for _ in range(3):
        game.undo()
    assert game.state == start


def testForkMustBeUnderTheLoad():
    level = Level.load(levelsDir.parent / "docs/fork-carry.json")
    # Push the other half of the same roller. No tine under the upper link.
    pose = replace(level.home,pos=(11,11,0))
    level.validate(pose)
    result = level.step(pose,"W")
    assert result.sausages[0].pos == (7,12,1)
    assert result.sausages[1].pos == (8,11,0)


def testBlockedForkLoadDropsWhilePlayerStepsAway():
    terrain = [
        (x, y, 0)
        for x in range(7)
        for y in range(5)
        if (x, y) not in {(4, 0), (5, 0)}
    ]
    level = Level(
        dict(
            name="Head carry",
            terrain=terrain,
            grills=[(4, 0, 0), (5, 0, 0)],
            walls=[(4, 2, 1)],
            ladders=[],
            player=dict(pos=(2, 2, 0), facing="E"),
            sausages=[dict(pos=(2, 2, 1), axis="X")],
            goal=dict(cookAll=True, returnHome=False),
            head=0,
        )
    )
    state = replace(
        level.home,
        pos=(4, 2, 0),
        facing="W",
        sausages=(Link((2, 2, 1), "X"),),
        head=None,
    )
    level.validate(state)
    feedback = []

    result = level.step(state, "E", feedback=feedback)

    assert not feedback
    assert result.pos == (5, 2, 0)
    assert result.head is None and result.sausages[0].pos == (2, 2, 0)
    level.validate(result)


def testCarriedLinksKeepTheirFace():
    level = Level.load(levelsDir.parent / "docs/fork-carry.json")
    for field, pos in [("head",(10,11,1)),("skewered",(9,11,0))]:
        link = Link(pos,"Y",1,(1,0,1,0))
        other = Link((1,2,0),"X")
        s = replace(level.home,pos=(10,11,0),sausages=(link,other),**{field:0})
        level.validate(s)
        result = level.step(s,"W")
        assert result.sausages[0] == replace(link,pos=add(pos,D["W"]))
        level.validate(result)
