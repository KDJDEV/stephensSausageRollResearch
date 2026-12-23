# Grill Lab 0.20 · World 3

Open **play.html** in the compact package. Choose a puzzle, then use the arrow keys or WASD to move, Z to undo and R to restart. Press G for the grid and C for coordinates. **Edit** opens the 3D editor. The full version also includes continuous video clips. Both editions run the same Python rules.

Open [world3.html](world3.html) locally to compare the layouts. Select a view and switch among **Recording**, **0.15** and **0.20**. Point at a cell to link its projection with the plan. On a stack, choose a sausage layer to check each height separately. **Save 0.20 JSON** exports the revised opening even when viewing an older grid. The plan shows starting objects throughout. Later overlays show fixed geometry, with a separate spawn view on Cold Cliff.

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

## Cold Finger in 0.18

Cold Finger’s western pillar bends east at z = 2. The two lower sausages can roll under its tip. The top sausage hits the overhang and drops onto Stephen’s head. To check this from the opening, press **Down, Right, Left × 5**, then **Down** to pivot the catch. These inputs are inferred from the World 3 recording. Only this interaction was checked.

The three stone segments are individual wall cells. The stoneWalls field only changes how they look. Editing a segment as a regular wall keeps its collision and replaces its stone finish.

## Fork carry in 0.17

In **Edit → Import**, choose **fork-carry.json**. Press **Playtest** and then **Left**. Both sausages move west one tile. The upper one stays on the fork and the lower one rolls. Press **Z** to restore the setup. This mid-puzzle example uses inferred positions from the supplied screenshot. All 0.16 opening layouts remain unchanged.

## Version 0.16 changes

All 24 puzzles in Worlds 2–3 are in the main campaign. These five corrections follow player feedback.

| Level | Change |
| --- | --- |
| Cold Escarpment | Raised (5,14) and (6,14) to z = 1. |
| Cold Frustration | Moved the horizontal sausage left and south one cell, to (4,1,1) and (5,1,1). |
| Cold Head | Removed the wall above (4,3,1). The shelf remains. |
| Cold Terrace | Restored the flat floor beneath the west ladder. Both outer ladders hang from z = 2 down to z = 1 at (2,0) and (7,0). |
| Cold Gate | Moved the two-block post from (0,5) to (0,4), beside (1,4,1). |

## World 2

**Emerson Jetty**  
Choose **Flower block · 608**. The one-tile rise at (−1,−4,1) now has the three red flowers in the marked screenshot. A new test checks that the adjacent lane is open and that turning into the rise is blocked. On move 40 of the existing replay the east end of the sausage catches against the block and the fork comes free. A control with the block flattened drags the sausage south instead. Version 0.14 already had the raised collision surface.

**Sad Farm**  
Choose **One-tile lane · 1532**. The fences occupy x = 3 and x = 5. Only x = 4 lies between them. The full-width bases now show which cells the rails occupy. The separate opening through the left fence spans rows 3 and 4, as required by the sideways push. The tests cover both directions of travel in the lane and the original 14-input opening.

**The Paddock**  

Both sausages moved one square south toward Stephen. They span x = −1 and 0 on rows −2 and −1. Stephen stays at (0,0,0) facing south. The ground, rails, grill positions and facing are unchanged. This correction came from the player’s report. The older win check used different starting positions.

## World 3 openings

The order follows the supplied run. Coordinates increase east, south and up. X starts at the west half and Y at the north half. Surfaces count ordinary and hot tiles once. The separate Cold Jag crossing excerpt starts in the middle of the puzzle and is excluded from these 14 openings.

| Board | Clip frames | Opening | Stephen | Sausage anchors | Surfaces | Grills |
| --- | --- | --- | --- | --- | ---: | ---: |
| 27 · Cold Jag | 472–1047 | 512 | (0,0,0) E | (1,-3,0) Y, (2,-3,0) Y, (6,-4,1) Y | 48 | 4 |
| 28 · Cold Finger | 1207–2007 | 1256 | (0,0,0) N | (-4,0,0) Y through z = 2 | 74 | 4 |
| 29 · Cold Escarpment | 2242–3197 | 2307 | (2,10,0) N | (1,2,0) X, (1,6,0) Y | 166 | 8 |
| 30 · Cold Frustration | 3517–4594 | 3565 | (0,0,0) N | (1,-3,0) Y, (1,-1,0) Y, (4,1,1) X | 77 | 3 |
| 31 · Cold Trail | 4942–5607 | 4971 | (8,4,0) E | (1,2,1) Y, (2,2,1) Y, (1,1,1) X | 139 | 7 |
| 32 · Cold Cliff | 5902–6383 | 5931 | (2,5,2) E | (1,2,2) X, (1,3,2) Y, (2,3,2) Y | 41 | 8 |
| 33 · Cold Pit | 6607–7060 | 6651 | (4,3,1) S | (3,2,1) Y, (8,1,1) X | 67 | 8 |
| 34 · Cold Plateau | 7222–7800 | 7258 | (3,5,0) E | (5,1,0) X, (8,1,0) Y | 76 | 4 |
| 35 · Cold Head | 7942–8512 | 7975 | (7,6,1) S | (5,5,1) Y, (5,4,1) X | 77 | 6 |
| 36 · Cold Ladder | 8647–9515 | 8671 | (4,1,1) E | (4,2,0) X, (4,3,0) Y, (5,3,0) Y | 82 | 4 |
| 37 · Cold Sausage | 9742–10253 | 9781 | (9,4,1) W | (6,1,1) X, (8,1,1) X, (6,2,1) X, (6,3,1) X, (8,3,1) X | 49 | 18 |
| 38 · Cold Terrace | 10477–11415 | 10530 | (3,4,0) W | (0,-1,2) X, (3,2,0) X, (8,-1,2) X | 68 | 4 |
| 39 · Cold Horizon | 11767–12180 | 11803 | (3,2,2) N | (4,1,2) Y, (4,0,2) X | 65 | 7 |
| 40 · Cold Gate | 12412–12993 | 12448 | (16,3,0) N | (14,2,0) Y through z = 6 | 103 | 28 |

## Evidence and remaining uncertainties

The 1920 × 1080 World 3 upload contains 13,252 frames at 30 fps. Frame numbers are zero-based. Add 19,287 and divide by 30 for seconds in the full TAS. The 14 title-to-exit intervals contain 9,479 frames. Frames outside those intervals include travel and transitions. The full app has a 960 × 540 copy of each interval. **Footage** shows the local recording time alongside the full TAS clock.

I decoded the recording and used optical flow to track camera movement through each puzzle. I checked the spawn effects, first motion, exposed boundaries and return approaches using the original resolution and perspective grids. The 60 comparison views include 45 from World 3 and 15 from World 2. The opening frame anchors the comparison. On a few boards the first motion overlaps the effects or the food arrives a few frames later. The starting positions combine evidence from nearby frames. The overlays are approximate. They can drift at the edges and show tiles behind objects.

**27 · Cold Jag**  
Frames 585 and 720 separate the western apron from the raised strip and show the eastern sausage leaving the post. The exposed spiral fixes the home column relative to the north ladder. The eastern roller starts on a single post. Tree collision height is inferred.

**28 · Cold Finger**  
Frames 1380 and 1507 show the two ends of the gallery. Three sausages share the same footprint. The west support rises at (-7,0,1) and bends east over (-6,0,2). Frames 1286-1304 show two sausages passing under the tip and the third landing on Stephen. The east post height is inferred.

**29 · Cold Escarpment**  
Compare the northern approach at 2445 with the southern return at 3150. Five ladders connect the low passages and shelves. The rear ladder appears during the northward pan. The pan also separates the two narrow breaks in the floor. The extent of the low floor behind the northern shelf and the inner edges beneath the high shelves are inferred.

**30 · Cold Frustration**  
Frames 3600 and 4290 show the upper and lower approaches to the central strip from different heights. The return shows water directly west of the middle grill. The rear strip, recess and far ladder are partly obscured. The horizontal sausage lies fully on the platform. The depth of the rear strip is estimated.

**31 · Cold Trail**  
Frames 5010 and 5325 expose the two ends. The far grill groups contain four and three cells. Eastward tracking exposes seven hot cells, the notch behind the divider and the isolated inner step. The two dark southeast edge extensions and exact west rim are inferred.

**32 · Cold Cliff**  
Compare 5931 with 5935 before the pair shifts toward the eastern edge at 5990. The pair starts in columns 1 and 2, below the crosswise sausage. Two visible ladder sections establish the cliff height. The opening pose precedes the first westward step. Frame 5935 shows the central pair before the eastward push. The extent of the side ladder below its upper segment and height of the three south blocks are inferred.

**33 · Cold Pit**  
Frames 6710 and 6936 separate the grill banks. Their bars run in different directions. The westward pass exposes the sunken connecting tile and the raised rim. The notch has no visible west ladder. The north lip has a small yellow mark with no visible landing. The west grill elevation and floor under the rim are inferred.

**34 · Cold Plateau**  
Frames 7305 and 7485 show opposite sides of the central raised square. The grill landing includes two plain tiles on the west side. The west return shows the south step beside the grill apron. The rear edge of the broad deck and collision height of the central post are inferred.

**35 · Cold Head**  
Compare 8145 with 8400 to locate the two raised grill banks and the channel between them. Both rollers start on the east deck. The west pass shows four rows and the ladder at the south end of the channel. The shelf at (4,3,1) is clear.

**36 · Cold Ladder**  
Frame 8671 shows the starting arrangement. Frames 9030 and 9360 show the ladder and end of the pier after the first moves. The horizontal roller lies across the two north–south rollers at the foot of the ladder. The south edge continues one tile beyond the upper terrace. The northwest corner is partly hidden in cloud.

**37 · Cold Sausage**  
Frames 9810 and 10050 show the bridge and the grating at different points in the crossing. The sparse pattern of lit bars in the first frame is misleading. The west bed spans six by three. Unlit bars are still grills. A single high tile projects from the deck. The home spiral briefly covers the southeast roller and the bridge elevation is inferred.

**38 · Cold Terrace**  
Frames 10590 and 10950 show the rear wall and the front pier. Both outer ladders require support underfoot. The central and forward ladders start on the floor.

**39 · Cold Horizon**  
Frames 11880 and 11940 show six successive alternating holes and the three hot squares on the right. Two hot squares run across the bottom and one sits above them. The home spiral sits on the southwest corner of the high block. The west ladder spans two heights. The east grill bank is L-shaped. The right lip of the alternating gaps and north edge are inferred.

**40 · Cold Gate**  
Frames 12555, 12615, 12735 and 12900 show the lower grill, climb, west plateau and return route. The western shelf overhangs a single-height grill lane along x = 4. Its back grill extent is inferred. The seven sausages and both six-step ladders follow player corrections. The three wall cells at height 1 leave room for a horizontal sausage at ground level and support the walkway at height 2.

## Verification

The source project contains tests/test_world3.py and tests/test_world2.py. They lock the recorded coordinates, heights, sausage axes, gaps, reference timestamps and other landmarks. The random walk check used seed 47 and 10,000 attempted moves per board, in the order 17, 18, 21 and 27–40. It checked state validity after each attempt. No win searches or new solutions were used.

The full project includes docs/world3-video.csv. Each decoded clip frame was compared with the corresponding source frame and both adjacent frames at 640 × 360 in grayscale. No adjacent frame improved mean absolute error by more than two intensity units. This checks timing after encoding. The original game’s collision data is unavailable. The coordinates and tests record the current interpretation, and the layouts have not been verified against internal game data.
