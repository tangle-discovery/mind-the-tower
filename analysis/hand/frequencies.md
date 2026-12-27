# First flap and first tower frequency by Rayleigh

Rayleigh: a guessed shape, its strain energy against its kinetic energy. The guess can only come out too high.

## Blade, first flap, standing still

Shape: the deflection of `tip-deflection.md` scaled to 1 m at the tip: 0, 0.003, 0.014, 0.038, 0.081, 0.149, 0.245, 0.375, 0.545, 0.758, 1.

- Modal stiffness, sum of EI x curvature^2 x 11.7 m: 19.0 kN/m.
- Modal mass, sum of mass per metre x shape^2 x 11.7 m: 1,612 kg. The blade weighs 68,500 kg; the outer third does the moving.
- f = sqrt(19,000 / 1,612) / 6.283 = **0.546 Hz**.

Our model 0.536, BeamDyn 0.546, ElastoDyn 0.543, report 0.555 (an earlier blade). Gap to ours +1.9 %, on the side Rayleigh must be.

**Turning.** Southwell: f^2 = f0^2 + B x rev^2 with B assumed 1.7 for first flap (our beam's own two frequencies give 1.65). At 7.5 rpm = 0.125 rev/s: sqrt(0.546^2 + 1.7 x 0.0156) = 0.570 Hz. Our model 0.560, ElastoDyn 0.566.

## Tower and pile, clamped at the seabed

Shape: static bending under a force at the centre of mass of the rotor and nacelle, 4.56 m above the tower top.

| From, m | To, m | I, m4 | Mass kg/m | Shape at the upper end |
|---|---|---|---|---|
| -30 | -15 | 20.7 | 13,030 | 0.007 |
| -15 | 0 | 18.4 | 11,590 | 0.026 |
| 0 | 15 | 16.4 | 10,310 | 0.060 |
| 15 | 41 | 15.3 | 9,640 | 0.148 |
| 41 | 67 | 11.1 | 7,790 | 0.276 |
| 67 | 93 | 6.46 | 6,110 | 0.449 |
| 93 | 119 | 3.48 | 4,590 | 0.679 |
| 119 | 144.4 | 2.30 | 3,350 | 0.949 |

E = 200 GPa. Force for 1 m at the mass centre: 1.395 MN. Slope there: 0.01115 rad per metre.

| Step | Stiffness MN/m | Mass t | Hz |
|---|---|---|---|
| Rotor and nacelle 948 t, tower's share 128 t | 1.395 | 1,075 | 0.181 |
| The weight above pushes the bent tower further: 0.079 MN/m less | 1.316 | 1,076 | 0.176 |
| Rotor and nacelle also nod: 3.2e8 kg m2 x 0.01115^2 = 40 t | 1.316 | 1,115 | **0.173** |

Our model 0.172 (0.172 by letting the whole machine swing), report 0.170 with soil, published decks in OpenFAST 0.179. The water moving with the pile adds 0.3 t of 1,100: nothing.
Soil would lower ours further; the model is clamped at the seabed, which is stiffer than the report's foundation.
