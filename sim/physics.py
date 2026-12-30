"""A private, single-action workspace. Rollback discards this entire object."""

from dataclasses import replace
from sim.engine import D, State, Fork, Blocked, add

DOWN = (0, 0, -1)
UP = (0, 0, 1)


def reverse(v):
    return -v[0], -v[1], -v[2]


class Motion:
    def __init__(self, level, state):
        self.level = level
        self.old = state
        self.pos = state.pos
        self.facing = state.facing
        self.held = state.skewered
        self.loose = state.looseFork
        self.head = state.head
        self.links = list(state.sausages)
        self.decks = list(state.platforms)
        self.loadDisplaced = False
        self.recoilState = None
        self.status = "playing"
        self.continuousHeat = set()

    @property
    def tip(self):
        return None if self.loose else add(self.pos, D[self.facing])

    def forkAt(self, p):
        return self.loose is not None and not self.loose.lost and self.loose.pos == p

    def locations(self):
        occupied = {}
        for i, link in enumerate(self.links):
            if link.lost:
                continue
            x, y, z = link.pos
            occupied[link.pos] = i
            if link.axis == "X":
                occupied[(x + 1, y, z)] = i
            elif link.axis == "Y":
                occupied[(x, y + 1, z)] = i
            else:
                occupied[link.cells()[1]] = i
        return occupied

    def deckAt(self, p):
        return any(not k.sunk and p in k.cells for k in self.decks)

    def hot(self, p):
        return p in self.level.grills or any(
            not k.sunk and p in k.hot for k in self.decks
        )

    def structureAt(self, p):
        return any(not k.sunk and p in k.blocks for k in self.decks)

    def supported(self, p, taken):
        return (
            self.level.support(p, taken) or self.forkAt(add(p, DOWN)) or self.deckAt(p)
        )

    def run(self, action, rider):
        """Resolve translation or both turn legs, followed by the goal predicate."""
        d, f = D[action], D[self.facing]
        ladder = self.level.ladders.get((self.pos, d))
        # A rider facing sideways can step onto an intermediate rung.
        # Keep the original base for descents and for rolling past the ladder.
        if not ladder and d not in (f, reverse(f)) and self.old.riding is not None:
            below = add(self.pos, UP, -1)
            top = self.level.ladders.get((below, d))
            if top and top[2] > self.pos[2]:
                ladder = top
        if self.decks:
            ladder = self.deckLadder(d, ladder)
        if ladder and ladder[2] < self.pos[2] and self.structureAt(ladder): ladder=None
        if ladder and ladder[2] < self.pos[2]:
            # Stop on the first sausage in the shaft. At the lip this
            # is an ordinary step, including the usual fork clearance.
            occupied = self.locations()
            for z in range(self.pos[2] - 1, ladder[2] - 1, -1):
                if (*ladder[:2], z) in occupied:
                    ladder = None if z + 1 == self.pos[2] else (*ladder[:2], z + 1)
                    break
        if (
            self.loose
            and ladder
            and d != (f if ladder[2] > self.pos[2] else reverse(f))
        ):
            ladder = None
        if (
            ladder
            and ladder[2] > self.pos[2]
            and not self.loose
            and d in (f, reverse(f))
        ):
            raise Blocked("Face sideways to climb with the fork")
        if rider is not None:
            self.translate(reverse(d), None, rider)
        elif ladder or self.held is not None or d == f or d == reverse(f):
            self.translate(d, ladder, None)
        else:
            self.turn(action, d, f)
        if self.decks and self.level.gravityDecks:
            self.resolvePlatforms()
        self.checkPose()
        if self.level.fences:
            # A turn or a sideways carry can end astride a rail even if
            # neither endpoint crossed that edge on its way to the new pose.
            if self.tip:
                self.checkEdge(self.pos, self.tip)
            for link in self.links:
                if not link.lost:
                    self.checkEdge(*link.cells())
        if self.status == "playing" and all(b.heat == (1, 1, 1, 1) for b in self.links):
            if not self.level.returnHome or (
                self.pos == self.level.dockPos
                and (
                    not self.level.requireFacing or self.facing == self.level.dockFacing
                )
            ):
                self.status = "won"
        return self.snapshot()

    def snapshot(self):
        return self.level.autoEquip(
            State(
                self.pos,
                self.facing,
                tuple(self.links),
                self.status,
                self.held,
                self.loose,
                self.head,
                tuple(self.decks),
            )
        )

    def checkEdge(self, p, q):
        if (p, q) in self.level.fences:
            raise Blocked(f"Fence between {p} and {q}")

    def turn(self, action, d, f):
        clockwise = f[0] * d[1] - f[1] * d[0] > 0
        if self.forkAt(add(self.pos, UP)) and self.loose.pinned is None:
            # A balanced fork turns with its carrier until a beam strips it.
            directions = "NESW"
            index = directions.index(self.loose.facing) + (1 if clockwise else -1)
            self.loose = replace(self.loose, facing=directions[index % 4])
        if self.head is not None:
            b = self.links[self.head].pivot(self.pos, clockwise)
            # The free end crosses the diagonal before reaching its new cell.
            pivot = add(self.pos, UP)
            start = next(p for p in self.links[self.head].cells() if p != pivot)
            end = next(p for p in b.cells() if p != pivot)
            corner = tuple(x + y - z for x,y,z in zip(start, end, pivot))
            other = self.locations()
            # The fork sweeps the lower roller out from under the free end
            # before it can transmit a turn to the shared load.
            base = other.get(add(start, DOWN))
            shared = base is not None and self.tip is not None and (
                base == other.get(add(self.tip, d)) or base == other.get(add(self.pos, d))
            )
            # A swinging end can knock a sausage off a post. Resolve
            # both legs in order, just as for a sweep with the fork.
            if not shared and any(
                other.get(p) not in (None, self.head)
                and not self.supported(p, other) for p in (corner, end)
            ):
                for target, origin in ((corner, start), (end, corner)):
                    delta = tuple(x - y for x, y in zip(target, origin))
                    self.push([target], delta, self.pos, self.tip)
                other = self.locations()
            blocked = shared or any(
                self.level.solid(p)
                or self.structureAt(p)
                or (self.forkAt(p) and self.loose.pinned != self.head)
                or other.get(p) not in (None, self.head)
                for p in (*b.cells(), corner)
            ) or (start, corner) in self.level.fences or (corner, end) in self.level.fences
            # Stephen can rotate underneath a stationary load. The fork
            # still has to clear its own arc at body height.
            if not blocked:
                if self.loose and self.loose.pinned == self.head:
                    # Rotate both the puncture and the handle around the head.
                    dx, dy, _ = D[self.loose.facing]
                    direction = (-dy, dx, 0) if clockwise else (dy, -dx, 0)
                    self.loose = replace(
                        self.loose, pos=end if self.loose.pos == start else pivot,
                        facing=next(k for k, v in D.items() if v == direction),
                    )
                for i in self.alignedStack(self.head):
                    rotated = self.links[i].pivot(self.pos, clockwise)
                    if any(self.level.solid(p) or self.structureAt(p)
                           or other.get(p) not in (None, i) for p in rotated.cells()):
                        raise Blocked("No clearance to turn the stack")
                    self.links[i] = rotated
                self.links[self.head] = b
        if not self.loose:
            corner = add(self.tip, d)
            for first, delta in ((True, d), (False, reverse(f))):
                target = corner if first else add(self.pos, d)
                self.checkEdge(add(target, reverse(delta)), target)
                # The corner push stands if the last part of the turn
                # would push the structure Stephen is standing on.
                if not first and tuple(self.decks) != self.old.platforms and any(
                    self.pos in deck.cells and target in deck.blocks for deck in self.decks
                ):
                    return
                if self.level.solid(target):
                    # Pushing against a fixed post from a floating deck
                    # drives the deck and its rider in the opposite direction.
                    raft = next((i for i, deck in enumerate(self.decks)
                                 if deck.rigid and not deck.sunk and self.pos in deck.cells), None)
                    if raft is not None:
                        back = reverse(delta)
                        dest = add(self.pos, back)
                        self.push([dest], back, dest, add(target, back), reaction=raft)
                        self.pos = dest
                        continue
                    # A post at the end of the arc stops the turn but the
                    # corner has already been swept (HD frames 545–552).
                    # Only a side push with a clear return path can survive.
                    if (target != corner and self.old.head is None
                            and self.links != list(self.old.sausages)):
                        self.push([self.tip], reverse(d), self.pos, self.tip)
                        return
                    raise Blocked(f"Fork blocked by solid terrain at {target}")
                # A failed push may already have moved a load. Retry the
                # reaction from the start of this leg, retaining the corner.
                saved = self.links[:], self.decks[:], self.loose, self.head, self.held
                heat = self.continuousHeat.copy()
                displaced = self.loadDisplaced
                try:
                    self.push([target], delta, self.pos, target, sweeping=first)
                except Blocked:
                    self.links, self.decks, self.loose, self.head, self.held = saved
                    self.continuousHeat = heat
                    self.loadDisplaced = displaced
                    raft = next((i for i, deck in enumerate(self.decks)
                                 if deck.rigid and not deck.sunk and self.pos in deck.cells), None)
                    if raft is not None and target in self.locations():
                        back = reverse(delta)
                        dest = add(self.pos, back)
                        self.push([dest], back, dest, add(target, back), reaction=raft)
                        self.pos = dest
                        continue
                    if first or self.old.head is not None or self.links == list(self.old.sausages):
                        raise
                    self.push([self.tip], reverse(d), self.pos, self.tip)
                    return
        self.facing = action

    def liftOverhang(self, dest, d):
        """Raise a projecting end up the shaft, then step onto the landing."""
        occupied = self.locations()
        x, y, z = self.pos
        for height in range(z + 1, dest[2] + 1):
            i = occupied.get((x, y, height))
            if i is None:
                continue
            if i == self.held:
                raise Blocked("Cannot lift a pinned sausage")
            self.head = i
            original = self.links[i]
            for _ in range(height, dest[2] + 1):
                if not self.moveLink(i, UP):
                    if self.links[i] != original and self.pushHeadAside(i, dest, d):
                        return (0, 0, 0)
                    self.links[i] = original
                    if self.pushHeadAside(i, dest, d):
                        return (0, 0, 0)
                    raise Blocked("No clearance for the ladder pickup")
            if not self.moveLink(i, d):
                # At a pillar the player can step under the other end.
                if add(dest, UP) in self.links[i].cells():
                    return (0, 0, 0)
                if not self.pushHeadAside(i, dest, d):
                    self.links[i] = original
                    if self.pushHeadAside(i, dest, d):
                        return (0, 0, 0)
                    raise Blocked("No clearance for the ladder pickup")
            return (0, 0, 0)
        forkLanding = add(dest, D[self.facing])
        i = occupied.get(forkLanding)
        if not self.loose and i is not None and i not in (self.held, self.head):
            if not self.moveLink(i, UP):
                raise Blocked("No clearance for the fork pickup")
            return (0, 0, 0)
        i = occupied.get(dest)
        if i is not None and i not in (self.held, self.head):
            self.head = i
            if not self.moveLink(i, UP) and not self.pushHeadAside(i, dest, d):
                raise Blocked("No clearance for the ladder pickup")
            return (0, 0, 0)
        return None

    def pushHeadAside(self, i, dest, d):
        """Move a blocked head load clear of the ladder shaft."""
        if self.loose and self.loose.pinned == i:
            raise Blocked("Pinned load cannot slide off the ladder")
        f = D[self.facing]
        path = {dest, add(dest, f)}
        for z in range(self.pos[2] + 1, dest[2] + 1):
            path.update((p[0], p[1], z) for p in (self.pos, self.tip) if p is not None)
        original = self.links[i]
        sides = (reverse(d), d, f, reverse(f))
        queue = [(original, 0)]
        seen = {(original.pos, original.axis)}
        for current, distance in queue:
            self.links[i] = current
            for side in sides:
                self.links[i] = current
                if not self.moveLink(i, side):
                    continue
                candidate = self.links[i]
                key = (candidate.pos, candidate.axis)
                if key in seen:
                    continue
                seen.add(key)
                taken = self.locations()
                if not any(self.supported(p, taken) for p in candidate.cells()):
                    continue
                if not any(p in path for p in candidate.cells()):
                    self.head = None
                    self.loadDisplaced = True
                    return True
                if distance < 4:
                    queue.append((candidate, distance + 1))
        self.links[i] = original
        self.head = i
        return False

    def translate(self, d, ladder, rider):
        f = D[self.facing]
        dest = ladder or add(self.pos, d)
        delta = tuple(b - a for a, b in zip(self.pos, dest))
        ascendingLadder = ladder is not None and delta[2] > 0
        self.checkEdge(self.pos, dest)
        if ascendingLadder and self.held is not None and self.level.liftHeight:
            # The underside of a submerged cap rides on the skewered link.
            # Raise it up the shaft before stepping across the bank.
            contacts = {add(p, UP) for p in self.links[self.held].cells()}
            for i, deck in enumerate(self.decks):
                if (deck.rigid and not deck.sunk and deck.cells[0][2] < 0
                        and delta[2] == self.level.liftHeight
                        and contacts.intersection(deck.blocks)):
                    raised = deck.moved(delta)
                    if any(self.level.solid(p) for p in raised.cells + raised.blocks):
                        raise Blocked("Island caught on land")
                    self.decks[i] = raised
        if self.tip:
            self.checkEdge(self.tip, add(dest, f))
        forkLoad = None
        if not self.loose and self.tip is not None:
            occupied = self.locations()
            forkLoad = occupied.get(add(self.tip, UP))
            if forkLoad in (self.held, self.head):
                forkLoad = None
            # On ascent, carry a fork-contact load even when its far half rests on a ledge.
            elif forkLoad is not None and not ascendingLadder and any(
                self.supported(p, occupied)
                for p in self.links[forkLoad].cells()
            ):
                forkLoad = None
            if forkLoad is not None and delta != (0, 0, 0):
                if not self.moveLink(forkLoad, delta):
                    self.loadDisplaced = True
        headMotion = None
        if ascendingLadder and self.head is None:
            headMotion = self.liftOverhang(dest, d)
        if ladder and abs(delta[2]) > 1:
            # A tall ladder uses one action. Check the outside column along
            # the whole shaft, including the carried fork and its free end.
            bottom, top = sorted((self.pos, dest), key=lambda p: p[2])
            occupied = self.locations()
            carried = [self.pos]
            if self.tip:
                carried.append(self.tip)
            if self.held is not None:
                carried.extend(self.links[self.held].cells())
            for point in carried:
                for z in range(bottom[2] + 1, top[2] + 1):
                    cell = (
                        bottom[0] + point[0] - self.pos[0],
                        bottom[1] + point[1] - self.pos[1],
                        z,
                    )
                    if (
                        self.level.solid(cell)
                        or self.forkAt(cell)
                        or occupied.get(cell) not in (None, self.held, self.head)
                    ):
                        raise Blocked(f"Ladder obstructed at {cell}")
        if self.level.solid(dest):
            raise Blocked(f"Player blocked by solid terrain at {dest}")
        # Check only the feet. The fork may project beyond the bank.
        # Reject before resolving a push, even if it would lose a sausage.
        if rider is None and not ladder and not self.supported(dest, self.locations()):
            raise Blocked(f"No footing at {dest}")
        tip = None if self.loose else add(dest, f)
        if tip and self.level.solid(tip):
            raise Blocked(f"Fork blocked by solid terrain at {tip}")
        if ladder and any(
            p in b.cells()
            for p in (dest, tip)
            for i, b in enumerate(self.links)
            if not b.lost and i not in (self.held, self.head)
        ):
            raise Blocked("A sausage is blocking the ladder")
        targets = [dest] if not tip else [dest, tip]
        load = None
        # A turn can leave a link resting on both Stephen and a roller
        # with no exclusive head owner. On a step, the head drives it
        # before the lower roller can transmit its surface motion.
        if self.head is None and not delta[2] and len(self.links) > 1:
            occupied = self.locations()
            above = occupied.get(add(self.pos, UP))
            base = occupied.get(dest)
            if (above is not None and above != self.held and base is not None
                    and self.links[base].transverse(delta)
                    and add(dest, UP) in self.links[above].cells()
            ):
                self.head = above
        if self.head is not None:
            # Resolve head-height contacts in the same push as the body
            # and fork. A fixed obstacle stops only the load.
            link = self.links[self.head]
            if not delta[2] and not any(
                self.level.solid(add(p, delta)) or self.structureAt(add(p, delta))
                or (self.forkAt(add(p, delta)) and self.loose.pinned != self.head)
                for p in link.cells()
            ):
                load, self.head = self.head, None
            else:
                self.carryHead(
                    headMotion if headMotion is not None else delta,
                    required=headMotion is not None,
                )
        if delta[2] < 0 and self.tip and any(
            self.raisedHull(k) and not deck.sunk and add(self.pos, UP) in deck.blocks
            for k, deck in enumerate(self.decks)
        ):
            self.push([], d, add(self.pos, d), add(self.tip, d), translating=True)
        self.push(targets, delta, dest, tip, translating=True, rider=rider, load=load)
        if self.hot(dest):
            if ladder or rider is not None:
                raise Blocked(f"Cannot step onto the grill at {dest} during this move")
            # Crater: the handle is in reach only during the hot step.
            self.recoilState = self.level.autoEquip(replace(self.snapshot(), pos=dest))
            self.loose = self.recoilState.looseFork
            self.held = self.recoilState.skewered
            if self.old.skewered is not None or self.held is not None or (
                self.old.head is not None and self.head is None
            ):
                # Retract the pushed load through normal contact resolution.
                self.push([self.pos, self.tip], reverse(delta), self.pos, self.tip)
            # A fork balanced on the head follows the recoil as well.
            if self.loose and self.loose.pos == add(dest, UP) and not self.loose.lost:
                self.loose = replace(self.loose, pos=add(self.pos, UP))
            dest = self.pos
            # A load just picked up during recoil already moved with the skewer.
            if self.head is not None and self.head == self.recoilState.head:
                self.carryHead(reverse(delta))
            self.settle(set(), self.pos, self.tip)
            self.settleFork()
        self.pos = dest
        if rider is not None:
            base = self.links[rider]
            if base.lost:
                self.status = "lost"
            elif base.pos[2] + 1 < self.pos[2]:
                self.descend(base.pos[2] + 1, d)
        if self.decks and not self.level.gravityDecks:
            self.sinkDecks()

    def checkPose(self):
        taken = self.locations()
        if self.decks and (
            self.hot(self.pos)
            or self.structureAt(self.pos)
            or self.structureAt(self.tip)
        ):
            raise Blocked("Structure obstructs player or fork")
        if self.pos in taken or self.forkAt(self.pos) or self.level.solid(self.pos):
            raise Blocked(f"Player collision at {self.pos}")
        if self.tip and (
            self.level.solid(self.tip)
            or self.forkAt(self.tip)
            or taken.get(self.tip) != self.held
        ):
            raise Blocked(f"Fork collision at {self.tip}")
        if not self.supported(self.pos, taken) and self.status != "lost":
            raise Blocked(f"No footing for the player at {self.pos}")

    def alignedStack(self, i, occupied=None):
        """Links directly above i with both halves resting on the link below."""
        if occupied is None:
            occupied = self.locations()
        stack = []
        while True:
            link = self.links[i]
            above = occupied.get(add(link.pos, UP))
            if above is None or self.links[above].axis != link.axis:
                return stack
            stack.append(above)
            i = above

    def moveLink(self, i, delta):
        # Check the whole load before committing a lift or descent.
        cells = self.locations()
        group = [i]
        if i == self.head:
            group.extend(self.alignedStack(i, cells))
        # An overhang can ride the fork load, and a loose cube can
        # ride the head load. Check both before committing either move.
        carried = set()
        feet = self.links[i].cells()
        onFork = self.tip and add(self.tip, UP) in feet
        for k, deck in enumerate(self.decks):
            if deck.sunk:
                continue
            if ((i == self.head and k in self.level.dropCubes)
                    or (onFork and self.level.dropTiers[k])):
                if any(add(p, UP) in deck.blocks for p in feet):
                    carried.add(k)

        for j in group:
            for cell in self.links[j].cells():
                p = add(cell, delta)
                if (self.level.solid(p)
                        or any(k not in carried and not deck.sunk and p in deck.blocks
                               for k, deck in enumerate(self.decks))
                        or (self.forkAt(p) and self.loose.pinned != j)
                        or (p in cells and cells[p] not in group)):
                    return False
        destinations = {k: self.decks[k].moved(delta) for k in carried}
        for deck in destinations.values():
            for p in deck.blocks:
                if (self.level.solid(p) or self.forkAt(p)
                        or (p in cells and cells[p] not in group)
                        or any(k not in carried and not other.sunk and p in other.blocks
                               for k, other in enumerate(self.decks))):
                    return False
        for k, deck in destinations.items():
            self.decks[k] = deck
        if self.loose and self.loose.pinned in group:
            self.loose = replace(self.loose, pos=add(self.loose.pos, delta))
        for j in group:
            self.links[j] = self.links[j].moved(delta, False)
        return True

    def carryHead(self, delta, *, required=False):
        if not self.moveLink(self.head, delta):
            if required:
                raise Blocked("No clearance for the ladder pickup")
            # Leave both halves in world coordinates. The support pass
            # catches the other half if Stephen is still underneath it,
            # or drops the link vertically once he steps clear.
            self.head = None

    def descend(self, z, d):
        """The sausage has settled. Follow its vertical path and test the fork."""
        distance = self.pos[2] - z
        taken = self.locations()
        for j in range(1, distance + 1):
            p = add(self.pos, DOWN, j)
            if (
                self.level.solid(p)
                or self.structureAt(p)
                or p in taken
                or self.forkAt(p)
            ):
                raise Blocked(f"No landing at {p}")
        if self.tip:
            oldTip = self.tip
            # The far half can catch on a neighboring roller even when
            # the tine itself has a clear descent (The Gorge).
            load = self.links[self.held].cells() if self.held is not None else (oldTip,)
            collision = any(
                self.level.solid(p) or self.structureAt(p)
                or taken.get(p) not in (None, self.held)
                for j in range(1, distance + 1)
                for cell in load
                for p in (add(cell, DOWN, j),)
            )
            # d is the actual rolling direction, opposite the key.
            backward = D[self.facing] == reverse(d)
            if (backward and distance >= 2) or collision:
                # A backward roll leaves the handle on the departure lip.
                if self.held is not None:
                    self.loose = Fork(oldTip, self.facing, self.held)
                    self.held = None
                else:
                    self.loose = Fork(oldTip, self.facing)
            elif self.held is not None:
                self.links[self.held] = self.links[self.held].moved(
                    (0, 0, -distance), False
                )
        self.pos = (*self.pos[:2], z)
        if self.hot(self.pos):
            raise Blocked("Cannot land on a grill")
        if self.head is not None:
            self.head = None
        self.settle(set(), self.pos, self.tip)
        self.settleFork()

    def push(self, targets, delta, body, tip, translating=False, rider=None, load=None, sweeping=False, reaction=None):
        """Collect direct contacts and carried stacks before committing any movement."""
        occupied = self.locations()
        moving = {}
        carried = set()
        shifted = {}
        slidingContacts = set()
        solidParts = {
            p: i
            for i, k in enumerate(self.decks)
            if k.rigid and not k.sunk
            for p in k.blocks
        }
        tops = {
            p: i
            for i, k in enumerate(self.decks)
            if k.rigid and not k.sunk
            for p in k.cells
        }
        # A moving platform can enclose one end between its own floor
        # and overhang. Bank contact alone leaves an ordinary roller free.
        # Snapshot contacts before shifting any part of the assembly.
        locked = {
            occupied[p] for p, owner in tops.items()
            if p in occupied and (
                solidParts.get(add(p, UP)) == owner
                or tops.get(add(p, UP)) == owner
            )
        } if tops else set()

        # A link clamped under the overhangs of two different rafts
        # connects them until it is pushed independently.
        clamps = {
            j: {tops[p] for p in self.links[j].cells()
                if p in tops and solidParts.get(add(p, UP)) == tops[p]}
            for j in locked
        }

        def rolls(i):
            return (i not in locked and i not in carried and i != self.held
                    and self.links[i].transverse(delta))

        pending = list(targets)
        # Carry a balanced fork through the normal fork push and clearance checks.
        scrapedFork = False
        if translating and self.forkAt(add(self.pos, UP)) and self.loose.pinned is None:
            # A low beam lets the player through but strips the fork.
            scrapedFork = self.level.solid(add(body, UP))
            if not scrapedFork:
                pending.append(self.loose.pos)
        f = D[self.facing]
        shiftedFork = False
        released = False

        def schedule(i, steps=1):
            if moving.get(i, 0) >= steps:
                return
            if i == self.head:
                raise Blocked("Contact with a head load")
            previous = moving.get(i, 0)
            moving[i] = steps
            for j in range(previous + 1, steps + 1):
                for p in self.links[i].cells():
                    if self.level.fences:
                        self.checkEdge(add(p, delta, j - 1), add(p, delta, j))
                    pending.append(add(p, delta, j))

        if rider is not None:
            schedule(rider)
        if self.held is not None:
            # A fixed obstruction can scrape the off-axis half off the fork.
            def blockedByDeck(p):
                if p not in solidParts:
                    return False
                deck = self.decks[solidParts[p]]
                if self.pos in deck.cells:
                    return True
                return any(
                    self.level.solid(add(cell, delta))
                    or (self.held not in locked and add(cell, delta) in occupied)
                    for cell in deck.blocks
                )

            def pinned(p):
                # A rail catching the unpierced half strips the link off
                # the retracting fork, just like a post (Sad Farm).
                if (add(p, reverse(delta)), p) in self.level.fences:
                    return True
                i = occupied.get(p)
                if i is None or i == self.held:
                    return self.level.solid(p) or blockedByDeck(p)
                return any(
                    self.level.solid(add(q, delta)) or blockedByDeck(add(q, delta))
                    for q in self.links[i].cells()
                )

            if delta == reverse(f) and any(
                pinned(add(q, delta)) for q in self.links[self.held].cells()
            ):
                self.held = None
                released = True
            else:
                schedule(self.held)

        # When a post strips the skewered base, leave its passenger
        # behind too. Gravity decides what still supports it.
        if load is not None and not released:
            carried.add(load)
            schedule(load)

        def deckBelowWater(index):
            return self.decks[index].cells[0][2] < 0

        # The Decay: lift the underside on the skewered link before crossing
        # the lip. A side impact on an unrelated structure is still blocked.
        lifting = set()
        if translating and delta[2] > 0:
            aboveHead = solidParts.get(add(self.pos, UP))
            if aboveHead is not None and self.raisedHull(aboveHead):
                lifting.add(aboveHead)
            aboveFork = solidParts.get(add(self.tip, UP)) if self.tip else None
            if aboveFork is not None and (
                self.level.dropTiers[aboveFork] or self.ladderTable(aboveFork)
            ):
                lifting.add(aboveFork)
        if (translating and self.held is not None
                and 0 < abs(delta[2]) <= self.level.maxClimb):
            contact = {add(p, UP) for p in self.links[self.held].cells()}
            for index, deck in enumerate(self.decks):
                if (deck.sunk or not deck.rigid or deckBelowWater(index)
                        or not contact.intersection(deck.blocks)):
                    continue
                template = self.level.home.platforms[index]
                if delta[2] < 0:
                    # Follow a descending skewer unless the bank has taken
                    # the weight. Do not lower below the original waterline.
                    if (deck.cells[0][2] + delta[2] >= template.cells[0][2]
                            and not self.grounded(deck)):
                        lifting.add(index)
                    continue
                lifting.add(index)

        if translating and self.tip and not delta[2]:
            aboveFork = solidParts.get(add(self.tip, UP))
            if aboveFork is not None and self.ladderTable(aboveFork):
                deck = self.decks[aboveFork]
                home = self.level.home.platforms[aboveFork]
                # Keep carrying a raised structure until it lands. A link
                # clamped inside its own deck travels with it, while a link
                # underneath provides independent support.
                onDeck = any(
                    p in other.cells for k, other in enumerate(self.decks)
                    if k != aboveFork and not other.sunk for p in deck.blocks
                )
                onRoller = any(
                    add(p, DOWN) in occupied and add(p, DOWN) not in deck.cells
                    for p in deck.blocks
                )
                if (deck.cells[0][2] > home.cells[0][2] and not self.grounded(deck)
                        and not onDeck and not onRoller):
                    lifting.add(aboveFork)
        # Find the whole stack before testing overhead clearance.
        stackQueue = list(lifting)
        while stackQueue:
            base = self.decks[stackQueue.pop()]
            for other, upper in enumerate(self.decks):
                if (other not in lifting and not upper.sunk
                        and any(p in base.cells for p in upper.blocks)):
                    lifting.add(other)
                    stackQueue.append(other)
        if delta[2] > 0 and self.held is not None:
            for index in lifting:
                deck = self.decks[index]
                template = self.level.home.platforms[index]
                if deck.cells[0][2] + delta[2] > template.cells[0][2] + self.level.maxClimb:
                    raise Blocked("Structure above lift range")
                for p in deck.blocks + deck.cells:
                    for rise in range(1, delta[2] + 1):
                        q = add(p, UP, rise)
                        if (self.level.solid(q) or solidParts.get(q, index) not in lifting
                                or tops.get(q, index) not in lifting or self.forkAt(q)
                                or q in occupied and occupied[q] != self.held):
                            raise Blocked("Structure obstructed above the ladder")


        def moveStructure(index, distance=1):
            """Queue a rigid assembly and everything borne exclusively by it.

            Propagate contact through connected structures before committing.
            An end resting on the bank can slide free of a departing deck.
            """
            nonlocal shiftedFork
            if shifted.get(index, 0) >= distance:
                return
            # A settled span may slide along a bank with its old floor
            # underwater. An initially submerged island must be raised first.
            submerged = deckBelowWater(index) and self.level.home.platforms[index].cells[0][2] < 0
            if submerged or (delta[2] and index not in lifting):
                raise Blocked("Cannot lift a floating structure")
            deck = self.decks[index]
            if self.pos in deck.cells and index != reaction:
                raise Blocked("Cannot push the deck underfoot")
            previous = shifted.get(index, 0)
            shifted[index] = distance
            for other, upper in enumerate(self.decks):
                if (other != index and not upper.sunk and not self.grounded(upper)
                        and (self.level.dropTiers[index] or other not in self.level.dropCubes)
                        and any(p in deck.cells for p in upper.blocks)):
                    # A bank arrests an upper deck while its support slides beneath it.
                    travel = distance
                    if not delta[2]:
                        for step in range(1, distance + 1):
                            if any(self.level.solid(add(p, delta, step)) for p in upper.blocks):
                                travel = step - 1
                                break
                    if travel:
                        moveStructure(other, travel)
            for link, owners in clamps.items():
                if index in owners and len(owners) > 1 and link not in moving:
                    schedule(link, distance)
                    carried.add(link)
                    for owner in owners:
                        moveStructure(owner, distance)
            for j in range(previous + 1, distance + 1):
                for p in deck.cells + deck.blocks:
                    q = add(p, delta, j)
                    self.checkEdge(add(q, delta, -1), q)
                    if self.level.solid(q) or (
                        p in deck.cells and q in self.level.surfaces
                    ):
                        raise Blocked("Structure caught on land")
                    # A deck surface at z is the floor of the voxel at z.
                    # A separate arm can slide across it (Wobblecliff).
                    # Two solids, or two floor tiles, still push each other.
                    owner = (solidParts if p in deck.blocks else tops).get(q)
                    if owner is not None and owner != index:
                        moveStructure(owner, distance - j + 1)
                    if p in deck.blocks:
                        if q in occupied:
                            schedule(occupied[q], distance - j + 1)
                        if self.forkAt(q) and distance > 1:
                            raise Blocked("Fork caught in moving structure")
                        pending.append(q)
            for i, link in enumerate(self.links):
                if (
                    link.lost
                    or (i in moving and i not in carried)
                    or i in (self.held, self.head)
                ):
                    continue
                feet = link.cells()
                if any(p in deck.cells for p in feet) and (index in lifting and i in locked or all(
                    (not self.level.support(p, occupied) or occupied.get(add(p, DOWN)) in moving)
                    and tops.get(p, index) in shifted
                    for p in feet
                )):
                    schedule(i, distance)
                    carried.add(i)
                    for h, loadLink in enumerate(self.links):
                        if h in moving or h in (self.head, self.held) or loadLink.lost:
                            continue
                        if (any(add(p, DOWN) in feet for p in loadLink.cells())
                                and not any(self.supported(p, set()) or
                                            occupied.get(add(p, DOWN), i) not in moving
                                            for p in loadLink.cells())):
                            schedule(h, distance)
                            carried.add(h)
            if (
                self.loose
                and not self.loose.lost
                and self.loose.pos in deck.cells
                and not shiftedFork
            ):
                if distance > 1:
                    raise Blocked("Detached fork on fast structure")
                shiftedFork = True
                pending.append(add(self.loose.pos, delta))

        def gather():
            nonlocal shiftedFork
            while pending:
                p = pending.pop()
                if p in solidParts:
                    moveStructure(solidParts[p])
                if self.level.solid(p):
                    raise Blocked(f"Sausage blocked by solid terrain at {p}")
                if self.forkAt(p) and not shiftedFork:
                    self.checkEdge(p, add(p, delta))
                    shiftedFork = True
                    if self.loose.pinned is not None:
                        schedule(self.loose.pinned)
                    else:
                        pending.append(add(p, delta))
                i = occupied.get(p)
                if i is not None:
                    schedule(i)

        try:
            if reaction is not None:
                moveStructure(reaction)
            if translating and not delta[2]:
                for index in self.level.dropCubes:
                    if not self.decks[index].sunk and any(
                        p and add(p, UP) in self.decks[index].blocks and not self.level.solid(add(add(p,delta), UP))
                        for p in (self.pos,self.tip)):

                        moveStructure(index)
            for index in lifting:
                moveStructure(index)
            if translating and not delta[2]:
                for index, k in enumerate(self.decks):
                    if (
                        k.rigid
                        and not k.sunk
                        and f == reverse(delta)
                        and any(D[face] == delta and self.pos == k.ladderBase(high, face)
                                for high, face in k.ladders())
                    ):
                        moveStructure(index)
            gather()
        except Blocked:
            # A blocked chain transmits pressure to its nearest link. The
            # tine enters that link only. No speculative push was committed.
            if (
                rider is None
                and translating
                and self.held is None
                and not self.loose
                and delta == f
                and tip in occupied
                and occupied[tip] in moving
                and not released
            ):
                if load is not None:
                    self.head = load
                    self.carryHead(delta)
                self.held = occupied[tip]
                return
            if (
                shiftedFork
                and self.loose.pinned is None
                and D[self.loose.facing] == delta
                and add(self.loose.pos, delta) in occupied
                and not shifted
                and set(moving) == {occupied[add(self.loose.pos, delta)]} | (
                    {rider} if rider is not None else set()
                )
            ):
                # The target stays pinned. The roller driving the fork
                # still moves, rolls and cooks through the normal path.
                target = occupied[add(self.loose.pos, delta)]
                del moving[target]
                self.loose = replace(self.loose, pinned=target)
            else:
                raise
        if not delta[2] and moving:
            # Reconstruct the start of this push leg, including the second
            # leg of a sweep. Only the equipped fork can carry a projecting end.
            forkLoad = None
            if tip is not None:
                forkLoad = occupied.get(add(add(tip, delta, -1), UP))
            counter = set()
            # Propagate support moves from low to high. A stationary support
            # under either end prevents an automatic carry.
            for i in sorted(range(len(self.links)), key=lambda j: self.links[j].pos[2]):
                b = self.links[i]
                if not b.pos[2] or b.lost or i == self.head:
                    continue
                # A neighbor may already have pushed this link one square.
                # Its own support can still drive it a second square.
                if i in moving and max(moving.values()) == 1:
                    continue
                # A shared load may still belong to the stack at the start
                # of a turn. Let gravity transfer it to the stationary player.
                if not translating and add(body, UP) in b.cells():
                    continue
                bases = {
                    occupied[add(p, DOWN)]
                    for p in b.cells()
                    if add(p, DOWN) in occupied
                }
                if not bases or not bases.issubset(moving):
                    continue
                # A parallel rolling base can drive a passenger over a fixed
                # support under its projecting end (Cold Jag).
                driven = b.transverse(delta) and all(
                    self.links[j].axis == b.axis for j in bases
                )
                if not driven and any(self.supported(p, set()) for p in b.cells()):
                    continue
                # Translation and rolling are separate. A crosswise rider
                # travels with the top surface of a roller. Its own cargo
                # inherits that displacement without another driving roll.
                if any(p in tops and tops[p] not in shifted and self.grounded(self.decks[tops[p]]) for p in b.cells()):
                    continue
                if i == forkLoad and (translating or self.recoilState is None):
                    if not translating:
                        # A turning fork slides out from under a shared load.
                        continue
                    # A shared load travels with the tines. The roller below
                    # it can still turn and expose a different cooking face.
                    carried.add(i)
                    steps = 1
                else:
                    rotating = {j for j in bases if rolls(j)}
                    # A skewered link sliding into the base of a parallel
                    # stack can roll the base out from under its passenger.
                    def travel(j):
                        base = self.links[j]
                        drivenByFork = self.held is not None and any(
                            occupied.get(add(p, reverse(delta))) == self.held
                            for p in base.cells()
                        )
                        separate = base.axis != b.axis or drivenByFork
                        # The top of a counter-rotating roller is stationary.
                        # A parallel stack still rolls together as a column.
                        if j in counter and separate:
                            return 0
                        return moving[j] * (2 if j in rotating and separate else 1)

                    steps = max(map(travel, bases))
                    if not steps:
                        continue
                    if rotating and b.transverse(delta):
                        counter.add(i)
                    if not rotating or not b.transverse(delta):
                        carried.add(i)
                # Cold Jag: a ledge arrests the passenger while the rollers
                # keep traveling. Gravity resolves the remaining supports.
                if any(
                    self.level.solid(add(p, delta, j))
                    for p in b.cells()
                    for j in range(1, steps + 1)
                ):
                    continue
                schedule(i, steps)
                gather()
        if self.decks:
            # A roller underneath a solid overhang drives the assembly.
            # The top tangent travels twice as far as the cylinder center.
            # A sliding or carried base transfers only its own displacement.
            if (moving or translating and any(self.raisedHull(k) for k in range(len(self.decks)))) and not delta[2]:
                for index, deck in enumerate(self.decks):
                    if deck.sunk or not deck.rigid or index in shifted or deckBelowWater(index):
                        continue
                    bases = {
                        occupied[add(p, DOWN)]
                        for p in deck.blocks + deck.cells
                        if add(p, DOWN) in occupied
                    }
                    # A span resting on Stephen follows his head, even
                    # when the other end touches a faster rolling support.
                    headSupport = (self.level.dropTiers[index] or index in self.level.dropCubes
                                   or (translating and self.raisedHull(index)))
                    if headSupport and self.pos not in deck.cells:
                        if sweeping and add(tip, UP) in deck.blocks:
                            continue
                        if translating and add(self.pos, UP) in deck.blocks and not self.level.solid(add(body, UP)):
                            moveStructure(index)
                            gather()
                            continue
                    if bases.intersection(locked, moving):
                        # Two parallel rollers can slide together across a raft
                        # joint without dragging either deck sideways.
                        if any(
                            len(owners) == 2 and index in owners and j in moving and
                            any(k != j and {tops.get(p) for p in self.links[k].cells()} == owners
                                for k in moving)
                            for j, owners in clamps.items()
                        ):
                            continue
                        group = {index}
                        for j, owners in clamps.items():
                            if j not in moving and index in owners:
                                group.update(owners)
                        if tops.get(self.pos) in group:
                            continue
                        # An axial shove slips past a second support.
                        if len(bases) > 1 and all(
                            not self.links[j].transverse(delta) for j in bases if j in moving
                        ):
                            continue
                        if not any(
                            owners & group and j not in moving and
                            any(self.level.support(p, set()) for p in self.links[j].cells())
                            for j, owners in clamps.items()
                        ):
                            bases.intersection_update(moving)
                    if bases and bases.issubset(moving):
                        if self.pos in deck.cells:
                            continue
                        # A grounded arch lets a roller slide underneath.
                        if self.grounded(deck) or (rider in bases and any(
                            add(p, reverse(delta)) in deck.blocks
                            for p in self.links[rider].cells()
                        )):
                            continue
                        # A roller can slide under a span braced against land.
                        if ((index in self.level.dropSpans or index in self.level.dropCubes) and any(
                                self.level.solid(add(p, delta)) for p in deck.blocks)):
                            continue
                        # A lip immediately behind a roller pushes it along
                        # with the structure, limiting travel to one square.
                        def driveDistance(j):
                            braced = any(add(p, reverse(delta)) in deck.blocks
                                         for p in self.links[j].cells())
                            return moving[j] * (2 if rolls(j) and not braced else 1)

                        drive = max(map(driveDistance, bases))
                        if any(
                            add(p, delta) in self.level.surfaces for p in deck.cells
                        ):
                            continue
                        # A bank can stop the second step of a rolling span.
                        if drive == 2 and any(
                            add(p, delta, 2) in self.level.surfaces for p in deck.blocks
                        ):
                            drive = 1
                        moveStructure(index, drive)
                        gather()
            self.continuousHeat = {
                (i, j)
                for i in carried
                for j, p in enumerate(self.links[i].cells())
                if tops.get(p) in shifted and self.hot(p)
            }
            for index in shifted:
                self.decks[index] = self.decks[index].moved(
                    tuple(v * shifted[index] for v in delta)
                )
            if shifted:
                # A roller bridging two supports stays in place when one
                # slides away. Only that end makes new grill contacts.
                for i, link in enumerate(self.links):
                    if i in moving or link.lost:
                        continue
                    for j, p in enumerate(link.cells()):
                        owner = tops.get(p)
                        if owner in shifted and p in self.decks[owner].cells:
                            if rolls(i) and shifted[owner] % 2:
                                self.links[i] = replace(link, down=link.down ^ 1)
                            slidingContacts.add((i, j))
                # Block bottoms can touch the surface of another group.
                for parts in ("cells", "blocks"):
                    points = [
                        p
                        for k in self.decks
                        if k.rigid and not k.sunk
                        for p in getattr(k, parts)
                    ]
                    if len(points) != len(set(points)):
                        raise Blocked("Overlapping structures")
            if shifted and (self.structureAt(body) or self.structureAt(tip)):
                raise Blocked("Displaced structure hits the player")
            self.shiftDecks(moving, delta, targets, occupied)
        if self.loose and not self.loose.lost and self.loose.pinned is None and not shiftedFork:
            base = occupied.get(add(self.loose.pos, DOWN))
            # A sliding link carries the loose fork. A rolling one
            # turns out from under it, leaving gravity to settle it.
            if base in moving and not rolls(base):
                self.loose = replace(self.loose, pos=add(self.loose.pos, delta, moving[base]))
        if shiftedFork:
            self.loose = replace(self.loose, pos=add(self.loose.pos, delta))
        for i, steps in moving.items():
            b = self.links[i]
            if self.loose and self.loose.pinned == i and not shiftedFork:
                self.loose = replace(self.loose, pos=add(self.loose.pos, delta, steps))
            if any(shifted.get(tops.get(p)) == steps and self.raisedHull(tops[p]) for p in b.cells()):
                carried.add(i)
            roll = steps % 2 == 1 and (rolls(i) or (
                i in locked and not shifted and i != self.held and i not in carried
                and self.links[i].transverse(delta)
            ))
            self.links[i] = b.moved(tuple(v * steps for v in delta), roll)
        if (scrapedFork or moving or released or shiftedFork or self.loadDisplaced or self.decks
                or self.old.head is not None
                or (not translating and not sweeping and any(b.pos[2] for b in self.links))):
            self.settle(set(moving), body, tip, sweeping=sweeping, slidingContacts=slidingContacts)
            self.settleFork(body)
        self.loadDisplaced = False

    def settleFork(self, body=None):
        if not self.loose or self.loose.lost:
            return
        fork = self.loose
        if fork.pinned is not None:
            b = self.links[fork.pinned]
            self.loose = replace(fork, pos=(*fork.pos[:2], b.pos[2]), lost=b.lost)
            return
        cells = self.locations()
        p = fork.pos
        if self.level.solid(p) or self.structureAt(p) or p in cells:
            raise Blocked(f"No room for the fork at {p}")
        # During a push self.pos still refers to the departure square.
        # Counter-rotating parallel rollers can leave the fork directly
        # above the arriving rider even as both rollers move away.
        head = add(self.pos if body is None else body, UP)
        while p != head and not self.supported(p, cells):
            if p[2] == 0:
                self.loose = replace(fork, pos=p, lost=True)
                return
            p = add(p, DOWN)
        self.loose = replace(fork, pos=p)

    def settle(self, moving, body, tip, sweeping=False, slidingContacts=()):
        # During the first leg only, defer the fall until the fork clears.
        transient = add(tip, UP) if sweeping else None
        taken = set()
        for i in sorted(range(len(self.links)), key=lambda j: self.links[j].pos[2]):
            b = self.links[i]
            if b.lost:
                continue
            while i not in (self.held, self.head):
                overPlayer = add(body, UP) in b.cells()
                overFork = not self.loose and tip is not None and any(
                    add(p, DOWN) == tip for p in b.cells()
                )
                if overPlayer and overFork and self.head is None:
                    self.head = i
                    break
                if overFork or any(
                    p == transient or self.supported(p, taken) for p in b.cells()
                ):
                    break
                if overPlayer and self.head is None:
                    self.head = i
                    break
                moving.add(i)
                if b.pos[2] == 0:
                    self.status = "lost"
                    b = replace(b, lost=True)
                    break
                b = b.moved(DOWN)
            if not b.lost:
                heat = list(b.heat)
                for j, p in enumerate(b.cells()):
                    if (
                        p == body
                        or (p == tip and i != self.held)
                        or p in taken
                        or self.structureAt(p)
                        or self.level.solid(p)
                        or (self.forkAt(p) and self.loose.pinned != i)
                    ):
                        raise Blocked(f"Sausage collision at {p}")
                    taken.add(p)
                    if (
                        (i in moving or (i, j) in slidingContacts)
                        and self.hot(p)
                        and (i, j) not in self.continuousHeat
                    ):
                        k = b.down * 2 + j
                        heat[k] = min(2, heat[k] + 1)
                        if heat[k] == 2 and self.status != "lost":
                            self.status = "burned"
                b = replace(b, heat=tuple(heat))
            self.links[i] = b

    def deckLadder(self, d, ladder):
        for deck in self.decks:
            if deck.sunk:
                continue
            for high, face in deck.ladders():
                outward = D[face]
                if self.pos == high and d == outward:
                    return deck.ladderBase(high, face)
                if (d == reverse(outward) and self.pos[:2] == add(high, outward)[:2]
                        and self.pos == deck.ladderBase(high, face)
                        and (not deck.rigid or self.loose or d != reverse(D[self.facing]))):
                    return high
        return ladder

    def shiftDecks(self, moving, delta, targets, occupied):
        if delta[2]:
            return
        for i, deck in enumerate(self.decks):
            if deck.sunk or deck.rigid:
                continue
            bases = {
                occupied[add(p, DOWN)] for p in deck.cells if add(p, DOWN) in occupied
            }
            push = any(add(p, UP) in deck.cells for p in targets)
            pull = (
                deck.rung
                and delta == D[deck.direction]
                and self.old.pos == add(add(deck.rung, delta), DOWN)
                and self.old.facing in D
                and D[self.old.facing] == reverse(delta)
            )
            if not (push or pull or (len(bases) == 1 and bases.issubset(moving))):
                continue
            candidate = deck.moved(delta)
            if any(
                self.level.solid(p)
                or p in self.level.surfaces
                or any(
                    j != i and not other.sunk and p in other.cells
                    for j, other in enumerate(self.decks)
                )
                for p in candidate.cells
            ):
                raise Blocked("The platform is blocked")
            self.decks[i] = candidate

    def ladderTable(self, index):
        deck = self.level.home.platforms[index]
        # The gap under a table admits the fork between the legs.
        return deck.rigid and any(
            high[2] >= 2 and add(high, DOWN) in deck.blocks
            for high, _ in deck.ladders()
        )

    def raisedHull(self, index):
        home = self.level.home.platforms[index]
        return (any(p[2] < 0 for p in home.blocks)
                and self.decks[index].cells[0][2] > home.cells[0][2] + 1)

    def grounded(self, deck):
        return any(p in self.level.surfaces or add(p, DOWN) in self.level.walls
                   for p in deck.blocks)

    def unsupportedPlatforms(self):
        """Trace contacts upward from fixed land. A raft and its cargo
        cannot keep each other afloat without an independent support.
        """
        # Each group needs just one grounded contact. A deck's walking
        # surface supports a load at the same z. Solid parts support at z+1.
        footing = set(self.level.surfaces)
        footing.update(add(p, UP) for p in self.level.walls)
        pending = {i for i, k in enumerate(self.decks) if not k.sunk}
        loads = {i: b.cells() for i, b in enumerate(self.links) if not b.lost}
        if self.loose and not self.loose.lost and self.loose.pinned is None:
            loads[-1] = (self.loose.pos,)
        while pending:
            count = len(pending) + len(loads)
            for i, cells in tuple(loads.items()):
                held = i in (self.held, self.head)
                supported = self.pos in footing if held else any(
                    p in footing or (self.tip and self.pos in footing and add(self.tip, UP) == p)
                    for p in cells
                )
                if supported:
                    footing.update(add(p, UP) for p in cells)
                    del loads[i]
            for i in tuple(pending):
                k = self.decks[i]
                portable = self.ladderTable(i) or i in self.level.dropCubes
                span = self.level.dropTiers[i] > 0
                startsOnHead = add(self.level.home.pos, UP) in self.level.home.platforms[i].blocks
                on_fork = (self.tip is not None and (portable or (span and startsOnHead))
                           and add(self.tip, UP) in k.blocks)
                on_head = (portable or span or self.raisedHull(i)) and add(self.pos, UP) in k.blocks
                if ((self.pos in footing and (on_fork or on_head))
                        or any(p in footing for p in k.blocks + k.cells)):
                    footing.update(k.cells)
                    footing.update(add(p, UP) for p in k.blocks)
                    pending.remove(i)
            if count == len(pending) + len(loads):
                break
        return pending

    def resolvePlatforms(self):
        """Check the final position after all pushes and support transfers."""
        falling = self.unsupportedPlatforms()
        if not falling:
            return
        # A raised overhang can settle on the bank when its roller leaves.
        for i in sorted(falling):
            home = self.level.home.platforms[i]
            if home.cells[0][2] < 0:
                continue
            floor = home.cells[0][2] - self.level.dropTiers[i]
            while i in falling and self.decks[i].cells[0][2] > floor:
                lower = self.decks[i].moved(DOWN)
                for k, link in enumerate(self.links):
                    if not link.lost and any(
                        p in self.decks[i].cells and add(p, UP) in self.decks[i].blocks
                        for p in link.cells()
                    ):
                        self.links[k] = link.moved(DOWN)
                if any(self.level.solid(p) or p in self.locations()
                       or p in (self.pos, self.tip) or self.forkAt(p)
                       or any(j != i and not other.sunk and p in other.blocks
                              for j, other in enumerate(self.decks))
                       for p in lower.blocks):
                    raise Blocked("No room to lower the structure")
                # A rider descends with a span that settles on a lower support.
                if self.pos in self.decks[i].cells:
                    self.pos = add(self.pos, DOWN)
                self.decks[i] = lower
                falling = self.unsupportedPlatforms()
        # Loose cubes can land on a lower surface when their support slides
        # out. Resolve the lowest first so that a stack settles bottom up.
        for i in sorted(falling & self.level.dropCubes, key=lambda j: self.decks[j].blocks[0][2]):
            cube = self.decks[i]
            while i in falling and cube.blocks[0][2] > 0:
                lower = cube.moved(DOWN)
                base = lower.blocks[0]
                if (self.level.solid(base) or self.structureAt(base)
                        or base in self.locations() or self.forkAt(base)
                        or base in (self.pos, self.tip)):
                    raise Blocked("No room for the falling cube")
                self.decks[i] = cube = lower
                falling = self.unsupportedPlatforms()
        for i in falling:
            self.decks[i] = replace(self.decks[i], sunk=True)
        # Remove an entire unsupported component before settling its loads.
        # A grill that goes under disappears along with its parent.
        self.continuousHeat.clear()
        previousFork = self.loose
        self.settle(set(), self.pos, self.tip)
        self.settleFork()
        if self.loose != previousFork:
            # A loose fork may itself have been holding a stack up.
            self.settle(set(), self.pos, self.tip)
        if not self.supported(self.pos, self.locations()):
            self.status = "lost"

    def sinkDecks(self):
        """Load-sensitive and buoyant pieces used in the earlier lab stages."""
        occupied = self.locations()
        for i, deck in enumerate(self.decks):
            if deck.sunk or deck.rigid or deck.kind == "floating":
                continue
            loaded = self.pos in deck.cells or any(p in occupied for p in deck.cells)
            braced = any(
                add(p, DOWN) in occupied or self.level.support(p, set())
                for p in deck.cells
            )
            if not braced and (loaded or deck.kind == "suspended"):
                self.decks[i] = replace(deck, sunk=True)
                if self.pos in deck.cells:
                    self.status = "lost"
                self.settle(set(), self.pos, self.tip)
