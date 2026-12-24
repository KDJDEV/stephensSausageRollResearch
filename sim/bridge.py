"""Stateless browser bridge shared by the local server and offline Python bundle."""

import json
from sim.engine import Level, State
from sim.physics import Motion


def viewState(level, state):
    """Distinguish loss of a sausage from loss of the player's footing."""
    result = state.toDict()
    if state.status == "lost":
        motion = Motion(level, state)
        result["playerLost"] = not motion.supported(state.pos, motion.locations())
    return result


def dispatch(payload):
    data = json.loads(payload)
    level = Level(data["level"])
    if "state" in data:
        state = State.read(data["state"])
        level.validate(state)
        if data.get("explain"):
            messages = []
            trace = []
            after = level.step(
                state, data["action"], feedback=messages, trace=trace
            )
            message = messages[0] if messages else None
            if after == state and not message and not trace:
                message = "No change after contact with the grill"
            result = {"state": viewState(level, after), "reason": message}
            if trace:
                result["recoil"] = [viewState(level, step) for step in trace]
            return json.dumps(result, sort_keys=True)
        state = level.step(state, data["action"])
    else:
        state = level.home
    return json.dumps(viewState(level, state), sort_keys=True, separators=(",", ":"))
