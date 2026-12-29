# Grill Lab v0.22

A deterministic Python simulator with editable opening layouts for the 86 named puzzles in the supplied TAS. The level selector groups the recording order into seven worlds. The untitled ending and overworld are excluded. All openings load and accept movement. Exact geometry and completion remain unverified on many boards, especially those with tall or moving structures.

| Scope | Evidence |
| --- | --- |
| 86 opening JSON files | 46 main campaign levels across Worlds 1–4 and 40 draft layouts in Worlds 5–7. Each has a board-specific review note. |
| 344 reference samples | Four images per named title. See [the timestamp index](docs/grillLab-timestamps.csv) for time, JSON path and uncertainty. |
| 8 full replay reconstructions | Southjaunt, Infant’s Break, The Anchorage, Emerson Jetty, Cove, Rough Field, Fallow Earth and Cold Finger. Compare 145 selected poses. Inputs are inferred from video. |
| 6 excerpts | Sad Farm, The Great Tower, Cold Jag, Land’s End, Sea Dragon and Wobblecliff. Cold Jag and Sea Dragon start from intermediate positions. The six excerpts cover 45 poses. |
| 70 motion clips | Full runs from title to exit in Worlds 2–7. See [audit16.csv](docs/audit16.csv) for frame ranges, initial poses, changes and remaining uncertainties. |
| 6 synthetic boards | Isolated riding, fork drops, skewering, stacks, head loads and platforms. |

Choose a board from the name menu or open **Footage**, select a title and click **Play from start**. Each title has a note about what to verify. A simulator win establishes feasibility under the model only. Inferred terrain, obstacles, starting poses, contact rules and exits can change the puzzle. Some drafts may be impossible. See [the reconstruction ledger](docs/levels.md).

## Play now

Open the separately supplied **grillLab-v0.22.html** in a desktop browser with WebGL and WebAssembly enabled. Save it to disk first. The file contains Python, Three.js, the rules, level data and reference frames. No internet connection is required. The initial load may take a few seconds.

To run the source project instead, unzip it, enter the grillLab directory and use Python 3.10 or newer. On Windows, double-click **play.bat** if Python is on PATH. Otherwise run the following command.

```sh
python serve.py --open
```

The server binds to the local loopback interface on port 8765. Use [the local page](http://127.0.0.1:8765/) if the browser doesn't open. Use `--port 8766` to change the port. No pip packages are required to play. Stop with Ctrl+C. The source version uses Python on your machine. The standalone version runs the same Python code through Pyodide. Changes to source files require rebuilding the standalone version.

## Version 0.21

An obstacle at head height holds the sausage still while Stephen turns or walks underneath. Try **Head carry** in the labs. Press Right once to move under the other half and again to step clear. The sausage drops vertically. The fork still checks its own path. Cold Gate retains the 0.20 shelf opening.

## Version 0.19

**Cold Gate** starts with seven sausages. Both tall ladders run from z = 1 to z = 7. The adjacent high shelf is level with the top landing.

**Cold Finger** has a complete 136-input replay reconstructed from the World 3 recording. Select **Footage → 28 · Cold Finger → Watch replay** to run it through the live simulator. **Stop replay** hands control back to you. A numbered checkpoint loads the history through that move and shows its reference image. This replaces the current run. The checkpoints and demonstration inputs stay outside the training observations.

| Move | HD frame | What to look for |
| --- | --- | --- |
| 7 | 1293 | The overhang separates the top sausage from the lower pair. |
| 12–13 | 1327–1334 | Stephen turns under his load while the fork pushes the pair east. |
| 15–16 | 1346–1353 | The load pushes the middle sausage away and bridges onto the base. It stays aligned when Stephen turns south. |
| 19–20 | 1370–1380 | Stephen backs away. The fork displaces the lower support and clears the falling sausage. |
| 45, 73, 101 | 1507, 1643, 1781 | Successive trips feed the three sausages into the grill lane. |
| 126 | 1901 | All twelve patches are cooked. |
| 136 | 1954 | Stephen has returned to the dock facing north. |

The 28 checkpoints use frame numbers from the 30 fps World 3 upload. The replay file uses full TAS seconds. The camera moves continuously and some frames show a turn or fall in progress. The inferred action list, identities during occlusion and individual face indices are reconstructions. The recording shows no input log or internal state. The tests compare discrete states with annotations and check the final win. They do not establish every possible head interaction.

## Version 0.18

Cold Finger’s western pillar bends east at z = 2. The two lower sausages can roll under its tip. The top sausage hits the overhang and drops onto Stephen’s head. To check this from the opening, press **Down, Right, Left × 5**, then **Down** to pivot the catch. These inputs are inferred from the World 3 recording. Only this interaction was checked.

## Version 0.17

When one end of a sausage rests on the fork and the other on a rolling sausage, a forward push moves them together one square. The upper sausage keeps its downward face. The other end of an ordinary crosswise stack can still travel two squares when the fork is clear of the upper link.

To reproduce the reported position, open **Edit → Import**, select [fork-carry.json](docs/fork-carry.json), then choose **Playtest** and press **Left**. Press **Z** to undo. The fixture uses a reconstructed mid-puzzle position and the existing Cold Escarpment map. Its heat and starting face assignments are illustrative. The 0.16 layout viewers remain current. The openings are unchanged.

## Version 0.16

The 24 World 2 and World 3 openings now live in levels. The default Gymnasium curriculum includes all 40 levels in Worlds 1–3. The larger default observation arrays can affect older saved experiments. Pass campaignPaths(world=1) for the earlier curriculum. Extract the release into its own folder to avoid duplicate entries from old drafts.

The compact package includes both worlds. Extract it and open **play.html**. The five [World 3 corrections](docs/world3.md) cover Cold Escarpment, Cold Frustration, Cold Head, Cold Terrace and Cold Gate. The low ends of Cold Terrace’s two outer ladders hang one tile above ground. The simulator checks for support when ascending or descending. Promotion records the selected campaign scope. Completion evidence is tracked separately.

## World 3 and three World 2 updates in 0.15

All 14 World 3 levels have revised opening layouts. The Paddock’s two horizontal sausages moved one tile south toward Stephen, to rows −2 and −1. Emerson Jetty now shows the red flowers on the raised block at (−1,−4,1). The fence bases on Sad Farm show the full blocked cells, making the single open column visible. Start a fresh run on these boards. The shared physics engine is unchanged.

Open [world3.html](docs/world3.html) to compare 60 views of the new layouts with 0.15 and the supplied recordings. The [layout notes](docs/world3.md) list starts, frame ranges and uncertain geometry. In the full application choose **Footage** and use **World 3 recording** to jump to a particular frame. The new compact package opens on Emerson Jetty and includes all of World 3. It includes the stills, editor, and the earlier Cold Jag excerpt. No new solutions were sought.

## World 2 in 0.14

All ten boards were reviewed against the 1080p World 2 recording. Nine physical setups changed. Cove kept its grid and starting poses and gained the corrected grate orientation. Older saves may diverge. Start a new run after updating.

Open [world2.html](docs/world2.html) in a browser to compare 39 views with the previous and revised grids, inspect coordinates and save individual JSON files. The [World 2 notes](docs/world2.md) list the corrections, assumptions and verification for each puzzle. The full application includes 960 × 540 clips. Choose **Footage → World 2 recording** on a World 2 puzzle to inspect individual moments. The Paddock correction is included in 0.15. The original 0.14 package predates this change.

For a quick test, open **Footage → Emerson Jetty → 77 · 326.867s**. Press **Right**. The fork pushes the sausage one cell east and rebounds off the post. Stephen still faces south. Press **Z** to undo the push.

## Layout review in 0.13

All 70 named boards in Worlds 2–7 were reviewed. This version changes 65 layouts or starting setups, with 11 player entries and 30 sausage lists revised. See [the review method and remaining issues](docs/fullRuns.md). Several elevations and moving supports are provisional. World 1 and the untitled ending are outside this pass.

Open **Footage**, choose a title and use **Later view** to check a part of the board obscured at entry. **Opening** and **Return** jump back to an early view and ahead to the last two seconds. Each jump leaves the simulation alone. Numbered checkpoints load a replay position. In Wobblecliff compare steps 9, 10 and 22 to see the gray arm slide across the supporting deck. The replay ends before the unresolved support transfer.

Start a fresh run after updating. Older saves can have different geometry and action outcomes. Version 0.16 expands the default curriculum through World 3.

## Ledge animation in 0.12

Pushes, rolls and turns finish before the fall begins. Undo lifts an object back to ledge height before moving it across. Try **Right** in the **Fork drop** lab to watch the rider clear a two-block drop. Use **Z** to undo. This changes visual timing only. The physics, observations and puzzle files are unchanged.

## Water animation in 0.11

From Southjaunt, press **Down, Down, Left**. The left sausage falls in. Stephen and his fork stay on the bank. Press **Z** to undo. The loss message identifies what fell. The loss still ends the episode. This release changes the browser display and leaves puzzle physics, level files and Gym observations unchanged.

## Platform gravity in 0.10

In Worlds 6 and 7, removing the final support sinks the whole platform and its attached parts. Try **60 · Sea Dragon** from the opening with **Up, Up, Left, Left**, then press **Z**. The platform sinks and comes back on undo. Losing an empty structure leaves the puzzle running.

Eight provisional layouts have revised contacts. See the [support rules and coordinate changes](docs/gravity.md). Start a fresh run when comparing versions.

## Ledges and fork recovery in 0.9

Stephen needs footing at the destination height to walk forward, backward or sideways while skewering. The fork can hang over a gap. To descend without a ladder, ride a sausage. A backward drop of two or more levels leaves the fork behind. A clear forward drop keeps it.

Walk or turn into position immediately behind a loose fork, facing along its tines, to equip it automatically. A skewered sausage comes with it. Approach from the prongs or back into the handle facing away to push the fork. An aligned fork in a starting layout is equipped at reset. A blocked input leaves the game move counter and undo history unchanged. In Gym it still counts toward the episode time limit.

Older replays with direct drops or an extra pickup input may diverge. The 0.9 release retained the 0.8 boards.

## Earlier motion review and playback examples

The 0.8 review changed 66 boards. The four layouts retained at that time were Sad Farm, Cove, Fallow Earth and Land’s End. These have older replay evidence. The motion and evidence ledger in [review.md](docs/review.md) explains what remains unverified. Most drafts have no successful replay. Reset old experiments before switching versions because the starting coordinates, collision geometry and observation shapes have changed.

* **20 · The Great Tower**. From the opening press Up, then Left. The bottom rollers each move one square per turn. The upper six travel together and land one level lower on the second turn. Open Footage and compare steps 0, 1 and 2. Continue at step 12, then press Right to bring the second roller alongside the first.
* **60 · Sea Dragon**. Open Footage, select the checkpoint at 1921.96 s and press Up. The two rollers go west one tile. The post and four hot tiles move west two tiles. This checkpoint loads a reconstructed intermediate position. Use Play from start to return to the full puzzle.

* **18 · Sad Farm**. Open Footage and choose move 10. Press Down, Left. A rail catches the trailing end, leaving the sausage behind on the last step. Undo once to recover the pin.
* **25 · Fallow Earth**. Compare the gap under the southern half at move 0, the overhang to the north at move 4, the pin at move 8 and the fully cooked sausage at move 45. Move 50 finishes the trace.
* **51 · Land’s End**. Press Right five times from the opening. Stephen rides west on the same half across alternating gaps. The white arrow on the east tower marks a separate exit.
* **86 · God Pillar**. Inspect the approximate table footprints and gaps in Edit. Each table has four solid legs and an elevated top. From the opening press Right, Left five times, Down and Up to move the first table north. The simulation cannot reproduce the full table stack.

## Check the grill pickup and ladders

Open **Footage → 19 · Cove → 63 · 392.99s**. Press **Left**. The nearer sausage is pinned against its neighbor and the post. The fork catches it as the player lunges onto the grill. They recoil together. The player returns to the same square with the sausage on the grill and facing west. The counter advances to 64. Press **Z** to undo both parts together. Move 26 gives a second example. The reconstructed replay ends on move 84.

To go up with the fork, face across the ladder and press toward it. For a northbound ladder, face east or west and press Up. Facing backward or straight into the ladder blocks ascent. This applies when carrying a sausage too. Forkless climbing retains the previous forward ascent rule. Descent is unchanged.

## Test the other movement rules

* **Lab · Barrel crossing** starts on the second half of a north–south sausage. Press Left once. Both the rider and sausage move east, and two underside patches cook. Left again finishes this test. Restart and try Up three times to turn, walk along the sausage and step onto the raised bank.
* **Lab · Fork drop** starts two levels above the landing. Press Right. The rider rolls west, looks back toward the ledge and loses the fork. Press Z to restore the complete position.
* **Excerpt · Cold Jag · crossing** starts during the recording. In Footage select Cold Jag and jump to move 7. Press Left twice. A jammed roll lets you step onto the other sausage, then the ladder landing. Down descends the ladder. Compare the frame at move 10. This is a partial reconstruction with estimated heights and inputs.
* **Lab · Stack rollers**, **Lab · Head carry** and **Lab · Floating dock** are interaction tests. They have no verified winning paths. Try Right on each, or turn first to inspect the overhead pivot.

## Test sideways movement

Select **Draft 41 · Wretch’s Retreat**. From restart press **Down, Up, Left, Left, Left**. On move five, the panel should read **Skewered · Facing west**. Use **Down** or the **South** button to move one square south while still facing west. Use **Up** or **North** to return. The panel always shows both perpendicular directions. Obstacles can block either direction. The message at the bottom gives the cause and relevant board coordinates. Use **C** to see coordinates on the board. Save your replay from State if a particular position behaves unexpectedly.

Select **Lab · Lift workshop**. Press **Left** to skewer the sausage against the post. Press **Down**, then **Up**. The player and sausage move south one square together and return, still facing west. All three inputs count as moves.

## First comparison

Choose **Southjaunt**, open **Footage** and click **5 · 31.06s**. The board should show the first sausage over the grate and two cooked patches on its underside. Its exposed face is still red. Use **Z** to go back one step and press **Down** to repeat the sweep. For the recoil experiment select **The Anchorage** in Footage and compare moves 50 and 51. The player returns to the same pose while the left sausage advances. Each checkpoint replaces your run. You can resume play or undo any prefix.

| Control | Behavior |
| --- | --- |
| Arrows or WASD | Board-relative movement. Forward and backward translate. A perpendicular direction turns the fork through the corner. While skewered, perpendicular inputs move the player, fork and sausage sideways with facing locked until release. |
| Z or Y / R | Undo a changed state or restart. Standard gamepad Y also requests undo. Undo also works after a loss. |
| Left drag / Shift-drag or right drag / wheel | Orbit, pan or zoom |
| Home / G / C | Reset camera, grid, coordinates |
| State | Inspect the level, immutable state snapshot and accepted inputs. Save or load replay JSON. |
| Footage | Select title and timestamp. The buttons with move numbers load reconstructed prefixes. |

Cook both halves of each sausage once on each side. The heat display shows the top pair over the bottom pair in JSON order. Orange means cooked. Black means burned. Return to the white dock if shown. A white arrow also requires the initial facing. The counter excludes input attempts that left the board unchanged.

## Edit a level

Choose **Edit** to change the initial layout. Set **Height** before clicking. The brush projects onto the chosen Z plane, including above or below visible objects. Hover to read the target coordinates. Dragging moves the camera. Ground and Grill replace the terrain column, Water removes that column, and Remove deletes objects at the selected elevation. To change an object's pose, remove it and stamp it again. Select Player to relocate the starting pose. Sausages extend east for E/W and south for N/S. Ladder uses the lower tile, facing and chosen rise. Fence blocks one edge at the selected height. Rail occupies the entire chosen cell and aligns with the selected axis. Dock places an independent exit with a required heading. Use Remove at the dock anchor to revert to the starting pose.

Fork places a detached fork and makes the player forkless. Head places a sausage above the player along the selected axis. Float, Fragile and Braced add independent one-cell decks. Edit JSON for multi-cell platforms or moving ladders. Removing a platform cell deletes its whole group. Uncheck **Return to dock** for cooking-only experiments.

Use **Undo edit** for corrections, then **Playtest** for validation. A puzzle needs a supported player, a clear fork and at least one supported sausage. Validation does not check solvability. **Export JSON** saves a copy locally. Export before switching levels, loading checkpoints or closing the page. Edited levels persist in memory across playtest and restart. Import valid level JSON from Edit. To add a board to the source menu, save its file under levels or drafts and reload. Keep experimental maps under drafts. The footage panel’s **New draft from title** sets up a blank canvas with the chosen title and order.

## Research setup

From the unpacked project directory, optionally activate a virtual environment, then run the following.

```sh
python -m pip install -r requirements.txt
python -m pytest -q
python -m sim.replay replays/southjaunt.json
python tools/reachability.py
python tools/checkWorld2.py
python tools/benchmark.py
python tools/stress.py
```

Run `python tools/importTas.py` to regenerate `results/tas_results` from the numbered
demos in `TASInputs`. The importer checks chapter names against `videoOrder.txt`,
uses gaps in `timings.txt` to trim travel, and applies eight verified demo
assignments where the demo numbers differ from chapter order.

Run `python tools/checkTas.py` to check the campaign against `results/tas_results`.
Use `--level 4` to inspect one board or `--json results/tas-check.json` to save
the results and failure states. Move numbers start at 1 in the converted replay.
The checker stops at the first rejected move or terminal state. An unfinished
replay used every input without winning. A board can diverge from the recording
before the first observable failure.

These scripts do not train a policy. The search checker operates independently of the environment. To prevent any file access by an experimental agent, give it only observations and rewards over your own process boundary. A Python object in the same process is not a sandbox. Keep replays, images, docs and test fixtures out of any training corpus.

```python
from sim.env import GrillEnv
env = GrillEnv(observation="entities", maxSteps=500, render_mode="ansi")
obs, info = env.reset(seed=7)
checkpoint = env.getState()
obs, reward, terminated, truncated, info = env.step(env.action_space.sample())
print(env.render())
env.setState(checkpoint)
env.close()
```

The default curriculum includes 46 boards from Worlds 1–4. To opt into all provisional layouts, pass `levels=campaignPaths()`. For one world, use `campaignPaths(world=4)`. For the seven complete replay comparisons use the selection below. Replay directions are never observations.

## Kaggle RL progression

Open [notebooks/kaggle_rl_progression.ipynb](notebooks/kaggle_rl_progression.ipynb) in Kaggle to run parallel MCTS sweeps across all 40 levels in Worlds 1–3. It tries guided and UCT variants, validates found routes, saves resumable per-level results, and reports total wins and the consecutive campaign prefix. Enable Kaggle Internet for the default GitHub clone, or attach this repository as a Kaggle Dataset and point the setup cell to it.

For example, run `python -m sim.mcts --worlds 1 2 --mode guided --workers 4` for parallel MCTS from a terminal. Each worker explores an independent tree with a different seed; the first verified win asks the other workers to stop. Per-worker budgets apply, and separate log files are kept for each worker count.

Use `--mode bfs` for breadth-first search. It prints progress every 10 seconds with the current depth, state count and frontier size. Elapsed seconds are recorded in both the JSONL result and any saved replay JSON file. By default, output is under `results/mcts_results`; `--out` selects another folder (for example, `--out results/bfs` puts the log at `results/bfs/bfs-seed0.jsonl`). A found route is included in the JSONL result and saved as a per-level replay JSON file. Resume skips a level only when that route file exists, so missing routes are regenerated even if the JSONL log already has a row for the level; regenerated results replace the old log row rather than duplicate it.

```python
from sim.engine import Level, Game, levelsDir
from sim.env import GrillEnv

from sim.catalogue import campaignPaths

route = campaignPaths()
paths = [route[i-1] for i in (2, 3, 16, 17, 19, 24, 25)]
env = GrillEnv(levels=paths, sequential=True)
obs, info = env.reset(seed=123)
level = Level.load(paths[0])
state = level.home
nextState = level.step(state, "N")
assert state == state.clone()
game = Game(level)
game.step("N")
game.undo()
```

See [the research API](docs/research.md), [mechanics and evidence](docs/mechanics.md), [geometry and confidence](docs/levels.md) and [test record and limitations](docs/verification.md).

## Optional browser checks and standalone build

For UI integration tests, install Playwright with `python -m pip install playwright`, then run `python -m playwright install chromium`. With the local server running, execute `python tools/checkBrowser.py`. To test a standalone build, pass its path as the argument. The test disables network access for file URLs. The CHROMIUM environment variable can override the browser executable.

Rebuilding the offline version requires Node/npm only for fetching the Python runtime. The source server is independent of Node.

```sh
npm install --no-save pyodide@0.27.7
python tools/buildOffline.py node_modules/pyodide grillLab-v0.22.html
python tools/checkBrowser.py grillLab-v0.22.html
python tools/buildOffline.py node_modules/pyodide play.html --worlds23 --stills-only
```

The viewer uses original procedural meshes and bundled Three.js 0.160.1 with RoundedBoxGeometry. See web/THREE-LICENSE.txt. The HTML bundles Pyodide 0.27.7 and Python. See tools/MPL-2.0.txt and tools/PYTHON-LICENSE.txt. The stills and motion clips are excerpts from the supplied recording for visual comparison. The original movie and game executable are not distributed in the project.
