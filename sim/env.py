"""Gymnasium interface. The only dependency on rendering is an optional text view."""

from copy import deepcopy
from pathlib import Path

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from .engine import D, Level, State, levelsDir

directions = tuple(D)
statuses = ("playing", "won", "burned", "lost")


def sparse(before, action, after):
    return float(after.status == "won") - float(after.status in ("lost", "burned"))


class GrillEnv(gym.Env):
    """Reset after a win advances one level if sequential is enabled.

    The observation contains static and dynamic entities, padded to the largest
    level in this environment. No action masks or solution data are computed.
    """

    metadata = {"render_modes": ["ansi"]}

    def __init__(
        self,
        levels=None,
        observation="entities",
        rewardFn=sparse,
        sequential=True,
        maxSteps=1000,
        render_mode=None,
    ):
        if levels is None:
            levels = sorted(levelsDir.glob("[0-9][0-9]-*.json"))
        self.levels = [
            item if isinstance(item, Level) else Level.load(Path(item))
            for item in levels
        ]
        if (
            not self.levels
            or observation not in ("entities", "flat")
            or render_mode not in (None, "ansi")
        ):
            raise ValueError("Check level list, observation and render_mode")
        if maxSteps <= 0:
            raise ValueError("Expected positive time limit")
        self.sequential, self.limit = sequential, maxSteps
        self.rewardFn, self.render_mode = rewardFn, render_mode
        self.flat = observation == "flat"
        self.action_space = spaces.Discrete(4)
        self.static = [self._fixed(l) for l in self.levels]
        size = max(
            len(rows)
            + 3
            + len(l.home.sausages)
            + sum(len(k.cells) + len(k.blocks) for k in l.home.platforms)
            for l, rows in zip(self.levels, self.static)
        )
        self.shape = (size, 12)
        self.observation_space = (
            spaces.Box(-512, 512, (size * 12 + 1,), np.int16)
            if self.flat
            else spaces.Dict(
                {
                    "entities": spaces.Box(-512, 512, self.shape, np.int16),
                    "status": spaces.Discrete(4),
                }
            )
        )
        self.index = 0
        self.current = None

    @staticmethod
    def _fixed(level):
        rows = []
        for k, cells in enumerate(
            (level.surfaces - level.grills, level.grills, level.walls), 1
        ):
            rows.extend([k, *p, 0] for p in sorted(cells))
        for l in level.data.get("ladders", []):
            rows.append([4, *l["pos"], directions.index(l["dir"])])
            if l.get("rise", 1) > 1:
                rows.append([12, *l["pos"], l["rise"]])
        for fence in level.data.get("fences", []):
            rows.append([11, *fence["pos"], directions.index(fence["dir"])])
        rows.append([5, *level.dockPos, directions.index(level.dockFacing)])
        return rows

    def observe(self):
        s = self.current
        a = np.zeros(self.shape, np.int16)
        rows = self.static[self.index]
        n = len(rows)
        a[:n, :5] = rows
        a[n, :5] = [6, *s.pos, directions.index(s.facing)]
        for i, b in enumerate(s.sausages):
            a[n + 1 + i] = [
                7,
                *b.pos,
                int(b.axis == "Y"),
                b.down,
                *b.heat,
                b.lost,
                i == s.skewered,
            ]
        n += 1 + len(s.sausages)
        if s.looseFork:
            f = s.looseFork
            a[n, :6] = [
                8,
                *f.pos,
                directions.index(f.facing),
                0 if f.pinned is None else f.pinned + 1,
            ]
            a[n, 10] = f.lost
        if s.head is not None:
            a[n + 1, :6] = [9, *s.sausages[s.head].pos, 0, s.head + 1]
        n += 2
        for index, platform in enumerate(s.platforms):
            ladders = dict(platform.ladders())
            for point in platform.cells:
                a[n, :6] = [
                    10,
                    *point,
                    ("floating", "fragile", "suspended").index(platform.kind),
                    index + 1,
                ]
                a[n, 6:8] = [platform.rigid, point in platform.hot]
                a[n, 10] = platform.sunk
                if point in ladders:
                    a[n, 11] = directions.index(ladders[point]) + 1
                n += 1
            for point in platform.blocks:
                a[n, :6] = [13, *point, 0, index + 1]
                a[n, 10] = platform.sunk
                n += 1
        code = statuses.index(s.status)
        if self.flat:
            return np.append(a.ravel(), np.int16(code))
        return {"entities": a, "status": code}

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        if seed is not None:
            self.action_space.seed(seed)
        advance = (
            self.sequential
            and self.current is not None
            and self.current.status == "won"
        )
        default = min(len(self.levels) - 1, self.index + int(advance))
        self.index = int((options or {}).get("level", default))
        if not 0 <= self.index < len(self.levels):
            raise ValueError("Invalid level index")
        self.current = self.levels[self.index].home
        self.steps = self.moves = 0
        self.total = 0.0
        return self.observe(), {"level": self.index}

    def step(self, action):
        if (
            self.current is None
            or self.current.status != "playing"
            or self.steps >= self.limit
        ):
            raise gym.error.ResetNeeded("Call reset before stepping")
        if not self.action_space.contains(action):
            raise ValueError("Action outside [0,3]")
        before = self.current
        direction = directions[int(action)]
        self.current = self.levels[self.index].step(before, direction)
        self.steps += 1
        self.moves += int(self.current != before)
        reward = float(self.rewardFn(before, direction, self.current))
        self.total += reward
        done = self.current.status != "playing"
        timeout = self.steps >= self.limit and not done
        info = {"level": self.index}
        if done or timeout:
            info["episode"] = {
                "l": self.steps,
                "r": self.total,
                "moves": self.moves,
                "outcome": "timeout" if timeout else self.current.status,
            }
        return self.observe(), reward, done, timeout, info

    def getState(self):
        """Episode snapshot for branches within the same ordered level set."""
        return deepcopy(
            dict(
                index=self.index,
                state=self.current.toDict(),
                steps=self.steps,
                moves=self.moves,
                total=self.total,
                rng=self.np_random.bit_generator.state,
                actionRng=self.action_space.np_random.bit_generator.state,
            )
        )

    def setState(self, snapshot):
        s = State.read(snapshot["state"])
        i = snapshot["index"]
        if not 0 <= i < len(self.levels):
            raise ValueError("Invalid level")
        self.levels[i].validate(s)
        self.index, self.current = i, self.levels[i].autoEquip(s)
        self.steps, self.moves, self.total = (
            snapshot[k] for k in ("steps", "moves", "total")
        )
        self.np_random.bit_generator.state = deepcopy(snapshot["rng"])
        self.action_space.np_random.bit_generator.state = deepcopy(
            snapshot["actionRng"]
        )
        return self.observe()

    def render(self):
        if self.render_mode == "ansi":
            return self.levels[self.index].name + "\n" + self.current.serialize()
        return None
