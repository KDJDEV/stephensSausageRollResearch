from dataclasses import replace

from sim.engine import Level, levelsDir
from sim.mcts import Heuristic


def testHeuristicTracksMovingPlatformGrills():
    level = Level.load(levelsDir.parent / "drafts" / "60-sea-dragon.json")
    heuristic = Heuristic(level)

    initial = heuristic(level.home)
    moved_platform = level.home.platforms[0].moved((-20, 0, 0))
    moved = replace(level.home, platforms=(moved_platform,))

    assert heuristic(moved) < initial
