# Verification record

This is a regression suite and a set of falsifiable hypotheses about the movie. A matching run does not establish equivalence over other reachable states.

## World 2 checks in 0.14

The [new ledger](audit14.csv) retains full TAS frame numbers. See [World 2](world2.md) for local timing and evidence limits. The tests in tests/test_world2.py check opening positions, tile counts, camera references and specific geometry. Tests in tests/test_replays.py exercise the four complete and two partial World 2 comparisons, with 98 inferred poses. The older World 2 sections of the following historical notes are superseded.

A seeded random walk with one Random(47) stream attempted 10,000 inputs on each board from 17 through 26. All returned states passed the consistency checks. Run `python tools/checkWorld2.py` to repeat the independent search on the five boards with simulator wins outside the four full comparisons. This may take several minutes and substantial memory. No search runs in the environment or browser.

For each of the 7,608 bundled World 2 video frames the [timing check](world2-clip-checks.csv) compares grayscale intensities with the source frame at 640 × 360 and with its two immediate neighbors. The per-clip mean absolute difference ranged from 1.48 to 2.40 on a scale of 0–255. No neighboring frame reduced the mean absolute difference by more than two units. This checks the video encoding and indexing only. Static intervals can have indistinguishable frames.

The desktop browser checks include all ten World 2 opening seeks and the Emerson Jetty rebound, undo and completion. Both the server and full standalone application were exercised. The 35-view comparison page was checked separately for image decoding, version switching and equality of all ten downloads with the JSON inputs.

## Layout and contact checks in 0.13

The [run ledger](audit13.csv) is checked against the reference index, clip durations, board notes and opening anchors. Tests check the fixed ladder endpoints, seven newly visible sausage counts, the Cold Gate return, Drumlin’s offset, moving ladders, God Pillar hole spacing and two platform contacts in Wobblecliff. The simulator-only tree crossing is separate from the movie comparisons. All 45 moving groups start supported. A separate random walk used a single Random(47) stream and 2,000 attempted inputs per board in recording order 17–86. All 140,000 returned states passed validation. No learning was run.

Each of the 66,611 clip frames was compared at reduced resolution with its source timestamp. See [fullRuns.md](fullRuns.md) for the method and its limits. Both browser builds were tested for video playback, opening, later and return jumps, and the Wobblecliff replay. For that excerpt, compare steps 9–10, 22 and 34–35. The group translations in the tests are manual estimates from the video.

## Ledge animation in 0.12

Run `python tools/checkFalls.py` with Playwright and Chromium installed. An optional output directory saves five rendered frames per case. The check reads Three.js positions at 101 points in each move and at the corresponding times during undo. It verifies that horizontal travel and sausage rotation finish before descent. The cases cover a sausage entering water in Southjaunt, the rider and roller landing on lower terrain in Fork drop, the sinking Sea Dragon structure, a rider entering water and a loose fork pushed off land. These checks use the simulator's own starting and ending positions. The animation durations are visual choices.

## Water animation in 0.11

The browser bridge derives `playerLost` on water losses from the engine's support check at the final player position. The animation uses that flag. Live moves and replay actions share this calculation. Fixtures cover a push from a bank, a push from a deck, a rider going into the water with a sausage and the loss of a platform carrying Stephen. The browser test repeats Down, Down, Left on Southjaunt, checks the loss message, then undoes the turn. A visual comparison of both standalone builds confirmed that Stephen stays visible on the bank in 0.11.

## Platform gravity in 0.10

The 18 tests in tests/test_platform_gravity.py covered the 44 opening assemblies in that version, four campaign examples of losing the last support, alternate supports, unloaded and loaded decks, sinking chains in both list orders, heat on landing, submerged collision and ladder removal, fork loads, blocked moves, undo, replay and Gym state restoration. The Sea Dragon checkpoint in tests/test_structures.py checks the transfer to another roller. Chromium tested sinking and undo on the Sea Dragon opening in both builds. A seeded walk with random.Random(47) and tools.stress.stress checked 3,000 attempted inputs per World 6 and 7 opening, in order, with validation after every step. These checks test consistency under the [modeled rules](gravity.md). They do not establish exact game geometry or solve the puzzles.

## Ledge and fork changes in 0.9

The updated rules follow player feedback. The added fixtures check forward and backward cliff attempts, legal fork overhangs, the difference between stepping into water and losing a roller, recovery from the handle in four directions, pushing from the prongs, backing into the handle, pickup on a turn with a pinned sausage, and undo. The browser test loads a small custom board and checks a blocked backward drop, one-step pickup, fork overhang and rejection of a direct water step. The forward-drop behavior with a clear fork remains an inference.

## What was checked

* The Python suite gave 282 passing tests on Python 3.12.16. It exercises body pushes, both fork legs, transactional blocking, axial sliding, transverse rolling, stationary heat, partial and double cooking, recoil, chains with two branches, overhangs, losses, terminal undo, falling stacks, experimental pinning, release, sidesteps with fixed facing in all four headings and both sausage axes, lifting, replay, hashing, serialization, observations, episode accounting, RNG restoration and curriculum progression. The tests include 300 seeded attempted actions on each of 93 files with duplicate-step and invariant checks.
* The Gymnasium checker ran for both observation types. The in-process Python kernel benchmark ran 102,000 Southjaunt transitions in about 1.36 s on the development machine. This is a single small trace with no observation encoding, rendering or learning. Run tools/benchmark.py on the intended hardware.
* An earlier run of tools/reachability.py found a winning state for all 16 World 1 puzzles before the 0.9 changes. It explores unique nonterminal states, preferring states with more heat. It stops at the first win or a state budget. It prints counts without returning directions. The agent never calls this verifier. Additional exploratory checks with tools/auditCampaign.py found wins on some drafts. Revised maps and rail interactions have unverified status where older results no longer apply. Searching all remaining states is outside the validation scope.
* Each of the 86 opening states round-trips, has a nonterminal movement and runs through both Gym observation formats. The tests check menu order, JSON paths, timestamp alignment, frame availability, double-sided fence collisions, rollback, ladder shaft clearance and the separate finish pose.
* Chromium with software WebGL exercised both the loopback server and standalone build. The file test ran with network access disabled. It covered keyboard movement, undo, a brush click, edit undo, export, import, playtest, a saved replay, restart, three more final checkpoints, sidesteps in both directions, blocked steps while carrying, ladder ascent and turning again after release. The Wretch’s Retreat check uses both arrow keys and clickable sidestep controls after the first five inputs SNWWW. It checks that the player and attached sausage move together and that hitting the post explains the blocked input. The checks also cover the first ride and undo in Barrel crossing, the detached fork and undo in Fork drop and loading the final partial checkpoint in Cold Jag. The Cove test checks both recoil pickups and undo, then loads the final checkpoint. A ladder fixture checks a blocked backward climb and a successful sideways climb. The tests also play and seek in video clips, load Tower and Sea Dragon checkpoints, select Sty and God Pillar, check the new brushes and initialize all 86 openings inside the offline Python runtime. Selected rendered views were inspected manually. No physical controller was tested. Other browsers, mobile layouts and all possible editor operations were not exhaustively checked.

In 0.8, `python tools/stress.py` completed 22,000 seeded attempts on each of 71 draft files and six labs, totaling 1,694,000 transitions including blocked inputs. The vertical tests cover both halves and both axes under reversed input, blocked-roll dismount, rider-driven chain movement, cooked faces, a two-level fall in both headings, shorter falls with and without fork contact, pinning a loose fork, head capture and knockoff, platform supports and RNG-backed Gym restoration. These tests use constructed setups. They check the proposed rules and do not independently confirm them in the original game.

## Movie checks

| Board | Time window in seconds | Accepted inputs | Checkpoints | Main evidence |
| --- | --- | --- | --- | --- |
| Southjaunt | 30.0–36.05 | 34 | 11 | Sweeps, rear push, overhang, tandem movement, pose on completion |
| Infant’s Break | 43.5–49.79 | 32 | 11 | Two orientations, asymmetric grates and per-half cooking |
| The Anchorage | 275.5–296.13 | 112 | 13 | Three-body chains, unsupported ends and two recoil events |
| Emerson Jetty | 313.80–343.70 | 179 | 28 | Cutout, post rebound, narrow pier and return |
| Sad Farm, opening | 356.033–358.29 | 14 | 8 | Fence gap, pin, sidestep and release |
| The Great Tower, opening | 409.10–412.45 | 13 | 8 | Two sweeps, six-link displacement, drop and separation of base rollers |
| Cove | 382.20–396.54 | 84 | 16 | Two grill pickups, crab walking, release at a post and return to the dock |
| Rough Field | 561.50–578.533 | 100 | 20 | Offset start, passable north edge, grill access and return |
| Fallow Earth | 589.60–598.35 | 50 | 18 | Overhang, heat strip, pin and release |
| Cold Jag, partial crossing | 665.43–667.37 | 10 | 8 | Reverse roll, upper support change, walk across a blocked pair and ladder descent |
| Land’s End, opening | 1560.02–1560.96 | 5 | 6 | Rider and roller cross staggered gaps |
| Sea Dragon, contact | 1921.96–1922.43 | 1 | 2 | Relative travel of two rollers and an attached grill bank |
| Wobblecliff, opening | 3162.10–3168.78 | 40 | 13 | Sliding gray arm, axial displacement and the independent far panel |

The action strings are human-readable reconstructions from frame sequences. They are not captured inputs or timestamps for every keypress. The tests compare body coordinates, heading and ordered sausage anchors including inferred heights in the excerpts with manually interpreted, snapped grid states at those timestamps. Several frames fall during interpolation or contain smoke. Review adjacent samples before concluding that a heading or position is wrong. The underside, exact face identity and actions within short occlusions are inferred. Heat checks are model predictions constrained by visible darkening and eventual completion. There is no automated visual equality test.

The motion fixtures are based on relative motion and manual grid estimates. The tests independently check the transition outputs against those estimates. See [review.md](review.md) for the distinction between frame tracking, visual comparison and simulator-only tests.

## Known discrepancies and limits

1. Fork release and pickup are modeled by a single cell with direction and an optional sausage index. The handle’s precise landing after a drop, changes of grip, remote pinning, impact during diagonal motion and recovery while climbing lack complete movie tests.
2. The Cold Jag sequence supports a moving rider and a stationary dismount. The grid offsets, the blocked passenger behavior and vertical timing are inferred. The simulation approximates stacks using contact sets, half-turn parity and a bottom-up gravity pass. Multi-layer counter-rotation, intermediate contacts during two-cell travel, simultaneous head and fork loads and unusual ladder poses need further checks. A swept or carried load can block a move in cases where the original may let it slip.
3. The fixed-facing sidestep and rider direction come from player corrections. All maps use the same thrust and release rules. Exact skewering eligibility against long chains and the ability to release at a change of elevation are uncertain. Wretch’s Retreat has an interaction test and lacks an end-to-end replay.
4. Straight recoil preserves pushes. A new skewer is carried back on recoil. Attempts starting with an already skewered sausage or entering a grill while riding or climbing remain restricted. The forkless forward ascent rule remains provisional. Heat and water-loss timing are hypotheses. Deadlocks remain playable. The numbered boards retain entry facing because two reconstructed runs contain a final dock turn. The actual goal predicate under a detached fork remains unknown.
5. Static terrain has one top per column. Platforms support simple translation, ladder movement, bracing and sinking. Carrying arbitrary loads across multiple interlocked platforms, pre-puzzle bracing in the overworld, branching tree assemblies, material-specific behavior and persistent world changes are unresolved.
6. Camera, colors and avatar are original visual aids. Animation interpolates committed states. The logical turn uses two grid contacts. Free-fall timing and the displayed fork arc are illustrative. A finished board freezes for inspection.

## Reporting a mismatch

Save the replay from State before restarting. Record the source time, the last matching move and the first disagreeing object. Compare the action prefix using python -m sim.replay. First check the initial JSON against a later frame that exposes the same tiles. Only change a transition rule when geometry alone cannot explain the mismatch. Add a focused regression test and recheck all thirteen film traces.
