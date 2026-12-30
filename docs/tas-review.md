# TAS review for Worlds 1?7

All 86 replays win on their final move. The [checker report](../results/tas-check.json) records the results. The [regression tests](../tests/test_tas_regressions.py) also validate all 11,832 intermediate and final states.

## Input counts

The [count audit](tas-counts.csv) compares the supplied totals with the recorded puzzle intervals and the moves passed to the checker. The timed intervals match 65 supplied counts, including every World 7 level. The other 21 differ. The checker omits an opening move followed immediately by Undo where present. No padding or truncation was used to force a match.

The numbered demos for The Great Tower, Cold Finger and Pressure Points differ from the timed recording. The importer uses the timed intervals for these three because they match the supplied totals of 238, 138 and 189. The original demos are preserved.

## Diagnoses

The table covers the 45 failures from the initial campaign review, including World 7. Passing a replay confirms its route. Hidden supports, unused shoreline and some heights remain estimates. See the [layout audit](audit16.csv) for details.

Level | Cause | Change
---|---|---
20 The Great Tower | Mechanics and replay | Used the timed solution and corrected how counter-rotating rollers carry crosswise loads.
29 Cold Escarpment | Mechanics | Corrected how a turning fork transfers a load to a roller.
30 Cold Frustration | Both | Raised the opening plate and ladder and prevented a second translation of a load picked up during recoil.
32 Cold Cliff | Mechanics | Allowed climbing from an intermediate rung above a roller.
36 Cold Ladder | Mechanics | Allowed stepping onto a roller in the descent path.
38 Cold Terrace | Mechanics | The fork slips out from under the load during a turn.
39 Cold Horizon | Mechanics | Allowed climbing from an intermediate rung above a roller.
41 Wretch's Retreat | Mechanics | The turning fork clears an overhang and catches a falling roller.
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
57 Rough View | Layout | Restored the gap between towers and corrected ladder and grill offsets.
61 Folklore | Both | Moved the central grill island and coupled rafts through a shared trapped roller.
62 The Decay | Both | Moved the bridge and ladder one row closer, lowered the far bank and carried Stephen down with the settling span on move 68.
63 The Splitting Bough | Mechanics | A fork turning into a fixed post drives the raft back.
64 Captive Hydra | Both | Restored the rear shelf and bridge and limited the travel of a braced roller.
65 Rattlesnakes | Both | Corrected the rails and cooking when a moving grill makes contact. Hidden underside geometry remains inferred.
66 Sty | Layout | Separated the dock from the moving structure.
67 Split Face | Both | Split the caps and corrected support and settling on the piers.
68 Four-faced Liar | Layout | Rebuilt the elevated cross, ladder and checkerboard island.
69 Suspension Bridge | Both | Corrected the far bank and allowed rollers to slide under a braced span.
70 Curious Dragons | Both | Adjusted terraces and allowed the upper structure to ride the lower one.
71 Ancient Dam | Both | Restored the submerged cradle and west ladder. The first climb lifts the gate and roller, then the fork pulls both onto the bank.
72 Apex | Both | Added the summit beam and corrected support transfers between rollers, head and fork.
73 The Stone Tree | Both | Restored the ladder crossings and grill. Corrected partial turns against a blocked roller.
74 The Backbone | Both | Corrected the landings and ladder height. The cube follows a translating fork and falls on a turn.
75 Baby Swan | Layout | Restored the hull, western ladder pair and grill offset.
76 Shy Dragon | Both | Restored the stacked links and square deck. A stationary platform can support a load as the roller leaves.
77 Lovers' Sadness | Layout | Widened the west bank and restored the square grill and both tree crosses.
78 Dragonclaw | Layout | Rebuilt the T-shaped span, stepping stones and west grill.
79 Obscene Gesture | Layout | Corrected the raised spine, two climbs and northern grill.
80 The Nursery | Both | Interlocking arms travel up the ladder together. Corrected the comb grill and northwest island.
81 Canal | Both | Rebuilt the raised bank and paired rafts. A hull resting on land lets a second deck slide beneath it.
82 Mommy Swan | Both | Removed a duplicate roller and modeled the fork-supported load and two successive drops.
83 Loft of the Spirit | Both | Corrected the stairs, wall and L-shaped grill. The second ascent carries the deck overhead.
84 Wobblecliff | Both | The grill moves independently and falls onto the lower support. A ridden roller slides out under the slab. The final dock is inferred from the exit sequence.
85 Plateau Ferry | Both | Rebuilt both ferries. A roller carried by the deck also moves the link above it. The wooden cap settles twice.
86 God Pillar | Both | Each table has ladders only at the left and right ends of its front and back faces. The fork lifts and transfers the tables. The rear wall aligns the upper seven while the bottom one straddles the shore. The summit height is inferred.
