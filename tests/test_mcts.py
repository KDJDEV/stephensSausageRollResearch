from dataclasses import replace

from sim.engine import Level, levelsDir
from sim.mcts import Heuristic, parallelSearch


def testHeuristicTracksMovingPlatformGrills():
    level = Level.load(levelsDir.parent / "drafts" / "60-sea-dragon.json")
    heuristic = Heuristic(level)

    initial = heuristic(level.home)
    moved_platform = level.home.platforms[0].moved((-20, 0, 0))
    moved = replace(level.home, platforms=(moved_platform,))

    assert heuristic(moved) < initial


def testParallelSearchReturnsVerifiedWin():
    level = Level.load(levelsDir / "06-eastreach.json")
    result = parallelSearch(
        level, mode="guided", workers=2, seed=0, maxStates=10_000, maxSeconds=20
    )

    assert result["outcome"] == "won"
    assert result["workers"] == 2
    assert result["verified"]
    assert result["actions"]
