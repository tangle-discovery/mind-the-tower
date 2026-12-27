# Tip deflection at rated wind, blade as a clamped beam

Inputs: thrust 2.20 MN (our model and OpenFAST at 10.66 m/s, controller on), EI flapwise from the turbine's blade file, blade 117 m.

Load: one blade takes 2.20 / 3 = 0.733 MN. A rotor at even induction has thrust per metre growing in step with radius, and falling off at the very tip: 0.42 kN/m at the root to 11.5 kN/m at 90 % span, half at the tip. The strips below are 11.7 m.

| Span | Load kN/m | Moment MN m | EI, N m2 | Curvature 1/km | Slope rad | Deflection m |
|---|---|---|---|---|---|---|
| 0.0 | 0.4 | 55.1 | 1.525e11 | 0.36 | 0 | 0 |
| 0.1 | 1.7 | 46.5 | 5.851e10 | 0.80 | 0.007 | 0.04 |
| 0.2 | 2.9 | 38.2 | 2.523e10 | 1.51 | 0.020 | 0.20 |
| 0.3 | 4.1 | 30.3 | 1.429e10 | 2.12 | 0.042 | 0.56 |
| 0.4 | 5.4 | 22.9 | 8.979e9 | 2.55 | 0.069 | 1.20 |
| 0.5 | 6.6 | 16.3 | 5.280e9 | 3.08 | 0.102 | 2.20 |
| 0.6 | 7.8 | 10.5 | 2.820e9 | 3.74 | 0.142 | 3.63 |
| 0.7 | 9.1 | 5.9 | 1.404e9 | 4.18 | 0.188 | 5.55 |
| 0.8 | 10.3 | 2.5 | 4.780e8 | 5.13 | 0.242 | 8.07 |
| 0.9 | 11.5 | 0.4 | 1.140e8 | 3.83 | 0.295 | 11.2 |
| 1.0 | 6.4 | 0 | 1.9e5 | 0 | 0.317 | **14.8** |

Moment: sum of load times arm outboard. Curvature: moment over EI. Slope and deflection: curvature summed twice, trapezoids.

Hand **14.8 m**, our model 14.2 m, OpenFAST 14.2 m. Gap 4 %. Left out here, in order of size: the spin pulls the blade straight (it adds 9 % to the flap stiffness, from the two flap frequencies in `frequencies.md`), the blade twists and sheds load, the arc shortens the span. They partly cancel against the prebend being pulled straight.

Root moment: hand 55.1 MN m, our model 58.1, OpenFAST 58.8. The hand load has no hub loss and spreads the thrust in a straight line.
