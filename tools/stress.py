"""Check state invariants over seeded random walks in drafts and interaction labs."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sim.engine import D, Level, levelsDir


def stress(path, rng, count=22000):
    board = Level.load(path)
    state = board.home
    history = []
    for step in range(count):
        if state.status != "playing" or len(history) > 120:
            state = board.home
            history = []
        key = rng.choice(list(D))
        try:
            result = board.step(state, key)
            board.validate(result)
        except Exception as exc:
            raise AssertionError(
                f"{path.name} at {step} after {''.join(history)} then {key}"
            ) from exc
        if result != state:
            history.append(key)
        state = result
    print(f"{path.name} passed {count:,} attempts")


if __name__ == "__main__":
    rng = Random(47)
    for file in sorted(levelsDir.glob("lab-*.json")) + sorted(
        (levelsDir.parent / "drafts").glob("*.json")
    ):
        stress(file, rng)
