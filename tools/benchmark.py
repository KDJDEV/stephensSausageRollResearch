"""Repeat a public validation trace to measure unrendered kernel throughput."""

import json, time, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sim.engine import levelsDir, Level

doc = json.loads((levelsDir.parent / "replays/southjaunt.json").read_text())
level = Level.load(levelsDir / doc["level"])
actions = doc["actions"]
repeats = 3000
start = time.perf_counter()
for _ in range(repeats):
    state = level.home
    for action in actions:
        state = level.step(state, action)
    assert state.status == "won"
duration = time.perf_counter() - start
print(
    f"{repeats*len(actions):,} kernel steps in {duration:.2f}s  |  {repeats*len(actions)/duration:,.0f} steps/s"
)
