"""The movable floor and overhang together lock the roller in Folklore."""
from dataclasses import replace
import pytest
from sim.engine import D, Game, Level, levelsDir


@pytest.mark.parametrize("index,pos,key", [
    (0,(-3,2,0),"N"), (0,(-3,-2,0),"S"),
    (1,(3,2,0),"N"), (2,(-2,3,0),"E"),
])
def testFolkloreSlide(index,pos,key):
    level = Level.load(levelsDir.parent/"drafts/61-folklore.json")
    game = Game(level)
    links = list(game.state.sausages)
    links[index] = replace(links[index],down=1,heat=(1,0,0,1))
    game.state = replace(game.state,pos=pos,facing=key,sausages=tuple(links))
    for _ in range(2):
        start = game.state
        level.validate(start)
        end = game.step(key)
        level.validate(end)
        assert end.sausages[index] == start.sausages[index].moved(D[key],False)
        assert end.platforms[index] == start.platforms[index].moved(D[key])
        assert game.undo() == start and game.step(key) == end


def testWithoutLowerDeckRolls():
    level = Level.load(levelsDir.parent/"drafts/61-folklore.json")
    data = level.data
    data["platforms"][0]["cells"].remove([-4,0,0])
    level = Level(data)
    deck = level.home.platforms[0]
    s = replace(level.home,pos=(-3,2,0),facing="N")
    level.validate(s)
    t = level.step(s,"N")
    level.validate(t)
    assert t.sausages[0].down == 1
    assert t.platforms[0] == replace(deck.moved((0,-2,0)), sunk=True)


def testTreeSlidesBeforeLosingBankSupport():
    game = Game(Level.load(levelsDir.parent/"drafts/79-obscene-gesture.json"))
    start = game.replay("NNNNEWWN")[-1]
    slide = game.step("S")
    assert slide.platforms[0] == start.platforms[0].moved(D["S"])
    assert slide.sausages[0] == start.sausages[0].moved(D["S"], False)
    for action in "SESW":
        supported = game.step(action)
    assert not supported.platforms[0].sunk
    assert game.step("W").platforms[0].sunk
    assert game.undo() == supported
