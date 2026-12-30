"""User-specified gravity and inferred support cases. These are regression
tests of the simulator, separate from the movie checkpoints."""

from dataclasses import replace
import pytest
from sim.catalogue import campaignPaths
from sim.engine import Game, Level, State
from sim.env import GrillEnv, directions
from sim.physics import Motion


def canopy(world=6):
    return dict(
        name="Last support",
        world=world,
        terrain=[[x, 0, 0] for x in range(6)],
        grills=[],
        player=dict(pos=[0, 0, 0], facing="E"),
        platforms=[dict(kind="floating", rigid=True, cells=[[2, 1, 1], [2, 2, 1]])],
        sausages=[dict(axis="Y", pos=[2, 0, 0])],
    )


def testOpeningSupport():
    assemblies = 0
    for path in campaignPaths()[59:86]:
        level = Level.load(path)
        assert level.gravityDecks
        assert level.home.status == "playing"
        assert all(not k.sunk for k in level.home.platforms), path
        assemblies += len(level.home.platforms)
    assert assemblies == 49  # Includes the movable grill in Wobblecliff.


@pytest.mark.parametrize(
    "number,keys", [(60, "NNWW"), (75, "WWSNN"), (83, "NESSWWNNE"), (86, "SEWWWWWNW" + "WSENW" * 4)]
)
def testLastSupport(number, keys):
    g = Game(Level.load(campaignPaths()[number - 1]))
    g.replay(keys[:-1])
    before = g.state
    assert not any(k.sunk for k in before.platforms)
    end = g.step(keys[-1])
    assert end.status == "playing"
    assert [i for i, k in enumerate(end.platforms) if k.sunk] == [0]
    assert State.read(end.serialize()) == end
    g.level.validate(end)
    assert g.undo() == before
    assert g.step(keys[-1]) == end
    assert g.reset() == g.level.home


@pytest.mark.parametrize("world", [6, 7])
def testRollAwayAndNoGhostContacts(world):
    data = canopy(world)
    data["platforms"][0].update(
        blocks=[[2, 1, 2]], hot=[[2, 2, 1]], rung=[2, 1, 1], direction="N"
    )
    g = Game(Level(data))
    s = g.step("E")
    deck = s.platforms[0]
    assert deck.sunk and deck.cells[0] == (4, 1, 1)
    m = Motion(g.level, s)
    assert not m.structureAt(deck.blocks[0])
    assert not m.hot(deck.hot[0])
    assert not m.deckAt(deck.rung)
    assert m.deckLadder((0, -1, 0), None) is None
    assert g.step("E").sausages[0].pos == (4, 0, 0)
    assert g.step("E").platforms == (deck,)
    with pytest.raises(ValueError):
        g.level.validate(replace(s, platforms=(replace(deck, hot=()),)))


def testBlockedPushRollsBack():
    data = canopy()
    data["walls"] = [[4, 1, 1]]
    g = Game(Level(data))
    assert g.step("E") == g.level.home and not g.history


def testUnsupportedOnResetAndNoFalseAnchorFromPassenger():
    data = canopy()
    data["sausages"][0]["pos"] = [0, 0, 0]
    data["player"] = dict(pos=[2, 1, 1], facing="E")
    s = Level(data).home
    assert s.platforms[0].sunk and s.status == "lost"


def testMutualSupportIsNotGround():
    data = canopy()
    data["platforms"][0].update(
        cells=[[2, 1, 0], [2, 2, 0], [2, 1, 2]], blocks=[[2, 1, 1]]
    )
    data["sausages"][0]["pos"] = [2, 1, 0]
    s = Level(data).home
    assert s.platforms[0].sunk and s.sausages[0].lost and s.status == "lost"
    data["terrain"].append([2, 2, 0])
    data["platforms"][0]["cells"].remove([2, 2, 0])
    assert not Level(data).home.platforms[0].sunk


@pytest.mark.parametrize("land", [False, True])
def testCargoFallsAfterLastBraceLeaves(land):
    data = canopy()
    data["sausages"].append(dict(axis="Y", pos=[2, 2, 1]))
    if land:
        data["grills"] = [[4, 2, 0]]
    g = Game(Level(data))
    s = g.step("E")
    g.level.validate(s)
    assert s.platforms[0].sunk and s.sausages[1].pos == (4, 2, 0)
    assert s.sausages[1].lost == (not land)
    assert s.sausages[1].heat == (int(land), 0, 0, 0)
    assert s.status == ("playing" if land else "lost")


@pytest.mark.parametrize("reverseOrder", [False, True])
def testSupportChainFallsTogether(reverseOrder):
    data = canopy()
    # The lower raft supports cargo that braces the upper one.
    data["sausages"].append(dict(axis="Y", pos=[2, 2, 1]))
    data["platforms"].append(dict(kind="floating", rigid=True, cells=[[2, 2, 2]]))
    if reverseOrder:
        data["platforms"].reverse()
    g = Game(Level(data))
    assert not any(k.sunk for k in g.state.platforms)
    s = g.step("E")
    assert all(k.sunk for k in s.platforms)
    assert s.sausages[1].lost


def testGymMarksAllPartsAndRestores():
    env = GrillEnv(levels=[Level.load(campaignPaths()[59])])
    env.reset(seed=21)
    before = env.getState()
    for key in "NNWW":
        obs, _, done, _, _ = env.step(directions.index(key))
    rows = obs["entities"]
    for kind in (10, 13):
        parts = rows[rows[:, 0] == kind]
        assert len(parts) > 0 and all(parts[:, 10] == 1)
    assert not done
    after = env.getState()
    assert not env.setState(before)["entities"][:, 10].any()
    assert (env.setState(after)["entities"] == rows).all()


def testAnotherBraceKeepsCanopyUp():
    data = canopy(7)
    data["sausages"].append(dict(axis="Y", pos=[4, 0, 0]))
    g = Game(Level(data))
    s = g.step("E")
    assert s.platforms[0].cells[0] == (4, 1, 1)
    assert not s.platforms[0].sunk


def testSinkingDoesNotDropCargoThatStillHasSupport():
    data = canopy()
    data["sausages"].append(dict(axis="Y", pos=[2, 1, 1]))
    g = Game(Level(data))
    s = g.step("E")
    assert s.platforms[0].sunk and s.sausages[1].pos == (3, 1, 1)
    assert s.status == "playing"
    g.level.validate(s)


def testForkAndItsLoadFallWithPlatform():
    data = canopy()
    data["looseFork"] = dict(pos=[2, 2, 1], facing="N")
    data["sausages"].append(dict(axis="Y", pos=[2, 2, 2]))
    data["platforms"][0]["cells"] = [[2, 2, 1]]
    g = Game(Level(data))
    assert g.state.platforms[0].sunk and g.state.looseFork.lost
    assert g.state.status == "lost" and g.state.sausages[1].lost
    g.level.validate(g.state)


def testApexLadderDropsWithCube():
    game = Game(Level.load(campaignPaths()[71]))
    after = game.replay("SWNNEWSSWWNNWEEESSESNEEW")[-1]
    beam, cube = after.platforms
    assert not cube.sunk
    assert cube.blocks == ((4, -1, 5),)
    assert cube.rung == (4, -1, 6)
    game.level.validate(State.read(after.serialize()))


def testBackboneCubeLandsOnForkThenLosesSupport():
    game = Game(Level.load(campaignPaths()[73]))
    supported = game.replay("SWW")[-1]
    ladder, cube = supported.platforms
    assert ladder.rung == (-4, 1, 3)
    assert supported.fork == (-2, 1, 1)
    assert cube.blocks == ((-2, 1, 2),) and not cube.sunk
    game.level.validate(supported)
    assert game.step("E").platforms[1] == cube.moved((1, 0, 0))
    assert game.undo() == supported
    assert game.step("N").platforms[1].sunk
    assert game.undo() == supported
    assert game.reset().platforms[1].blocks == ((-2, 1, 3),)
