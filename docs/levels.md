# Reconstruction ledger

The original input is a 640 × 360 gameplay recording, approximately 64 minutes 13 seconds long, sampled at 30 frames per second. The timer printed in the video filename is not its full media duration. A pass over the lower title region at two samples per second grouped high-contrast title events. The names were transcribed from the frames, with false detections discarded. Close inspection used additional time samples on selected puzzles. The frame index is in reference/index.json. Times are measured from the start of the supplied file and can fall on transitions. The order is the observed route, not a claim that paths through the overworld are unique.

The scan yielded 97 candidate groups. Manual review retained 86 named puzzles. The short title Sty required a lower contrast threshold. Index times mark sampled title appearances and can differ by half a second between detector passes. Run `python tools/scanTitles.py movie.mp4 > candidates.csv` with FFmpeg on PATH and NumPy installed to reproduce the candidate scan. Inspect the peak samples to reject false positives. Names were read visually.

Each of the 86 entries has four reference samples. Another 162 checkpoint frames span seven full replays and six excerpts. The [World 3 update](world3.md), [World 2 update](world2.md), [previous review](fullRuns.md) and [per-puzzle ledger](audit16.csv) cover the continuous clips for Worlds 2–7. Image names give the order and sample number or move count. Layouts were traced in local integer coordinates using the fork length and two-cell sausages to estimate spacing. Repeated views reveal some cells behind effects and moving objects. The original collision grid and controller stream were unavailable.

[grillLab-timestamps.csv](grillLab-timestamps.csv) records the title time, four sample times, level file and individual uncertainties for every opening. The evidence field uses these categories.

* **replay** means an inferred end-to-end run reached completion and matched selected positions.
* **reachable** means an independent search found a win under the model. This does not validate geometry.
* **layout** marks a main campaign layout whose completion is unverified.
* **draft** means completion remains unverified on the current layout. Partial footage comparisons can still apply.

The directory marks reconstruction maturity independently. A layout under drafts remains experimental even if a trace works. World 4 (orders 41–46) is part of the main campaign after owner verification. Metadata is advisory for the shipped files and may become stale if you change a board.

## File contract

Each level JSON is independent. The engine contains no level-specific layout tables. For a minimal starting point see levels/02-southjaunt.json.

| Field | Meaning |
| --- | --- |
| name, order, sourceSeconds | Display name, movie position and representative timestamp. Custom files can omit sourceSeconds. |
| terrain, grills | Disjoint arrays of [x,y,z] surface points. One surface per column. Other columns are water. |
| walls | Solid unit blocks anchored at [x,y,z]. |
| ladders | List of objects with pos at the low end (on the floor or one tile above it) and dir in NESW. The adjacent landing is rise units above the base, default 1. |
| fences | Objects with pos and dir. Both sides of the boundary block horizontal travel at the stated height. |
| railWalls | Visual rail segments with pos and axis X or Y. Each occupied tile must also be in walls. |
| crossBars, planks, flowers | Optional lists of grill cells with horizontal bars, terrain cells with wooden decking and terrain cells with red flowers. The underlying terrain and grill lists define collision. |
| hdOpening, hdFrames | Zero-based opening and inspection frames in the separate recording for that world. Add 9,261 frames for World 2 or 19,287 frames for World 3 to align with the full TAS. |
| player | pos at the feet, facing in NESW. The entry pose is the default exit. |
| sausages | Each pos is the west or north cell. Axis X extends east, Y extends south. Optional down defaults to 0, heat to four zeros. |
| goal | cookAll is true. returnHome defaults to true and requireFacing defaults to false. An optional dock object with pos and facing overrides the exit pose. |
| looseFork | Optional pos, facing, pinned (zero-based link index or null) and lost flag. Omit to start with a held fork. |
| head | Optional zero-based index of the link above the player. |
| platforms | Worlds 6 and 7 require [grounded support](gravity.md) for every kind. Array of objects with cells, kind (floating, fragile or suspended), optional sunk, optional rung on a deck cell and direction pointing outward in NESW. A rigid group sets rigid to true. The entries in `blocks` occupy solid voxels. The hot array is a subset of cells and moves with the group. |
| draft | Display label. The legacy experimentalSkewer flag is ignored. Curriculum selection uses the directory and filename. |

Valid anchors have integer x and y in −256 to 256 and z in 0 to 64. The editor stamps heights 0 to 32. Empty space above terrain is available for dynamic objects. There are no tunnels under raised ground. Walls can model simple obstructions. The model cannot encode arbitrary unsupported terrain slabs or arbitrary moving platforms yet.

## World 1

Every entry below passed a reachability search. Only the three marked **replay** have end-to-end comparisons. The other entries are candidate transcriptions. Treat starting poses, concealed floor cells and exterior edges as provisional.

| Order | Name | Evidence or area to inspect |
| --- | --- | --- |
| 1 | Lachrymose Head | Two bands of three grills and mixed axes. Confirm the three starting anchors under entry effects. |
| 2 | Southjaunt | **Replay**. Two vertical links, exposed corners and return lip. |
| 3 | Infant’s Break | **Replay**. The right L-shaped grill and initially concealed left anchor matter. |
| 4 | Comely Hearth | The east end hangs beyond the walking area. Check the north shelf. |
| 5 | Little Fire | Diagonal hot cells. Check the right link’s starting row. |
| 6 | Eastreach | Two irregular hot clusters. Confirm the isolated outer ends. |
| 7 | Bay’s Neck | Inner holes and a small south lip. |
| 8 | Burning Wharf | Pier tips and voids are difficult to distinguish from planks. |
| 9 | Happy Pool | Loop around two isolated grates. Verify the inner edge near the entrance. |
| 10 | Maiden’s Walk | The two southern cells and west edge have limited visibility. |
| 11 | Fiery Jut | Broad grill field. Far edge extent is inferred. |
| 12 | Merchant’s Elegy | Parallel links and two heated columns. |
| 13 | Seafinger | Initial overhang and right-hand connector are particularly uncertain. |
| 14 | The Clover | Three arms. Interior void boundaries and boardwalk widths need a second pass. |
| 15 | Inlet Shore | Opposite edge grates. Check the initial longitudinal offsets. |
| 16 | The Anchorage | **Replay**. Grate recoil, long overhangs and simultaneous translation. The far end of the detached southern strip has limited evidence. |

## Worlds 2–7

| World | Orders | Initial reconstruction and limits |
| --- | --- | --- |
| 2 | 17–26 | See [World 2](world2.md) for the ten opening poses and [the comparison tool](world2.html) for the two versions. Four complete replays and two excerpts have frame checks. Tower completion remains unverified. |
| 3 | 27–40 | Separate heights, ladders and snow shelves. Cold Jag has an opening file and a distinct mid-ride comparison file. The latter uses local coordinates and estimated heat. |
| 4 | 41–46 | Owner-verified main campaign layouts. Raised banks, posts, slots and rails. Wretch’s Retreat has a fixed-facing movement regression. |
| 5 | 47–59 | Height transitions, gaps and detached-fork situations. Land’s End starts on the high dock beside a roller and returns to that dock. Other exit poses may also need revision. |
| 6 | 60–74 | See the [World 6 recording review](world6.md) for revised layouts and cube drops. Sea Dragon has a one-turn comparison. Verify travel, support and attachment constraints. |
| 7 | 75–86 | Mobile swans, wooden lifts and tables use simplified independent pieces. God Pillar has eight provisional tables. Tower building and the final transition remain unresolved. |

The isolated Cold Jag crossing and six lab fixtures do not count toward the 86. Opening geometry is independent from the overworld. The engine does not simulate persistent changes made before puzzle entry. An assembly can translate and press against other groups. Only designated single cubes can drop onto lower supports. Assemblies cannot currently hinge, rotate or move a standing player as a passenger. These constraints can prevent an original route from working.

For correction, pick a source frame showing the edge in question and open the corresponding layout. Compare with the grid and coordinate overlays. Check that both halves of a link occupy the intended tier before editing the ground underneath. Export a copy, then test the affected movement in isolation. Retain uncertainty for any cells beyond the camera.
