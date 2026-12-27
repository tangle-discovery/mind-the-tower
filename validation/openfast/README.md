# Second code: OpenFAST 3.5.3 with ROSCO 2.10.6 on the published IEA 15 MW decks

An independent check of the team's own model. OpenFAST was run on the published machine; our model was then run on the same cases as a closed box, through `model/API.md`, and nothing in it was changed for this. Misses are listed next to hits.

## What it says

1. **Steady wind: the two codes agree once the blades are alike.** With our blade's twist locked, thrust is within 1.1 % of OpenFAST at 13 winds from 5 to 25 m/s, and the mean flap moment at the blade root within 2.4 %. With twist free, against OpenFAST's twisting blade: thrust, power and root moment within 1.5 % at 8 and 10 m/s, and the controller settles at 4.40 deg of pitch against 4.45 at 12 m/s. (`compare.csv`)
   In high wind the older wake form of the 3.5 deck is the odd one out: held at the same pitch our model makes 6.04 and 3.94 MW at 18 and 25 m/s, OpenFAST 5.34 and 1.11 with that form and 6.07 and 3.89 with its newer one. (`high_wind.md`)
2. **Blade twist matters more than anything else we varied.** At 10 m/s, same speed and pitch, the tip twists 3.5 deg and the rotor loses 11.6 % of its thrust. In the operating gust from rated wind the tip passes the tower at 16.4 m instead of 13.4 m; ours says 17.2 m. (`twist.csv`, `twist_gust.csv`)
3. **The published controller hunts near rated wind** when the blades twist and the wake has memory: pitch 0 to 9 deg and back every 12.5 s in steady 12 m/s. **Our own model does not do this:** with the same instant pitch drive a kicked swing dies by 28 percent a cycle; it hunts only when its drive lags, and then nine times less. In rough wind at 12 m/s the published gains give a 25 to 51 % larger equivalent range at the blade root and 68 to 156 % larger at the tower base than gains cut by 15 %, for the same power (`rough_wind.csv` and `rough_wind_seed2.csv`, two seeds of five minutes). The effect is known; `hunting.md` says who found it first, and which settings it needs.
4. **Parked in 50 m/s, feathered, the blades shake themselves edgewise once the wind is off the bow, and our model says so too late.** OpenFAST is calm at 0 and 8 deg of yaw error, keeps shaking at 15, 20, 30, 45 and 60 (the tip moves 3 to 17 m from side to side when the runs end at 80 s), aborts at 35 and 40 because the tip passes the speed of sound, and is calm at 90. Our model is calm up to 20 deg and shakes from 30 to 60. **So at 15 and 20 deg ours is on the unsafe side.** With OpenFAST's stall model off it shakes more, not less. Sizes of several metres are past what the blade model can carry; read them as "it does not stop", not as loads. (`storm.csv`, `edge_damping.csv`, `compare.csv`)
5. **Hold the pitch at its rated setting and let the wind climb to 20 m/s:** the rotor passes 1.2 times rated speed after 7.9 s and the blade meets the tower after 15.8 s, in 18.5 m/s. Our model reaches the speed after 7.6 s and stops itself at 12 rpm before a strike. (`hand_cases.csv`)
6. **CP 0.489 and CP 0.462 are both right.** See below.

## Where OpenFAST and the published report disagree

| What | Published | OpenFAST | Remark |
|---|---|---|---|
| first edgewise frequency, blade standing still | 0.642 Hz | 0.740 Hz (ElastoDyn), 0.715 Hz (BeamDyn) | the decks and the report disagree about edge stiffness or mass; cause not found |
| flap moment at the root, 25 m/s | 8.1 MNm | 13.5 MNm | the published value sits closer to the air load alone. At 9, 10.5 and 12 m/s it lies between OpenFAST's air load and its full root moment, which also carries weight and spin. Not settled at 25 m/s: air load alone was not written out there |
| power at 8 m/s | 6.34 MW | 6.67 MW | our steady runs have no wind shear, the published table has; see the CP table |
| thrust at 10.66 m/s | 10 % more | | ROSCO limits the thrust near rated wind and has already pitched to 1.9 deg there; the published table has 0 deg |
| first tower frequency | 0.170 Hz | 0.179 Hz | the deck is clamped at the seabed, the report has soil |

Power coefficient of the rigid rotor at tip speed ratio 9, pitch 0, 10 m/s, no tower:

| Conditions | CP, OpenFAST | Published | CT, OpenFAST | Published |
|---|---|---|---|---|
| wind square on: no tilt, cone or shear | 0.491 | 0.489 (report) | 0.800 | 0.804 (report) |
| tilt 6 deg, cone 4 deg, shear 0.12 | 0.464 | 0.462 (table) | 0.776 | 0.778 (table) |
| tilt 6 deg, cone 4 deg, no shear | 0.475 | not on file | 0.783 | not on file |

## Where our model and OpenFAST disagree

Every gap above 10 % is in `compare.csv` with its cause, or with "not found". The ones worth an engineer's time:

- **Our turbulence is too calm over the rotor.** At the hub both winds are equally rough; averaged over the rotor ours is about a third smoother (0.72 against 1.22 m/s at 12 m/s). Tower base moments come out up to 42 % lower and the tightest pass 2 to 4 m wider at 8 to 15 m/s. They are two wind models, both allowed by the standard, and only one OpenFAST seed per wind stands against four of ours.
- **Parked at 90 deg yaw error, our blade carries half the load:** 26 against 55 MNm at the root. Cause not found.
- **Pitch driven to -5 deg at 11 m/s:** OpenFAST's rotor loses torque and slows; ours speeds up to 8.8 rpm. Not twist, not dynamic stall. Cause not found.
- **Tower base in steady wind above 18 m/s:** ours is lower, by 12 MNm at 25 m/s. About half of that is the wind's push on the tower itself.
- **At 25 m/s in turbulence** the two are not alike: our model feathers and stops at cut-out, the published controller file has its shutdown switched off.

## Files

| File | What is in it | Script in `tools/` |
|---|---|---|
| `compare.csv` | OpenFAST beside our model, gap in percent, cause | `compare.py`, `of_cases.py`, `ours.mjs`, `ours_all.sh` |
| `steady.csv`, `steady_vs_published.csv` | steady wind, controller on | `steady_cases.py`, `steady.py` |
| `twist.csv`, `twist_gust.csv` | blade that can twist (BeamDyn) against one that cannot | `beamdyn_cases.py`, `twist.py`, `twist_gust.py` |
| `rough_wind.csv`, `rough_wind_traces.csv`, `rough_wind_life.csv` | what the hunting costs in turbulence | `rough_wind.py` |
| `high_wind.md`, `high_wind.csv`, `wake_form.csv` | twisting blades at 18 and 25 m/s, and what the wake form does | `high_wind.py` |
| `hunting.md`, `hunting.csv`, `hunting_cycles.csv`, `hunting_traces.csv` | does the controller hunt | `hunting.py` |
| `modes.csv`, `cp_check.csv` | frequencies; the two published power coefficients | `modes.py`, `cp_check.py` |
| `gusts.csv`, `gust_worst_trace.csv`, `gust_rated_trace.csv` | gust cases; worst case and rated gust at 20 Hz | `cases.py`, `gusts.py` |
| `hand_cases.csv`, `hand_traces.csv` | what a visitor's hand can do | `cases.py`, `hand.py` |
| `storm.csv`, `edge_damping.csv` | parked in 50 m/s | `cases.py`, `storm.py` |
| `pitch_travel.csv`, `pitch_travel_bins.csv` | how far the blades turn in a year | `pitch_travel.py` |
| `spike_tests.csv` | the false loads described below | `coherent_gust_step.py`, `ringing.py` |
| `ours/` | our model on the same cases, with the model version in `made_from.txt` | `ours.mjs` |
| `../../analysis/loads/` | design loads and 25 year fatigue from these runs | `../../analysis/loads/loads.py` |

To rerun: OpenFAST 3.5.3, ROSCO 2.10.6 and TurbSim from conda-forge, the published repository at the two commits below, then `cases.py`, `steady_cases.py` and the others put jobs in a queue that `queue_run.py` works through. Raw output stays out of git.

## Every change made to the published decks

1. The decks at commit 28ae083 are written for OpenFAST 4 and do not load in 3.5.3. We run the same repository's decks from just before that change (parent of commit 4f5e13b). `same_turbine.py` compares them value by value: 578 values and files are equal; what differs is file format, one library path, and switches that exist in only one version. One of those switches matters: the newer deck has wake memory on, the older one off (`hunting.md`).
2. The controller file is the newer commit's own, unchanged except logging off. Its pitch drive model is off (PA_Mode 0), so blades take the demanded angle at once.
3. Time step 0.01 s instead of 0.005 s, with the 100 t transition piece moved from SubDyn to ElastoDyn's platform at the same place. Means at 12 m/s match the published step to about 0.01 % (`yaw_stability.py`).
4. Turbulence, gust, storm and hunting runs use 26 stations along the blade instead of 50 and a coarser wave load mesh.
5. BeamDyn: 1/300 s step with 6th order elements in the hunting and gust runs, 0.0025 s in the fixed speed ones. Longer steps did not converge.
6. Parked runs: controller off, wake model off, yaw and rotor locked, tower shadow off. The yaw lock is needed: with the controller module off nothing holds the nacelle, and our first storm runs had it turning like a weather vane. Those were withdrawn.
7. Wind boxes include points down the tower, which OpenFAST needs below the rotor.
8. Output lists are our own.

## Cases

- Steady: uniform wind, no shear, no waves. 90 s, last three turns counted.
- Turbulence: class B, 8, 10, 12, 15, 18, 25 m/s, **one seed of five minutes each** after 60 s of start, sea state of the report for that wind. The standard asks for six seeds of ten minutes.
- Gusts: IEC operating gust at rated and cut-out wind, coherent gust with 67 deg turn both ways, one start position each so far.
- Parked: 50 m/s steady, yaw 0, 30, 90 deg, blades feathered and flat, 80 s.
- Hand cases, hunting: in their own files.

## Faults met in OpenFAST itself

- **False one-step loads.** With the wind 67 deg off the rotor, AeroDyn's dynamic stall model gives wrong forces for single steps (a power coefficient of 4.2 in one). They looked like a tower load of 1,052 MNm. The time step does not cure it; switching dynamic stall off does. Every table is cut one second before the first such step, and says so. (`spike_tests.csv`)
- **Wake memory form 2 with BeamDyn** loses a third of the power for no physical reason. Form 3 does not. Others have reported it (`hunting.md`).
- **BeamDyn stops converging** 10.9 s into the coherent gust. The closest pass comes earlier and is on file.
- A tower strike ends the run; what came before is kept.

## What this cannot say

- Nothing here is a measurement. Two codes that agree can be wrong together, and both use the same published blade sections.
- Most load runs use a blade that cannot twist. In the rated wind gusts that puts blade root loads about 15 % too high and the tip about 1 to 3 m too close to the tower.
- One turbulence seed per wind says little about extremes. Fatigue between the winds that ran is interpolated, and 3 to 7 m/s takes the 8 m/s value.
- No soil, no wakes of neighbours, no yaw error in normal running, no start and stop cycles.
- A parked blade in deep stall is beyond what strip theory can promise. That the shaking exists in both codes is a warning, not a load.
- OpenFAST gives the gap to the blade's pitch axis, ours to its nearest edge. That makes ours read smaller for the same position.
- The machine was shared and slow: about two and a half processor cores in all. That is why seeds are few.
