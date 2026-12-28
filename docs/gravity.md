# Platform gravity in Worlds 6 and 7

The rule that an unsupported platform should sink comes from player feedback. The contact model below is an implementation hypothesis. The transfer in the Sea Dragon excerpt has a video checkpoint. The deliberate failures below are simulator tests.

## Try it

* **60 · Sea Dragon**. From the opening press Up, Up, Left, Left. The moving structure outruns its only roller and sinks. Press Z to restore it. For comparison, load the 1921.96 s checkpoint from Footage and press Up. The post reaches the next roller and stays up.
* **86 · God Pillar**. From the opening use `SEWWWWWWNWWWSENEWNW` in compass directions in 0.13. One of the eight tables sinks. The other seven retain their own support. Use the arrow keys with the default camera.

## Transition model

On reset and after each complete move or turn, the Python engine traces support up from fixed surfaces and wall tops. A solid foot can rest on land. A grounded sausage or loose fork can support a contact one voxel higher. Either grounded end holds a sausage up. A held or head-carried sausage depends on Stephen's footing. One grounded contact anywhere holds the entire assembly up. The engine repeats the check until it finds no additional grounded objects. Side contact and cargo resting exclusively on its own raft do not establish support.

In Apex and The Backbone, the marked single cubes first drop vertically to the next support, including a fork directly underneath. See the [World 6 review](world6.md). Every remaining unsupported group sinks together with its attached grills, posts, and ladder. Surviving loads settle under normal gravity. Losing an empty platform lets play continue. Losing Stephen or a sausage ends play. An input blocked by collision rolls back all tentative movement. Undo and reset restore the group. Sunk groups retain their last coordinates for undo, replay and entity indexing. Their cells no longer interact with anything.

The level field `world` selects this behavior for 6 and 7, including older JSON with `kind` set to `floating`. Older boards and isolated labs retain their existing buoyancy settings. Old saves and replay positions can diverge. Start a new run for comparisons.

## Provisional contacts in 0.10

These historical coordinates were revised again for some boards in [0.13](fullRuns.md).

The v0.9 drafts below lacked a path to land at reset. These changes estimate occluded or misaligned contacts. The exact geometry needs further verification. All other draft files retain their previous positions.

| Board | Change in local coordinates |
| --- | --- |
| 63 · The Splitting Bough | Move the second sausage one tile west to (2, −1, 0) and extend the branch over its eastern half. |
| 65 · Rattlesnakes | Extend the dark hook onto the bank with a foot at (1, −5, 0). Its strip supports the roller under the pale bar. |
| 69 · Suspension Bridge | Align the two outer rollers with the beams at (0, −4, 0) and (6, −4, 0). |
| 76 · Shy Dragon | Add a lower contact at (1, −4, 1) above the first roller. |
| 77 · Lovers’ Sadness | Shift the center roller one tile south to (−3, 0, 0) beneath the tree. |
| 83 · Loft of the Spirit | Raise the shelf beneath the inner half to (−1, 1, 1). |
| 84 · Wobblecliff | Extend the near bank to (1, 0, 0) and add a foot at (2, −6, 0) beneath the far box. |
| 85 · Plateau Ferry | Extend the wooden arm over the middle roller at (−3, −4, 1). |

Complex joints, a whole structure dropping onto another floor, and mid-turn loss followed by renewed contact remain unverified. The model evaluates support after the whole input and sends ungrounded groups directly into the water.
