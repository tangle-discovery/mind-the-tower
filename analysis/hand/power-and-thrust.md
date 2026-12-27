# Power and thrust from the actuator disc

Inputs: rotor diameter 241.94 m (dial), air 1.225 kg/m3 (report), rated wind 10.66 m/s and thrust 2.457 MN there (published 50 point table), tip speed ratio 9.

Disc area: 3.1416 x 120.97^2 = 45,973 m2.
Dynamic pressure at 10.66 m/s: 0.5 x 1.225 x 10.66^2 = 69.6 Pa. Times the area: 3.200 MN.
Power in the wind: 3.200 MN x 10.66 m/s = 34.1 MW.

**From thrust to power.** CT = 2.457 / 3.200 = 0.768. Momentum: CT = 4a(1 - a), so a = 0.5 x (1 - sqrt(1 - 0.768)) = 0.259.
Ideal power coefficient: 4a(1 - a)^2 = 4 x 0.259 x 0.741^2 = 0.569. That would be 19.4 MW. The rotor takes 15.7 MW from the air (0.462). The missing 19 % should be explainable:

| Loss | Hand estimate | Factor |
|---|---|---|
| Wake turns: Glauert's optimum at tip speed ratio 9 is 0.584 instead of 0.593 | 0.584 / 0.593 | 0.985 |
| Three blades, not a disc: Betz' shortened radius, (1 - 0.92 / (3 x sqrt(81 + 0.44)))^2 | (1 - 0.034)^2 | 0.933 |
| Drag: lift over drag 115 (mean over the outer blade in our model at 9 m/s, weighted by radius squared). Loss about (2/3 x 9) / (115 x 0.741) | 1 - 0.070 | 0.930 |
| Rotor tilted 6 deg in sheared wind (CCBlade with and without, `validation/power_gap`) | 0.4619 / 0.4886 | 0.945 |
| Product | | 0.808 |

0.569 x 0.808 = **0.460**. Published 0.462, our model 0.468 in the same definition. Gap of the hand value: -0.4 %, better than such an estimate deserves.

**Electric power**: 0.460 x 34.1 MW x 0.9576 (generator, turbine files) = **15.0 MW**.

**Thrust at 10 m/s**, same CT 0.778 (table): 0.5 x 1.225 x 100 x 45,973 x 0.778 = 2.19 MN. OpenFAST 2.23, our model with a twisting blade 2.07, with the twist locked 2.22. So the blade that may twist carries 5 to 7 % less than the simple sum. See `validation/ledger.md`.
