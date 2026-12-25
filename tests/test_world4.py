from dataclasses import replace

from sim.engine import Level, Link, levelsDir


def testGatorPaddockHasFourStaggeredLadders():
    level = Level.load(levelsDir / "46-gator-paddock.json")
    ladders = [
        (tuple(ladder["pos"]), ladder["dir"], ladder["rise"])
        for ladder in level.data["ladders"]
    ]
    assert ladders == [
        ((6, 6, 1), "E", 1),
        ((7, 8, 1), "N", 1),
        ((5, 7, 0), "E", 1),
        ((6, 8, 0), "E", 1),
    ]


def testWorld4IsPartOfMainCampaign():
    levels = sorted(levelsDir.glob("[0-9][0-9]-*.json"))
    world4 = [path for path in levels if Level.load(path).data["world"] == 4]
    assert [path.name for path in world4] == [
        "41-wretchs-retreat.json",
        "42-toads-folly.json",
        "43-sludge-coast.json",
        "44-foul-fen.json",
        "45-crunchy-leaves.json",
        "46-gator-paddock.json",
    ]
    assert all(Level.load(path).data["review"] == "layout" for path in world4)
    assert all(not Level.load(path).data.get("draft") for path in world4)


def testGatorPaddockBurnerRecoilPushesDroppedOverheadSausage():
    level = Level.load(levelsDir / "46-gator-paddock.json")
    state = replace(
        level.home,
        pos=(8, 1, 0),
        facing="E",
        sausages=(Link((7, 1, 1), "X"),),
        head=0,
    )
    level.validate(state)
    feedback = []
    trace = []

    result = level.step(state, "E", feedback=feedback, trace=trace)

    assert not feedback
    assert result.pos == state.pos and result.status == "playing"
    assert result.head is None and result.sausages[0].pos == (6, 1, 0)
    assert len(trace) == 1
    assert trace[0].pos == (9, 1, 0)
    assert trace[0].sausages[0].pos == (7, 1, 0)
    level.validate(result)
