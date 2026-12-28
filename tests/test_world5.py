import json
from dataclasses import replace
from pathlib import Path

from sim.engine import Fork, Game, Level, Link, State

ROOT = Path(__file__).resolve().parents[1]


def winning_states(name):
    replay = json.loads((ROOT / "replays" / f"{name}.json").read_text())
    game = Game(Level.load(ROOT / "drafts" / replay["level"]))
    states = [game.state]
    for action in replay["actions"]:
        state = game.step(action)
        assert state != states[-1]
        game.level.validate(state)
        assert State.read(state.serialize()) == state
        states.append(state)
    assert state.status == "won"
    assert all(link.heat == (1, 1, 1, 1) for link in state.sausages)
    for previous in reversed(states[:-1]):
        assert game.undo() == previous
    return states


def test_crater_drop_carry_release_and_recover():
    states = winning_states("crater")
    assert states[40].looseFork.pinned == 0
    assert states[40].looseFork.pos == (5, 4, 2)
    assert states[43].head == 0
    assert states[43].looseFork.pos == (4, 4, 3)
    assert states[59].head is None
    assert states[59].looseFork.pos == (10, 4, 1)
    assert states[118].looseFork is None
    assert states[118].skewered == 0


def test_dead_end_lift_then_push_whole_island():
    states = winning_states("dead-end")
    island = states[0].platforms[0]
    assert island.rung == (4, 3, -2)
    assert states[20].platforms[0] == island
    raised = island.moved((0, -1, 3))
    assert states[21].platforms[0] == states[36].platforms[0] == raised
    assert states[37].platforms[0] == raised.moved((0, -1, 0))


def test_skeleton_roll_under_loose_fork_and_carry_it_back():
    level = Level.load(ROOT / "drafts" / "49-skeleton.json")
    # The east tower and its approach are one row farther north.
    start = State(
        pos=(23, 0, 1), facing="W", looseFork=Fork((22, 0, 2), "W"),
        sausages=tuple(Link(p, "Y", down=1) for p in (
            (22, -1, 0), (22, -1, 1), (23, -1, 0)
        )),
    )
    level.validate(start)
    pushed = level.step(start, "E")
    level.validate(pushed)
    assert pushed.pos == (22, 0, 1)
    assert pushed.looseFork == start.looseFork
    assert [b.pos for b in pushed.sausages] == [(21, -1, 0), (21, -1, 1), (22, -1, 0)]
    assert all(b.down == 0 for b in pushed.sausages)

    back = level.step(State.read(pushed.serialize()), "W")
    level.validate(back)
    assert back.pos == start.pos
    assert back.looseFork == Fork((23, 0, 2), "W")
    assert back.sausages[:2] == pushed.sausages[:2]
    assert back.sausages[2] == start.sausages[2]


def draft(order):
    return Level.load(next((ROOT / "drafts").glob(f"{order}-*.json")))


def test_gorge_skewer_and_drop_between_shelves():
    game = Game(draft(47))
    assert game.state.sausages[0].pos == (1, 2, 3)
    for key in "ESWWWNSWENNEENENEEESEEE":
        before = game.state
        assert game.step(key) != before
        game.level.validate(game.state)
    assert game.state.pos == (11, 1, 3) and game.state.riding == 1
    dropped = game.step("W")
    game.level.validate(dropped)
    assert dropped.pos == (12, 1, 1)
    assert dropped.looseFork == Fork((12, 0, 2), "N", 0)
    assert [link.pos for link in dropped.sausages] == [
        (12, 0, 2), (12, 0, 0), (13, 0, 1)
    ]


def test_widows_finger_channel_and_low_grill():
    level = draft(48)
    assert level.ladders[(13, 1, 0), (1, 0, 0)] == (14, 1, 2)
    assert all((x, y, 0) in level.grills for x in (2, 3) for y in (4, 5))
    assert level.heights[5, 6] == 1


def test_skeleton_hook_clearance():
    level = draft(49)
    for x, y in [(5, 6), (7, 5)]:
        assert level.solid((x, y, 1))
        assert (x, y, 0) in level.surfaces and not level.solid((x, y, 0))


def test_pressure_points_four_row_channel():
    level = draft(53)
    assert all((10, y) not in level.heights for y in range(4, 8))
    assert {(10, 3, 0), (10, 8, 0)} <= level.walls


def test_open_baths_first_roll():
    game = Game(draft(54))
    assert game.step("E").riding == 0
    assert game.step("W").pos == (4, 8, 1)
    assert game.state.looseFork == Fork((5, 8, 2), "E")
    assert game.step("E").sausages[1].pos == (6, 8, 1)


def test_rough_view_east_spur():
    level = draft(57)
    assert level.home.pos == (5, 6, 0)
    assert {(9, 9, 0), (9, 10, 0), (7, 9, 0)} <= level.surfaces


def test_baby_rock_staggered_crossing():
    level = draft(58)
    # At the south approach the upper sausage is on the fork.
    state = replace(
        level.home, pos=(9, 5, 1), facing="N", skewered=1,
        sausages=(Link((9, 4, 0), "X"), Link((8, 4, 1), "X")),
    )
    level.validate(state)
    for key in "NSSSSSEE":
        after = level.step(state, key)
        level.validate(after)
        assert after != state and after.status == "playing"
        state = after
    assert state.pos == (11, -1, 1)
    assert state.sausages[0].heat == (1, 1, 1, 1)
    assert state.skewered == 1


def test_gorge_head_takes_priority_over_rolling_support():
    level = draft(47)
    start = State(
        pos=(12, 0, 1), facing="E", looseFork=Fork((12, 0, 2), "N", 0),
        sausages=(
            Link((12, 0, 2), "X", down=1),
            Link((12, 0, 0), "Y", down=1),
            Link((13, 0, 1), "Y"),
        ),
    )
    level.validate(start)
    after = level.step(start, "E")
    level.validate(after)
    assert after.pos == (13, 0, 1) and after.head == 0
    assert after.sausages[0] == replace(start.sausages[0], pos=(13, 0, 2))
    assert after.looseFork == Fork((13, 0, 2), "N", 0)
    assert after.sausages[2] == Link((14, 0, 0), "Y", down=1)


def test_gorge_fork_handle_cannot_support_a_blocked_load():
    level = draft(47)
    start = State(
        pos=(16, 0, 1), facing="E", head=0, looseFork=Fork((16, 0, 2), "W", 0),
        sausages=(
            Link((16, -1, 2), "Y", down=1),
            Link((12, 0, 0), "Y", down=1),
            Link((16, 0, 0), "Y", down=1),
        ),
    )
    level.validate(start)
    after = level.step(start, "W")
    level.validate(after)
    assert after.pos == (17, 0, 1) and after.head is None
    assert after.sausages[0] == Link((16, -1, 0), "Y", down=1)
    assert after.looseFork == Fork((16, 0, 0), "W", 0)
