"""Recording landmarks and short movement checks for the World 6 drafts."""

from dataclasses import replace

from sim.catalogue import campaignPaths
from sim.engine import Game, Level, State


def board(number):
    return Level.load(campaignPaths()[number - 1])


def testFolkloreBeforeFirstPush():
    level = board(61)
    assert level.home.pos == (-1, 1, 0)
    assert level.home.sausages[3].pos == (1, -1, 0)
    assert all((0, y, 0) not in level.surfaces for y in range(-9, -3))
    assert (0, -10, 0) in level.surfaces


def testDecayUpperShelfAndSupport():
    level = board(62)
    lower, upper = level.home.sausages[2:]
    span = level.home.platforms[1]
    assert upper.pos == (-1, -6, 2)
    assert (1, -5, 3) in span.cells
    x, y, z = lower.pos
    assert (x, y, z + 1) in span.blocks


def testStaggeredHotEnds():
    blue, white = board(65).home.platforms
    assert set(blue.hot) == {(3, 1, 0), (3, 2, 0)}
    assert set(white.hot) == {(4, 0, 0), (4, 1, 0)}
    assert (4, 2, 0) not in white.cells


def testSuspensionBridgeOpenWater():
    level = board(69)
    left, right = level.home.platforms
    assert max(x for x, y, z in left.cells) == 3
    assert min(x for x, y, z in right.cells) == 5
    assert (4, -3, 0) not in level.surfaces


def testDamWestClimb():
    game = Game(board(71))
    states = game.replay("EWNSWNNNW")
    assert (-2, 1, 1) in [s.pos for s in states]
    assert states[-1].pos == (-3, -2, 2)
    assert all(not s.platforms[0].sunk for s in states)


def testDecayLiftAtShortLadder():
    # 151-152 s. The pierced end is beside Stephen. The other end lifts
    # the projecting block of the white tower as he steps up.
    level = board(62)
    home = level.home
    west, roller, rear, upper = home.sausages
    tower, span = home.platforms
    assert set(tower.cells) == {(-3, -3, 3), (-3, -4, 3)}
    assert {z for x, y, z in tower.blocks if y == -4} == {-1, 0, 1, 2}
    assert {z for x, y, z in tower.blocks if y == -3} == {1, 2}
    before = replace(
        home, pos=(0, -1, 0), facing="W", skewered=1,
        sausages=(west, replace(roller, pos=(-1, -2, 0)), rear, upper),
        platforms=(tower.moved((2, 1, 0)), span),
    )
    level.validate(before)
    after = level.step(before, "N")
    assert after.pos == (0, -2, 1)
    assert after.sausages[1].pos == (-1, -3, 1)
    assert after.skewered == 1
    assert after.platforms == (before.platforms[0].moved((0, -1, 1)), span)
    level.validate(State.read(after.serialize()))
    # Descend in open water without leaving the pillar behind.
    assert level.step(after, "S") == before
    across = level.step(after, "E")
    assert across.platforms[0] == after.platforms[0].moved((1, 0, 0))
    level.validate(across)
    assert (0, -4, 0) in set(across.platforms[0].blocks) & level.surfaces
    returned = level.step(level.step(across, "W"), "S")
    assert returned.pos == before.pos
    assert returned.sausages == before.sausages
    assert returned.platforms == across.platforms
    level.validate(State.read(returned.serialize()))

    # A ceiling in the vertical path blocks the whole input atomically.
    ceiling = Level(dict(level.data, walls=[*level.data["walls"], [-1, -2, 4]]))
    ceiling.validate(before)
    assert ceiling.step(before, "N") == before


def testDecaySteppedSpan():
    level = board(62)
    home = level.home
    span = home.platforms[1]
    assert (3, -5, 0) in span.cells
    assert {z for x, y, z in span.blocks if x == 3} == {2}
    start = replace(home, pos=(0, -4, 0), facing="E")
    level.validate(start)
    rolled = level.step(start, "E")
    assert rolled.sausages[2].pos == (3, -5, 0)
    assert rolled.platforms[1] == home.platforms[1].moved((0, 0, -1))
    assert (3, -5, -1) in rolled.platforms[1].cells
    level.validate(State.read(rolled.serialize()))

    # Separate checkpoint with the fork through the southern half.
    pull = replace(rolled, pos=(4, -4, 0), facing="W", skewered=2)
    level.validate(pull)
    released = level.step(pull, "S")
    assert released.sausages[2].pos == (3, -4, 0)
    assert released.platforms[1].sunk
    level.validate(released)


def testDamStartsInChannelAndLiftsWithFork():
    game = Game(board(71))
    gate = game.state.platforms[0]
    assert (1, -3, -1) in gate.blocks
    assert (1, -3, 0) in gate.cells
    assert (1, -3) not in game.level.heights
    assert game.state.sausages[0].pos == (1, -3, 0)
    before, lifted, landed = game.replay("EWNNNWS")[-3:]
    assert before.platforms[0] == gate
    assert lifted.platforms[0] == gate.moved((-1, 0, 1))
    assert lifted.sausages[0].pos == (0, -3, 1)
    assert landed.platforms[0] == gate.moved((-1, 1, 1))
    assert landed.sausages[0].pos == (0, -2, 1)
    assert game.step("S").platforms[0] == landed.platforms[0]
