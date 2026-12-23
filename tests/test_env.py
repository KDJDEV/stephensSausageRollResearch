import json
import gymnasium as gym
import numpy as np
from gymnasium.utils.env_checker import check_env
import pytest
from sim.engine import levelsDir
from sim.env import GrillEnv, directions


@pytest.mark.parametrize("obs", ["flat", "entities"])
def testContract(obs):
    env = GrillEnv(observation=obs, render_mode="ansi")
    check_env(env, skip_render_check=True)
    assert "Lachrymose" in env.render()
    o, _ = env.reset(seed=94)
    assert env.observation_space.contains(o)


def testSnapshotAndSeed():
    env = GrillEnv(observation="flat")
    env.reset(seed=18)
    snap = json.loads(json.dumps(env.getState()))
    action = env.action_space.sample()
    first = env.step(action)
    env.setState(snap)
    assert env.action_space.sample() == action
    second = env.step(action)
    np.testing.assert_array_equal(first[0], second[0])
    assert first[1:] == second[1:]


def testTimeLimit():
    env = GrillEnv(maxSteps=1, rewardFn=lambda s, a, t: -0.25)
    env.reset()
    _, r, term, trunc, info = env.step(0)
    assert trunc and not term and r == -0.25 and info["episode"]["l"] == 1
    with pytest.raises(gym.error.ResetNeeded):
        env.step(1)
    assert env.reset()[1]["level"] == 0


def testProgression():
    env = GrillEnv()
    env.reset(options={"level": 1})
    replay = json.loads((levelsDir.parent / "replays/southjaunt.json").read_text())
    for action in replay["actions"]:
        _, reward, end, timeout, info = env.step(directions.index(action))
    assert reward == 1 and end and not timeout
    assert info["episode"] == dict(r=1.0, l=34, moves=34, outcome="won")
    assert env.reset()[1]["level"] == 2


def testSkewerSidestepCountsAsMove():
    env = GrillEnv(levels=[levelsDir / "lab-lift.json"], maxSteps=2)
    env.reset()
    held, *_ = env.step(directions.index("W"))
    assert env.current.skewered == 0
    after, reward, end, timeout, info = env.step(directions.index("S"))
    assert not np.array_equal(after["entities"], held["entities"])
    assert env.current.pos == (2, 4, 0) and env.current.facing == "W"
    assert env.current.sausages[0].pos == (1, 4, 0)
    assert env.current.skewered == 0
    assert timeout and not end and reward == 0
    assert info["episode"]["l"] == 2 and info["episode"]["moves"] == 2
