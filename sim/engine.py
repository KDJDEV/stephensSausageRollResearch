"""Immutable transition kernel. Coordinates refer to the bottom of an occupant."""

from dataclasses import dataclass, replace, asdict
import json
from pathlib import Path

D = dict(N=(0, -1, 0), E=(1, 0, 0), S=(0, 1, 0), W=(-1, 0, 0))
axes = dict(X=D["E"], Y=D["S"])
levelsDir = Path(__file__).resolve().parents[1] / "levels"


def add(p, d, scale=1):
    return p[0] + scale * d[0], p[1] + scale * d[1], p[2] + scale * d[2]


def point(v, *, minimum=0):
    if (
        len(v) != 3
        or any(type(x) is not int or abs(x) > 256 for x in v)
        or not minimum <= v[2] <= 64
    ):
        raise ValueError(f"Expected integer [x,y,z] with |x,y| ≤ 256 and {minimum} ≤ z ≤ 64")
    return tuple(v)


@dataclass(frozen=True, slots=True)
class Link:
    pos: tuple
    axis: str
    down: int = 0
    heat: tuple = (0, 0, 0, 0)  # 2 * material face + longitudinal half
    lost: bool = False

    def cells(self):
        x, y, z = self.pos
        if self.axis == "X":
            return self.pos, (x + 1, y, z)
        if self.axis == "Y":
            return self.pos, (x, y + 1, z)
        return self.pos, add(self.pos, axes[self.axis])

    def transverse(self, d):
        return bool(d[0] if self.axis == "Y" else d[1])

    def pivot(self, center, clockwise):
        """Rotate on the head, preserving the ordering of material patches."""
        sign = 1 if clockwise else -1
        x, y, _ = center
        a, b = [(x - sign * (v - y), y + sign * (u - x), h) for u, v, h in self.cells()]
        heat = self.heat
        if a > b:
            heat = (heat[1], heat[0], heat[3], heat[2])
        return replace(
            self, pos=min(a, b), axis="Y" if self.axis == "X" else "X", heat=heat
        )

    def moved(self, d, roll=True):
        transverse = self.transverse(d)
        return replace(
            self, pos=add(self.pos, d), down=self.down ^ int(roll and transverse)
        )

    @classmethod
    def read(cls, obj):
        link = cls(
            point(obj["pos"]),
            obj["axis"],
            obj.get("down", 0),
            tuple(obj.get("heat", [0] * 4)),
            obj.get("lost", False),
        )
        if (
            type(link.lost) is not bool
            or type(link.down) is not int
            or link.axis not in axes
            or link.down not in (0, 1)
            or len(link.heat) != 4
            or any(type(h) is not int or not 0 <= h <= 2 for h in link.heat)
        ):
            raise ValueError("Invalid sausage axis, face or heat")
        return link


@dataclass(frozen=True, slots=True)
class Fork:
    pos: tuple
    facing: str
    pinned: int | None = None
    lost: bool = False

    @classmethod
    def read(cls, obj):
        if obj is None:
            return None
        if obj["facing"] not in D or type(obj.get("lost", False)) is not bool:
            raise ValueError("Invalid fork facing")
        return cls(
            point(obj["pos"]), obj["facing"], obj.get("pinned"), obj.get("lost", False)
        )


@dataclass(frozen=True, slots=True)
class Deck:
    cells: tuple
    kind: str
    sunk: bool = False
    rung: tuple | None = None
    direction: str | None = None
    rigid: bool = False
    blocks: tuple = ()
    hot: tuple = ()
    ladderFaces: tuple = ()

    def ladders(self):
        """Yield each ladder's top cell and outward direction."""
        if self.rung:
            yield self.rung, self.direction
        for direction in self.ladderFaces:
            for high in self.cells:
                # Only the ends of a face carry ladders.
                dx, dy, _ = D[direction]
                if (add(high, D[direction]) not in self.cells
                        and (add(high, (dy, -dx, 0)) not in self.cells
                             or add(high, (-dy, dx, 0)) not in self.cells)):
                    yield high, direction

    def ladderBase(self, high, direction):
        down = (0, 0, -1)
        bottom = add(high, down)
        while add(bottom, down) in self.blocks:
            bottom = add(bottom, down)
        return add(bottom, D[direction])

    def shape(self):
        # Translation-invariant signature, including attachments.
        a = self.cells[0]
        return replace(self.moved(tuple(-v for v in a)), sunk=False), a

    @classmethod
    def read(cls, obj):
        # A rigid island can start below the waterline with its cap exposed.
        def component(v):
            return point(v, minimum=-64 if obj.get("rigid") else 0)

        cells = tuple(map(component, obj["cells"]))
        blocks = tuple(map(component, obj.get("blocks", [])))
        hot = tuple(map(component, obj.get("hot", [])))
        rigid = obj.get("rigid", False)
        if type(rigid) is not bool or ((blocks or hot) and not rigid):
            raise ValueError("Attachments need a rigid structure")
        if (
            len(set(blocks)) != len(blocks)
            or set(cells) & set(blocks)
            or not set(hot) <= set(cells)
            or len(set(hot)) != len(hot)
        ):
            raise ValueError("Invalid structure or grill attachment")

        if (
            not cells
            or type(obj.get("sunk", False)) is not bool
            or len(set(cells)) != len(cells)
            or (not rigid and len({p[2] for p in cells}) != 1)
            or obj["kind"] not in ("floating", "suspended", "fragile")
        ):
            raise ValueError("Check platform type and footprint")
        faces = tuple(obj.get("ladderFaces", ()))
        if faces and (not rigid or obj.get("rung") is not None
                      or any(f not in D for f in faces) or len(set(faces)) != len(faces)):
            raise ValueError("Invalid ladder faces on rigid platform")
        rung = component(obj["rung"]) if obj.get("rung") is not None else None
        if rung is not None and (rung not in cells or obj.get("direction") not in D):
            raise ValueError("A ladder needs a platform cell and outward direction")
        return cls(
            cells,
            obj["kind"],
            obj.get("sunk", False),
            rung,
            obj.get("direction"),
            rigid,
            blocks,
            hot,
            faces,
        )

    def moved(self, d):
        return replace(
            self,
            cells=tuple(add(p, d) for p in self.cells),
            blocks=tuple(add(p, d) for p in self.blocks),
            hot=tuple(add(p, d) for p in self.hot),
            rung=add(self.rung, d) if self.rung else None,
        )


@dataclass(frozen=True, slots=True)
class State:
    pos: tuple
    facing: str
    sausages: tuple
    status: str = "playing"
    skewered: int | None = None

    looseFork: Fork | None = None
    head: int | None = None
    platforms: tuple = ()

    @property
    def fork(self):
        return None if self.looseFork else add(self.pos, D[self.facing])

    @property
    def riding(self):
        if not self.pos[2] or any(
            not deck.sunk and self.pos in deck.cells for deck in self.platforms
        ):
            return None
        below = add(self.pos, (0, 0, -1))
        return next(
            (
                i
                for i, b in enumerate(self.sausages)
                if not b.lost and below in b.cells()
            ),
            None,
        )

    def clone(self):
        return replace(self)  # nested values immutable

    def toDict(self):
        return dict(asdict(self), riding=self.riding)

    def serialize(self):
        return json.dumps(self.toDict(), sort_keys=True, separators=(",", ":"))

    @classmethod
    def read(cls, data):
        if isinstance(data, str):
            data = json.loads(data)
        return cls(
            point(data["pos"]),
            data["facing"],
            tuple(map(Link.read, data["sausages"])),
            data.get("status", "playing"),
            data.get("skewered"),
            Fork.read(data.get("looseFork")),
            data.get("head"),
            tuple(map(Deck.read, data.get("platforms", []))),
        )


class Blocked(Exception):
    """A collision rolls back the entire action, including an earlier sweep leg."""


class Level:
    def __init__(self, data):
        self.data = data
        self.liftHeight = data.get("liftHeight", 0)
        if type(self.liftHeight) is not int or not 0 <= self.liftHeight <= 64:
            raise ValueError("Invalid lift height")
        self.gravityDecks = data.get("world") in (6, 7)
        self.name = data["name"]
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Expected a level name")
        self.grills = frozenset(map(point, data["grills"]))
        self.walls = frozenset(map(point, data.get("walls", [])))
        self.surfaces = self.grills | frozenset(map(point, data["terrain"]))
        if len(self.surfaces) != len(data["grills"]) + len(data["terrain"]):
            raise ValueError("Duplicate terrain or grill")
        self.openBelow = frozenset(map(point, data.get("openBelow", [])))
        self.heights = {p[:2]: p[2] for p in self.surfaces}
        if len(self.heights) != len(self.surfaces):
            raise ValueError("Only one terrain surface per column")
        if self.walls & self.grills or any(
            self.heights.get(p[:2], p[2]) > p[2] for p in self.walls
        ):
            raise ValueError("Wall inside a grill or solid terrain")
        # A fence blocks traversal of either side of one edge, leaving both tiles usable.
        self.fences = set()
        for obj in data.get("fences", []):
            a = point(obj["pos"])
            b = add(a, D[obj["dir"]])
            self.fences.update(((a, b), (b, a)))
        self.ladders = {}
        for obj in data.get("ladders", []):
            p, d = point(obj["pos"]), D[obj["dir"]]
            rise = obj.get("rise", 1)
            if type(rise) is not int or not 1 <= rise <= 64 - p[2]:
                raise ValueError("Invalid ladder rise")
            high = add(add(p, d), (0, 0, rise))
            # A bottom rung can hang one unit above a floor. It provides
            # no support itself. Motion checks actual footing at either end.
            suspended = (p[0], p[1], p[2] - 1) in self.surfaces
            if (p not in self.surfaces and not suspended) or (
                high not in self.surfaces
                and high[:2] in self.heights
                and self.heights[high[:2]] > high[2]
            ):
                raise ValueError("Check ladder base and exit height")
            if p in self.walls or high in self.walls or (p, d) in self.ladders:
                raise ValueError("Blocked or duplicate ladder")
            self.ladders[p, d] = high
            self.ladders[high, add((0, 0, 0), d, -1)] = p
        self.maxClimb = max(
            (top[2] - base[2] for (base, _), top in self.ladders.items()),
            default=0,
        ) if self.gravityDecks else 0
        # An already raised hull can be carried up another ladder on the head.
        self.maxDeckHeight = self.maxClimb + max(
            (p[2] for p, _ in self.ladders), default=0
        )
        self.home = State(
            point(data["player"]["pos"]),
            data["player"]["facing"],
            tuple(map(Link.read, data["sausages"])),
            looseFork=Fork.read(data.get("looseFork")),
            head=data.get("head"),
            platforms=tuple(map(Deck.read, data.get("platforms", []))),
        )
        # Each portable ladder can add its full rise to a stack.
        self.maxDeckHeight += sum(
            max((top[2] - deck.ladderBase(top, face)[2]
                 for top, face in deck.ladders()), default=0)
            for deck in self.home.platforms
        )
        self.dropSpans = frozenset(
            i for i, obj in enumerate(data.get("platforms", []))
            if obj.get("dropOneTier") and self.gravityDecks and obj.get("rigid")
        )
        self.dropTiers = {
            i: obj.get("dropTiers", int(i in self.dropSpans))
            for i, obj in enumerate(data.get("platforms", []))
        }
        for i, tiers in self.dropTiers.items():
            if type(tiers) is not int or not 0 <= tiers <= 64:
                raise ValueError("Invalid platform drop distance")
            if tiers and not (self.gravityDecks and self.home.platforms[i].rigid):
                raise ValueError("Only rigid gravity platforms can drop")
        self.dropCubes = frozenset(
            i for i, obj in enumerate(data.get("platforms", [])) if obj.get("canDrop")
        )
        for i in self.dropCubes:
            cube = self.home.platforms[i]
            if (not self.gravityDecks or not cube.rigid or len(cube.blocks) != 1
                    or cube.cells != (add(cube.blocks[0], (0, 0, 1)),)):
                raise ValueError("Only a single solid cube can drop")
        # Older files may still carry the obsolete experimentalSkewer flag.
        # Pinned-thrust behavior is the same on all boards.
        dock = data.get("goal", {}).get("dock", data["player"])
        self.dockPos = point(dock["pos"])
        self.dockFacing = dock["facing"]
        if self.dockFacing not in D:
            raise ValueError("Invalid dock direction")
        self.requireFacing = data.get("goal", {}).get("requireFacing", False)
        self.returnHome = data.get("goal", {}).get("returnHome", True)
        if not data.get("goal", {}).get("cookAll", True):
            raise ValueError("Only cookAll goals are supported")
        self.validate(self.home, initial=True)
        self.home = self.autoEquip(self.home)
        if self.gravityDecks and self.home.platforms:
            from sim.physics import Motion

            motion = Motion(self, self.home)
            try:
                motion.resolvePlatforms()
            except Blocked as error:
                raise ValueError(str(error)) from error
            self.home = motion.snapshot()
            self.validate(self.home)

    def autoEquip(self, s):
        """An aligned handle in reach is equipped immediately, including on reset."""
        fork = s.looseFork
        if (
            fork
            and not fork.lost
            and fork.facing == s.facing
            and fork.pos == add(s.pos, D[s.facing])
            and (s.pos, fork.pos) not in self.fences
        ):
            return replace(s, looseFork=None, skewered=fork.pinned)
        return s

    @classmethod
    def load(cls, path):
        return cls(json.loads(Path(path).read_text(encoding="utf8")))

    def solid(self, p):
        return p in self.walls or (self.heights.get(p[:2], p[2]) > p[2] and p not in self.openBelow)

    def validate(self, s, initial=False):
        if s.facing not in D or s.status not in ("playing", "won", "burned", "lost"):
            raise ValueError("Invalid pose or status")
        if (
            not initial
            and any(b.lost for b in s.sausages)
            and s.status not in ("lost", "burned")
        ):
            raise ValueError("A lost link ends the episode")
        if not s.sausages or len(s.sausages) != len(self.home.sausages):
            raise ValueError("Check sausage count")
        if s.skewered is not None and (
            s.looseFork is not None
            or type(s.skewered) is not int
            or not 0 <= s.skewered < len(s.sausages)
        ):
            raise ValueError("Invalid skewer")
        if len(s.platforms) != len(self.home.platforms):
            raise ValueError("Platform count changed")
        deckCells = [p for deck in s.platforms if not deck.sunk for p in deck.cells]
        if len(deckCells) != len(set(deckCells)) or any(
            self.solid(p) for p in deckCells if p[2] >= 0
        ):
            raise ValueError("Platform collision")
        blocked = set()
        for index, (template, deck) in enumerate(zip(self.home.platforms, s.platforms)):
            if deck.rigid or template.rigid:
                if (
                    template.cells[0][2] < -self.liftHeight
                    or deck.shape()[0] != template.shape()[0]
                    or (
                        deck.cells[0][2] - template.cells[0][2] not in (0, self.liftHeight)
                        and not (
                            template.blocks and template.cells[0][2] >= 0
                            and 0 < deck.cells[0][2] - template.cells[0][2] <= self.maxDeckHeight
                        )
                        and not (0 < template.cells[0][2] - deck.cells[0][2] <= self.dropTiers[index])
                        and not (index in self.dropCubes and 0 <= deck.blocks[0][2] < template.blocks[0][2])
                    )
                ):
                    raise ValueError("Structure changed shape or elevation")
                if deck.sunk:
                    continue
                if any(p in self.surfaces for p in deck.cells) or any(
                    p in blocked or (p[2] >= 0 and self.solid(p)) for p in deck.blocks
                ):
                    raise ValueError("Structure collision")
                if s.pos in deck.hot:
                    raise ValueError("Standing on a mobile grill")
                blocked.update(deck.blocks)
        loose = s.looseFork
        if blocked.intersection(
            [s.pos, s.fork, loose.pos if loose and not loose.lost else None]
        ):
            raise ValueError("Structure intersects player or fork")
        pinned = loose.pinned if loose else None
        if loose and not loose.lost:
            if self.solid(loose.pos) or loose.pos == s.pos:
                raise ValueError("Loose fork collision")
            if pinned is not None and (
                type(pinned) is not int
                or not 0 <= pinned < len(s.sausages)
                or loose.pos not in s.sausages[pinned].cells()
            ):
                raise ValueError("Invalid loose fork attachment")
        if s.head is not None and (
            type(s.head) is not int
            or not 0 <= s.head < len(s.sausages)
            or add(s.pos, (0, 0, 1)) not in s.sausages[s.head].cells()
            or s.sausages[s.head].lost
        ):
            raise ValueError("Invalid head support")
        if self.fences and (
            (s.pos, s.fork) in self.fences
            or any(link.cells() in self.fences for link in s.sausages if not link.lost)
        ):
            raise ValueError("A fence separates the two halves")
        taken = set()
        for i, link in enumerate(s.sausages):
            if link.lost and not initial:
                continue
            for p in link.cells():
                if (
                    link.lost
                    or p in taken
                    or p in blocked
                    or self.solid(p)
                    or (p == s.pos and s.status != "lost")
                    or (loose and not loose.lost and p == loose.pos and i != pinned)
                    or (p == s.fork and i != s.skewered)
                ):
                    raise ValueError(f"Sausage collision at {p}")
                taken.add(p)
        if s.skewered is not None and s.fork not in s.sausages[s.skewered].cells():
            raise ValueError("Fork detached")
        if loose and not loose.lost:
            taken.add(loose.pos)
        if (
            self.solid(s.pos)
            or (s.fork is not None and self.solid(s.fork))
            or (
                s.status != "lost"
                and not self.support(s.pos, taken)
                and s.pos not in deckCells
            )
            or s.pos in self.grills
        ):
            raise ValueError("Check player footing and fork clearance")
        for i, link in enumerate(s.sausages):
            if (
                not link.lost
                and i not in (s.skewered, s.head)
                and not any(
                    self.support(p, taken, s.fork) or p in deckCells
                    for p in link.cells()
                )
            ):
                raise ValueError("Unsupported sausage")

    def support(self, p, taken, fork=None):
        below = add(p, (0, 0, -1))
        return (
            p in self.surfaces
            or below in taken
            or below in self.walls
            or below == fork
        )

    def step(self, s, action, *, feedback=None, trace=None):
        """Resolve an input atomically. Optionally record a blocked move for the UI."""
        if action not in D:
            raise ValueError("Action must be N, E, S or W")
        if s.status != "playing":
            return s
        from sim.physics import Motion

        s = self.autoEquip(s)

        def run(rider):
            motion = Motion(self, s)
            result = motion.run(action, rider)
            if trace is not None and motion.recoilState is not None:
                trace.append(motion.recoilState)
            return result

        direction = D[action]
        facing = D[s.facing]
        walk = (
            s.skewered is not None
            or direction[:2] == facing[:2]
            or direction == tuple(-v for v in facing)
        )
        riding = s.riding if walk and (s.pos, direction) not in self.ladders else None
        if riding is not None and s.sausages[riding].transverse(direction):
            try:
                return run(riding)
            except Blocked as obstruction:
                # Retry the dismount from the pre-roll state. No speculative
                # pushes, fork drops or cooking escape a rejected roll.
                try:
                    return run(None)
                except Blocked:
                    if feedback is not None:
                        feedback.append(
                            f"Roll blocked · {obstruction}. No clear step off."
                        )
                    return s
        try:
            return run(None)
        except Blocked as exc:
            if feedback is not None:
                feedback.append(str(exc) or "Move blocked")
            return s


class Game:
    def __init__(self, level):
        self.level = level
        self.reset()

    def reset(self):
        self.state = self.level.home
        self.history = []
        self.actions = []
        return self.state

    def step(self, action):
        after = self.level.step(self.state, action)
        if after != self.state:
            self.history.append(self.state)
            self.actions.append(action)
            self.state = after
        return self.state

    def undo(self):
        if self.history:
            self.state = self.history.pop()
            self.actions.pop()
        return self.state

    def replay(self, actions):
        self.reset()
        return [self.step(a) for a in actions]
