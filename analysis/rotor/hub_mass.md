# How light can the hub be?

**Verdict.** The lightest hub we found that holds weighs **111 t**, five times the 21.4 t in the published file. The 21.4 t hub is a ball with a wall of 12.62 mm. Under the blades' design moment its iron passes the limit at about 6 percent of the load, and even with the stress spread out perfectly it could not carry more than 34 percent.

**For the page:** Bend one blade root with the 131 MNm of the worst gust: the published 21.4 t hub starts to give at about 6 percent of it and is finished by a third. Ours, 111 t, holds.

This file replaces two heavier answers. We first drew 186 t, then 159 t, both with cast floors across the blade openings and separate necks. The old hand said a real hub of this size weighs 60 to a little over 100 t. That was right: the shape was wrong, not only the walls.

## Published, rule, real, ours

| Hub casting | Mass, t | Where from |
|---|---|---|
| Published file of this turbine | 21.4 | spreadsheet of the reference repository; wall 12.62 mm |
| NREL's own rule of 2015, wall a tenth of the hub radius | about 85 | NREL/TP-5000-63008, page 5; read and worked out by the old hand (knowledge/first.md). The report itself could not be opened |
| Older rule still in WISDEM, 2.3 times the blade plus 1.3 t | about 151 | knowledge/first.md |
| Offshore hubs of 8 MW and more | 40 to 50 | NREL, Large Castings, 2023, table 1 (knowledge/first.md) |
| Haliade-X, 12 MW | about 60 | an estimate in [Windpower Monthly](https://www.windpowermonthly.com/article/1577816/haliade-x-uncovered-ge-aims-14mw), 2019 |
| Heaviest single piece of an 18 MW machine | 70 | the foundry, [DHHI](https://www.dhhi.com.cn/newsview.php?id=1033) |
| Hub for 14 MW and more, Shandong | over 100 | Binzhou Daily, 28 February 2026 (knowledge/first.md); wall over half a metre |
| **Ours** | **111** | this file; skin 52 mm, 102 mm behind the pads |

## Does the light one hold?

Limit: 200 MPa anywhere (0.2 percent proof stress 220 MPa of EN-GJS-400-18-LT in thick walls, EN 1563, over 1.1) and 1.00 of the 25 year fatigue life. Same five gust cases, same shaft, same bearing ring, same plate for all.

| Hub | Mass, t | Highest stress, MPa | Worst 0.1 percent of the iron, MPa | Seat out of flat, mm | Fatigue use | Verdict |
|---|---|---|---|---|---|---|
| Reference mass, spare iron in the pads | 21.7 | 4007 | 3139 | 30.5 | 22.77 | fails: 20.03 times the stress limit; 22.77 times the 25 year fatigue limit |
| Reference mass, spare iron in pads and a thin floor | 21.8 | 4863 | 3105 | 9.4 | 24.26 | fails: 24.31 times the stress limit; 24.26 times the 25 year fatigue limit |
| **Ours** | 111.3 | 190 | 183 | 1.0 | 0.87 | passes |

The reference numbers are elastic. No iron reaches 3105 MPa, so read them as "about 16 times over the limit", not as a stress that could exist. Real iron yields and shares load, so the hand sum below gives the kindest answer. The bearing seat would warp up to 30 mm, where the rollers are squeezed by a quarter of a millimetre.

**By hand, kindest case.** 131 MNm over a round tube of 2.93 m radius at 200 MPa asks for M / (pi r2 s) = 24 mm of wall. The skin of a ball meets the pad at 40 degrees, so it needs 38 mm there before anything bends. The published wall is 12.62 mm, 34 percent of that. So 21.4 t is out without any computer model.

## Where the iron sits

| Region | Wall, mm | Mass, t | Highest stress, MPa | In which case |
|---|---|---|---|---|
| skin | 52 | 41 | 191 | gust on all three |
| rear belt | 102 | 21 | 185 | one blade at its peak, level |
| bearing pads | 170 deep, 313 wide | 23 | 107 | one blade at its peak, down |
| blend from pad to skin | radius 250 | 3 | 182 | gust on all three |
| shaft flange and its throat | 480 long, radius 200 outside | 21 | 187 | one blade at its peak, up |
| front collar | 240 deep, 180 wide | 3 | 100 | one blade at its peak, up |

Skin, belt and throat all work at 185 to 191 MPa, so no region is left to thin. The pads work at half that, but they are 170 mm deep because an M64 stud needs 142 mm of thread and drill point. Fatigue is worst at shell x -3190 y -2287 z -2317, 0.87 of the life.

## Mesh refinement

| Element size, mm | Unknowns | Highest stress, MPa | Worst 0.1 percent, MPa | Seat out of flat, mm | Fatigue use |
|---|---|---|---|---|---|
| 200 | 391,104 | 194 | 185 | 0.97 | 0.81 |
| 140 | 632,331 | 190 | 184 | 0.97 | 0.87 |
| 110 | 936,477 | 190 | 183 | 0.97 | 0.87 |

Stress moves by 2 percent and settles; fatigue goes from 0.81 to 0.87 and settles. The swings behind the fatigue sum come from the turbulent runs of analysis/loads, one to three series a wind speed: 39 MNm edgewise and 37 flapwise once a turn (`root_joint.json`). An earlier shape looked fine at 260 mm and read 263 MPa once a corner at the nut seat got its true radius, so the finer meshes are not a formality.

## How it got lighter, step by step

| Step | Mass, t | Highest stress, MPa | Fatigue use | Verdict |
|---|---|---|---|---|
| cast floors and necks, the shape drawn until 04:40 (floors keep the seat round, plate not counted; with it 208 MPa) | 158.7 | 199 | 0.83 | passes |
| ball, 40 mm everywhere | 82.5 | 466 | 1.58 | fails: 2.33 times the stress limit; 1.58 times the 25 year fatigue limit |
| ball, 55 mm, belt of 105 behind the pads | 105.6 | 457 | 1.55 | fails: 2.28 times the stress limit; 1.55 times the 25 year fatigue limit |
| ball, 50 mm, shaft flange 320 long | 104.7 | 306 | 1.03 | fails: 1.53 times the stress limit; 1.03 times the 25 year fatigue limit |
| ball, 50 mm, shaft flange 420 long | 109.8 | 211 | 0.85 | fails: 1.06 times the stress limit |
| ball, 52 mm, belt 102 with a short edge | 108.8 | 226 | 0.81 | fails: 1.13 times the stress limit |
| ball, 52 mm, belt 117, shaft flange 480 long | 111.8 | 194 | 0.81 | passes |
| ball, 52 mm, belt 102 with a long edge | 111.3 | 194 | 0.81 | passes |

Three changes did it:

1. **One ball, no necks.** A ball of 4.56 m radius runs straight through the corners of all three pads and of the shaft flange. The necks and the double wall behind them were 43 t.
2. **No cast floors.** They kept the bearing seats round and carried the drives, 18 t. Now the plate between blade and bearing keeps the seat round, and each drive hangs on a bolted bracket of 0.46 t.
3. **A long shaft flange.** The skin turns inwards behind the shaft flange, and its bending passes through the throat between the outer radius and the nut seat. At 200 mm of flange that throat read 457 MPa, at 480 mm it reads 187.

**The plate is now part of the hub.** Without it the seat goes 29 mm out of round, with it 1.4 mm. For that it takes 1276 N per mm of rim, pulled one way and pushed the other. The old 20 mm plate would buckle at 0.53 times that load; the new 30 mm plate stands 1.78 times it with a loose edge and 2.84 clamped (`plate_buckling.json`). It costs 5 t for three. Only friction between the bolted faces hands that load to the plate. At the worst gust the faces creep on the pulled side, where the bending thins the clamp: there they hold 0.47 of the load at a friction of 0.3. The rest of the circle takes over and holds 3.03 times the load, 1.51 times if the faces are oily (`plate_grip.py`, by hand). So the plate holds, but its rim will fret; a turned step between ring and plate would stop that and is not drawn yet.

## What forces the rest

- **The moment, not a margin of ours.** Our largest root moment is 97 MNm before factors, 7 percent above what we read from figure 6-1 of the report (91). With the report's figure the 109.8 t step would pass, a saving of 1.5 t. The load is not where the weight comes from.
- **The root circle.** Three 5.2 m roots on a 3.97 m hub radius force a ball 9.1 m across. Skin that bends weighs about as the size to the power 1.5 at the same moment (our scaling, a run with a smaller root would settle it): a 4.6 m root would save about 17 percent of it.
- **The bolts.** 140 studs M64 a blade ask for pads of 23 t.
- **Stronger iron.** EN-GJS-450-18 has 340 MPa proof stress up to 60 mm wall against 230 for our grade ([EN 1563](https://asremavad.com/wp-content/uploads/2019/01/DIN-EN-1563-2012-ductile.pdf)), and in the paper we use for fatigue (Bleicher and others, 2024, table 4) it bears 125 MPa from zero against 99. But the standard gives no value above 60 mm ([Coswig](https://walze-coswig.de/en/home/products/hand-mould-casting/material-information-on-hand-mould-casting/)) and no impact energy at minus 20 degrees is on file for it. A cold offshore hub is why the LT grade exists. We stay with it.

## Which number is which

| Number | Where | What it covers |
|---|---|---|
| 21.4 t | the project's spreadsheet, sheet Overview, "Hub mass [t]" | the cast shell with its shaft flange, nothing else. Our own sum with the tool's formula gives the same mass at a 12.6 mm wall |
| 69.0 t | the spreadsheet, "Hub_System", and 69.131 t as HubMass in the ElastoDyn file | shell 21.4 t plus pitch system and spinner 47.6 t. This is the hub every load simulation of this turbine carries |
| 190.0 t | report NREL/TP-5000-75698, table 5-1, line "Hub" | not split in print. Section 5.2: shell sized for an emergency stop, pitch system from a regression. Read as shell plus pitch system |

The report and the spreadsheet differ by 121 t for one machine. The report's text gives a flange half the hub diameter and four times the shell thickness; the file has 0.6 and 6. So the file is a later run of the tool, not a copy of the report. One of the authors has since written that table 5-1 "should not be considered at all" (issue 74 of the repository, read by the old hand). So the heavy number was withdrawn and the light one stayed. Neither is backed by a strength check of the casting under blade bending.

## The line of code

WISDEM, `wisdem/drivetrainse/hub.py`, class `HubShell`, `compute`, lines 126 to 135 in release 4.0.0:

```
# Size shell thickness, assuming max torsional stress from torque can not exceed design allowable stress, ...
sph_hub_shell_thick = (((dsgn_hub_diam**4.0 - 32.0 / np.pi * inputs["max_torque"] * dsgn_hub_rad / stress_allow_pa) ** (1.0 / 4.0)) - dsgn_hub_diam) / (-2.0)
```

`max_torque` is the blades' inertia times the rotor speed over the stopping time (line 39). So the wall is a closed ball twisted about the shaft while braking. Blade root bending is not an input of the class at all, and the mass line below it is that of a full sphere: the three blade mouths are not cut out. The class has inputs for a yield strength, a stress concentration (3.0 in this project) and a factor (2.0), which makes the answer look careful.

**Did later versions change it?** No. We compared the file in releases 3.0.0, 3.2.0, 3.4.0, 3.10.0, 3.12.0, 3.16.0, 3.18.1, 4.0.0 and 4.3.0 and in the current main branch on 2026-12-24. The rule is the same in all of them. What changed: the default factor went from 1.0 to 2.0 between 3.4.0 and 3.10.0, and since 3.18.1 a user can type in the shell mass by hand (`hub_shell_mass_user`).

This is the same kind of fault as in the bedplate, where a beam sum cannot see a tube go oval: a part is sized for the one load the formula knows.

## The whole hub side

| | t | What is in it |
|---|---|---|
| Ours, as drawn | 259 | casting 111, pitch bearings 76, plates and nut rings 31, pitch drives and brackets 20, studs and nuts 14, spinner 4, cabinets, rungs and small parts 3 |
| Report | 190 | hub, one line; the authors withdrew this number later (knowledge/first.md) |
| Repository | 69 | shell 21.4, pitch system and spinner 47.6 |
| IEA 22 MW reference, hub system | 120 | report DTU E-0243, table 1; sized by the same tool family, so no independent check |
| Real 12 to 16 MW machines, whole hub side | not on file | no maker prints it; three searches on 2026-12-24 |

With the casting down, the three pitch bearings with their plates and nut rings weigh as much as the hub, 107 t. They are the next place to look.

## What a tonne saved costs

Pitch bearing, plate and nut ring, one of three, from `bearing_section.py` (two dimensional, about 14 percent on the safe side for the blade studs against the 3D sector):

| Change | Saved for three, t | Blade studs, MPa per kN of pull | Outer ring lip, MPa | Inner ring nose, MPa | Static factor of the rollers, tilt counted |
|---|---|---|---|---|---|
| as drawn | 0.0 | 0.0817 | 343 | 416 | 1.29 |
| nut ring 60 mm shorter | 3.4 | 0.0936 | 344 | 420 | 1.34 |
| nut ring 50 mm narrower | 5.5 | 0.0916 | 343 | 418 | 1.32 |
| no nut ring, loose sleeves | 16.9 | 0.1259 | 353 | 456 | 1.52 |
| upper lip 25 mm thinner | 4.5 | 0.0832 | 426 | 415 | 1.23 |
| nose 20 mm thinner | 3.3 | 0.0842 | 344 | 506 | 1.35 |
| 25 mm less steel outside the outer bolts | 4.9 | 0.0820 | 361 | 422 | 1.18 |
| stiffener plate 45 mm, as first drawn | -12.2 | 0.0794 | 342 | 424 | 1.27 |
| rollers 60 instead of 70 mm | 3.9 | 0.0826 | 330 | 392 | 1.11 |

The blade studs live 25 years up to 0.1073 on this scale (IEC 61400-6 line). The lip may take 455 MPa (42CrMo4 quenched and tempered, 500 MPa yield at this thickness, assumed from EN 10083-3 and to be settled by the ring maker's certificate, over 1.1). DG03 asks for a static factor of 1.5; ours reaches 1.51 with a level raceway and 1.29 with the computed tilt, so nothing more comes off the rings. The first row was run with a 20 mm plate. The lighter hub needs a 30 mm one (above), which gives 4.7 t of that saving back.

