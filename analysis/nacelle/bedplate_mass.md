# The bedplate that flattens

**The published bedplate of the 15 MW reference is a bent tube with a 50 mm wall. Hang the reference's own machine on it, without any wind, and our shell model reads 428 MPa. A beam sum for the same place says 136. The report allows itself 200, and that in the worst gust.** The tube goes oval: at the mouth it loses 47 mm of height and gains 52 mm of width on 2437. A beam has no word for that.

**A second reader inside the team took this number apart afterwards** (`faults.md`, F35). The model leaves out a flange of 3.9 t near the mouth; with it the same shells read 258 MPa. It also takes the foot as rock; on the reference tower with the foot ring as drawn they read 507. So the published tube stands somewhere between 250 and 500 MPa at rest, depending on two ends nobody has drawn. Over 200 it is in every case tried.

![The published elbow at rest](bedplate/oval.svg)

![Stress along the elbow](bedplate/along.svg)

The blue line is the proof. It is the same shell, the same load, the same wall, only every section is held round by weightless discs. The peak drops to 152 MPa and sits on the beam sum. So the difference is not a modelling accident at a flange. It is the flattening and nothing else.

## What was put in
- **Shape.** Centre line a quarter ellipse, 5 m by 4.875 m; 6.5 m across at the tower, 2.2 m at the nose; wall 50 mm. Table 5-3 on page 28 and section 5.4 on page 27 of the report (NREL/TP-5000-75698, 2020). The taper between the two ends is not in the report. It is taken from the program that sized it, WISDEM, `drivetrainse/layout.py`: diameter = sqrt((6.5 cos a)^2 + (2.2 sin a)^2).
- **Mass.** The report prints 70.3 t (page 28). The later tabular file prints 42.3 t for the same wall. Our tube weighs 43.6 t, so the later figure is the one that belongs to 50 mm.
- **Load.** Blades, hub, shaft, bearings, generator, brake and nose, 754 t, each at its own place from the mass table of the tabular file; 24.8 MNm at the nose flange. Plus the tube's own weight. The reference's own light hub, not ours, which is four times as heavy.
- **Support.** Foot held all round, as if the yaw bearing were rock. That is kind to it.
- **Steel.** The report does not name one. The data file says `steel_drive`, ASTM 4140, yield 485 MPa. That is a forging steel; plate of 50 mm for welding would be S355 with 335 (EN 10025).
- **Mesh.** 8 node shells in CalculiX, linear. Peak at rest 429 MPa with 7,584 nodes, 430 with 16,560, 428 with 28,992. In the gust 1597, 1595, 1596.

## Four ways to read one tube, dead weight only

| method | peak, MPa | from |
|---|---|---|
| straight beam, M / (pi r^2 t) | 148 | by hand |
| the check in today's WISDEM | 160 | our replay of `drive_structure.py`: curved beam, outer fibre only |
| hand formula for a curved tube between two flanges | 450 | beam x 1.8 / h^(1/3), h = 0.16 at the peak |
| the same for an endless bend | 825 | beam x 1.8 / h^(2/3) |
| our shells | 428 | `elbow.py` |

h = wall x bend radius / tube radius squared. Theodor von Karman explained the flattening in 1911 (Zeitschrift des VDI 55, pages 1889 to 1895). R. A. Clark and E. Reissner gave the short formula in 1951 (Bending of Curved Tubes, Advances in Applied Mechanics 2, pages 93 to 122). We have not held either paper; both are cited in the report we did open: Rodabaugh, Iskander and Moore, End Effects on Elbows Subjected to Moment Loadings, ORNL/Sub-2913/7, 1978. Its page 3: "This difference between a curved pipe and a curved beam is due to distortions in the plane of the cross section." The milder power for flanges at both ends is the correction of the piping code ASME B31.3, table D300, as quoted by others; the code itself was not opened.

**Is our shell model any good?** Put to a plain 90 degree pipe bend with h = 0.1, it gives a stress factor of 9.20; page 2 of the same Oak Ridge report has 1.95 / h^(2/3) = 9.05. It gives a flexibility of 15.0; theory without ends says 16.5, and the report's page 22, with pipe on both ends, 13.0.

## A real elbow would have stiffeners. Would they save it?
The report draws none and names none. We assumed a 100 mm ring at the nose flange, open in the middle. Kinder guesses:

| what is inside | mass, t | peak at rest, MPa | mouth height / width, mm | flange drops, mm | peak in our gust, MPa | fatigue sum, 25 years |
|---|---|---|---|---|---|---|
| nothing, as published | 44 | 429 | -47 / +52 | 22 | 1597 | 11 600 |
| a full plate over the nose mouth | 44 | 368 | -24 / +32 | 16 | 1420 | 7 360 |
| one full bulkhead, 50 mm, in the middle | 51 | 246 | -22 / +24 | 9 | 993 | 6 030 |
| three ring frames, 350 x 50 mm | 49 | 227 | -18 / +19 | 12 | 889 | 3 210 |
| three full bulkheads, 50 mm | 65 | 246 | -8 / +8 | 5 | 924 | 5 560 |
| seven ring frames, 350 x 50 mm | 56 | 184 | -8 / +9 | 8 | 812 | 1 670 |
| held perfectly round, weightless | 44 | 152 | -0 / +0 | 4 | 677 | 1 190 |

Three rings of 5.6 t cut the peak nearly in half. Nothing on this list meets 200 MPa in the gust, not even the tube held perfectly round: with 50 mm the wall itself is too thin for the moments we compute. The gust is ours, extreme turbulence and the gust that turns, load factor 1.35 included; the report prints no hub loads, so its own gust is not on file. That is why the case at rest is the one to quote.

## Does it fall down?
No. A peak on the surface is not a collapse. With yielding steel and large movements in the model, the elbow carries at least 2.2 times its dead load with the 485 MPa steel (2.15 on a finer mesh) and 1.6 times with S355. In our strongest gust of extreme turbulence it gives way at 0.79 of the load with the strong steel and at 0.57 with S355. Below 1 means it folds. Script: `bedplate/collapse.py`, coarse mesh, the last load that still found balance.

## Has anybody written this before?
We looked on 24 December 2026 and found nobody who says that this elbow flattens. Where we looked:
- The report itself, pages 25 to 28: "circular ring elements" sized for "cumulative stresses from bending, torsion, shear forces, and axial loads to 200 MPa". No shell model is mentioned.
- **The later reference, IEA 22 MW (2024), section 3.3**: the same sentence, the same 200 MPa, a wall of 100 mm, 75 t. "The same process adopted during the design of the 15 MW RWT."
- Release notes of the 15 MW repository: version 1.1 replaces the nacelle masses of the report with those of the program. Its issue list has one entry with the word bedplate (number 199, about a centre of mass).
- WISDEM on GitHub: twelve issues and requests with "bedplate", none with ovality, ovalization or ovalisation. Number 746 (November 2026) found that the rotor torque never reached the bedplate; number 593 reworked the stress sum.
- **WISDEM's code, the nearest anybody came**: `drive_structure.py` corrects the bending of the bedplate for its curvature, as a curved beam. It takes the outer fibre; the line for the inner fibre, where a curved beam is worst, is there but switched off. The result goes into the slot for hoop stress of the von Mises sum, where it largely cancels against the straight sum. That is how we read the code; its authors should judge.
- Papers and theses by web search: work on the generator rotor of this machine (Bichan and others 2024, Machines 12, 277), on hollow forged shafts, which says that Frame3DD knows no notch factors (Hollas and others 2025, reply to referees of WES 2025-94), and on flexible drivetrains (WES 10, 2903, 2025). No shell or solid model of this bedplate.
- Not searched: theses behind library doors, papers in Chinese, company reports. If somebody got there first, the citation belongs here.

# Is ours just fat?

Ours is a casting, EN-GJS-400-18-LT, 165/165/165 mm at foot, middle and nose, 165 t with flanges, foot and door frame. This part asks the thin one to do the job, with our own heavier machine on it (259 t hub with pitch system today).

**Strength decides, then fatigue. The air gap does not.** Rotor and stator hang on the same flange, so when the elbow bends they go down together. Only a flange that goes out of flat can move one against the other, and that takes 0.59 mm of the 10.16.

| elbow | wall, mm | elbow alone, t | beam sum in the gust, MPa | peak in the gust, MPa | peak at rest, MPa | flange drops in the gust, mm | gap moves, mm | fatigue sum over 25 years | verdict |
|---|---|---|---|---|---|---|---|---|---|
| published: steel, 50 mm, its own masses, our gust | 50 | 44 | | 1596 | 428 | | no stator circle in it | 11 300 | fails: strength and fatigue |
| ours, half the wall | 100/88/98 | 71 | 151 | 386 | 168 | 20 | 1.05 | 8.4 | fails: strength and fatigue |
| ours x 0.6 | 120/105/117 | 84 | 126 | 317 | 138 | 16 | 0.9 | 2 | fails: strength and fatigue |
| ours x 0.7 | 140/122/136 | 98 | 109 | 266 | 115 | 14 | 0.79 | 0.55 | fails: strength |
| ours x 0.8 | 160/140/156 | 112 | 95 | 227 | 100 | 12 | 0.7 | 0.15 | fails: strength |
| ours x 0.9 | 180/158/176 | 125 | 84 | 196 | 87 | 10 | 0.65 | 0.045 | holds |
| **ours** | 200/175/195 | 138 | 76 | 174 | 77 | 9 | 0.59 | 0.014 | holds |
| four rings inside | 100/100/100 | 86 | 148 | 582 | 248 | 16 | 1.07 | 115 | fails: strength and fatigue |
| a 60 mm web across the middle | 100/100/100 | 89 | 148 | 446 | 204 | 10 | 1.1 | 49 | fails: strength and fatigue |
| the wall we had for a 190 t hub | 150/140/175 | 112 | 85 | 237 | 104 | 12 | 0.65 | 0.099 | fails: strength |
| the same, core drawn oval, flanks 15 % thicker | 150/140/175 | 112 | 85 | 234 | 104 | 11 | 0.64 | 0.087 | fails: strength |
| the same with one 80 mm bulkhead, 1.2 m hole | 150/140/175 | 122 | 85 | 191 | 86 | 7 | 0.66 | 0.0089 | holds |

Loads: extreme turbulence of our own model at 11 to 25 m/s, and the gust that turns, from OpenFAST: 68.7 MNm at the rotor centre (`analysis/loads/design_loads.json`), turned all round because the file does not say which way it pointed, with the largest thrust and with none. Load factors 1.35 on wind, 1.1 on weight. Worst: gust turning, nose down, no thrust. Allowed 200 MPa: yield 220 for walls of 60 to 200 mm (EN 1563) over 1.1. Shells 5,840 and 8,760 nodes: 174 and 175 MPa.

Ours again as a solid casting with door, foot fillet and both flanges, worst load case "gust turning, nose down, no thrust":

| element size | nodes | peak in the gust, MPa | 99.9 % of the casting below, MPa | gap moves, mm | fatigue sum |
|---|---|---|---|---|---|
| 300 mm | 59,166 | 215 | 194 | 1.63 | 0.0094 |

Read the peak as "about at the limit", not as a margin.

**The lightest one that works.** Wall against peak follows a power of 1.21 in our own runs. Scaled until the solid model reads 200 MPa, the wall could be 1.06 times ours: 173 t against 165 t. Fatigue alone would allow 0.66 times the wall. 26 t of the total are flanges, foot and door frame, which the shell rows leave out.

**What we tried to make it lighter.** Four rings and a web looked good on paper and took the stress into themselves. An oval core with thicker flanks changes nothing, the peak moves round to where the wall got thin. One bulkhead in the middle with a hole to climb through works: the same peak with about a tenth less iron. It splits the sand core in two and puts a sloping wall in the way of the people who climb to the hub. Not taken yet. It is the first thing to try if the tower asks for tonnes. The other lever is the hub: by hand, every 10 t less out there takes about 1 t off here.

## Weak points of this page
- The turning gust is one pair of OpenFAST runs, coarse in time and with the reference's own blades and masses. It may be turned the kind way; the time series would settle it.
- No parked rotor in the 50 year storm and no emergency stop in the elbow runs.
- The fatigue curve for cast iron is the synthetic one of the GL 2010 guideline as the designer remembers it. The text could not be opened here. Whoever holds the guideline settles it. Steel is taken as welded plate, class 90.
- All load cycles are taken at three times the rotor speed. A rainflow count of a simulated year settles it.
- Nothing here has been compared with a built bedplate.

Rerun: `python analysis/nacelle/bedplate/elbow.py --case published --nt 48` (cases and meshes in its head), `collapse.py`, `figures.py`, `sweep.sh`, `fe.py --h 200`, then `table.py`. The page that moves the elbow reads `cad/nacelle/bedplate_shape.json`, written by `shape.py`.
