# At this size, what sets the limit first?

Everybody says blade mass. Gravity grows with the cube of the diameter, strength with less, and edgewise fatigue at the blade root ends the growth. This page tests that on the 15 MW machine, sized from 120 to 340 m.

Status: **run and answered, with ten blade shapes: no, it is not the blade's weight. At 242 m it is a thin ring of tower steel in a turning gust. Once that is mended, growing brings the main bearing first.**

## The prediction, 2026-12-24 02:24 UTC

Written after one run at the reference diameter, 241.94 m (`analysis/edge/baseline.json`), and hand scaling. No other diameter has been run. A utilisation is load times its factor over strength over its factor; for fatigue it is how much the load could be multiplied by, turned upside down, before 25 years use up the life. 1.0 is the limit.

Pure similarity: every length grows with the diameter, tip speed and power per area stay, the sea and the air stay as they are.

| Rank | Limit | At 242 m | How I expect it to scale | Diameter where it reaches 1.0 |
|---|---|---|---|---|
| 1 | Root studs, M48, load share 0.25 | 2.35 | close to diameter^0.8, weight in it | below 120 m |
| 2 | Main bearings as drawn, 1.2 m apart | 1.91 | diameter^0.3 | below 120 m |
| 3 | Pile weld at the mudline | 1.41 | flat below 242 m, then up as the tower's own beat falls onto the waves; peak near 320 m at about 2 | below 120 m |
| 4 | Leading edge rain erosion | 1.26 in speed, 8 repairs in 25 years | does not care about size, only tip speed | over at every size |
| 5 | Spar cap strain in a gust that turns | 1.16 | flat within 5% | over at every size |
| 6 | Blade root on a road, 4.4 m | 1.18 | diameter | 205 m |
| 7 | Tower base weld | 0.86 | up with the same wave beat | 265 m |
| 8 | **Trailing edge at the widest chord, gravity and wind** | 0.91 | diameter^0.8 | **270 m** |
| 9 | Crane hook height | 0.86 | diameter, half | 290 m |
| 10 | Crane lift of the nacelle | 0.41 | diameter^3 | 325 m |
| 11 | Tip to tower gap | 0.95 | nearly flat, own weight adds a little | 340 m or never |
| 12 | Flutter, needs 1.2 times rated speed | 0.83 | flat | never |
| 13 | Tower between once and three times a turn | 0.80 | flat | never |
| 14 | Pitch bearing pressed flat, worst gust | 0.75 | flat, a little up | never |
| 15 | Flapwise strength at the root | 0.37 | flat | never |
| 16 | Pitch bearing wear by small moves | 0.31 | up, big rotors make fewer long sweeps | never, 0.5 at 340 m |
| 17 | **Edgewise gravity fatigue of the root laminate** | 0.25 | diameter^0.8 | **never; about 1,000 m if carried on** |
| 18 | Parked blades shaking in a storm from the side | far over without power to yaw, damped within 8 degrees of the wind | flat | depends on power to yaw, not on size |

**The three claims I stand on**

1. The thing everybody says is wrong in place, right in kind. Gravity does eat the blade, but at the trailing edge near the widest chord, not at the root. The root laminate has three quarters of its life margin left at 242 m and is still under 0.4 at 340 m.
2. Most limits that are over at 340 m were already over at 120 m. They are choices in the drawing (bearing spacing, bolts, coating, carbon thickness), not walls that come with size.
3. After one honest design change for each limit, the first that size itself brings is not in the blade. It is the tower and pile: their own beat falls as the machine grows, the waves do not follow, and somewhere between 290 and 330 m the two meet.

**With design changes I expect**

- Carbon 25% thicker clears the spar cap and buys the gap; blade mass up by less than 10%.
- Trailing edge glass half as thick again moves its limit past 340 m.
- Root 15% larger with twice the studs does not clear the studs with the 0.25 load share. It needs a joint with a load share near 0.1.
- Nothing in the list clears the pile by scaling. It needs more steel than similarity gives.

**What would prove me wrong**

- Root laminate above 0.6 anywhere up to 340 m, or above the trailing edge anywhere: claim 1 falls.
- Trailing edge under 1.0 at 340 m, or over 1.0 below 230 m: the 270 m is wrong.
- Tip gap changing by more than 15% between 120 and 340 m: the hand rule that it does not care about size is wrong.
- Pile and tower falling with size past 242 m instead of rising: claim 3 falls.
- Any ranking that flips when an uncertain input moves inside its own range: then that ranking does not count.

**Weak inputs behind it.** Laminate fatigue slope 10 and factor 1.8; the share of the outside load a stud feels; the bearing rating, computed from the space it has, not from a maker; coating strength at 95 m/s; clamped pile foot; waves always in line with the wind.

## A second prediction, with the weights we drew, 2026-12-24 03:55 UTC

The first prediction and all sizes run so far use the published weights. Our own drawings weigh more. The hub side is 291 t. The simulation deck says 69 t for it and the report 190 t. Everything on top of the tower is 1,236 t against 948 t (fault F01 in `faults.md`).
This is written before any run of ours with `masses: 'as_built'`. Three numbers were already known when it was written:

- The front main bearing carries 16.0 MN in place of 8.6 (the physicist's note).
- The tower swings at 0.151 Hz in place of 0.172, clamped (the skeptic's sum).
- With the hub as drawn, and nothing else changed, the bearing pair lasts 12.4 years at 242 m (`analysis/life/main_bearing.json`).

The rest is hand scaling. "Over from" means the utilisation passes 1.0 there.

| Limit | At 242 m, published | At 242 m, as built | Crossing, published | Crossing, as built | Why |
|---|---|---|---|---|---|
| Main bearings, two tapered rows | 1.0 with a 190 t hub | 1.25 | about 240 m | **about 185 m** | load goes with the hub, life with the 10/3 power |
| Trailing edge at the widest chord | 0.90 | 0.92 | 273 m | 262 m | laminate 3% heavier |
| Crane lift of the nacelle | 0.41 | 0.58 | 326 m | **290 m** | 1,012 t in place of 714 t, cube of the diameter |
| Crane hook height | 0.86 | 0.86 | 285 m | 285 m | height does not weigh |
| Tower beat against once a turn | 0.73 | 0.84 | over below 162 m | over below **205 m** | a heavier top swings slower, and small rotors turn faster |
| Tower beat against the passing blades | 0.83 | 0.73 | never | never | the same change helps here |
| Pile weld, waves in line | 1.0 | 1.12 | falls with size | flat above 242 m | the beat moves towards the waves |
| Pile weld, waves from the side | 0.46 | 0.65 | falls with size | flat above 242 m | same |
| Root laminate, root studs, tip gap, flutter, erosion, road | | within 3% | no change | no change | they do not see the hub |

**What I stand on**

1. The order changes. With published weights the trailing edge is the first wall that size itself brings, near 273 m. With real weights the main bearing comes first, about 80 m of diameter earlier.
2. The chain runs through the hub. A hub heavy enough to live kills the bearing behind it and softens the tower under it. Blade mass, the thing everybody names, adds 3%.
3. The trailing edge stays first inside the blade.

**What would prove it wrong:** the bearing crossing above 220 m, the trailing edge moving by more than 20 m, or the pile falling with size as fast as it does with published weights.

## The result, 2026-12-24 07:20 UTC

**What sets the limit first at this size, and is it the thing everybody says it is?**

No. At 242 m the worst part is a ring of tower steel 21 mm thick, 119 m above the sea. It folds when a gust swings the wind round, at 2.0 times its limit with the published weights and 2.5 times with the weights we drew. The blade's own weight reaches its limit at 255 to 269 m, at the trailing edge near the widest chord, and the root laminate that everybody names is at a quarter of its limit here and a third at 340 m.

In our redrawn machine, with that ring thicker, the first wall that size brings is the main bearing, at 234 m with the stronger blade and at 253 m without it. The hub is what it carries.

Every number below is computed with the team model, ten blade shapes, 57 runs a machine (33 of ordinary wind in three seeds, 24 of gusts, rough wind and storm), at 120, 180, 242, 300 and 340 m for three states of the machine. The first full run used eight shapes; what moved stands further down. Files: `analysis/edge/sizes.csv`, `crossings.csv`, `ranges.csv`, `order.csv`, picture `analysis/edge/sizes.svg`.

### The order at four sizes

Plain copies of the machine at constant tip speed. The number is the utilisation, 1.0 is the limit.

With the weights we drew, on the published tower and pile standing in sand:

| Place | 180 m | 242 m | 300 m | 340 m |
|---|---|---|---|---|
| worst | pile weld, waves ahead 2.4 | tower shell 2.5 | tower shell 3.0 | tower shell 3.3 |
| second | pile weld, side waves 2.1 | pile weld, side waves 1.6 | root on a road 1.5 | crane lift 1.7 |
| third | tower shell 1.6 | pile weld, waves ahead 1.5 | rain 1.26 | root on a road 1.7 |
| fourth | tower base weld 1.6 | rain 1.26 | pile weld, side waves 1.2 | main bearings 1.28 |
| fifth | rain 1.26 | root on a road 1.2 | crane lift 1.2 | rain 1.26 |
| sixth | tower beat, once a turn 1.2 | tower beat, once a turn 1.03 | pile weld, waves ahead 1.2 | trailing edge 1.25 |
| seventh | spar cap 0.9 | tower base weld 0.98 | main bearings 1.15 | crane height 1.2 |
| eighth | trailing edge 0.8 | main bearings 0.97, trailing edge 0.97 | trailing edge 1.1 | pile weld, waves ahead 1.1 |

With the published weights:

| Place | 180 m | 242 m | 300 m | 340 m |
|---|---|---|---|---|
| worst | pile weld, side waves 2.0 | tower shell 2.0 | tower shell 2.3 | tower shell 2.5 |
| second | pile weld, waves ahead 1.9 | pile weld, side waves 1.6 | root on a road 1.5 | root on a road 1.7 |
| third | rain 1.26 | pile weld, waves ahead 1.4 | pile weld, side waves 1.4 | rain 1.26 |
| fourth | tower base weld 1.2 | rain 1.26 | rain 1.26 | both pile welds 1.2, trailing edge 1.2 |
| fifth | tower shell 1.0 | root on a road 1.2 | pile weld, waves ahead 1.2 | crane height 1.2 |
| sixth | tower beat, once a turn 0.9 | trailing edge 0.93 | trailing edge 1.1 | crane lift 1.1 |
| seventh | spar cap 0.9 | spar cap 0.9 | crane height 1.05 | main bearings 1.0 |

"Main bearings" are the two rows we drew last, 36 MN each. The first rows we drew, 26.75 MN, are over from 233 m with published weights and from 170 m with ours. The pair in the 2020 report is over at every size, 2.8 to 4.7. The road only matters on land, and a blade this long leaves by ship.

A small copy does not fold at the same ring. At 120 and 180 m the foot goes first, in the gust that comes and goes without turning; from 242 m up it is the thin ring near the top in the gust that turns. So the line for the tower shell dips near 180 m.

### How sure the order is

I drew every uncertain input at once, 20,000 times: strengths, slopes, ratings, damping, the size of the fatigue loads (`analysis/edge/order.mjs`). The ranges are partly our own guesses, so read these as "how much our doubt can shuffle", not as odds.

| What I say | Holds in |
|---|---|
| At 300 and 340 m the tower shell is the worst part | 100 and 99 of 100 draws with the drawn weights, 87 and 94 with the published |
| At 242 m the tower shell is the worst part | 89 drawn, 51 published; the side wave weld takes nearly all the rest |
| The trailing edge is over at 300 m | 67 drawn, 60 published |
| Road and crane left out, the first limit that growing brings is the main bearing, drawn weights | 57 of 100, between 213 and 279 m. The trailing edge has 31, the tower shell 11 |
| The same with published weights: the trailing edge | 49 of 100, between 212 and 318 m. The tower shell has 30, the main bearing 13 |

The head of the list is firm: at this size it is the tower shell. What growing brings first is **not** firm. With published weights it is a toss between the trailing edge and the tower shell; with real weights the main bearing leads, and the trailing edge is close behind. From third to ninth place the parts trade seats: at 300 m with drawn weights the trailing edge can stand anywhere from third to twelfth. A ranking inside that group does not count.

### After one design change for each limit

Drawn weights, carbon 25 percent thicker, trailing edge glass half as thick again, root 15 percent wider, and the tower and pile that the support designer drew for them, with the damper swinging.

| Limit | At 242 m before | At 242 m after | Over from, before | Over from, after |
|---|---|---|---|---|
| Tower shell in the turning gust | 2.5 | 0.91 | every size | **284 m** |
| Main bearings, 36 MN rows | 0.97 | 1.03 | 253 m | **234 m** |
| Trailing edge | 0.97 | 0.85 | 255 m | 296 m |
| Pile weld, waves ahead | 1.5 | 0.99 | every size | under at every size, by a hair |
| Pile weld, side waves | 1.6 | 0.61 | below 318 m | never |
| Tower base weld | 0.98 | 0.60 | below 239 m | never |
| Tower beat, once a turn | 1.03 | 0.85 | below 262 m | never |
| Spar cap in the gust | 0.88 | 0.75 | never | never |
| Crane height, crane lift | 0.86, 0.62 | the same | 285 m | 285 m |
| Rain | 1.26 | 1.26 | every size | every size |

A cure in one place costs in another. The thicker blade weighs 15 percent more (cap 5, trailing edge 4, root 6), and that is what pulls the bearing from 253 down to 234 m. The steel of tower and pile goes from 1,923 t to 2,942 t at this size. In the machine we present, which has the new tower but not the heavier blade, the bearing stands at 0.97 and the trailing edge at 0.96.

So the walls that size really brings, once each part has been mended once, stand close together: bearing 234 m, tower shell 284 m, crane 285 m, trailing edge 296 m. For this machine the inputs were not varied, so do not read an order into the last three.

### One weld, three lives

The weld at the seabed carries three different lives in this project. Same place, same curve (DNV-RP-C203, D in sea water), same thickness rule, same factor of 3. Only the load differs. `analysis/life/pile_weld.csv` has the sums.

<!-- pile table, analysis/edge/pile_words.py -->

| Whose sum | Its load | Published pile, 55.3 mm | Corrected pile, 83.5 mm |
|---|---|---|---|
| the support designer | wind from the 22 MW report brought down to this size, wave damage added on top | 7.5 years | 34 years |
| the life engineer (this page) | wind and waves run together in the team model | 5.0 years (225 MNm) | 30 years (216 MNm) |
| the same cycles at the size OpenFAST gives | stretched to OpenFAST's load, one wind seed | 2.0 years (274 MNm) | 11 years (263 MNm) |
| waves from the side, this page | wave spectrum on the sway of tower and pile | 2.9 years | 600 years |

<!-- end -->

MNm is the swing at the seabed that does the same damage in ten million turns. The step from 7.5 to 5 years is how wind and waves are joined: the support designer adds two damages, we run both at once and the tower answers to the sum. OpenFAST swings more still, so the honest reading of the published pile is 2 to 8 years, and of the thick one 11 to 34.

The 151 and 170 years on the page belong to something else: the bolts of the flanges.

### The first prediction beside the result (published weights)

| Limit | Predicted crossing | Found | Range over the inputs | Verdict |
|---|---|---|---|---|
| Root studs | below 120 m | under 1.0 to 340 m | from 310 m, or never | wrong: the joint was redrawn and the bolt rule replaced |
| Main bearings as published | below 120 m | below 120 m | same | right |
| Pile weld, waves ahead | below 120 m, rising past 242 m | over at every size, **falling** | every size, or below 292 m | wrong way |
| Rain | every size | every size | same | right, it does not see size |
| Spar cap in the gust | over at every size, 1.16 | 0.85 to 0.93 | from 322 m, or never | wrong: the blade twists out of the gust, and the strength factor was 2.43, not 2.2 |
| Root on a road | 205 m | 207 m | same | right, a sum not a test |
| Tower base weld | 265 m | over only below 215 m | below 184 to below 233 m | wrong way |
| **Trailing edge** | **270 m** | **269 m** | 208 m to never | right, and partly luck: the range is wide |
| Crane height, crane lift | 290 m, 325 m | 285 m, 326 m | same | right, sums |
| Tip to tower gap | never | never, 0.75 to 0.89 | same | crossing right, but it moves 17 percent with size, and I had said 15 would sink the hand rule: the hand rule falls |
| Flutter, pitch bearing, root strength | never | never | flutter is not sure, the published answers disagree; pitch bearing from 313 m at the worst end | right |
| Tower beat | never | over below 162 m | same | wrong for small machines |
| Root laminate, own weight | never, under 0.4 at 340 m | never, 0.35 | never | right |
| Tower shell in a turning gust | not on my list | over from 180 m, and at 120 m | every size to from 220 m | **missed altogether, and it is the worst part** |

**The three claims**

1. *Gravity eats the blade at the trailing edge, not at the root.* Holds. Root laminate 0.26 at 242 m and 0.35 at 340 m; trailing edge 0.93 and 1.21.
2. *Most limits that are over at 340 m were already over at 120 m.* Falls. Of nine over at 340 m, five are over at 120 m (published bearings, both pile welds, rain, tower shell) and four came with size (trailing edge, crane height, crane lift and, just, the bearings we drew), not counting the road. That is half, not most.
3. *After design changes the first wall is tower and pile, because their beat falls onto the waves.* Falls. The welds get easier with size, because steel grows with the cube and the sea does not grow at all. After the changes the main bearing comes first, at 234 m, and the tower shell at 284 m.

### The second prediction beside the result (weights as drawn)

| Limit | Predicted crossing | Found | Verdict |
|---|---|---|---|
| Main bearings, the rows drawn when it was written (26.75 MN) | 185 m, about 55 m earlier than published | 170 m, 63 m earlier than published (233 m) | right in kind, too timid |
| Trailing edge | 262 m | 255 m | inside the 20 m I allowed |
| Crane lift | 290 m | 285 m | right, a sum |
| Tower beat, once a turn | below 205 m | below 262 m | **wrong**: I had clamped the pile, the run stands it in sand |
| Pile weld, waves ahead | flat above 242 m | falls 23 percent to 340 m; with published weights it falls 13 | **wrong** |
| Pile weld, side waves | 40 percent worse at 242 m | 2 percent better | **wrong**: a heavier top swings slower but is also harder to shake |

The main point of it holds: with the real hub the bearing comes before the trailing edge.

### What moved from eight blade shapes to ten

At 242 m and up nearly nothing: every limit over 0.8 moved by less than 7 percent with published weights, except the bearings, which were redrawn. Below 200 m the tower moved a lot: the foot weld went from 1.4 to 2.1 at 120 m, the pile weld from 2.3 to 3.2, and the size below which the foot weld is over from 171 to 215 m. With the drawn weights the once a turn beat went from 0.91 to 1.03 at 242 m, because that machine now stands in sand with its decks and cables hung in the tower. The answer did not change, the third place did. The older tables stay as `analysis/edge/runs/fourth_pass_*.csv`.

### What is new, and how far I looked

Not new: that the trailing edge goes before the root. ECN found it for a 20 MW machine in 2011 (ECN-E--11-017, p. 41, about 20 percent short at the largest chord), and Sandia for its 100 m blade (SNL100-03, 0.3 to 352 years). Not new either: that the 15 MW blade has weak places. Scott and others (2022) report small compressive fibre failures in the spar cap and skin buckling, in some cases at under 3 percent of the design load.

I looked in the reports of the 15 MW and 22 MW reference machines, UPWIND and ECN 20 MW, Sandia's 100 m blade series, Ashuri 2016, Sieros 2012, Yao 2022, Mehta 2024 and Scott 2022, and in the two search notes of teammates (`knowledge/edge-search-structures.md`, `knowledge/edge-search-machinery.md`). Kolios and others (2026) rank failure modes of a large blade; I could read only an excerpt, because the full text was closed to us. I found nobody who ranks tower shell, bearings, welds, rain, crane and blade together over size. That is "not found in these", not "never done", and I do not call it new.

### Two places where another method disagrees

- **Fatigue loads.** Over the life our swing at the tower foot is 22 percent smaller than OpenFAST's, at the seabed 13 percent smaller, at the blade root 2 to 5 percent apart. OpenFAST had one wind seed a speed. The welds are therefore worse than this page says, up to 1.3 times in load at the tower foot, and that is in the draws above.
- **The gust.** In the same turning gust the foot of the published tower bends with 438 MNm in our model and 461 in OpenFAST, whose blade cannot twist; the support designer sized with 461. With the drawn weights it is 518, with the new tower 547 (`analysis/edge/gust_foot.csv`). By hand from OpenFAST's moments the thin ring is at 1.9 times its limit, by a line between our foot and top moments 2.06, in the full run 2.01.

### What it takes to cure the worst part

The published shell above 15 m weighs 803 t. Raising each ring until it stands at its limit in the turning gust takes 127 t, a sixth more steel; without any safety factor it takes 12 t (`analysis/edge/shell_cure.csv`). So the tower is over its limit by a small margin in steel, though by a large one in stress.

### Mistakes made on the way

Until 04:20 our turning gust turned the wind two seconds before it rose, so the rotor never felt it, and the tower shell was missed. The first bearing sums had the wrong lever. The pile weld had a factor counted twice. The stud stress was a level read as a swing. A rule for small towers in the shared model hid that plain copies below 242 m are too soft. Each is fixed, and the older passes stay in `analysis/edge/runs/`.

### What this does not say

- It does not say 242 m is too large. Four of the five worst limits are cleared by thicker steel, a damper, other bearings or a slower tip in rain. They are choices in a drawing, and size makes each choice dearer.
- Buckling of the blade skin and lightning are not computed. Parked blades in a storm from the side depend on power to turn the nacelle, not on size, and the codes disagree there.
- The bearing rows are ours, and so is their rating. A maker's rating for a ring of 3.4 m is not on file. Between 31 and 40 MN the crossing moves from 211 to 285 m.
- The 77.4 GWh a year printed in the report fits a windier site than the one it names. That is our inference from the arithmetic, the report does not say so. The lives here use the wind the report names.

### The one measurement that would settle the rest

A fatigue test of the trailing edge glass at a million cycles and more, on the thick laminate as built. The slope between 9 and 12 alone moves that wall from about 210 m to never, further than everything else together. For the tower shell it would be a measured roundness of the finished rings; for the bearing, a maker's rating.
