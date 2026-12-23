# Worlds 2–7 layout review for 0.13

The [level ledger](audit13.csv) has one row for every named puzzle in these worlds, in recording order. All 70 boards were reviewed. The revision changes 65 physical setups relative to 0.12. Cove, Beautiful Horizon, Fallow Earth, Land’s End and Sea Dragon retain their earlier geometry and starting positions.

| World | Reviewed | Revised | Examples of later evidence |
| --- | ---: | ---: | --- |
| 2 | 10 | 7 | The Great Tower’s water notches and separate burner heights. Twisty Farm’s second approach. |
| 3 | 14 | 14 | Cold Gate’s western grill and low return. Cold Jag’s landing past the crossing. |
| 4 | 6 | 6 | The southern margin of Wretch’s Retreat and the two ladders above Foul Fen’s dock. |
| 5 | 13 | 12 | Drumlin’s staggered center sausage. Rough View’s two cutouts. |
| 6 | 15 | 14 | Ancient Dam’s moving ladder and The Backbone’s separate moving parts. |
| 7 | 12 | 12 | The Nursery’s northwest sausage. Wobblecliff’s sliding arm. God Pillar’s exposed water holes. |

Across the 70 files there are changes to 65 terrain lists, 35 grill lists, 30 wall lists, 36 ladder lists, six fence lists and 12 sets of moving structures. Eleven player entries and 30 sausage lists differ. Categories overlap and some coordinate sets moved together when an origin was adjusted. The counts describe file differences. They do not express confidence.

## Inspect a board

In **Footage** select a title, then use **Opening**, **Later view** or **Return**. The jumps pause the recording and leave the played position unchanged. Opening seeks to a useful early view. Stephen may already have moved as entry particles clear. Later view selects a separate timestamp per board. Return seeks two seconds before the clip ends. Use the speed menu, playback controls and frame buttons to examine adjacent motion. The numbered replay buttons replace the current run with a reconstructed state. **Play from start** restores the opening.

For a direct comparison, select **84 · Wobblecliff** and load moves 9 and 10. The arm moves one tile west with the sausage. At move 22 the arm has moved back east while the sausage stays to the west. Compare moves 34 and 35 for the second panel. See the earlier and later frames before treating a single pose as a stationary position.

To import an individual layout, unzip the pack and choose its JSON under **Edit → Import**. Load it in version 0.13 for the revised platform contacts. Make a copy before exporting changes. Older state snapshots and action sequences can diverge. For attribution and experiment reproducibility, record the version and exact JSON used.

## Reading the ledger

Frame numbers are zero-based in the original 30 fps file. End frames are inclusive. All seconds use the movie clock. The two track columns identify the registration window, which can start before the sampled title or end before the departure effect. The clip columns cover the longer review sequence. Each note describes evidence and uncertainty specific to its board.

Positions use x/y/z with east, south and up positive. The player entry includes facing. Each sausage starts at the specified end and extends one cell along positive X or Y. A moving group may include surfaces, solid parts, grills and a ladder. A fixed wall and a raised surface have different collision behavior. There are 45 separately modeled groups in the late worlds.

## Evidence and reproducibility

The source is a 640 × 360 recording at 30 fps. The original motion pass followed 91,792 consecutive frames including travel between titles. For this review, the 70 clips preserve 66,611 frames of named runs at 448 × 252, approximately 37 minutes total. The intervening overworld travel, untitled ending and audio are excluded. Each clip was decoded and compared to the corresponding original frames at 80 × 45 in grayscale. Average absolute difference was 1.431 on a 0–255 scale. The largest single-frame mean was 8.453. These figures check timing and image integrity. A stationary scene can mask a shift of a frame.

The registration pass measured frame changes throughout each local window. It estimated camera displacement and scale at five-frame intervals from feature tracks, downweighting motion that disagreed with nearby background features. It used a perspective approximation to align the ground and corrected modest drift on apparent returns. The composites use every fifth registered pose plus early views and a late view. Moving objects may disappear in a median. A raised tile can project onto a different row. Long pans and scene changes reduce the accuracy of this method.

I visually compared selected aligned views, ordered sequences and additional close views for each puzzle. The program processed every frame. Individual frames were not all manually inspected. I used later exposures to trace boundaries and separate overlapping pieces, then compared them with the openings to estimate initial positions. The movie supplies neither hidden collision cells nor controller inputs. Where a surface remains hidden, its height, extent or connection may still be wrong.

To rerun the measurements from the source project, supply the original video. The compressed clips have a different resolution and time origin.

```sh
python -m pip install numpy opencv-python-headless
python tools/checkFootage.py movie.mp4
python tools/registerViews.py movie.mp4 views 20 40 79 84 86
```

Omit the numbers to process all 70 windows. Each numbered NPZ contains frame number, mean grayscale change and changed pixel count in `frames`. Its `poses` contains frame number, estimated x and y shifts, scale increment accumulated over the run and an approximate inlier count. JPEG suffixes identify the early views (`o`, `a`), median (`m`) and chronological strip (`s`). The overlaid grid is relative to the estimated camera position. The level JSON uses a separately chosen local origin.

## Remaining limits

* Cold Gate’s stack count, tall ladder rises and obscured base remain estimates. Apex has uncertain vertical distances. The Great Tower replay covers the initial split and separation of the lower rollers.
* The Decay, Split Face, The Backbone, Obscene Gesture, The Nursery, Mommy Swan and Plateau Ferry have more sausages in the draft after checking later views. The inner start in Mommy Swan is especially uncertain.
* The tree crossing in Obscene Gesture is possible under a simulator movement probe. Branch clearance, the exact near-bank height and the original crossing sequence need further evidence.
* Wobblecliff has a 40-input opening excerpt. Continuing south after the excerpt can sink the gray arm in the model while it stays visible in the recording. The underside, moving supports and hot corner need further work.
* The vertical lift in Loft of the Spirit and the tall table stack in God Pillar exceed the horizontal translation model. God Pillar’s eight three-by-three table footprints are separated by two rows of land along each side. Their final vertical arrangement is unresolved.
* Only Cove and Fallow Earth have complete replay comparisons in these six worlds. A valid opening and a passing movement test do not establish solvability or exact geometry. Keep provisional layouts separate from verified training benchmarks.
