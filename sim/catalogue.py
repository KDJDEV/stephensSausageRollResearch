"""Source paths for the movie route. No replay inputs enter the environment."""

from .engine import levelsDir
import json


def campaignPaths(world=None):
    """Select opening layouts in recording order, including provisional drafts."""
    if world is not None and world not in range(1, 8):
        raise ValueError("Choose a world from 1 to 7")
    paths = []
    for folder in (levelsDir, levelsDir.parent / "drafts"):
        for path in folder.glob("[0-9][0-9]-*.json"):
            board = json.loads(path.read_text(encoding="utf8"))
            if board.get("partial") or (
                world is not None and board.get("world") != world
            ):
                continue
            paths.append((board["order"], path))
    return [path for order, path in sorted(paths)]


def menuPaths():
    main = campaignPaths()
    files = {
        p for d in (levelsDir, levelsDir.parent / "drafts") for p in d.glob("*.json")
    }
    return main + sorted(files.difference(main))
