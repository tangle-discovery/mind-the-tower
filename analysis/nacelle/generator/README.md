# Generator electromagnetics: 240 slots, 200 poles, rotor outside

The published machine does not make its torque. Ours does, on the same gap radius, length, poles, slots and magnet size.
Computed only: nothing here has been compared with a built machine.

| | table 5-4 | field model of the table's machine | ours |
|---|---|---|---|
| torque at rated current, MNm | 21.03 | 14.28 (14.62 at the best current angle) | 19.95, as needed |
| slot depth, mm | 400 | 400 | 141 |
| copper / iron / magnets, t | 9.0 / 181 / 24.2 | 12.9 / 166 / 24.6 | 22.8 / 92.9 / 24.6 |
| efficiency, % | 96.55 | not computed | 95.66 with fans |

**Changed:** slot 141 mm deep, tooth 72 mm wide and parallel so a finished coil slides on, 13 turns of two 22 x 4 mm strips wound on edge, four separate
three phase systems on every fourth segment, two paths each, 2.9 kV line at 925 A per system, magnets N40SH in 4 x 50 blocks per pole, 36 radial ducts.
All values: `results.json`. Comparison: `summary.csv`. Method: `hand.md`.

## What holds
- Torque by two routes, Maxwell stress and flux linkage times current: 19.948 and 19.949 MNm. From 67 000 to 133 000 unknowns the torque moves 0.012 % (`fe_mesh.json`).
- Table 5-4: 4770 V is per phase (3 x 4770 x 1084.55 = 15.5 MW). 21.03 MNm equals the 60 kPa stress target, not what the winding gives. It would take 1.58 times the current.
- Controller maximum, 1.1 x rated torque, needs 1.11 x current; 1.5 x current gives 28.5 MNm. Worst line voltage 3.28 kV against 3.3 kV.
- Ripple 1.1 % peak to peak. Cogging 79 kNm peak, 0.39 % of rated, 1.6 % apart between two meshes.
- Short circuit at the terminals, magnets at 100 C: lowest field 0.19 T, 0.21 T above the N40SH knee. Plain N40 would lose strength over 13 % of its section.
- Magnetic pull 194 kPa, 669 kN on one stator segment. Spring 0.29 MN per mm of offset, hand value 0.30.
- Swapping the two strips between paired coils cuts circulating loss from 28.9 to 1.8 kW. `fe_checks.json`: strip eddies without magnets 19.1 kW, Dowell 19.2 kW; block formula within 0.01 % of the exact square plate.

## What is weak
- **Efficiency misses.** 680 kW lost, 14.98 MW at the terminals, 0.9 points under the table, 0.1 under the controller file. The converter (about 2 %) is not in it.
- **Winding heat.** Hot spot 136 C, class F limit 155 C. If the 0.5 mm liner gap is not filled with resin it is 170 C. Three of four fan groups: 157 C. Use class H material.
- **Rotor loss 94 kW** (magnets 37, solid yoke 58). The yoke part comes from a surface formula, not from a field solution with eddy currents.
- **Magnet at 120 C** in a short circuit has 0.01 T left. Keep magnets below 100 C; they run at 85 C.
- **Power factor 0.82** asks for 18.6 MVA of converter. Turning the current 15 degrees gives 0.91 for 1.5 % less torque.
- Copper is up 9.9 t on the table's own turns and section; iron is down 73 t.
- The rotor steel ring is drawn 127 mm thick as published. The field needs 64 mm: torque stays within 0.01 %. Stiffness decides the rest.
- Teeth reach 1.69 T in the body and 2.1 T in the corners at rated.
- Cogging assumes perfect geometry. Magnet and slot position errors add slower terms that are not computed.
- Below about 235 m rotor diameter at 15 MW the design stops with a reason: the current density passes what the air can cool.

## Assumed, and what settles it
| assumed | value | settled by |
|---|---|---|
| liner gap filled, 0.2 W/mK; wall 0.25 W/mK | hot spot | cut open one trial coil, then a heat run on one segment |
| film coefficients, 85 % of smooth duct values | hot spot, magnets | flow test on a one segment duct model |
| rotor yoke steel, permeability 600, 0.22 microohm m | 58 kW | field solution with eddy currents, then a ring sample of the plate |
| S355 magnetisation curve | small, yoke is below 1.5 T | ring sample |
| iron building factor 1.5 | 25 kW | loss test on a stacked segment |
| ground wall 2.0 mm for 3.3 kV converter supply | slot width | partial discharge test on coils |
| cooler, filter and trunking 300 Pa, fan 60 %, 40 C air | 36 kW fans | cooler supplier |
| end winding inductance and leads | under 2 % of voltage | 3D field model of one segment end |

Two dimensional model: no end field, and ducts are smeared into the iron. Short circuit uses constant inductance fitted at the fault current; two phase faults are not computed.

## Sources
Table 5-4 of NREL/TP-5000-75698. Sheet: SIJ Acroni M400-50A data sheet. Magnets: Arnold neodymium catalogue, pages 6, 25, 33, 34. The N42SH page draws 25 kOe where its
own table guarantees 20, so N40SH was chosen: its curves agree with its table. Voltage class: ABB PCS6000 catalogue (3.3 kV, up to 3.4 kV).

## Run
`./run_fe.sh rated`, then `./run_fe.sh period_1 noload period_0.5 ref demag sweep angle gap cogging mesh` (about 35 minutes on a busy machine, one thread), then
`python checks.py; python hand.py; python thermal.py; python losses.py; python results_io.py; python plots.py`.
