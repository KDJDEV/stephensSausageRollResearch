# Historical motion review for 0.8

For current board changes and full runs see [the 0.13 review](fullRuns.md).

## What changed

Of 70 named boards in this range, 66 have changes to the physical layout or starting state. Sad Farm, Cove, Fallow Earth and Land’s End retain their earlier replay-backed layouts. World 1 and the separate Cold Jag crossing fixture are unchanged. The changes are hypotheses about the supplied recording. No solution search or training was used for this revision.

Read [motion.csv](motion.csv) by recording order. Its changedFields column compares the JSON with 0.7. Changing the origin can affect many coordinates on a single board. The player field includes both position and direction. The groups column counts independently translatable assemblies. The note column lists the main unresolved geometry for each board. A draft may be unsolvable even if its opening is legal.

## Method and coverage

The analysis followed the 30 fps stream from the Emerson Jetty title through the exit of God Pillar. An initial longer pass ran into the untitled sequence. The bounded second pass retained 91,792 consecutive frames, indices 9,338 through 101,129 inclusive. This includes transitions between levels. Each title window resets the tracker. The analysis used frame differences, color components and short feature tracks. The median optical flow estimates shared camera movement. Residual tracks help locate relative motion. Water, particles, shadows and occlusion can all produce residual motion. The movingFeaturesFrames column counts frames with at least one such residual. It cannot count puzzle moves or certify a layout.

Visual review used entry and return sequences, perspective-corrected grids, views after pieces separated, and close time sequences around transfers. The tracking pass covered every frame. Human-readable visual comparisons are selective. There is no automatic conversion from tracks to verified collision cells. The fork, two-cell bodies and recurring floor patterns constrain tile spacing. Heights can project onto the next row. Several provisional openings still rely on estimates of hidden supports, grates, level boundaries and fork directions.

For a repeatable measurement, install NumPy and opencv-python-headless. From the project directory run the following commands with the original 30 fps video.

```sh
mkdir tracks
python tools/trackVideo.py movie.mp4 tracks
```

Each numbered NPZ file contains a UTF-8 JSON buffer under data. Load it with `json.loads(numpy.load("tracks/20.npz")["data"].tobytes())`. Each record gives frame number, median x and y displacement, mean grayscale change, red, yellow and blue component boxes and residual features. Component boxes store x, y, width, height and area. Features store x, y and residual dx, dy. Image coordinates are at 320 × 180. Frame indices refer to the original recording.

The 70 clips bundled with 0.8 showed 366.4 seconds in total, with full temporal sampling and reduced resolution. They provide a quick way to inspect opening motions in Footage. They omit most of the recording. Scrubbing uses a nominal 30 fps time step. The clips, stills and replay checkpoints are review material and never enter Gym observations.

## Stronger evidence and unresolved cases

| Recording time in seconds | What can be compared | What still needs work |
| --- | --- | --- |
| 409.08–412.45 | The Great Tower starts with a four-tier cross stack. After two turns the base pair has traveled two tiles and the upper six have traveled four. The six have fallen one height. Compare checkpoints 0, 1 and 2. | Later grill pod geometry, the outer rim and later collisions have no end-to-end trace. |
| 684–692 | Cold Finger’s three rollers separate from a shared footprint. | The eastern neck is partly hidden in the first view. |
| 969–982 | Cold Sausage’s overlapping cluster separates into four horizontal links in line with a fifth offset. | Exact rows and grill boundaries remain inferred. |
| 1914–1924 | Sea Dragon’s pale head and four burners travel as one unit. The 1921.96 checkpoint recreates a particular mid-puzzle arrangement. Press Up to compare the transfer to the second support. | The intermediate state was reconstructed separately. No recorded path from the opening to that checkpoint has been established. |
| 1965–1988 | Folklore’s three tree bases travel independently. | The branch clearances and links under the entry effects are inferred. |
| 2176–2181 | Rattlesnakes’ pale and dark sections separate. | The submerged edges and the connections to the hot ends are provisional. |
| 2492–2538 | Apex has a long descent and a moving ladder. | The shaft, vertical transitions and ladder support are incomplete. |
| 2968–2998 | Canal’s two assemblies move within the channel. | Joint ownership and clearance at the landing are uncertain. |
| 3103–3130 | Loft of the Spirit has an elevated wooden lift. | Rigid groups translate horizontally only. The elevation changes cannot yet be reproduced. |
| 3162–3175 | Wobblecliff shows a roller at the south lip and large pieces changing relative position. | The hidden underside and final descent are unresolved. |
| 3272–3340 | God Pillar’s wooden tops move off the water holes. The model has eight rigid tables with four solid legs per table. | The higher stack formed around 3289 s cannot yet be assembled by these physics. |

## Research use

Keep the replay fixtures separate from agent inputs. For benchmark comparisons pin the exact level files and engine version. A passing transition test checks the encoded expectation. A randomized walk checks state consistency. Neither supplies evidence about hidden tiles or every legal move. No board in Worlds 6–7 has an independently verified complete route in this release.
