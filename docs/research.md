# Research API

## State and transitions

`sim.engine.Level.load(path)` parses and precomputes the board. `Level(data)` also accepts a level dictionary. Treat board data as read-only. Dynamic state consists of nested frozen dataclasses with tuple coordinates. Use `level.step(state, direction)` for a deterministic successor without a history allocation. `State.fork` is the equipped tine cell or None. A separate looseFork stores location, heading, attachment and loss. The head index identifies an overhead load. The derived riding index identifies the supporting link. Platforms retain their footprints and rung locations. The state supports equality, hashing, clone(), toDict(), serialize() and State.read(data). Call level.validate(state) when restoring an external snapshot. Checkpoints are meaningful only for the same board. For cross-process keys include the board identifier and canonical serialized state. A Python process hash is not a stable persistent ID.

`Game(level)` adds reset(), step(), undo(), history and actions. replay(actions) resets first and returns one state per attempted input. No-ops do not enter history. Replay JSON uses a level object or bundled filename and an actions string. Checkpoint entries give accepted movement count, approximate movie time, body XY, heading and each link XY anchor in creation order. Complete traces use XY pairs at z=0. Partial runs include heights as XYZ triples. World 2 replay timestamps use the complete TAS time. Subtract 308.7 seconds to find the corresponding time in the shorter recording. The command line runner emits newline-separated states including the initial pose.

The browser calls sim/bridge.py. The server and the standalone build both parse the submitted level, validate the previous state, run one transition and return the next serialized state. The renderer interpolates between committed states. Animation does not participate in collision or cooking.

## Gymnasium

GrillEnv takes an ordered list of Level instances or file paths. The default selects the 16 numbered files under levels. Import campaignPaths from sim.catalogue and pass GrillEnv(levels=campaignPaths()) for all 86 opening boards or campaignPaths(world=3) for one world. Labs and the Cold Jag excerpt are excluded. Reset with options={"level": 0} for the first board. Level indices are zero-based, distinct from the movie's one-based title order. The default reset after success advances one level, stays at the last level after completing it and repeats the current level after failure or timeout. Set sequential=False to disable automatic advancement. Passing a seed re-seeds Gymnasium and the action space. Use an explicit level option as well when reproducing a run from the beginning of a curriculum.

Actions 0, 1, 2 and 3 correspond to north, east, south and west. A failed movement still consumes a timestep. By default, a win pays +1, a burn or loss pays −1, other actions pay 0. Supply a pure rewardFn(before, directionString, after) for other protocols. Default maxSteps is 1000. Terminal outcomes take precedence over timeouts. Call reset after either. info includes the level index. At episode end the episode dictionary gives l for attempts, r for return, moves for state changes and outcome. Render mode None is headless. The optional ansi mode returns the name and serialized state as text.

### Entity encoding

The default observation is a dictionary with entities and status. The int16 matrix has one row per entity, zero padded to the largest configured board. The flat alternative concatenates the row-major matrix and the status scalar. Status codes 0–3 mean playing, won, burned and lost.

| Column | Meaning |
| --- | --- |
| 0 | 0 padding, 1 ordinary surface, 2 grill, 3 wall, 4 ladder base, 5 dock pose, 6 player, 7 sausage, 8 detached fork, 9 head load, 10 deck cell, 11 fence, 12 extended ladder rise, 13 rigid solid block |
| 1–3 | Integer x, y and z |
| 4 | Direction 0–3 in action order for ladders, fences and poses. A type 12 row uses the ladder base coordinates and stores the rise in column 4. Unit ladders omit this supplemental row. Sausages use 0 for X or 1 for Y. |
| 5 | Downward material face |
| 6–9 | Heat on the two halves of face 0 followed by face 1 |
| 10–11 | Lost flag and attached-to-fork flag |

After the sausage rows two fixed slots represent the detached fork and head load. Empty slots are zero. For the fork, column 4 is direction, column 5 is the pinned sausage index plus one or zero when unpinned, and column 10 is loss. For the head load, column 5 is its sausage index plus one. Deck rows follow. Column 4 is kind (0 floating, 1 fragile, 2 suspended), column 5 is group index plus one, column 10 is sunk, and column 11 is outward direction plus one for a ladder or zero otherwise. On type 10 rows, column 6 marks a rigid group and column 7 marks a moving grill. Type 13 rows use the same group index in column 5 and sunk flag in column 10. Ignore submerged cells and blocks when computing contacts. World 6 and 7 boards require support even for kind 0. Riding follows from positions and supports. Rebuild observation shapes when upgrading to 0.8.

Level name, input history, remaining time, reference frames, hints, action masks and successor states are absent. Goal flags are also omitted. Use a fixed rule configuration across an experiment. Otherwise the task may be partially observable. The observation is structured and encodes object identity by stable row order within a level. It already supplies perceptual information a human would have to infer. Keep this distinction in mind for claims about learning from scratch.

getState() returns a JSON-compatible episode snapshot including the board index, physical state, counters and random generator states. setState(snapshot) restores the same ordered environment and returns an observation. It does not capture state inside user-supplied callbacks. Cloning the kernel state alone does not copy an episode clock.

For large searches use the immutable Level API. It skips HTTP, rendering, observation padding, history and Gym adapters. Use separate environment instances for workers. The core has no global RNG or graphics dependency.
