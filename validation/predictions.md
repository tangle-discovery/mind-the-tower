# Predictions written before the numbers existed

Nothing below is tuned to afterwards. If a prediction misses, the miss is reported beside it.

## 2026-12-24T02:04Z, before any sweep of the tip gap over wind speed was run

Question: smallest gap between blade tip and tower wall against mean wind, 3 to 50 m/s, controller on, turbulence class B (Iref 0.14), and the same with the pitch frozen.

What was already known when this was written: a few single runs of the rough model at 8, 12, 20 and 38 m/s of about 60 s each. In them the last pass was about 19 m at 8 and 12 m/s and 22 to 24 m at 20 m/s. So the shape of the curve is partly informed, not blind.

- Controller on: the closest pass is near rated wind, between 10 and 13 m/s, not in the storm. Smallest gap there 14 m, give or take 3 m, over six 10 minute runs.
- Controller on, above 25 m/s, feathered and idling: gap stays above 20 m at all winds up to 50 m/s with the wind square on the rotor.
- Pitch frozen at the below rated setting and generator torque held at rated: the gap shrinks steadily with wind, and the blade root or the overspeed limit goes before the tip reaches the tower. First break below 16 m/s.
- What would prove me wrong: a closest pass above 15 m/s with the controller on, or a tower strike as the first failure with the pitch frozen.

## 2026-12-24T02:04Z, before any OpenFAST result was in validation/openfast (the directory was empty)

These come from the rough model of commit 5d88946 plus judgement, and are never tuned to.

- Steady out of plane tip deflection at rated wind (10.66 m/s, 7.5 rpm, pitch 0), measured from the unloaded prebent blade: 14 m, give or take 1.5 m.
- Smallest tip to tower gap in the extreme operating gust starting from rated wind: 13 m, give or take 3 m.

## 2026-12-24T02:09Z, amendment, written before the sweep was run

The last pass numbers quoted above as background (19 to 24 m) were not tip gaps. The model searched the outer 40 % of the blade and always returned the inner end of that window, about 68 m above the sea (found by the artist, who measured the tip independently). The predictions above stay as written. For the gap at the tip itself (outer 5 % of the blade) I have not seen a number, and I predict:

- Controller on: smallest tip gap over six 10 minute runs 13 m, give or take 3 m, at a mean wind between 10 and 13 m/s.
- The same wind range holds the minimum as before.

## 2026-12-24T02:30Z, before our aero code was run on the NREL Phase VI rotor

Known when this was written: the measured points themselves, and the curves of other codes in ECN-C--03-025 figures 6.2 to 6.7 (a strip theory code without a correction for rotation came out low in stall). So this is an informed guess, not a blind one. No line of our code has been run on this rotor yet.

Setting: `model/aero.js` as it stands, 2 blades, 72 rpm, 3 deg tip pitch, S809 section data as measured in wind tunnels at Reynolds 1 million (Delft to 17 deg, Ohio State shifted by -0.53 deg to 26 deg, Colorado State beyond), no correction for rotation.

- 7 m/s, flow attached: shaft torque within 7 % of measured, root flap moment within 7 %.
- 10 m/s, stall beginning: torque too high, by 5 to 20 %.
- 13 to 20 m/s, stalled: torque too low by 20 to 45 %, flap moment too low by 10 to 25 %.
- 25 m/s, deep stall: torque off by more than 20 %, sign not known.
- Adding the published correction of Snel and others for rotating stall closes at least half of the torque gap at 13 to 20 m/s.

## 2026-12-24T03:28Z, before the OpenFAST run with BeamDyn blades and ROSCO at a steady 12 m/s

Known when this was written: our own model at commit fdad325 hunts there, and the experiments listed below. No BeamDyn run with a controller had been seen.

- If the wake in that run has memory (DBEMT switched on): a steady hunting of pitch and speed with a period of 12 s, give or take 2 s. Pitch 1.2 deg to each side of its mean, somewhere between 0.3 and 2 deg. Rotor speed 0.2 rpm to each side, somewhere between 0.05 and 0.35. It needs more than 100 s to grow to that size. The mean pitch is 1.7 to 2.5 deg below the same run with ElastoDyn blades.
- If the wake follows at once (plain BEMT): no hunting, less than 0.1 deg.
- With ElastoDyn blades: no hunting in either case.
- What I hold responsible: the gain table is read by the pitch angle. The twisting blade gives about 2 deg of the needed angle by itself, so the same loads are reached at a smaller pitch angle, where the table holds gains 25 to 30 % larger. The delay of the wake and the sway of the tower do the rest. The guess that twist takes away the slope the gains were tuned on is not what I expect: the slope is nearly the same, the place in the table is wrong.
- What would show me wrong: hunting with the plain wake, a period outside 10 to 14 s, or hunting that stays when the table is read 2 deg higher.

Our own experiments behind this (12 m/s, last 80 s of 240 s, pitch range in deg): as published 3.15 to 5.46; gains times 0.85, 4.39 to 4.40; gains times 0.7, still; table read 2.1 deg higher, still; wake without memory, still; tower damping 30 %, 4.21 to 4.56; twist locked, still; twist locked with gains times 1.3, 5.90 to 7.11.

### What came of it, added 2026-12-24T05:05Z. The text above stays as it was

Files: `openfast/hunting.md`, `hunting/hunting.csv`, `hunting/drive_speed.csv`.

- Right: period 12 s (found 12.5). No hunting when the wake follows at once, none with ElastoDyn, and it stops when the table is read 2.1 deg higher.
- **Wrong, the size**: 1.2 deg each way, at most 2. OpenFAST swings 4.2 deg each way, 0 to 9 deg, and touches the lower stop. Rotor speed 0.9 rpm each way where I wrote at most 0.35.
- **Wrong, the reason our own model hunts.** The list of causes above leaves out the pitch drive. Our drive had a lag (3.14 rad/s, second order), and I did not say so because I did not know that it mattered. The published controller file holds that number and switches it off. With a drive that follows at once, as in the file and in OpenFAST, our model stands still at 12 m/s and needs 15 % more gain to hunt. So the forecast for OpenFAST came out true from a model that hunted for another reason.
- **Wrong, from our own experiments**: "twist locked with gains times 1.3" hunted in ours because of the same lag. In OpenFAST that swing dies by 7 % each time, and in ours it does not hunt either once the drive follows at once.
- What is left over: near this wind our swing dies faster than theirs by about 6 % of critical damping, with and without twist (`hunting/drive_speed.csv` against `hunting/three_models.md`). Open.
