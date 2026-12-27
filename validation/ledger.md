# Ledger of predictions

One row per prediction: when it was written, what came out, hit or miss. The full wording is in `predictions.md`. Rows are added, never reworded. "Open" means the run does not exist yet.

| # | Written | Prediction | Outcome | Verdict | File |
|---|---|---|---|---|---|
| 1 | before this run, with the task | Power within 3 % of the published table | 42 of 50 points. Misses: 3.0 m/s (-34 %, which is 0.015 MW) and all seven points from 20.0 m/s up, growing to -5.6 % at 25 m/s | **miss** | `performance.csv` |
| 2 | before this run, with the task | Thrust within 3 % of the published table | 45 of 50 points. Misses: the five points from 21.7 m/s up, worst -4.4 % at 25 m/s | **miss** | `performance.csv` |
| 3 | 2026-12-24T02:04Z | Controller on: closest pass (any part of the outer 40 % of the blade) at a mean wind of 10 to 13 m/s, 14 m give or take 3 | 15.20 m at 11.5 m/s, the smallest of 120 runs of ten minutes, six a wind speed. One hour of wind a speed, not a gap for fifty years | hit | `gap_sweep.csv` |
| 4 | 2026-12-24T02:04Z | Feathered in 25 to 50 m/s, wind square on: gap stays above 20 m | At the tip 24.96 m or more at 28, 33, 40 and 50 m/s. Any part of the outer 40 % of the blade: 18.0 m, because the blade higher up stands nearer to the tower | hit at the tip, which is what a gap means here | `gap_sweep.csv` |
| 5 | 2026-12-24T02:04Z | Pitch frozen: root or overspeed fails before the tip reaches the tower, first break below 16 m/s | Frozen at 0 deg: overspeed in all three runs at 13 m/s and in every run above, none up to 12 m/s. Smallest gap until then 13.40 m. In stall our section data give too little torque (rows 9 to 15) | hit | `gap_sweep.csv`, way `fine` |
| 6 | 2026-12-24T02:04Z | Steady out of plane tip deflection at rated wind 14 m, give or take 1.5, in OpenFAST | 14.2 m at 10.66 m/s, 14.7 m at 10 m/s (ElastoDyn blade). The prediction said pitch 0; the OpenFAST run had settled at 1.9 deg | hit, with that remark | `openfast/steady.csv` |
| 7 | 2026-12-24T02:04Z | Smallest gap in the extreme operating gust from rated wind 13 m, give or take 3, in OpenFAST | 13.4 and 13.9 m with the blade that cannot twist (two runs), 16.4 m with the blade that can (BeamDyn). The prediction did not say which blade. The real one twists, so 16.4 counts | **miss** by 0.4 m; inside the band with the stiffer blade | `openfast/twist_gust.csv`, `openfast/gusts.csv` |
| 8 | 2026-12-24T02:09Z | Controller on: smallest gap at the tip itself 13 m, give or take 3, at 10 to 13 m/s | 15.20 m at 11.5 m/s | hit | `gap_sweep.csv` |
| 9 | 2026-12-24T02:30Z | Phase VI, 7 m/s: shaft torque within 7 % of measured | -0.4 % | hit | `phase6/phase6.csv` |
| 10 | same | Phase VI, 7 m/s: root flap moment within 7 % of measured | +27 % | **miss** | same |
| 11 | same | Phase VI, 10 m/s: torque 5 to 20 % too high | 11 % too low; the sign was wrong | **miss** | same |
| 12 | same | Phase VI, 13 to 20 m/s: torque 20 to 45 % too low | 33 to 77 % too low | **miss**, worse than predicted | same |
| 13 | same | Phase VI, 13 to 20 m/s: flap moment 10 to 25 % too low | +3 % to -5 % | **miss**, better than predicted | same |
| 14 | same | Phase VI, 25 m/s: torque off by more than 20 % | -43 % | hit | same |
| 15 | same | Snel's rotation correction closes at least half of the torque gap at 13 to 20 m/s | Up to 18 m/s yes (errors +8 to +31 %); at 20 m/s no (-68 % becomes +52 %) | **miss** at 20 m/s | same |
| 16 | 2026-12-24T03:28Z | OpenFAST with a twisting blade, wake with memory, published controller, steady 12 m/s: pitch and speed hunt with a period of 12 s, give or take 2 | 12.5 s | hit | `openfast/hunting.csv` |
| 17 | 2026-12-24T03:28Z | Size of that swing 1.2 deg of pitch each way, somewhere between 0.3 and 2 | 4.2 to 4.5 deg each way | **miss** | `openfast/hunting.csv` |
| 18 | 2026-12-24T03:28Z | Rotor speed 0.2 rpm each way, somewhere between 0.05 and 0.35 | 0.85 rpm each way | **miss** | `openfast/hunting.csv` |
| 19 | 2026-12-24T03:28Z | It needs more than 100 s to grow to that size | The first swing had 2.5 deg each way already | **miss** | `openfast/hunting_cycles.csv` |
| 20 | 2026-12-24T03:28Z | No hunting (less than 0.1 deg) when the wake follows at once, and none with a blade that cannot twist | 0.04 deg after 240 s; under 0.05 deg | hit | `openfast/hunting.csv` |
| 21 | 2026-12-24T03:28Z | Mean pitch 1.7 to 2.5 deg below the run with the blade that cannot twist | 4.3 against 6.6 deg, 2.3 below | hit | `openfast/hunting.csv`, `openfast/steady.csv` |
| 22 | 2026-12-24T03:28Z | It stops when the gain table is read 2 deg higher | It dies by 28 % a swing | hit | `openfast/hunting.csv` |

Rows 3 to 5 were written after a few single runs of the rough model had been seen; row 8 after it was found that those runs had not measured the tip. Rows 1 and 2 are judged on rigid blades at the table's own pitch and speed, in the table's own definition (tilt 6 deg, shear 0.12). Rows 16 to 22 came from our own model, which hunted for a reason we had not seen: its pitch drive lags. `predictions.md` says what was wrong with them.

## Which pitch drive

The blade cannot follow the controller's order at once. The published controller file holds a number for that lag, 3.14 rad/s, and a switch that is set to off, so the published runs and OpenFAST move the blade at once. The machine a visitor flies keeps the lag: a real drive has one. **Assumed**: the value is in the published file, the published runs do not use it; a measured step of the supplier's drive would settle it. Every comparison uses the drive as the other side had it.

| Rows | Pitch drive of ours | Why |
|---|---|---|
| 1, 2, 9 to 15, C1, C2, C3 | none: pitch held | the other side held it too |
| 6, 7, 16 to 22 | none of ours: OpenFAST alone, order followed at once | |
| C4, C6, C7, "Beside row 6" | follows at once | as in OpenFAST |
| 3, 4, 8 | lag 3.14 rad/s; the winds from 10 to 13 m/s also with a drive that follows at once | the machine as the visitor flies it |
| 5 | none: pitch frozen | |

What the lag costs, in 30 runs of the sweep done both ways: the smallest gap of all is 15.20 m with it and 15.49 m without. Run by run the difference goes from 0.36 m less to 1.45 m more; most runs move by less than 0.3 m. The sweep was made before the wind on the tower was in the model; the run with the smallest gap moves by 2 mm with it, but the tower moments in the sweep files are too low above 25 m/s.


## Checks, not predictions

Compared after both numbers could be seen. They count as evidence that the model agrees or does not, never as a prediction that came true.

| # | Compared | What | OpenFAST | Ours | Remark | File |
|---|---|---|---|---|---|---|
| C1 | 2026-12-24, after the twist fix of 03:24Z; ours rerun 04:37Z with ten blade shapes | Whole rotor with blades that can twist (BeamDyn), 10 m/s, 7.14 rpm and pitch 0 held in both: thrust, power, tip twist, root flap moment | 1.968 MN, 12.92 MW, -3.54 deg, 51.3 MN m | 1.983 MN, 13.04 MW, -3.41 deg, 52.7 MN m | Nothing tuned. We had fixed our twist axis with a BeamDyn blade standing still, not with this run. At 8 and 12 m/s thrust agrees within 0.7 % and power within 1.5 %. Twist is 7.4 % less than BeamDyn's at 8 m/s, 3.6 % at 10 and 2.0 % at 12 | `against_openfast/beamdyn.csv` |
| C2 | same | The same rotor held at 18 m/s and 15.55 deg, and at 25 m/s and 22.70 deg, the pitch a blade without twist needs | Twist -4.40 and -3.34 deg. One degree of pitch is worth 4.1 MW at 18 m/s and 5.6 MW at 25 (`openfast/high_wind.csv`) | Twist -4.74 and -4.27 deg | **A miss, worth 0.2 deg of pitch at 18 m/s and 0.5 deg at 25 m/s**: by that much our blade meets the air at a steeper angle than theirs and makes more power. Said in degrees because power is so steep in pitch here that the megawatts mislead. Two numbers sent out before 04:20Z (2.7 MW and -3.46 deg at 25 m/s) are void: our blade was fluttering, see C5. Two thirds of it is explained: a blade bent out of its own face and pitched at once is swept back in the rotor plane, and AeroDyn 3.5.3 leaves that sweep out of the air speed but not out of the section's angle. With the same step put into our blade code we get 5.58 and 2.17 MW (BeamDyn 5.34 and 1.11, ours 6.04 and 3.94) and at 90 % of the blade -5.81 and -8.65 deg of attack (BeamDyn -5.85 and -8.86, ours -5.56 and -7.89). We keep our own form, which takes the air speed square to the bent section. The last third, 0.05 and 0.2 deg, is open | `against_openfast/projection.csv`, `against_openfast/beamdyn.csv` |
| C3 | same | The reference publishes the blade's stiffness twice, and the two do not agree | The 6x6 matrices, which BeamDyn reads: up to 13 % softer in flap than the beam table from 10 to 70 % of the span, up to 8 % stiffer beyond 75 %. Same air loads: tip bends 13.70 m | The beam table, which ElastoDyn reads: 12.54 m. With the 6x6 stiffness put into our blade: 13.45 m | **We fly the beam table**, because the controller runs and the published frequencies we compare with were made with it. If the 6x6 blade is the true one, our gap to the tower is too large by about 0.6 m at 10 m/s (18.90 against 18.34 m) | `against_openfast/twist_beamdyn.csv`, `against_openfast/beamdyn.csv` |
| C4 | same | Tip bend at 10.66 m/s, our twist locked | ElastoDyn 14.21 m | 14.81 m; 14.24 m when our blade is made straight and given three shapes, as ElastoDyn has | The 4 % is ElastoDyn's simplification, not a difference in load | `against_openfast/straight_blade.csv` |
| C5 | 2026-12-24T04:33Z | How many blade shapes are enough? | | Ten: the lowest eight and two twist shapes. With eight, the blade at 25 m/s and 22.7 deg of pitch shook itself up to 14 deg of twist each way at 2.9 Hz; with 10, 12, 14, 16 or 24 it stands still, as BeamDyn's does. With ten, the highest shape (12.5 Hz) shook in the last second of a runaway because a 0.02 s step cannot follow it; it is damped now | Both were faults of our sums, not of the machine. `refinement.mjs --quick` holds the pitch by hand at 9, 15 and 25 m/s and with flat blades in 25 m/s, and compares with 24 shapes and half the step: rotor runs away after 7.84 s, 7.86 s and 7.85 s | `refinement.mjs` |
| C6 | 2026-12-24T04:47Z | Operating gust from rated wind, smallest gap at the tip | Twisting blade 16.4 m, one start position. Blade that cannot twist 13.4 and 13.9 m | Twisting 16.5 to 17.7 m over four start positions, twist locked 12.8 to 14.1 m | The same step of about 3 m between the two blades. The gust itself is the same formula. Ours has thickness counted, theirs not | `against_openfast/gust.csv`, `openfast/twist_gust.csv` |
| C7 | 2026-12-24T04:51Z | How fast a small swing of the pitch loop dies at a steady 12 m/s, share of critical damping | Twisting -2.2 % (it grows), cannot twist +12.6 % | Twisting +4.1 %, cannot twist +19.1 % | **A miss.** The published controller hunts in OpenFAST and stands still in ours. We are 6 points too well damped with either blade, so it is not the twist. With the lagging drive ours is at -1.2 % and hunts, for a reason of its own. In our model a drive slower than 4 rad/s makes this blade hunt with the published gains; in OpenFAST, and in the breaker's small loop model (-2.0 %), even an instant drive is not enough | `hunting/drive_speed.csv`, `hunting/three_models.md` |

## Beside rows 1 and 2

- Pitch is the lever. At 25 m/s 0.1 deg of pitch is worth 3.8 % of power, at 20 m/s 2.8 %. Pitching 0.155 deg less at 25 m/s, or 0.115 deg less at 20 m/s, gives rated power, and thrust is then within 3 % at 20 of the 21 points above rated (the miss is -4.7 % at 10.67 m/s).
- NREL's CCBlade, given the published pitch and our reading of the table's settings, misses the same way: -2.9 % at 20 m/s and -4.8 % at 25 m/s. Our own model sits 0.3 % and 0.9 % below CCBlade there (`power_gap/high_wind.csv`).
- Not settled: which input of the original run makes up the rest. In CCBlade at 25 m/s, how the polars are interpolated between thicknesses moves power by 1.5 %, and leaving the shear out by 4 to 5 %.
- AeroDyn as a third opinion (`openfast/cp_check.csv`), power coefficient at tip speed ratio 9, pitch 0. Wind square on, flat rotor: AeroDyn 0.4908, CCBlade 0.4898, ours 0.4922. With tilt, cone and shear: AeroDyn 0.4637, CCBlade 0.4619, ours 0.4678. We are the highest of the three, by 0.3 % flat and 0.9 % with cone and prebend. Thrust: AeroDyn 0.7758, CCBlade 0.777, ours 0.7807.

## Beside rows 9 to 15: the test on somebody else's measurements

NREL Phase VI, a 10 m two bladed rotor in the NASA Ames wind tunnel, run through the same `model/aero.js` file as the 15 MW machine (`phase6/run.mjs`, sources in its head).

- Attached flow, 6 to 9 m/s: torque -13, 0, -8, -8 %. At 6 m/s a wind error of 0.1 m/s is already worth 5 % of torque.
- The flap moment at 7 and 10 m/s is 27 and 13 % above the measurement. We are in company there: in NREL's blind comparison (NREL/TP-500-29494, figure 9) the performance codes also lie near 1.9 kNm at 7 m/s against 1.46 measured, and Risoe's flow solver at 1.66. That does not make us right; we do not know the cause.
- Stall is where we miss. From 12 m/s the inner blade is past 20 deg, a turning blade then lifts more than the same section in a wind tunnel, and our section data do not know that: torque falls to a quarter of the measured value at 17 m/s. Snel's published correction repairs 11 to 16 m/s to within 8 to 16 % and overshoots above.
- We leave the correction out of the 15 MW model. That machine pitches to stay out of stall, so its normal running is not touched, but the runs with a frozen pitch, and what a stalled blade does after a failure, carry this error.
- Which tunnel's section data are used matters as much: at 13 m/s the torque error is -21 % with Ohio State data, -33 % with the mix named beforehand, -58 % with Colorado State data. The mix named beforehand is the one reported.

## Beside row 6: steady wind against OpenFAST, nothing tuned

`against_openfast/steady.mjs`, controller on, pitch drive without lag as theirs, no shear, no turbulence, thirteen winds from 5 to 25 m/s.

- The blade in those OpenFAST runs cannot twist. Ours can. With our twist locked for the comparison, thrust agrees within 1.1 %, pitch within 0.13 deg, blade root flap moment within 0.8 % (2.5 % at 25 m/s). The tip bends 5 to 11 % more up to 14 m/s, 0.3 to 0.8 m more in every wind; row C4 says why. The gap comes out 4 to 7 % smaller.
- **Tower, a miss that had a cause.** In `steady.csv` our mean moment at the tower base falls short by 7 % at 18 m/s, 13 % at 21 and 23 % at 25 m/s. The model had no wind on the tower itself. With the drag coefficient of the published deck (0.5) in the model since 05:00Z, the base moment is 162.6 against 162.9 MN m at 12 m/s, 79.1 against 77.9 at 18 and 53.3 against 52.9 at 25 (`against_openfast/tower_drag.csv`). `steady.csv` has not been run again since.
- With twist free, as the model runs, it needs 2 to 2.5 deg less pitch above rated wind, and at 10 m/s it carries 12 % less thrust. BeamDyn, which can twist, says the same (row C1).
- Rewritten 2026-12-24 after the twist fix; the earlier text gave 2 to 2.6 deg of twist and 7 % less thrust, from a blade that turned about the wrong axis.
- The comparison found a mistake of ours: the bending moment at the seabed was 40 MN m too high at every wind, because it was read off the curvature of two shapes. It is now the balance of everything above the cut, and agrees within 1 % at 10.66 and 12 m/s.
- First tower frequency of the whole running model, by letting go: 0.172 Hz fore-aft, 0.175 Hz side to side. The report says 0.170, the decks in OpenFAST give 0.179 and 0.186. OpenFAST bends the tower in one prescribed curve; that curve in our own stiffness raises the frequency of the tower alone by 2.7 %, so part of the gap is theirs. The rest is open.
