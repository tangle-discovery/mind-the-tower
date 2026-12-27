# Support structure: tower, transition piece, pile, and how it goes up

Everything here is built from `build/derived.json` and `design.json` by `python cad/support/build.py`. Nothing has been built or measured in steel. "Computed" means a hand sum or a solver run whose file is named.

**Read this first (27 December 2026).** These notes describe an earlier state of the support structure: a tower of 906 t, a pile with collar of 1,312 t, joints with 164 M80, 180 M72, 180 M64 and 156 M56. After they were written the walls were made thicker and the studs changed. Today's solids and lists have a tower of 1,362 t, a pile with collar of 1,951 t (`masses.json`), and 156 M80, 176 M72, 196, 172 and 148 M64 (`parts.csv`). The reasons and the three weak points below are still worth reading. The numbers are not today's. The upper ring of joint F2 in `step/` still has the 180 holes for M72 of the earlier state.

## Did real parts find a place where the reference is too light?

The prediction written down before the work was yes. It came true, but not everywhere.

| Part | Reference, t | Ours, t | What happened |
|---|---|---|---|
| Tower | 853 (with 7% for outfitting) | 906, or 931 with the sway damper | **Too light by 6 to 9%.** The bare shell agrees: 792 against 798. Flanges are 64 t and bolts 16 t: together more than the 56 t allowance, before a single platform. |
| Transition piece, equipment | 100 | 156 | **Too light by half.** The skirt is 55 t, the two flange rings 27 t, the anode cage 16 t. |
| Pile and transition piece together | 1310 | 1312 | **Agrees.** The 1310 already holds the 100 t and 7% for outfitting, and that spare covers the gap. |

The line for the pile agrees only while its walls stay as thin as published. See the first weak point.

## The three weakest points

1. **The pile wall is too thin.**
   - It is 10 m across and 55.5 mm thick at the mud line: diameter over wall 180. The usual limit for a hammered pile is 120.
   - It buckles at 114% of its strength in the extreme load (can MP-09, workmanship class B).
   - Waves from the side swing the tower with almost nothing to stop it. In 25 years that uses 2.15 lives of the ring weld at the mud line, or 6.5 with the factor of 3 for a weld nobody can reach. Sixteen of its 25 ring welds use more than one life.
   - The team's edge study, a different program with a different load model, reports 1.8 lives at the mud line.
   - A sway damper of 25 t brings the worst spot to 0.13 (0.38 with the factor). An 83.5 mm wall cures buckling and the ratio, and costs about 600 t.
   - Files: `analysis/support/waves.py`, `buckling.py`, `fixes.py`; `analysis/edge/baseline.json`.
2. **The base joint cannot stand a gap.**
   - 164 studs M80 are at 88% of strength. With perfect flanges fatigue uses 0.34 of a life by hand, 0.04 by the solver.
   - A gap of 0.34 mm (hand) or 0.61 mm (solver) over 30 degrees uses up the whole life. That is the thickness of a few sheets of paper on a ring 10 m across.
   - Rings made to the common 1.0 / 2.0 mm flatness rule: 27% of joints go over by the solver, nearly all by hand. Shims above 0.5 mm bring the solver's share to zero. The hand curve still fails 43%, so drawing S-101 asks for a shim above 0.34 mm.
   - The shell weld just above the flange is right at its limit, 1.00.
   - Files: `analysis/support/flange.py`, `segment_fe/`, `tolerances/support/flange_gap.py`.
3. **The first swing is slower than published.**
   - We get 0.1716 Hz with the foot held still and 0.1714 with the report's own soil springs, against 0.17 published. So the steel is right.
   - With springs from the newer sand method (PISA) it is 0.156 Hz. One rotor turn is 0.125 Hz, so 25% clear.
   - If scour digs a hole 1.3 diameters deep, 0.144 Hz: 15% clear. The curve is `analysis/support/scour_curve.csv`.
   - The damper's own mass is not in these numbers. It would take off about another 1%.

Also weak:

- **Upper tower buckling:** 108% at 106 m, or 177% at 119 m if a quarter of the base moment reaches the top. Which one is true depends on the gust runs, which are not on file. In steady wind at rated power the top moment pulls the other way from the base moment, 57 against 248 MN m, which eases these cans. The price is 2.5 t or 66 t of plate.
- **Pile flange F0:** 94% of strength, fatigue 0.80 of a life with no gap at all.
- **Scour rock:** stones of 0.75 m rock in the 50 year storm. Stones that never move need 1.6 m.
- **Turning gear:** one blade held level asks 21.0 MN m of a generator rated at 19.95. The line we were given said 19.7 against 19.8: it used the older, lighter blade. The strongest steady twist on the shaft comes while the machine is being built.

## Why a bolted flange under the transition piece

| Joint | For | Against |
|---|---|---|
| Plain grout | Forgives a crooked pile | In 2009 transition pieces began to slide down. About 600 turbines were hit. The rules had promised more grip than plain steel gives. [1, 2] |
| Grout with weld beads (shear keys) | The cure that came after [2] | About 24 h to set, and the beads are weld toes on the pile |
| Slip joint | No bolts, no grout | We hold no numbers for 10 m, so we could not check it |
| **Bolted flange (chosen)** | Can be seen, measured and pulled again | Needs flat rings and huge bolts. One guide calls M72 too small for the next turbines and doubts that today's flatness limits are strict enough. [3] Our sums say the same. |

A skirt hangs over the joint, sealed at its lower edge, with an airtight deck inside, 8.6 m above the joint.

1. Klose, Mittelstaedt, Mulve, ISOPE 2012, first page.
2. Schaumann, Boehm, Schuermann, Steel Construction 14 (2021), no. 2, fourth page of the article.
3. The Empire Engineering Guide to Offshore Wind Foundations, p. 21.

## What each part is

| Part | What it does |
|---|---|
| Four tower sections | Cans up to 3.25 m high, two long seams each, turned so no four plates meet |
| F0 to F5 | Six ring joints: 164 M80, 164 M80, 180 M72, 180 M64, 156 M56, 172 M48. Studs, two nuts, two washers, pulled with a hydraulic tensioner to 0.7 of yield |
| Door frame | 126 x 316 mm ring that puts back 1.6 times the steel cut out |
| Platforms, ladder, lift, cables, switchgear | One platform under each joint, at bolting height |
| Sway damper | 25 t of plate on 10 m rods under the top platform. Our addition. It moves about six times as far as the tower does, and its stops are not designed |
| Transition piece | Flange to flange, 10 m, with the work deck at 14.7 m, crane, stairs, boat landing, rest platform |
| Skirt, anode cage | Covers the joint; 48 aluminium anodes, about 200 kg each |
| Pile | 10 m across, 45 m in sand, thicker first 1.5 m as a driving shoe |
| Cable entry | Through a hole in the pile wall, with a bend guard. No outside J-tubes |
| Rock | Filter layer before the pile, armour after the cable |
| Tensioner, blade yoke | `tools.glb` and nodes in `support.glb`. The tensioner clears the shell by 8 mm |

## Going up

`build.json` has 26 steps in order. The turbine ship needs 57.6 h for one machine if the weather never stops it.

- **Tallest lift:** nacelle with hub, 742 t, hook 154 m above deck. The tallest crane sheet we read gives 162.5. Its load at 35 m reach is not on file, so this lift is not proven.
- **Tightest fit:** a blade. 144 studs of M48 in 52 mm holes leave about 0.4 mm after shop errors. The hub sways 211 mm each way in 1 m waves at 7.9 s, and 416 mm at 6 s. Short waves are worse, because the bare tower swings once in about 5.7 s. The two people in the hub feel the floor tilt about 1.5 degrees to one side and then the other, or 2.9 in the short waves.
- **Wind on the bare tower:** it starts to swing across the wind at 13.4 m/s on the pile. On the quay, 26.6 m/s.

## What we do not know

- **Loads:** the 415 MN m at the tower base is read off a figure in the 2020 report. Fatigue moments are scaled from the 22 MW report. The team's OpenFAST runs on file (`analysis/loads/design_loads.json`) are steady wind only, with 248 MN m at the base. They cannot replace either number until the gust and turbulence runs are in.
- **From memory, not opened:** the formulas of EN 1993-1-6 and 1-9, the weld curve of DNV-RP-C203, the flange fatigue curve of Schmidt and Neuper, bolt and washer sizes, anode rates, and scour depth of 1.3 diameters. Someone must check them against the books.
- **Assumed:** crane motion, crew sizes, hours marked assumed in `build.json`, dense sand all the way down.
- **Tower top:** the nacelle and the tower agree on 172 M48 on 6301 mm. The nacelle file still says 120 mm thick; use 140. The thin ring carries 113.6 MN m against 113.1 asked, the thick one 128.3. OpenFAST gives 68.5 there in plain steady wind, which backs the hand sum of 68.1 for dead weight; the nacelle's first 120 bolts carried 60.5.

## Rebuild and move the dials

| Command | What it makes |
|---|---|
| `python cad/support/build.py` | Everything |
| `python cad/support/build.py --glb` | Page model only |
| `bash cad/support/test_dials.sh` | Rebuilds a 120 m rotor on a 90 m tower and a 260 m rotor, in temporary copies |
| `python drawings/support/sheets.py` | Four shop drawings, with a DXF of the flange |

Both dial settings rebuild. That does not make them good machines: the build prints a WARNING line for every part over its limit, and both have some.
