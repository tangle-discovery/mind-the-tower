# What the nacelle weighs, and where the reference is too light

Written by `cad/nacelle/rollup.py` from `cad/nacelle/parts.csv` and the drawn shapes. Reference: `reference/iea15.json`, table nacelle_masses. x is measured from the tower axis, minus is towards the rotor.

We wrote down before drawing: "Turning masses into real parts finds at least one place where the reference is too light." It does: rear main bearing (20 t against 14), main shaft with seals, covers and oil (45 t against 16), nose with spacer and clamp ring (50 t against 11), bedplate (164 t against 42), yaw system (65 t against 28). It also finds places where the reference is too heavy: front main bearing (20 against 48), rotor brake (9 against 24), generator stator (167 against 238), frame, floor, crane, stairs, cabinets (34 against 49), cooling (8 against 9).

| Item | Ours t | Reference t | Ratio | x ours m | x reference m | Why |
|---|---:|---:|---:|---:|---:|---|
| Front main bearing | 20.2 | 48.1 | 0.42 | -7.67 | -7.09 | tapered rows of 3.4 m instead of one spherical pair; the published pair lives under a year with this rotor |
| Rear main bearing | 20.2 | 13.5 | 1.5 | -5.69 | -5.9 | same ring as the front one |
| Main shaft with seals, covers and oil | 45.2 | 15.7 | 2.87 | -6.96 | -6.99 | the published shaft is a bare tube. Ours carries a 200 mm flange for the hub studs, 120 mm of wall behind the ring seats and the seals |
| Nose with spacer and clamp ring | 50.2 | 10.9 | 4.62 | -6.31 | -6.04 | wall 200 mm, because the preload of the bearing and the gust that turns both go through it |
| Rotor brake | 8.6 | 24.3 | 0.36 | -5.26 | -7.59 | eight sectors and six calipers hold the locked rotor; the published figure is a rule of thumb for a high speed brake |
| Generator rotor | 143.5 | 130.3 | 1.1 | -6.89 | -6.52 |  |
| Generator stator | 166.9 | 238.5 | 0.7 | -6.46 | -6.52 | slot 141 mm deep instead of 400: the published slot is mostly empty |
| Bedplate | 163.9 | 42.3 | 3.88 | -1.26 | -1.28 | the published 50 mm elbow goes oval: 250 to 500 MPa at rest in shells, by how stiff its ends are, against 200 allowed. Ours is 175 to 200 mm of cast iron at 193 MPa in the worst gust |
| Yaw system | 64.7 | 28.2 | 2.29 | 0.09 | 0.0 | made for 185 MNm of tilt and 49 MNm of holding; the published weight is a curve over rotor diameter |
| Frame, floor, crane, stairs, cabinets | 33.9 | 48.7 | 0.7 | 3.41 | 0.0 | published item also holds small equipment that is not drawn here |
| Transformer | 30.6 | 30.6 | 1.0 | 5.55 | 0.0 | kept at the published weight |
| Converter | 12.0 | 12.0 | 1.0 | 6.1 | 0.0 | kept at the published weight |
| Cooling | 7.8 | 9.4 | 0.83 | 7.45 | -6.52 | sized from 1162 kW of heat; weight assumed |
| Cover with hoist deck and rods | 17.9 | 20.6 | 0.87 | 3.64 | -0.25 | 9 mm laminate with ribs |
| **Nacelle** | **785.6** | **673.0** | 1.17 | -3.48 | -4.91 | |

With the rotor that is drawn (481.3 t, reference 272.8) the tower top carries 1266.9 t, reference 945.8. It leans on the tower top with 88.7 MNm at rest, reference 67.9.

Read this with care:
- Weights of the transformer and converter are copied from the reference, so those two rows test nothing.
- 80 t of ours are assumed weights (bought parts and equipment); the rest is drawn volume times density.
- Not drawn and not weighed: cables below the slip ring, fire protection, spare tools, paint, weld metal, switchgear.
- A heavier drawing does not prove the reference wrong everywhere. For the bedplate there is a calculation of the published shape itself (`bedplate_mass.md`). For the yaw system there is only ours: it carries the heavier rotor that is drawn, so part of its extra weight comes from there.
