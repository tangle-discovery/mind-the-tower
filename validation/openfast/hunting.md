# Does the published controller hunt when the blades may twist?

Question: in steady 12 m/s wind, no turbulence and no shear, does the IEA 15 MW with ROSCO 2.10.6 as published keep swinging its pitch and speed when the blades can twist (BeamDyn), and not when they cannot (ElastoDyn)?

Numbers: `hunting.csv`, every swing in `hunting_cycles.csv`, traces at 2 Hz in `hunting_traces.csv`. Script: `tools/hunting.py`. Runs marked "going" have not reached their 300 s; the table is remade as they end.

## Answer

**In OpenFAST the published controller hunts, with no pitch drive lag at all**, when the blades can twist and the wake has memory. Pitch goes from 0 to 9 deg and back every 12.5 s, rotor speed from 6.5 to 8.3 rpm, power from 12.4 to 16.5 MW, in dead steady wind. The first swings grow by about 15 percent each; then the pitch meets its lower stop and the swing holds its size.

**It costs life in rough wind too.** In ordinary turbulence at 12 m/s the published gains wear the blade root about 10 times and the tower base about 8 times as fast as gains 15 percent lower, for the same power. One wind file of five minutes; details below.

With a pitch drive that lags (run B) it hunts a little more and a little slower: 4.8 deg each way every 14.5 s. So the lag is not what causes it here. The page can say: **in OpenFAST, the published controller hunts.** 

**Our own model does not agree, and this is a miss.** Same wind, same published gains, pitch drive at once in both: ours sits still at 11.4, 12 and 13 m/s. OpenFAST began with a kick, so we kicked ours too, with a short gust at 12 m/s: 3.7 deg each way at first, then 2.2, 1.4, 1.0, 0.6. That dies by about 28 percent a cycle, where OpenFAST's swing grows by about 15. With the lagging drive ours does hunt, 0.54 deg each way against OpenFAST's 4.8. So when our model hunts it is for its own reason, the drive lag, and "both codes hunt" must not be used as proof that ours is right. (`ours/hunt.csv`, model commit dbf3db2; `tools/ours.mjs hunt`.)

| Run, 12 m/s unless it says otherwise | Pitch drive | Seconds run | First swings, deg each way | Now, deg each way | Change per swing | Cycle | Verdict |
|---|---|---|---|---|---|---|---|
| A at 11.4 m/s | at once | 124, stopped | 2.5, 2.51, 2.51, 2.53 | 2.46 | -0 % | 12.54 s | hunts, holds its size |
| A at 12.4 m/s, wake time 12.6 s | at once | 150 | 2.06, 2.25, 2.36, 2.46 | 2.61 | +0 % | 11.61 s | hunts, holds its size |
| A at 13 m/s | at once | 127, stopped | 1.26, 1.2, 1.11, 1.03 | 0.602 | -9 % | 11.43 s | dies out |
| A at 13.2 m/s, wake time 11.4 s | at once | 150 | 1.14, 1.02, 0.869, 0.738 | 0.183 | -16 % | 11.43 s | dies out |
| **A. as published, wake with memory** | at once | 300 | 2.52, 2.9, 3.28, 3.63 | 4.16 | -0 % | 12.54 s | hunts, holds its size |
| **B. A with the pitch drive lagging (PA_Mode 1)** | lag 3.14 rad/s | 228, stopped | 3.18, 4.02, 4.49, 4.68 | 4.75 | -0 % | 14.52 s | hunts, holds its size |
| A again with a shorter step, 0.0025 s | at once | 120 | 2.52, 2.9, 3.29, 3.66 | 3.98 | +3 % | 12.24 s | hunts, holds its size |
| **A with no kick: calm at 14 m/s, wind eases to 12** | at once | 210 | 0.45, 0.471, 0.517, 0.583 | 1.76 | +15 % | 11.8 s | hunts, still growing |
| **A with the newer wake form (WakeMod 12)** | at once | 150 | 2.71, 3.31, 3.84, 4.22 | 4.33 | -0 % | 13.01 s | hunts, holds its size |
| A with pitch gains cut 15 % | at once | 245, stopped | 1.58, 1.26, 0.992, 0.775 | 0.0198 | -22 % |  | calm |
| A with the gain table read 2.1 deg higher | at once | 188, stopped | 1.4, 0.97, 0.655, 0.441 | 0.0118 | -28 % |  | calm |
| A with a wake without memory | at once | 300 | 1.78, 1.21, 0.828, 0.554 | 0.0064 | -30 % |  | calm |
| A with stiff blades | at once | 300 | under 0.05 | under 0.05 |  |  | calm |
| A with stiff blades and gains up 30 % | at once | 300 | 0.975, 0.942, 0.889, 0.84 | 0.199 | -7 % | 12.05 s | dies out |
| stiff blades, wake without memory | at once | 300 | under 0.05 | under 0.05 |  |  | calm |
| stiff blades, other form of wake memory (DBEMT_Mod 2) | at once | 300 | under 0.05 | under 0.05 |  |  | calm |

## Does it cost life in rough wind? Yes, and rough wind does not hide it

12 m/s, normal turbulence class B, waves on, twisting blades, wake with memory, pitch drive at once. The same wind file and sea in both runs; the only difference is 15 percent off every pitch gain. 60 s to start, 300 s counted, step 0.0025 s, no step ringing in either. Numbers: `rough_wind.csv`; traces: `rough_wind_traces.csv`; script: `tools/rough_wind.py`.

| | Published gains | Gains cut 15 % | Published against cut |
|---|---|---|---|
| Blade root flap moment, equivalent range at slope 10, blades 1, 2, 3, MNm | 31.3, 29.6, 33.6 | 23.9, 24.9, 26.5 | 25 % larger |
| Tower base fore and aft, equivalent range at slope 4, MNm | 87.2 | 51.8 | 68 % larger |
| Pitch travel, deg per second | 0.341 | 0.172 | twice as far |
| Share of pitch speed between 0.06 and 0.10 Hz | 72 % | 50 % | |
| Share of pitch angle between 0.06 and 0.10 Hz | 9.2 % | 3.2 % | |
| Spread of power (standard deviation), MW | 0.704 | 0.673 | 5 % larger |
| Mean power, MW | 14.81 | 14.83 | the same |
| Highest rotor speed, rpm | 8.21 | 8.01 | |
| Smallest gap, tip to tower, m | 16.9 | 17.0 | the same |

**What an owner pays.** In the hours at this wind the blade root is used up about 10 times as fast and the tower base 8 times as fast. Those hours are a small part of the life. With this swapped into the life estimate of `analysis/loads` (its other winds have stiff blades), the whole life's damage is 1.3 times as large at the blade root and 1.6 times at the tower base (`rough_wind_life.csv`). Cutting the gains by 15 percent cost nothing we measured here: same power, same gap, less overspeed.

**Is it the hunting or just the lower gain?** The skeptic ran the same cut in our own model where neither setting hunts: the blade root moved by 1 percent and the tower base by 5. So most of what we see is the hunting, if our model is right about that part. The swing sits in the 0.06 to 0.10 Hz band, where the steady runs put it (every 12.5 s is 0.08 Hz).

**Predictions, all written before the runs ended.** Loads engineer: the root drops by more than 3 percent with the gains cut, right (20 percent), but I said about 8, and 15 to 20 at the tower base where it is 41: far too small. Skeptic: root less than 10 percent larger, wrong (25); tower base 10 to 40 percent larger, too small (68); pitch travel 1.4 to 2 times, right (1.99).

**A second wind seed says the same, louder.** Another random wind of the same roughness and mean, same two gain sets, 300 s counted (`rough_wind_seed2.csv`). The published gains give a blade root range of 38.2 MNm against 25.2 (51 percent larger), a tower base range of 144.7 against 56.5 (156 percent larger) and 0.71 against 0.23 deg/s of pitch travel. Power is 14.75 against 14.82 MW. Between the two seeds the cost is 25 to 51 percent at the blade root and 68 to 156 percent at the tower base. With the gains cut, both seeds agree within 1 percent at the root (25.1 and 25.2) and 9 percent at the tower base (51.8 and 56.5); with the published gains they do not (31.5 and 38.2, 87 and 145). A swing that hangs on the wind it happens to meet is what hunting looks like. Whole life, with this seed swapped in: 2.3 times the damage at the root, 4.2 times at the tower base (`rough_wind_seed2_life.csv`). My guess, written before the run ended, was 10 to 35 percent at the root and 40 to 80 at the tower base: too small on both.

**What would change this.** Two wind files of five minutes, at one wind speed; the equivalent range at slope 10 hangs on a few large swings, and the ratio fell from 1.33 to 1.25 between 150 and 300 s counted. Six seeds of ten minutes would settle the size. The direction is the same in both seeds, for all three blades, and at every length we cut the first runs to (68, 154, 255 and 300 s). The wake time is fixed at 14.1 s while the wind runs from calm to gust.

## Settings, limits and who was right

**Pitch drive.** Every run on file in this folder, not only these, has PA_Mode 0: line 29 of the published `DISCON.IN` switches the drive model off and the blade takes the demanded angle in the next step. OpenFAST's ServoDyn adds no drive of its own. Only run B has the lag: PA_Mode 1, first order, 3.14 rad/s from line 213 of the same file.

**What stops it.** Any one of these: no twist, no wake memory, 15 percent less gain, or the gain table read 2.1 deg higher. The last is the physicist's cause: the twisting blade reaches the same load at a pitch about 2 deg lower (4.4 against 6.5 deg), where the table holds higher gains.

**Wake settings.** The 3.5 deck we run ships with WakeMod 1, a wake that follows at once. The newest published deck (OpenFAST 4 format) ships with wake memory on (DBEMT_Mod 2). In 3.5.3 with BeamDyn blades that form loses a third of the power for no physical reason (9.2 MW at 12 m/s after 30 s; run stopped at 40 s; others report the same in issue 2845 below), so the wake memory runs use DBEMT_Mod 3 with one fixed time constant of 14.1 s, worked out by hand for 12 m/s from Oye's formula. So "published controller" is exact; "published deck" is not: the wake form is our choice.

**Where it happens.** At 11.4 m/s the swing neither grows nor dies: 2.5 deg each way with the pitch on its lower stop half the time. At 12.4 m/s, with the wake time worked out for that wind (12.6 s), it grows by 9, 5, 4, 3 and 3 percent a swing and settles at 3 deg each way every 11.6 s, without ever touching the stop (2.1 to 8.1 deg). At 13 m/s it dies by 9 percent a cycle (with the 14.1 s of 12 m/s), at 13.2 m/s by 16 percent (with its own 11.4 s). So the band ends between 12.4 and 13 m/s here; its lower end is below 11.4 and not found. Merz found a narrow band on another machine, and issue 2845 reports 11 to 13 m/s for this one.

**The predictions.** Loads engineer: missed; I said it would die out. Physicist: period right (12 s, found 12.5), no hunting without wake memory or without twist right, gain cut and table shift right; size too small (1.2 deg, found 4.2), and stiff blades with 30 percent more gain do not hunt: that swing dies by 7 percent a cycle. Skeptic: B right, A wrong; with the drive at once it does not die out. Then right twice (`validation/hunting/three_models.md`): 12.4 m/s hunts, growing 0 to 10 percent a swing with a period of 10 to 13 s, and 13.2 m/s dies by 5 to 25 percent. My second set: B's size is within the 20 percent I gave it (13 percent bigger); its period, 14.5 s, is longer than my 12.8 to 13.8.

**It grows by itself.** Every other run starts with a kick from the unbent blades. This one starts in calm 14 m/s, lets the start-up die, and eases the wind to 12 m/s over 20 s. The swing then grows from 0.45 deg with nothing pushing it: 5, 10, 13, 15, 15, 16 percent a cycle. So the steady state is unstable; the hunting is not left over from the start.

**The newer wake form does not cure it.** The 3.5 deck's wake form leaves the sweep of the bent, pitched blade out of the air speed, and that made OpenFAST's power at 18 and 25 m/s too low against its own newer form (`high_wind.md`). With the newer one (WakeMod 12) and nothing else changed but the shorter step, the first swings grow by 22, 16 and 10 percent and hold about 4.3 deg each way: harder than run A. So the wake form does not explain why our own model sits still.

**A fault in runs A and B, checked.** BeamDyn and the rest of OpenFAST exchange forces once a step. At 1/300 s the rotor speed at times flips from step to step, in bursts, mostly when the pitch passes about 6.7 deg: up to 3.5 rpm between samples in A, 0.7 in B (columns `step_ringing_first_seen_s` and `samples_with_ringing_pct`). It does not make the hunting: at 0.0025 s there is no burst at all and run A repeats swing for swing (2.52, 2.90, 3.29, 3.66, 3.94 deg against 2.52, 2.90, 3.28, 3.63, 3.87). The runs at 12.4 and 13.2 m/s, the calm start, the newer wake form and the rough wind pair were all made at 0.0025 s.

**What this cannot say.** Five wind speeds, one wake time constant for each. Blade model with 6th order elements, chosen because it runs in reasonable time. Nobody has measured this on a real machine of this type here.

## Predictions, both written before any run had reached 60 s

- Loads engineer (03:26 on 24 December 2026, `working notes, not included`): it will not keep hunting; the swing dies to under 0.1 deg each way after 100 s; about 7 in 10 sure. Wrong if the last 60 s show 0.3 deg or more each way with a period of 10 to 14 s.
- Physicist (`validation/predictions.md`, commit a7a383c): no hunting when the wake has no memory; hunting when it has, period 12 s give or take 2, pitch about 1.2 deg each way (0.3 to 2), speed about 0.2 rpm each way; none with ElastoDyn; gains up 30 percent bring it back with twist locked; gains cut 15 percent stop it.
- Skeptic (04:06 on 24 December 2026; run A was then about 200 s in, which I had not seen): "no lasting hunting at 12 m/s; a slow swing near 11 to 12 s that dies out. If the run was set up with PA_Mode 2, it will hunt". Not as published, then, only with a pitch drive that lags. Lost: run A hunts without any lag. The full story and my next predictions: `validation/hunting/three_models.md`.

## Found before us

This is not a new kind of finding. The same swing was seen on this machine with this controller in 2021, and the reason was in print in 2011. The two that matter most come first, then the rest:

- **Risoe-R-1803, edited by Hansen and Zahle, December 2011, section 5.2, page 44** (https://backend.orbit.dtu.dk/ws/files/6562890/ris-r-1803.pdf), read. The NREL 5 MW in HAWCStab2, with the pitch drive made so fast that it does not count: "The closed-loop damping of the speed regulator mode is dramatically decreased by the flexibility of the turbine." The blades and the tower give way when the pitch moves, so the torque answers late, and the filter on the rotor speed makes that worse: lower it from 0.7 to 0.5 Hz and the damping "even becomes negative at operation at 12 m/s". The text blames the blades' flap motion and the tower; it does not name twist here. So a drive lag was never needed.
- **NLR forum 2428, March and April 2021** (https://forums.nlr.gov/t/iea-15mw-turbine-rosco-controller-oscillations/2428), all posts read, the attached figures not. This turbine and this controller (ROSCO 2.2.0) in Bladed: swings in pitch, torque and speed from 8 to 16 m/s, and again in steady 12 m/s with no shear or tower shadow. There they carry on "although with a gradually decreasing amplitude", so that swing was dying slowly; ours holds its size. The blades could bend but not twist ("I am not modelling the torsional or axial stiffness"). Flap stiffness times 1,000 stopped it. One of the people who write the controller: "Although small, the phase delay introduced by the actuator model could be causing some problems here." With a very fast drive "these oscillations I was seeing in the pitch do go away". That is the drive lag acting without twist, the same way our own model hunts. In OpenFAST we have not run the lag with stiff blades.
- **Merz 2016, Wind Energy Science 1, 153** (https://wes.copernicus.org/articles/1/153/2016/), read. The NREL 5 MW with its standard controller "is unstable when paired with a fully flexible aeroelastic model". Section 3.4: "Blade torsional flexibility is of particular importance; at a wind speed of 11.5 m/s, Model 6D (blade stiff in torsion) predicts a damping ratio of +0.296, whereas Models 7D and 8D (blade flexible in torsion) predict +0.012 and -0.019". It is held "in a narrow range of operation" just above rated: by the switch to the below rated control law on one side, by the gain schedule on the other. Figure 13 shows it in FAST v8 with BeamDyn, wind stepping down from 12.5 to 11.6 m/s. The paper also says a wake with memory is needed in any model used to tune the controller. In its words: "no single reference PI controller can be used with all models".
- **OpenFAST issue 2845** (https://github.com/OpenFAST/openfast/issues/2845), read. June 2025, still open when read. The IEA 15 MW on its monopile, BeamDyn, ROSCO with default gains, OpenFAST 4.1.2: swings from 11 to 13 m/s, calm above 13.5 m/s. At 12.5 m/s the pitch went between 0.9 and 12.2 deg and the rotor between 6.2 and 8.6 rpm. None with ElastoDyn, none with the wake memory switched off. A maintainer: "This does look like an instability in the controller." No confirmed cause on that page.
- **NLR forum 9951** (https://forums.nlr.gov/t/iea15mw-instability-response-using-beamdyn-in-openfast-v5-0/9951), read. The same turbine with BeamDyn at 11 m/s in OpenFAST 5; the advice was to change the wake and stall settings.
- NLR forum 9952: a torsional instability with BeamDyn and a free wake, controller off. Seen as a search excerpt only.
- Bortolotti and others 2024 (https://docs.nlr.gov/docs/fy24osti/88266.pdf), read in part. The torsion modes of a long slender blade have slightly negative damping, -0.3 percent, between 12 and 15 m/s in OpenFAST with steady aerodynamics. That is a 5 MW land turbine with a 206 m rotor, not the IEA 15 MW. A fast shake of the blade in twist is a different thing from the slow hunting asked about here, and both are watched for.
- De Pascali 2026, Wind Energy (https://onlinelibrary.wiley.com/doi/10.1002/we.70107): gives the reference pitch tuning as 0.032 Hz with damping 1. Search excerpt only.

Where I looked: three web searches on blade torsion, pitch loop and dynamic inflow for the IEA 15 MW and for large flexible blades, one on ROSCO tuning with flexible blades, one on OpenFAST 5; then I opened the pages above. The first two entries were found by a teammate and I read both. Where I did not look: journals behind a paywall, HAWC2 and Bladed user groups, theses.

**What stays ours:** each cause switched on and off by itself from the same start (twist, wake memory, drive lag, gain, gain table), the size and period on the released controller, and what it costs in rough wind if the pair below gives an answer.
