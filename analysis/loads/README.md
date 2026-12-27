# Loads for the designers

`design_loads.json` is made by `loads.py` from the OpenFAST runs of `validation/openfast`. Read `about.status` first: it says how much is behind the numbers today.

- Values are characteristic loads as simulated, in MN and MNm. **No safety factor is in them.** The factor that belongs to each case is beside it (`partial_safety_factor_not_applied`): 1.35 for normal cases, 1.10 for faults, 1.00 for fatigue (IEC 61400-1 ed.3, table 3).
- `ultimate_max` and `ultimate_min` are the largest and smallest values over all cases on file; `governing_once_factored` is the case that wins after each case gets its own factor.
- `damage_equivalent_range` is the constant range (peak to trough, not amplitude) that does the same damage: at 1 Hz for 25 years (7.89e8 cycles), and at 1e7 cycles. Slopes 3 and 4 are for steel, 10 for glass laminate.
- Main bearing forces come twice: at the published bearing spacing of 1.2 m, and at the row centres in `cad/nacelle/design.json`. The weight of the generator rotor and shaft is included; magnetic pull is not.
- **Parked at 30 degrees yaw error is not in the maxima.** There the edgewise shaking of the blades is still growing when the run ends (tip swing 6.0 m, then 9.1 m, feathered; 4.7 m, then 5.8 m with the blades at 0 degrees), so any load read off it depends on when the run was stopped. The cases sit in `about.unstable_cases_left_out_of_the_maxima` with their numbers. They have to be made stable or ruled out, not sized for.
- Fatigue rests on turbulence at 8, 10, 12, 15, 18 and 25 m/s, one seed of five minutes each; the winds between are interpolated and nothing below 8 m/s was run, so 3 to 7 m/s takes the 8 m/s value, which is on the high side. IEC asks for six seeds of ten minutes. More seeds would settle how far these move.
- `case_extremes.csv` has every case and every load; `fatigue_bins.csv` has the damage per wind speed.

Axes: blade root loads turn with the pitch ("flap" about the chord line, "edge" across it) unless the name says out of plane or in plane. Hub "fixed" does not turn, "rotating" turns with the shaft. Yaw bearing, tower base and mudline: x downwind, z up, y to the left looking downwind.
