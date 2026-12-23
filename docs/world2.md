# World 2 · Layout review for Grill Lab 0.16

Open [world2.html](world2.html) locally. Choose a level and a frame, then switch between **Recording**, **0.13** and **0.16**. Point at a highlighted surface to locate it on the other view. The plan shows the opening throughout. The projection shows the starting actors only on opening frames. In The Great Tower the layer selector isolates a pair of sausages. **Save 0.16 JSON** always exports the revised board.

The full simulator includes all ten boards. The compact package includes all 24 puzzles in Worlds 2 and 3. Open **play.html** in the compact package to play or edit either world offline. Use the arrow keys or WASD, Z to undo, R to restart, G for the grid and C for coordinates. The compact version includes stills and replay checkpoints. The full version adds motion clips and a menu of specific frames under **Footage → World 2 recording**. Loading a numbered replay checkpoint replaces your run. Changing the displayed video frame alone leaves the simulation untouched.

## Reading the evidence

The source was the supplied 1920 × 1080 recording at 30 fps. Its 10,027 frames were decoded. I matched samples to the full TAS, tracked camera displacement between successive gameplay frames using optical flow on reduced copies and inspected the original resolution at entrances, contacts and later reveals. I used the width of tiles, fork and links as scale references and fitted perspective grids to the exposed shoreline, grill corners and changes in elevation. The 39 views in the comparison tool are selected examples. The ten video clips preserve the 7,608 title-to-exit frames at 960 × 540.

Frame numbers below start at zero in the World 2 upload. To locate a frame in the full TAS, add 9,261 and divide by 30 to get seconds. The opening frame is the first visible sausage pose used for comparison. Spawn flashes can obscure the player, and a turn may already be underway. Nearby views, the return to the dock and the first changes in position constrain those starts. Some hidden surfaces were inferred. The grid is an approximate projection with no masking for objects in front of it. Its outer edges can drift.

Coordinates increase east, south and up. The table uses (x,y) on the ground. X anchors the west half, Y the north half. The player starts at z = 0. The opening surface count includes raised ground, tiles under rails and grills. An isolated wall over water contributes no floor.

| Order and board | Clip frames | Opening | Player | Sausage anchors | Surfaces | Evidence |
| --- | --- | ---: | --- | --- | ---: | --- |
| 17 Emerson Jetty | 73–1109 | 153 | (0,0) E | (−9,−3) X | 103 | Full replay, 28 poses |
| 18 Sad Farm | 1348–1988 | 1420 | (0,7) N | (1,3) Y | 77 | Opening, 8 poses. Independent win |
| 19 Cove | 2128–2800 | 2205 | (6,0) S | (5,3) Y, (6,3) Y | 37 | Full replay, 16 poses |
| 20 The Great Tower | 2938–4282 | 3012 | (0,0) E | Four pairs over (−1,−2) to (0,−1) | 237 | Opening, 8 poses |
| 21 The Paddock | 4618–5152 | 4692 | (0,0) S | (−1,−2) X, (−1,−1) X | 55 | Corrected start |
| 22 Beautiful Horizon | 5353–5946 | 5427 | (0,0) E | (−4,−1) Y, (−3,−1) Y | 27 | Independent win |
| 23 Barrow Set | 6328–7301 | 6399 | (0,0) E | (8,−1) X, (8,0) X | 88 | Low turn checked. Independent win |
| 24 Rough Field | 7513–8147 | 7584 | (1,0) E | (0,2) Y, (1,2) Y | 43 | Full replay, 20 poses |
| 25 Fallow Earth | 8353–8738 | 8427 | (3,2) E | (1,0) Y | 23 | Full replay, 18 poses |
| 26 Twisty Farm | 8998–9785 | 9072 | (2,10) E | (3,12) X, (5,10) Y | 65 | Independent win |

## Changes and remaining uncertainties

**17 · Emerson Jetty**  
Frames 180, 495 and 908 expose different ends of the pier. The west cutout spans x = −5 and −4 in rows −3 and −2. Frame 608 matches the marked screenshot. Red flowers now identify the tile at (−1,−4,1). Its height was already present in 0.14. This rise blocks the fork on an east turn from the lane and holds the east end of the sausage during withdrawal on move 40. The elbow has posts at (5,−6), (7,−6) and (5,−4). The openings at (6,−6) and (3,1) are water. The bases of freestanding posts are inferred.

Frames 545–552 explain why the corner was hard to reproduce. At move 77 Stephen stands at (4,−6) facing south. Pressing Right sweeps the sausage east from (5,−5) to (6,−5). The post prevents the turn from finishing. The fork returns south and the sausage stays displaced. A single undo restores both. The engine applies this rule to a static solid after a successful first-leg push, with a clear return and no head load. Its behavior against other kinds of obstruction is less certain.

**18 · Sad Farm**  
Frames 1469, 1532, 1650 and 1785 show the contact, passage and approaches from both sides. The only column between the parallel rails is x = 4. The 0.16 display gives every rail a full-tile base to show its existing collision footprint. Rails occupy cells on x = 3 in rows 0–2 and 5–6, and on x = 5 in rows 2–4. The separate opening through the west rail occupies rows 3 and 4 so that the north–south link can travel east. A pin on move 10, a south sidestep and a release at the lower rail on move 12 exercise the spacing. The north bank partly hides the foot of the rail.

**19 · Cove**  
The later view at 2220 confirms the southern outline. The two grill cells lie at (5,0) and (5,1) with bars across X. The physical grid and starts were retained. The two recoil pickups on moves 27 and 64 work with the post at (2,0). Smoke obscures the exact instant the fork takes hold.

**20 · The Great Tower**  
The 14 × 14 deck spans −7 through 6 on both axes. From z = 0 to 3 each pair runs Y, X, Y, X. The opening replay checks the bottom pair separating from the six upper sausages. Frames 3195 and 4038 expose the west and north banks separately. The west L shapes extend north from approach rows −4 and −1. Their inside corners are at x = −9 low and −11 high. The raised pads are (−9,−3) and (−9,0). The north L shapes extend east. The two banks have 24 hot cells in total. Gaps interrupt the elevated rim at (−8,−4), (−8,−1), (−4,−8) and (−1,−8). The ladders start at (−7,0) and (0,−7). These positions have regression checks. Support contacts hidden by the stacks and the full run remain unverified.

**21 · The Paddock**  
Frames 4697 and 5001 show both rows of the outside rails. Twelve occupied cells enclose the two grill lanes. Restored the ground at (−5,−2) and (4,−2), plus the raised block at (4,−3). In 0.15 both horizontal sausages move one tile south from their 0.14 positions. They now occupy x = −1 and 0 on rows −2 and −1, with the nearer half directly north of Stephen. The earlier win check no longer applies. Part of the floor directly below the rails is occluded.

**22 · Beautiful Horizon**  
Frames 5432 and 5685 put the east post at (0,−2), leaving (0,−3) clear. The western posts stand at (−3,−2) and (−3,1). The western cap is modeled one level above the bank based on the visible side.

**23 · Barrow Set**  
Frames 6416–6465 connect the two shores. The east bank reaches x = 12. Posts stand at (1,−2) and (11,0). Two gaps at (3,1) and (6,1) break the strip behind the rail. The top has seven cells. Stephen turns on the low cell (3,−1) at frame 6428 and goes north through it. A solid rectangle there would block that passage. The material below the raised top is inferred.

**24 · Rough Field**  
Frame 7586 puts Stephen in the third column, in line with the eastern link. The board spans nine columns. The stalks on the north edge allow travel. At frame 7965 the raised rim extends from (5,1) to (7,1) and down to (7,3). The two grills lie immediately inside. The obscured back edge at (7,0) is modeled as water.

**25 · Fallow Earth**  
Initially the link rests on (1,0) and spans the water at (1,1). Frames 8441 and 8446 bracket the fourth move. The fork shifts it north to (1,−1) and (1,0). The older layout began in that later position. This corrects the timing of the unsupported end without changing the ground.

**26 · Twisty Farm**  
Frames 9077, 9140 and 9540 separate the starting patch, bridge and north grills. The four-column start has three rows. The loop reaches row 13 with planks at x = 6 and 7. Two diagonals each have three posts. A separate post stands at (7,11). A two-by-two grill and a three-cell L are separated by grass at (8,3). The upper cap conceals its base.

## What the tests establish

The four complete replays cover 413 inputs and 82 manually interpreted poses. The two opening excerpts add 27 inputs and 16 poses. The replay files contain inferred inputs. Tests compare Stephen and the ordered sausage anchors at these poses and require completion for the four full runs. The previous search on five additional boards predates the change to The Paddock. Search neither supplies training observations nor verifies the geometry of unused cells.

The source project includes tests/test_world2.py for geometry, tests/test_replays.py for the movement checks and tools/checkWorld2.py for the five independent searches. All ten layouts are in the main campaign. The recording does not expose a collision map, controller stream, hidden faces or all interactions. Separate notes cover the [World 3 revision](world3.md). The post rebound rule is shared by all worlds.
