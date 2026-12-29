import json
import sys
from dataclasses import replace

from sim.engine import Level, levelsDir
import sim.mcts as mcts
from sim.mcts import Heuristic, bfs, main, parallelSearch, verify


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


def testBfsReturnsVerifiedShortestRoute():
    path = levelsDir / "02-southjaunt.json"
    level = Level.load(path)

    result = bfs(level, maxStates=100_000, maxSeconds=20)

    assert result["optimal"] == 34
    assert len(result["actions"]) == result["optimal"]
    assert result["seconds"] >= 0
    assert verify(path, result["actions"])


def testBfsReportsProgressAndElapsedTime(monkeypatch, capsys):
    clock = iter([0.0])
    monkeypatch.setattr(mcts.time, "perf_counter", lambda: next(clock, 11.0))
    level = Level.load(levelsDir / "02-southjaunt.json")

    result = bfs(level, maxStates=100_000, maxSeconds=20)

    assert result["seconds"] == 11.0
    assert "depth 1" in capsys.readouterr().out


def testRunnerRerunsWhenLoggedRouteFileIsMissing(tmp_path, monkeypatch):
    path = levelsDir / "02-southjaunt.json"
    output = tmp_path / "bfs"
    output.mkdir()
    log = output / "bfs-seed0.jsonl"
    previous = dict(
        world=1,
        order=2,
        file=path.name,
        name="Southjaunt",
        tas=34,
        optimal=34,
        states=29_772,
    )
    log.write_text(json.dumps(previous) + "\n")
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "sim.mcts",
            "--worlds",
            "1",
            "--orders",
            "2",
            "--mode",
            "bfs",
            "--out",
            str(output),
        ],
    )

    main()

    replayPath = output / "bfs-seed0-02-southjaunt.json"
    replay = json.loads(replayPath.read_text())
    assert replay["level"] == path.name
    assert len(replay["actions"]) == 34
    assert replay["seconds"] >= 0
    assert verify(path, replay["actions"])
    rows = [json.loads(line) for line in log.read_text().splitlines()]
    assert len(rows) == 1
    assert rows[0]["actions"] == replay["actions"]
    assert rows[0]["seconds"] == replay["seconds"]

    main()

    assert len(log.read_text().splitlines()) == 1
