# TAS review for Worlds 1?6

The original inputs win 58 of 74 levels, up from 41. World 7 is excluded. The regression cases in `tests/test_tas_regressions.py` validate each intermediate state and require a win on the final input.

## New wins

Level | Cause | Change
---|---|---
29 Cold Escarpment | Mechanics | Corrected how a turning fork transfers a load to a roller.
32 Cold Cliff | Mechanics | Allowed climbing from an intermediate rung above a roller.
36 Cold Ladder | Mechanics | Allowed stepping onto a roller in the descent path.
39 Cold Horizon | Mechanics | Allowed climbing from an intermediate rung above a roller.
42 Toad's Folly | Both | Realigned the northwest grill, bank and sausage. Corrected stack movement on ladders and skewering while carrying a load.
45 Crunchy Leaves | Layout | Corrected the row of the western tower and sausage.
47 The Gorge | Layout | Corrected the depth of the north bank.
48 Widow's Finger | Both | Shortened the east shelf and corrected stack separation during a skewer push.
49 Skeleton | Both | Corrected both banks, fork scraping and fork retention on grill recoil.
51 Land's End | Layout | Restored the west ladder.
53 Pressure Points | Layout | Corrected the depth of the north bank.
54 Open Baths | Both | Corrected the bath layout and how a loose fork rides a sliding sausage or drops from a rolling one.
55 Drumlin | Mechanics | Corrected loose fork skewering under a rider and recoil after a skewer is stripped.
56 Tarry Ridge | Layout | Restored three missing terrain tiles.
62 The Decay | Both | Moved the bridge and ladder one row closer, lowered the far bank and carried Stephen down with the settling span on move 68.
65 Rattlesnakes | Both | Corrected the rails and cooking when a moving grill makes contact. Hidden underside geometry remains inferred.
66 Sty | Layout | Separated the dock from the moving structure.

## Unresolved replays

These are observed failures, not confirmed causes. Move numbers are one-based. See `results/tas-check.json` for the states around each failure.

Level | Move | Result
---|---|---
20 The Great Tower | 101/174 | No footing at (-9, -1, 1)
30 Cold Frustration | 52/167 | No footing at (6, 1, 1)
38 Cold Terrace | 104/152 | Roll blocked · Sausage blocked by solid terrain at (6, 2, 0). No clear step off.
41 Wretch's Retreat | 136/136 | Inputs ended with 6/8 sides cooked, puzzle still active
57 Rough View | 24/190 | Roll blocked · Sausage blocked by solid terrain at (3, 0, 2). No clear step off.
61 Folklore | 25/364 | Sausage lost
63 The Splitting Bough | 65/119 | Fork blocked by solid terrain at (3, -3, 0)
64 Captive Hydra | 27/164 | Structure caught on land
67 Split Face | 10/104 | Sausage lost
68 Four-faced Liar | 34/182 | No footing at (-7, 0, 0)
69 Suspension Bridge | 26/231 | Fork blocked by solid terrain at (2, -1, 0)
70 Curious Dragons | 12/255 | Structure caught on land
71 Ancient Dam | 6/248 | Fork blocked by solid terrain at (-2, -2, 0)
72 Apex | 38/244 | Fork blocked by solid terrain at (2, -2, 7)
73 The Stone Tree | 21/216 | Player blocked by solid terrain at (1, -4, 0)
74 The Backbone | 9/188 | No footing at (-4, 2, 0)
