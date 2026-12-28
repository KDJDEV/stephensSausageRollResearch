"""Sparse visual checkpoints transcribed from the supplied video.

Time is an annotation for human review. These tests do not decode the movie.
"""

import json
from sim.engine import levelsDir
from sim.replay import run

fixtures = levelsDir.parent / "replays"

# Step count, video seconds, body x and y, facing, link anchors in level order.


def points(name):
    return json.loads((fixtures / name).read_text())["checkpoints"]


def checkMovie(file):
    states = list(run(fixtures / file))
    assert all(a != b and a.status == "playing" for a, b in zip(states, states[1:]))
    for step, time, pos, facing, *anchors in points(file):
        s = states[step]
        assert (s.pos, s.facing) == ((*pos, 0), facing), time
        assert [b.pos for b in s.sausages] == [(*anchor, 0) for anchor in anchors], time
    assert states[-1].status == "won"
    return states


def testSouthjaunt():
    states = checkMovie("southjaunt.json")
    assert states[5].sausages[0].heat == (0, 0, 1, 1)
    assert states[27].sausages[0] == states[5].sausages[0]
    assert [b.heat for b in states[29].sausages] == [(1, 1, 1, 1), (1, 1, 0, 0)]
    assert all(sum(b.heat) == 4 for b in states[32].sausages)


def testInfantsBreak():
    states = checkMovie("infants-break.json")
    assert states[19].sausages[1].heat == (1, 1, 1, 1)
    assert [sum(s.sausages[0].heat) for s in states[25:30]] == [0, 1, 2, 2, 4]


def testAnchorage():
    states = checkMovie("anchorage.json")
    for i in (51, 90):
        assert states[i].pos == states[i - 1].pos
        assert states[i].facing == states[i - 1].facing
        assert states[i].sausages != states[i - 1].sausages


def testColdJagCrossing():
    # This draft starts mid-puzzle. Only the observed crossing is modeled.
    file = "cold-jag-crossing.json"
    states = list(run(fixtures / file))
    assert len(states) == 11
    for step, time, pos, facing, *anchors in points(file):
        s = states[step]
        assert (s.pos, s.facing) == (tuple(pos), facing), time
        assert [list(b.pos) for b in s.sausages] == anchors, time
    assert [s.riding for s in states] == [0] * 8 + [1, None, None]
    assert states[7].sausages == states[10].sausages
    assert states[-1].status == "playing"


def testCove():
    states = checkMovie("cove.json")
    for n, i in [(27, 1), (64, 0)]:
        before, after = states[n - 1 : n + 1]
        assert before.pos == after.pos == (6, 1, 0) and after.facing == "W"
        assert before.skewered is None and after.skewered == i
        assert after.sausages[1 - i] == before.sausages[1 - i]
        a, b = before.sausages[i], after.sausages[i]
        assert a.pos == (4, 0, 0) and b.pos == (5, 0, 0)
        assert b.down == a.down and sum(a.heat) == 2 and b.heat == (1, 1, 1, 1)
        assert states[n + 1].skewered == i
    assert states[37].skewered == 1 and states[38].skewered is None
    assert states[74].skewered == 0 and states[75].skewered is None


def testFallowEarth():
    states = checkMovie("fallow-earth.json")
    assert states[3].sausages[0].pos == (1, 0, 0)
    assert states[4].sausages[0].pos == (1, -1, 0)
    assert states[7].sausages[0].heat == (0, 0, 0, 1)
    assert all(t.skewered == 0 and t.facing == "E" for t in states[8:18])
    assert states[12].sausages[0].heat == (0, 0, 1, 1)
    assert states[18].skewered is None
    assert states[45].sausages[0].heat == (1, 1, 1, 1)


def checkExcerpt(file):
    states = list(run(fixtures / file))
    for step, time, pos, facing, anchor in points(file):
        state = states[step]
        assert (state.pos, state.facing, state.sausages[0].pos) == (
            tuple(pos),
            facing,
            tuple(anchor),
        ), time
    assert all(a != b and b.status == "playing" for a, b in zip(states, states[1:]))
    return states


def testSadFarm():
    states = checkExcerpt("sad-farm.json")
    assert all(s.skewered == 0 and s.facing == "E" for s in states[10:12])
    assert states[12].skewered is None
    assert states[12].sausages == states[11].sausages


def testLandsEnd():
    states = checkExcerpt("lands-end.json")
    assert states[0].pos == (10, 2, 3) and states[0].riding is None
    assert states[0].sausages[0].pos == (9, 2, 2)
    assert [s.pos for s in states[1:4]] == [(9, 2, 3), (8, 2, 3), (7, 2, 1)]
    assert all(
        s.riding == 0 and s.sausages[0].down == i % 2 for i, s in enumerate(states[1:])
    )


def testEmersonJetty():
    states = checkMovie("emerson-jetty.json")
    assert len(states) == 180
    assert all(s.skewered == 0 for s in states[66:72])
    assert states[72].skewered is None
    before, after = states[77:79]
    assert before.pos == after.pos == (4, -6, 0)
    assert before.facing == after.facing == "S"
    assert before.sausages[0].down == after.sausages[0].down
    assert states[106].skewered == states[134].skewered == 0
    assert [sum(s.sausages[0].heat) for s in states[161:164]] == [0, 2, 4]


def testRoughField():
    states = checkMovie("rough-field.json")
    assert len(states) == 101
    assert states[15].skewered == 1 and states[17].skewered is None
    assert states[40].skewered == 0 and states[45].skewered is None
    assert states[24].sausages[0].pos == (4, -1, 0)
    assert states[33].sausages[0].pos == (4, 0, 0)
    assert [sum(link.heat) for link in states[20].sausages] == [0, 4]
    assert [sum(states[i].sausages[0].heat) for i in (87, 88, 91, 92)] == [0, 2, 2, 4]


def testColdFingerFullRun():
    from sim.engine import Level
    level = Level.load(levelsDir / '28-cold-finger.json')
    states = list(run(fixtures / 'cold-finger.json'))
    assert len(states) == 137
    for a, b in zip(states, states[1:]):
        assert a.status == 'playing' and a != b
        level.validate(b)
    for step, seconds, pos, facing, *links in points('cold-finger.json'):
        s = states[step]
        assert (s.pos, s.facing) == (tuple(pos), facing), seconds
        assert [list(b.pos) for b in s.sausages] == links, seconds
    assert [i for i,s in enumerate(states) if s.head is not None] == list(range(7,15))
    assert all(s.head == 2 for s in states[7:15])
    assert len({s.sausages[2].down for s in states[7:16]}) == 1
    assert states[15].sausages == states[16].sausages
    assert states[19].sausages[2].pos[2] == 1
    assert states[20].sausages[2].pos[2] == 0
    assert states[-1].status == 'won'
    assert all(b.heat == (1,1,1,1) for b in states[-1].sausages)
