"""Print accepted states from a browser replay or a local validation fixture."""

import json
from pathlib import Path
import argparse
from .engine import Level, Game, levelsDir


def run(path):
    doc = json.loads(Path(path).read_text(encoding="utf8"))
    level = doc["level"]
    if isinstance(level, str):
        name = Path(level).name
        source = levelsDir / name
        if not source.is_file():
            source = levelsDir.parent / "drafts" / name
        level = Level.load(source)
    else:
        level = Level(level)
    game = Game(level)
    yield game.state
    for action in doc["actions"]:
        yield game.step(action)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("file")
    for i, state in enumerate(run(parser.parse_args().file)):
        print(i, state.serialize())
