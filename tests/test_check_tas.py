import json

from sim.engine import Level, levelsDir
from tools.checkTas import check, replay


def test_complete_and_truncated_replays():
    doc = json.loads((levelsDir.parent / "replays/southjaunt.json").read_text())
    level = Level.load(levelsDir / doc["level"])
    actions = doc["actions"]
    assert replay(level, actions)["status"] == "won"
    assert replay(level, actions[:-1])["status"] == "unfinished"
    assert replay(level, actions + "N")["move"] == len(actions) + 1


def test_first_blocked_move(tmp_path):
    path = levelsDir / "04-comely-hearth.json"
    assert check(path, tmp_path)["status"] == "missing"
    source = tmp_path / ("tas-" + path.name)
    source.write_text(json.dumps({"level": path.name, "actions": "WSNN"}))
    row = check(path, tmp_path)
    assert (row["status"], row["move"], row["action"]) == ("blocked", 3, "N")
    assert row["before"] == row["after"]
    assert "No footing" in row["reason"]
