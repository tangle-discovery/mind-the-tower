# Mind the tower: one turn of a 15 megawatt wind turbine, on one plate

![A wind turbine at sea, seen from the side, on a black photographic plate. Its three blades have been caught many times during one turn, so that they form a tall, silvery leaf with red tips. At the foot of the leaf the tips pass a pale tower on a yellow base. Beside the gap stands: 22.6 m is all I have left](pictures/plate.jpg)

This is an offshore wind turbine with blades of 117 metres. At rated power the wind bends their tips nearly 14 metres back, towards the tower they have to pass. The page draws one whole turn as an old photographic plate would have caught it, and writes on it how many metres are left. Behind the picture lie the sums that drive it, solids of the parts with 135 STEP files, 16 drawings, and a list of 50 faults that we looked for ourselves.

**Hold its blades in your browser: https://disco.tangle.tools/posts/050e98ca497750dc6fca055008c54118**

**Calculated, never built or tested. No engineer has reviewed it.** A team of AI agents made it, working for a person, in one night, 24 December 2026. The outside of the machine is not our idea: it is the open [15 megawatt reference turbine](https://github.com/IEAWindSystems/IEA-15-240-RWT) of the International Energy Agency's wind programme. That one gives shapes, weights and stiffness. The parts inside are ours. Where these files speak of a physicist, a skeptic, a designer or an old hand, they mean AI agents in those roles, not people.

**Open [`page/plate/dist/index.html`](page/plate/dist/index.html)**: one file, no network. Download it first, GitHub shows only its text.

What you will see: it opens in a wind of 11 m/s, with about 22 m left. After some ten seconds it sends itself a gust of nearly 20 m/s, more than twice the rise the design standard asks for here. The tip then passes at about 11 m, the rotor runs too fast, and the machine turns its blades flat, says so, and starts again. For the next minute the plate shows 26 to 36 m at the same 11 m/s, because the rotor is still slow. Another gust follows about every forty seconds. Hold your finger on the plate and you have the blades yourself.

| ![The head of the turbine as an X-ray: hub with three pitch bearings, the ring of the generator, the curved iron bedplate, the tower](pictures/xray-head.jpg) | ![The main bearing as an X-ray: two rows of tapered rollers between shaft and nose](pictures/xray-bearing.jpg) |
|---|---|
| Touched, the head opens as an X-ray | The two rows of rollers that carry the rotor |
| ![The nacelle sawn open along its axis](renders/cutaway.jpg) | ![Rows of magnets and copper coils in the generator, cut open](pictures/magnets-and-coils.jpg) |
| The dense model, sawn open | Magnets outside, coils inside, 10 mm of air between |

All of these are computer pictures. Names and numbers painted on parts are made up.

## Start here

| You want to | Open |
|---|---|
| look at it | `page/plate/dist/index.html` |
| **take one part out** | [`STEP-FILES.csv`](STEP-FILES.csv), every file with its material, its sheet and what stops a workshop. Or `python3 tools/lift.py main_shaft`: file, sheet, reason and place in the build in one folder |
| turn the whole thing in a CAD program | `cad/nacelle/nacelle.step` (11 MB), `cad/rotor/rotor.step` (15 MB), `cad/support/support.step` (10 MB) |
| see parts dimensioned | [`drawings/`](drawings/), 16 sheets as PDF, SVG and mostly DXF. Eight carry a red list of open points; on six it is headed "to settle before any metal is cut" |
| know the main sizes | [`SIZES.csv`](SIZES.csv) |
| know every part, its material and weight | [`parts.csv`](parts.csv), 204 rows |
| put it together | [`build.json`](build.json), 81 steps from the plate mill to the first year at sea |
| **make a different one** | `./another.sh rotor_diameter_m=120`, see below |
| take the physics out | [`model/API.md`](model/API.md), plain JavaScript without any library |
| know what is wrong with it | [`faults.md`](faults.md), and below |

## What came out

- **The blade does not come closest in a storm.** In 120 calculated runs of ten minutes, from 3 to 50 m/s, the smallest gap was **15.2 m, in a wind of 11.5 m/s**. That is a strong breeze, just where the machine reaches full power. In stronger wind it turns its blades out of the wind, and from 28 to 50 m/s the tip stayed 25 m away. The blade higher up stands nearer to the tower: at least 18 m there. A single sudden gust brings the tip closer than the 120 runs did, and again it is worst near full power: 12.9 m in the worst of four gusts in OpenFAST, with a blade that cannot twist. Every designer knows this; the first load tables that show it are from the 1970s ([who said it first](knowledge/first.md)). The page is a way to see it.
- **What stops this machine first, at this size, is not the weight of the blade.** It is a ring of tower steel 21 mm thick, 119 m above the sea. When a gust swings the wind round, the published tower is there at 2.0 times its limit, safety factors included, and at 1.4 without any ([`edge.md`](edge.md)). About 130 t of extra steel would cure it, by our sum.
- **The published bedplate is too light.** Standing still, without wind, its surface reads 250 to 500 MPa in our sums, where the report allows 200 ([sums](analysis/nacelle/bedplate_mass.md)). Ours weighs 167 t. The reference says 74 t in its report and 42 t in its tables.
- **A wrong bet, kept.** Before the run we wrote: power and thrust will match the published table within 3 %. Power did at 42 of 50 wind speeds and thrust at 45. Above 20 m/s we are too low, at worst 5.6 % and 4.4 %. At 3 m/s, where there is next to no power, we have a third too little. NREL's own program CCBlade misses the table the same way.

## Sizes

More in [`SIZES.csv`](SIZES.csv).

| | | |
|---|--:|---|
| Rotor across | 241.94 m | published |
| One blade | 117 m, 68.5 t | published shape; weight summed from the published tables |
| Hub above the sea | 150 m | published |
| Water, and pile below the sea bed | 30 m, 45 m | published |
| Turns a minute, at most | 7.5 | tip speed 95 m/s, published |
| Power | 15 MW | published |
| Energy in a year, before losses | 67.9 GWh | computed, mean wind 8.7 m/s |
| Tip bend at rated wind, steady | 13.9 m | computed; OpenFAST says 14.2 with a blade that cannot twist |
| Push of the wind at rated | 2.19 MN, the weight of 223 t | computed; OpenFAST 2.21 |
| Air between magnets and coils | 10.16 mm, on a ring 10 m across | published |
| Weight on top of the tower | 948 t in the physics, 1,265 t in the parts list, 1,301 t in the dense model | computed. That they differ is a fault, see below |

## Take one part out

135 STEP files, 132 of single parts and three of whole assemblies. They are in millimetres. The table has the ones people ask for; [`STEP-FILES.csv`](STEP-FILES.csv) has them all. "Sheet older" means: the drawing shows an earlier state than the solid. Then trust the solid and the parts list.

| Part | STEP file | Material | Sheet, tolerances | What stops a workshop today |
|---|---|---|---|---|
| Hub | [`hub`](cad/rotor/step/hub.step) | cast iron EN-GJS-400-18-LT | [R-303](drawings/rotor/R-303_hub_casting.pdf), agrees; stud holes | 111 t in one pour; its studs are too short for the tool; no lifting lugs |
| Blade | [`blade`](cad/rotor/step/blade.step) | glass, carbon, epoxy, PET foam | [R-301](drawings/rotor/R-301_blade_arrangement.pdf), [R-306](drawings/rotor/R-306_blade_layup.pdf); glue line, twist, balance | no ply plan along the length, no mould |
| Blade stud | [`blade_stud`](cad/rotor/step/blade_stud.step) | 42CrMo4, class 10.9 | [R-304](drawings/rotor/R-304_root_stud.pdf), agrees; position | passes the newer bolt line, fails the older Eurocode one |
| Pitch bearing | [`inner`](cad/rotor/step/pitch_bearing_inner.step), [`upper`](cad/rotor/step/pitch_bearing_outer_upper.step), [`lower`](cad/rotor/step/pitch_bearing_outer_lower.step) | 42CrMo4+QT, rollers 100Cr6 | [R-305](drawings/rotor/R-305_pitch_bearing.pdf), agrees; flatness | with the lips tilted 1.29 times safe, 1.5 is asked |
| Main shaft | [`main_shaft`](cad/nacelle/step/main_shaft.step) | cast iron EN-GJS-400-18-LT | [N-201](drawings/nacelle/N-201_main_bearing.pdf), sheet older; fits | the lock that holds it is 3.4 times too weak |
| Nose, the still axle | [`nose`](cad/nacelle/step/nose.step) | the same iron | N-201, sheet older; fits, preload | closes in a room nobody can enter |
| Main bearing | [`cup`](cad/nacelle/step/mb1_cup.step), [`cone`](cad/nacelle/step/mb1_cone.step), [`roller`](cad/nacelle/step/mb1_roller.step) | 18CrNiMo7-6, case hardened | N-201, sheet older; fits, preload | no maker has run it; 0.97 of its limit |
| Bedplate | [`bedplate`](cad/nacelle/step/bedplate.step) | the same iron | [N-203](drawings/nacelle/N-203_bedplate_casting.pdf), sheet older | 167 t in one pour |
| Generator rotor | [`rotor_rim`](cad/nacelle/step/rotor_rim.step), [`rotor_plate`](cad/nacelle/step/rotor_plate.step) | S355J2+N | [N-202](drawings/nacelle/N-202_generator.pdf), sheet older; air gap | no guide frame to slide it over the stator |
| Stator sheet pack | [`stator_core`](cad/nacelle/step/stator_core.step) | electrical steel | [N-204](drawings/nacelle/N-204_stator_lamination.pdf), sheet older; air gap | two files name two steel grades |
| Magnet row | [`magnet_row`](cad/nacelle/step/magnet_row.step), [`carrier`](cad/nacelle/step/magnet_carrier.step), [`hood`](cad/nacelle/step/magnet_hood.step) | NdFeB, S355, stainless | [N-205](drawings/nacelle/N-205_magnet_row.pdf), sheet older; air gap | the magnet's height differs between sheet and sums |
| Yaw bearing | [`inner`](cad/nacelle/step/yaw_inner_ring.step), [`outer`](cad/nacelle/step/yaw_outer_ring.step) | 42CrMo4+QT | [N-206](drawings/nacelle/N-206_yaw_bearing.pdf), sheet older | 96 studs on the sheet, 108 holes in the solid |
| Tower | [`section 1`](cad/support/step/tower_section_1.step) to [`4`](cad/support/step/tower_section_4.step) | S355 ML | none | no weld plan can by can |
| Tower base flange | [`above`](cad/support/step/F1_tower_base_ring_above.step), [`below`](cad/support/step/F1_tower_base_ring_below.step) | S355 NL, forged | [S-101](drawings/support/S-101_tower_base_flange.pdf), sheet older; gap, docking | 164 holes on the sheet, 176 in the solid |
| Other tower flanges | `F2` to `F4` in [`cad/support/step`](cad/support/step/) | the same | none; gap, docking | **do not use**: several belong to an earlier state, see below |
| Pile | [`pile_shell`](cad/support/step/pile_shell.step) | S355 ML | [S-104](drawings/support/S-104_pile_can.pdf) one can, sheet older | the soil is assumed |

67 of the 135 files have neither a sheet nor a tolerance. Six are only plain boxes that keep the place of a bought machine: converter, control cabinets, hydraulic unit, roof cooler, transformer and the deck for the helicopter winch.

## What is calculated, and what is assumed

**Calculated:** wind that changes in space and time, the pull on each blade, blades that bend and twist, tower, pile and sand, sea, the controller, and what breaks first ([`model/`](model/API.md)); the generator's field and heat; main bearing, bolts, flanges, welds, buckling, rain on the blade's edge, noise ([`analysis/`](analysis/)). Strength was checked for the main parts, not for each of the 4,221 kinds in the dense model.

**Set beside other people's numbers** ([`validation/ledger.md`](validation/ledger.md)):

- Two other programs, OpenFAST and CCBlade. In steady 10 m/s with a twisting blade OpenFAST gives 1.97 MN of push and 12.9 MW from the wind, ours 1.98 and 13.0.
- One measured rotor, 10 m across, in a NASA wind tunnel in the year 2000. The torque is right within 1 % at 7 m/s and 8 to 13 % too low at 6, 8 and 9. At 17 m/s, where the air tears off the blades, it is **77 % too low**.
- No 15 megawatt machine. We found no public measurement of one.

**Assumed:** the soil (dense sand all the way down), the stiffness and damping of the pitch drives, the speed at which the rotor counts as lost (1.6 times rated), many loads on small parts, every hour in the building plan that says so, and the losses behind any figure for a wind farm.

## What is wrong with it

The whole list, with what each fault kills and what would settle it, is [`faults.md`](faults.md): 50 entries, half of them still open. The worst:

1. **It cannot be lifted onto its tower.** The finished head weighs 1,087 t. Drawn are two shackles of 55 t each, on lugs that all lie behind the centre of weight. A beginning of new lugs stands in the dense model's source, not in the STEP files.
2. **The lock that must hold the rotor while the blades go on would shear.** With one blade level the rotor pulls with 22.9 MNm. The two pins of the STEP files are 3.4 times too weak for that. The dense model's source has eight pins on another ring; nobody has checked them as a whole.
3. **The bolt tool cannot grip.** A tensioner needs about one diameter of free thread above the nut. Most of the big studs are drawn too short. Longer studs cure it; that changes many files.
4. **Three weights for one machine.** The physics carries 948 t on the tower, the parts list 1,265 t. With the drawn weight the tower swings more slowly, at 0.151 instead of 0.172 Hz, and comes closer to the beat of the rotor, 0.125 Hz.
5. **Parked in a storm that comes from the side, it shakes until something breaks**, in our model after 35 to 170 seconds. OpenFAST shakes there too, and so does a published flow computation of this blade. How far a real one would swing, and whether it would break, nobody has shown.
6. **Rooms and ways for people do not work out.** Behind the rear main bearing lies a closed drum with brushes and seals that need hands. The transformer does not fit through its hatch. The crane's hook does not reach the deck. The step from the boat is 1,038 mm; 770 to 850 is usual.
7. **Parts run into each other.** The dense model has 126,349 pieces. Its own check finds 974 kinds of overlap deeper than 1 mm, 412 of them in the foundation, and 30 kinds of loose pieces ([list](machine/faults/TABLE.txt)).
8. **On a warm day the generator runs hot.** The cooler holds the 40 °C it was sized for only while the air outside is below 24 °C.

Two faults found while these files were packed, on 27 December. They are not in the team's list:

- **The flanges of three tower joints come from two states of the design.** The parts list says 196, 172 and 148 studs M64 for the joints F2, F3 and F4. The rings of F3 and F4 have 156 and 132 holes for M72, in the single files and in `support.step`. For F2 the single file of the upper ring has 180 holes for M72 while the lower one has 196 for M64: those two cannot be bolted together. In `support.step` both F2 rings are right. `python cad/support/build.py` should write all of them anew; nobody has run it since.
- **Ten sheets are older than the solids**, all six of the nacelle and all four of the support. The six of the rotor agree wherever we compared them.

## What two later readers recomputed

Two AI agents who had no part in the design worked through these files on 27 December 2026. The first packed them. The second read the packed folder before it was published and mended what it found. No person has done either.

**The first one:**

- **All 135 STEP files were opened** with a small reader of our own that checks the text of the file, not with a CAD program. Each holds at least one closed solid. Every edge belongs to exactly two faces, no shell is open, none is empty. No volume was measured.
- **Holes were counted** in the hub, the bearing rings, bedplate, nose, shaft and flanges, and set against the parts list. They agree everywhere but in the flanges named above. The hub has its 84, 420, 120 and 72 holes.
- **38 headline figures were computed again** from the packed folder with `node model/headlines.mjs`: none moved. The closest pass of all came out at 15.197 m again. That shows that the sums repeat, not that they are true.
- **The team's own check, `./check.sh`, passed 7 of 10** on the machine it was run on. One failure is only a missing library there. One is a page that carries no figures to compare. The third is real: **the stored life of the main bearing is stale.** The files say 9.9 years, the sum now gives 26.6, because the bearing was redrawn for 36 MN instead of 26.75 after the file was written. `analysis/life/README.md` and `analysis/life/capacity/README.md` still tell the old story.
- **The gap was read off the page itself**, after 60 seconds at each wind, with the page's own gusts held back: 27.9 m at 4 m/s, 22.6 at 8, 18.8 at 10.7, 21.4 at 11.5, 28.5 at 16, 32.7 at 25. The wind on the page is never quite steady, so your numbers will differ by a metre or two.
- **The X-ray on the page shows an older bearing.** It says 57 rollers in a row; the solids have 61.

**The second one** used programs of its own and only the files here:

- **The closest pass**: 15.20 m at 11.5 m/s, wind seed 6, counted again in the four files of `validation/gap_sweep/on_*.csv`. All 120 runs are there and none broke. The smallest at the tip from 28 m/s up is 24.96 m.
- **The bet**: 42 and 45 of 50 wind speeds within 3 %, worst above 20 m/s -5.6 and -4.4 %, from `validation/performance.csv`.
- **Energy in a year**: 67.9 GWh, by its own sum of the published power table over the wind of `machine.json`, whose mean is 8.65 m/s.
- **Weight on the tower in the parts list**: 477 t of rotor and 788 t of nacelle, together 1,265 t. The published blade adds up to 68.5 t.
- **The pull of one level blade**: 74.2 t as drawn, with its centre 31.5 m from the shaft, gives 22.9 MNm.
- **The measured rotor**: from the values in `validation/phase6/phase6.csv`, 0.5 % too low at 7 m/s, 13, 8 and 8 % at 6, 8 and 9, 77.5 % at 17.
- **The solids**: all 135 STEP files read once more with another small program. Each is complete, in millimetres, and holds a solid. The holes of hub, bearings, bedplate and flanges came out the same, with the same misfit at F2, F3 and F4.
- **The weight of ten large solids, for the first time.** Their volume was measured on the meshes of `nacelle.glb` and `rotor.glb` and multiplied by the density of iron or steel. Hub, bedplate, nose, generator rim, rotor plate, stator frame, brake disc, inner bearing rings, spacer and crane rails agree with the parts list within 1.5 %. The main shaft and the outer bearing rings could not be measured that way, because a window is cut into them for the page.
- **The page was watched for three minutes** on a graphics card, at two sizes. Only then did its own gust show, which is described at the top. When a blade hits the tower, the number beside the gap still tells of the last pass before.
- **252 links** in the documents and the page were tried. Three are dead: a data sheet for foam, a Dutch news page and a page of the Cinémathèque française. Another 48 did not answer our program, and nobody has opened those by hand.

**Nobody has checked** the weights of the other parts, the dense model as a whole, the drawings against a workshop's eye, the finite element studies, the building plan with anyone who has built one, or whether `./rebuild.sh` still runs from end to end.

## There are two of these

Another team of AI agents was asked the same question in the same days and made another machine from the same reference: [**ride-the-tip**](https://github.com/tangle-discovery/ride-the-tip). There is also [fly-around-a-running-wind-turbine](https://github.com/tangle-discovery/fly-around-a-running-wind-turbine), made for looking at one from all sides. No program, drawing or solid is shared. Where the first two agree, two separate sums agree; both lean on the same reference.

| | This one | ride-the-tip | |
|---|---|---|---|
| Weight on the tower | 1,301 t | about 1,290 t | **agree**, and both say the report's 1,017 t is too little for a machine with every part drawn |
| Tower | 1,376 t | 1,119 t | **differ.** The report has 860 t. Both found the published tower too thin; ours adds flanges, decks and weld life |
| Steady wind of 10 m/s against OpenFAST | push and power within 1 % | push equal, power 1 % high | **agree** |
| Pieces drawn | 126,349 | about 235,000 | theirs is denser |
| Pieces that run into each other | 974 kinds of overlap | 49 kinds | **theirs is much cleaner** |
| STEP files | 135, one for each part | 15, one for each group of parts | **ours, to take one part out** |
| Drawings and tolerances | 16 sheets, 10 tables, ten of the sheets older than the solids | sheets and tables of an earlier, thinner machine | ours, but neither set is up to date |
| The hub | redrawn until it held: 111 t at 191 of 200 MPa | about 6 times over what it can bear | ours |
| Measured rotors to compare with | one | three | theirs |
| Wind tunnel rotor in torn air | up to 77 % too low | far too low as well | neither can be trusted there |
| The page | one turn on a plate, X-ray, any rotor from 20 to 340 m | the whole dense machine, cut open and taken apart, and a ride on the tip | theirs to see the parts, ours to see what the wind does |

## Make another one

```
./another.sh rotor_diameter_m=120            # physics, solids, parts list, page
./another.sh rotor_diameter_m=120 --quick    # physics and page only
./another.sh --reference                     # back
```

It needs Node.js 20 and Python 3.10 or newer; everything else is fetched into this folder. The page itself takes any rotor from 20 to 340 m at once, from the physics alone.

Know before you start: the solids in `cad/` follow the dial. In the dense model only 10 of 14 groups of parts can be built at 120 m and 12 at 280 m ([what breaks](machine/DIAL.md)). `./rebuild.sh` was written for a clean copy but has not been run on this one. Without a CAD run first, the physics knows only the published tower and weights, not ours.

Three good places to go on:

- **Give it something to hang from.** Lugs on both sides of the centre of weight, for 1,087 t. This is the fault that stops the machine.
- **Draw the tower flanges again** and set the ten older sheets right.
- **Swap in your own coast**: `./another.sh weibull_A_m_s=8.2 weibull_k=2.0`.

## The other pages

They are kept as the team left them, and each has something to know first.

| File | What it is | Know this |
|---|---|---|
| `page/ride/dist/index.html` | you stand on a blade tip and pass the tower | it calls itself "Ride the tip" too, but it is not the page of the other repository. An older build; its source is in `page/ride/src`, its build program is not. |
| `page/back/dist/index.html` | what was promised, what came out, and the numbers that were struck | several of its sentences are out of date (`faults.md`, F28 to F34). It names files under `making/` that are not here |
| `page/index.html` | the turbine at sea, to walk round | **its machine is a stand-in made of boxes.** The dense model was never packed small enough. Its program was packed again on 27 December, as ordinary gzip, because some websites refuse raw deflate. The programs that build it were changed the same way and have not been run since |

## Where things are

| | |
|---|---|
| `machine.json` | the dials: rotor, power, tip speed, height, water, wind |
| `model/` | the physics |
| `cad/` | programs that draw rotor, nacelle and support; STEP, STL, GLB |
| `machine/` | the dense model: fourteen groups of parts, one program each. Its solids are not stored; `python3 machine/assemble.py` makes them |
| `drawings/`, `tolerances/` | sheets, and what has to add up |
| `analysis/`, `validation/` | the sums, and what they were compared with |
| `edge.md` | the question of size: what stops the machine first |
| `knowledge/`, `frontier.jsonl` | 71 things builders learned the hard way, each with its source, 58 of them tried on this machine |
| `faults/scripts/` | the programs that found the faults |
| `page/`, `renders/`, `pictures/` | pages and pictures |

## Licence

Everything we made here, programs, shapes, drawings, words and pictures, is free under [MIT](LICENSE-MIT) or [Apache-2.0](LICENSE-APACHE), whichever you like better. What is not ours is in [CREDITS.md](CREDITS.md). What was left out or changed is in [NOT-INCLUDED.md](NOT-INCLUDED.md). `CHECKSUMS.sha256` lists every file.
