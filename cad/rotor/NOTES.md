# Rotor: blades, root joint, pitch bearings and drives, hub, spinner

Everything here is built from `build/derived.json` and the loads in `analysis/loads` by `python cad/rotor/design.py`, `parts.py` and `build.py`. Nothing has been cast, turned, pulled or weighed. "Computed" means a hand sum or a solver run whose file is named.

## Did real parts find a place where the reference is too light?

We wrote the prediction down before the work: at least one place. It came true at the hub and at the pitch system. The blade agrees.

| Part | Reference, t | Ours, t | What happened |
|---|---|---|---|
| Hub casting | 21.4 | 111.3 | **Too light by a factor of five.** The published wall is 12.6 mm. Its iron passes the limit at about 6% of the blades' design moment, and even spread out perfectly it could carry no more than 34%. Two hubs of that mass were run: 4007 and 4863 MPa against 200. `analysis/rotor/hub_mass.md` |
| Pitch system | 47.6 with the spinner | 141.5 | **Too light by a factor of three.** Three bearings 76, plates and nut rings 31, drives and brackets 20, studs and nuts 14. |
| Spinner | in the line above | 3.9 | |
| Whole hub side | 69.0 | 259.4 | The report of 2020 says 190 for the same machine. One of its authors has since withdrawn that table line. |
| One blade, laminate | 68.5 | 70.5 | **Agrees within 3%.** Ours holds the glue, planks and cores as layers. The steel in the root, 3.5 t, comes on top. |

Why the hub is so light on paper: the tool that sized it asks only what braking does to a closed ball twisted about the shaft. Blade bending is not an input. The line of code is quoted in `hub_mass.md`.

How sure is 111 t? It is the lightest of eight shapes we ran that held. Someone with more time could find a lighter one. The heaviest real casting for a machine of 14 MW and more that we have on file is "over 100 t". No maker prints the mass of a whole hub side.

## The reference has two different blades

For a while our blade looked 16 to 19% too soft in bending between 15 and 20% of its length. The fault was not in our layers. The reference repository describes the blade's stiffness twice, and the two do not agree:

| Bending stiffness across the blade, 10^10 N m2 | At 15% | At 20% | At 30% |
|---|---|---|---|
| File for the simple simulator (ElastoDyn) | 3.34 | 2.52 | 1.43 |
| Matrix in the turbine's own yaml file | 2.70 | 2.11 | 1.33 |
| Our layers added up | 2.82 | 2.05 | 1.40 |

The two published sets differ by up to 24%. Under the same wind the second bends 10% further at the tip than the first; ours bends 4% further. In this direction our layers stay within 8% of the matrix from 15 to 90% of the length. Nearer the root ours is up to 18% stiffer than the matrix, and there it agrees with the first file within 6%. Edgewise ours follows the first file within 13%; the matrix falls away from both towards the tip. `analysis/rotor/blade_gap.py`, `blade_gap.csv`

## The three weakest points

1. **The pitch bearing has too little in reserve.**
   - The design guide (NREL DG03) asks for a static factor of 1.5. With level raceways ours has 1.51. Under full load the rings tilt and it is 1.29. Waves in the faces, as the drawings allow, take off about another 5%: 1.23.
   - The cure is rollers about 12 mm longer and a wider ring. More rollers do not do it: ten more in each row give 1.35.
   - Files: `analysis/rotor/pitch_bearing.py`, `bearing_section.py`, `tolerances/rotor/flatness.csv`.
2. **The hub works close to its limit everywhere.**
   - 190 of 200 MPa on the finest of three meshes, and 0.87 of its fatigue life in 25 years.
   - The bearing seats stay round only because of the 30 mm plate between blade and bearing. Without it they go 29 mm out of round, with it 1.4 mm. The plate holds by friction alone. On the pulled side it creeps at 0.47 of the load, though the whole circle holds 3 times the load. Its rim will fret. A turned step would stop that, and is not drawn.
   - Files: `hub_runs.json`, `plate_grip.py`, `plate_buckling.py`.
3. **The root studs live 25 years with little to spare, and the glue round them is untested.**
   - Stress swing: 1.31 times below the wind industry's line (IEC 61400-6), 1.17 below the Eurocode's. The published controller hunts. With that counted, 1.29 and 1.15.
   - The joint opens at 1.31 times the design load, or 1.24 with the face waves the drawings allow.
   - The inserts pull out at 1.48 times the load, by a shear strength from a paper. Nobody has pulled one of ours.
   - The root must come to the bearing round within 1 mm. Lying bare on one support it sinks 22 mm, so it travels on a round steel frame.
   - Files: `root_joint.py`, `root_sector.py`, `tolerances/rotor/stacks.py`.

Also weak:

- **The loads are thin:** one to three random winds at each speed, where the standard asks for six. More winds move the fatigue numbers above.
- **The drive brackets slip at 1.22 times the load** with one of four drives dead, at an assumed friction of 0.3.
- **Lightning is drawn, not calculated.** The spacing of the copper straps and receptors is assumed.

## Was the published blade root wide enough?

Yes, for bonded inserts only. 5.2 m across takes 156 studs M48 with 102.7 mm between them, and the tensioner in the catalogue wants 100.5. T-bolts need such large cross holes that only 66 would fit, and the joint would open at 0.58 of the load.

## What each part is

| Part | What it does |
|---|---|
| Blade shell | Two infused halves: gelcoat, three-way glass, foam core, three-way glass |
| Spar caps | Pultruded carbon planks 5 mm thick, stacked up to the published thickness and dropped one by one towards the tip |
| Two webs | Foam core, glass skins, feet glued to the caps with a 10 mm bed that squeezes out |
| Copper | 30 receptors, a 95 mm2 conductor on the forward web, a strap to both caps every 9 m |
| On the skin | Plastic shell on the leading edge from 62% outwards, vortex generators inboard, drain at the tip |
| Root joint | 156 steel inserts 78 x 624 mm in the laminate, studs M48 x 982 with a slim shank, pulled to 975 kN |
| Plate, 30 mm | Between blade and bearing. Keeps the seat round, closes the blade, carries the hatch |
| Pitch bearing | Three rows of rollers, teeth inside. 216 rollers 70 x 70 in each of the two main rows, 264 small ones across. Outer ring in two halves, 140 studs M64 |
| Nut ring | One ring 300 mm deep under the inner ring. It stops the ring from rolling and gives the studs length |
| Pitch drives | Four a blade: 47 kW motor at its peak, three planetary stages, pinion with 17 teeth. Three are enough if one dies |
| Drive bracket | Welded steel, 10 screws M42 |
| Hub | One ball of ductile iron, EN-GJS-400-18-LT, 9.1 m across: skin 52 mm, 102 mm behind the pads. 84 studs M64 to the shaft |
| Spinner | Glass and foam sandwich in three panels on 30 rubber mounts, hatch in the nose, brush seal round each blade |

`machine/parts/hub.py`, the dense hub the page shows, was drawn by another builder from the same numbers (`cad/rotor/for_layout.json`). It is not my file.

## What a crooked blade does to a person

- The marks and the bearing allow one blade to stand 0.24 degrees off, and two blades 0.34 from each other. Older rules allow 0.3 either way, and [38% of measured turbines](https://wes.copernicus.org/articles/6/1079/2021/) were outside that.
- With one blade 0.3 up and another 0.3 down, the nacelle nods 92 mm from end to end every 8 s, at 2.9 thousandths of gravity. [People in a control tower](https://cppwind.com/wp-content/uploads/2020/12/Practical-Considerations-in-the-Assessment-of-Building-Motion-Acceptability-DenoonStrobel-2012.pdf) began to notice at about 2.5, at a faster shake; a slower one needs more. So this sits close to where people begin to feel it.
- At 1 degree it is 177 mm, at 2 degrees 353 mm.
- Any unevenness is multiplied by 2.3, because the rotor turns once in 8 s and the tower swings once in 6.
- Files: `tolerances/rotor/pitch_angle.csv`, `imbalance.csv`. Sources are in `stacks.py`.

## Other sizes

`bash cad/rotor/test_dials.sh` copies the project, turns `rotor_diameter_m` and rebuilds everything there. Result in `dial_test.json`:

| Rotor, m | Rebuilt | Clashes | Hub, t | One blade, t | Hub side, t | Root studs | Ring studs |
|---|---|---|---|---|---|---|---|
| 120 | yes | 0 | 13.7 | 8.6 | 31.7 | 152 M24 | 120 M33 |
| 180 | yes | 0 | 45.4 | 29.0 | 114.9 | 152 M36 | 128 M48 |
| 260 | yes | 0 | 139.3 | 87.5 | 306.3 | 156 M52 | 136 M72 |

These are shapes only. No finite element run was made at 120, 180 or 260 m, so the hub walls there are scaled, not proved.

## Assumed, and what would settle it

| Assumed | Settled by |
|---|---|
| 12% of the stud pull is lost over the years | Pulling some studs again after 500 h |
| The hardest worked roller takes 1.4 times its even share | A model of the full ring on the hub |
| Friction 0.3 between blasted steel faces | A slip test on the coated faces |
| Shear strength of the bond, from a paper | Pulling full size inserts out of a root block, slowly and 10 million times |
| Ring steel yields at 500 MPa at this thickness | The ring maker's certificate |
| Pitch travel in 25 years: 55% of the time at 0.1 degrees a second | The pitch counter of a longer set of simulated winds |
| Gearboxes, motors, cabinets: volume times a factor | A maker's data sheet |

## How to rebuild

```
. .venv/bin/activate      # python with requirements.txt; ./rebuild.sh makes this folder
python cad/rotor/design.py && python cad/rotor/parts.py && python cad/rotor/build.py   # about 2 minutes
python drawings/rotor/sheets.py                                                          # six sheets, SVG PDF DXF
python tolerances/rotor/stacks.py                                                        # 20 s
bash cad/rotor/test_dials.sh                                                             # 2 minutes
```

`rotor.glb` holds 54,532 stored triangles against a limit of 60,000. `clash.json` checks 112 parts against each other: 0 clashes. Eleven pairs touch on purpose and are listed there.
