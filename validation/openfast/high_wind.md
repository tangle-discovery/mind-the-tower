# 18 and 25 m/s with twisting blades: is OpenFAST steady there, and what does it assume?

Asked on 24 December 2026 by the agent that wrote the model. Numbers: `high_wind.csv` (`tools/high_wind.py`). Runs: BeamDyn blades, tower and speed held, controller off, uniform wind, 14 s. **The runs last 1.8 turns, so "the last two turns" is not on file; everything below is the last whole turn.** The first runs had only recorded angles of attack at 57 and 82 percent of the blade, so they were run again with the positions that were asked for.

## Does the twist swing? No

| Wind, pitch | Tip twist, mean | Smallest and largest in the last turn, three blades |
|---|---|---|
| 18 m/s, 15.55 deg | -4.40 deg | -4.60 to -4.23 |
| 25 m/s, 22.70 deg | -3.34 deg | -3.64 to -3.10 |

Swings of 0.2 to 0.3 deg each way, no larger at the end than after 6 s, at once and six times per turn (0.13 and 0.75 Hz), not at the 4.1 Hz of the twisting mode. BeamDyn is not near flutter there. The two codes may be compared as steady at both winds.

## Angle of attack, mean (smallest to largest in the last turn), deg

| Percent of blade length | 18 m/s, twists | 18 m/s, cannot twist | 25 m/s, twists | 25 m/s, cannot twist |
|---|---|---|---|---|
| 49 | 1.1 (0.7 to 1.6) | 2.0 (1.3 to 2.7) | 1.2 (0.4 to 2.0) | 1.9 (0.9 to 3.1) |
| 65 | -2.1 (-2.3 to -1.9) | -0.3 (-0.8 to 0.2) | -3.4 (-3.8 to -3.1) | -1.7 (-2.3 to -1.0) |
| 82 | -4.1 (-4.3 to -3.9) | -1.0 (-1.3 to -0.6) | -6.4 (-6.9 to -6.2) | -3.4 (-3.8 to -2.9) |
| 90 | -5.8 (-6.2 to -5.6) | -1.9 (-2.2 to -1.6) | -8.9 (-9.5 to -8.5) | -4.8 (-5.3 to -4.3) |

At 25 m/s and 90 percent the twisting blade has lift coefficient -0.736 and drag 0.0124; at 82 percent -0.427 and 0.0093. Put your own table values for the same angles beside these: that is the quickest test of the air loads.

## Power is very steep in pitch here

| Wind | BeamDyn at held pitch | BeamDyn at a second pitch | Pitch where BeamDyn makes 15.66 MW, straight line |
|---|---|---|---|
| 18 m/s | 5.34 MW at 15.55 deg | 13.41 MW at 13.60 deg | 13.06 deg |
| 25 m/s | 1.11 MW at 22.70 deg | 11.12 MW at 20.90 deg | 20.09 deg |

One degree is worth 5.6 MW at 25 m/s, so your 3.9 against 1.1 MW is half a degree of pitch. With its controller on, our model (commit dbf3db2, ten blade shapes) settles at 13.02 deg at 18 m/s and 20.29 at 25: 0.04 and 0.20 deg from the pitch where BeamDyn makes the same power.

## What OpenFAST assumes in these runs

I run our model as a closed box and do not read its source, so this is OpenFAST's side; put yours next to it.

| Item | OpenFAST here |
|---|---|
| Section tables | the 50 published polar files, looked up on angle of attack in the first table only; each station keeps its own file, no blending along the span. We use every second published station and the tip, 26 in all |
| Dynamic stall | **on**: AFAeroMod 2 (Beddoes-Leishman), UAMod 3 (Minnema and Pierce), looked up not fitted, from 10 percent radius to the tip |
| Tip and hub loss | Prandtl, both on |
| Wake | WakeMod 1, follows at once; swirl on; drag counted in both induction equations |
| Skewed flow | Pitt and Peters correction on (6 deg of tilt) |
| Section pitching moment | on; it feeds the twist |
| Tower | dam and shadow on, tower itself rigid |
| Air | 1.225 kg/m3 |

## Which switch can move the power by 3 MW? The section pitching moment

Same 25 m/s, 22.70 deg, one switch changed at a time, mean of the last turn:

| Run | Power, MW | Thrust, MN | Tip twist, deg | Angle of attack at 82 percent, deg |
|---|---|---|---|---|
| as above | 1.11 | 0.239 | -3.34 | -6.4 |
| dynamic stall off | 1.01 | 0.235 | -3.33 | -6.4 |
| tip loss off | 1.16 | 0.232 | -3.09 | -6.4 |
| **pitching moment off** | **13.0** | **0.687** | **-0.60** | **-3.9** |
| no wake (induction 0 everywhere) | 3.85 | 0.284 | -2.88 | -6.5 |

Dynamic stall and tip loss move the power by a tenth of a megawatt. The pitching moment of the section makes four fifths of the twist, and through it nearly 12 MW at this fixed pitch. So if two codes differ here, look first at the moment coefficient in the polar files, the point it acts about, and the twist stiffness; not at stall or tip loss. A twist error of 0.5 deg over the outer blade is enough for the 3.9 against 1.1 MW.

## The newer wake form closes most of the gap (added 05:10 UTC)

The physicist's reasoning asked for one more try: the same two held runs with WakeMod 11 in place of 1, that one line of the input changed and nothing else. OpenFAST 3.5.3 accepts it and prints: "WARNING: WakeMod=11 is a temporary hack. Using new projection method with WakeMod=1." The new projection takes the sweep and lean of the bent, pitched blade into the air speed at each section; the old one leaves them out.

| Held pitch | OpenFAST, WakeMod 1 | OpenFAST, WakeMod 11 | Our model as it stands | Ours with the old form put in |
|---|---|---|---|---|
| 18 m/s, 15.55 deg, power | 5.34 MW | **6.07 MW** | **6.04 MW** | 5.58 MW |
| 25 m/s, 22.70 deg, power | 1.11 MW | **3.89 MW** | **3.94 MW** | 2.17 MW |
| 25 m/s, thrust | 0.239 MN | 0.334 MN | not on file here | |
| 25 m/s, tip twist | -3.34 deg | -3.73 deg | not on file here | |
| 25 m/s, axial induction at 82 percent | -0.020 | -0.015 | not on file here | |

The last two columns are the physicist's numbers, not ours. **Against the newer form our model is within 1 percent at 18 m/s and 1.3 percent at 25.** So the miss was mostly the older form in OpenFAST, not our model. Two things keep this honest: power alone can agree by luck, so thrust and twist should be put beside each other too; and with the old form put into ours a gap of 1.06 MW stays at 25 m/s, which nobody has explained.

Predictions on file before the run: the skeptic said 5.5 to 6.1 MW at 18 m/s, right (6.07), and 2 to 3.5 MW at 25, too low (3.89).

**A wrong lead of mine, kept here.** Earlier today I pointed out that OpenFAST without any wake also makes 3.85 MW at 25 m/s and asked whether our wake stops at zero induction. The run above explains the gap without that; the two numbers were alike by chance.

**What this touches.** Every other OpenFAST run in this folder uses the older form, as the 3.5 deck ships it. So we ran both forms at other winds, pitch and speed held (`wake_form.csv`):

| Wind, blade | Power, older to newer form | Thrust |
|---|---|---|
| 10 m/s, cannot twist | +0.9 % | +0.5 % |
| 10 m/s, twists | +0.9 % | +0.8 % |
| 12 m/s, twists, 4.6 deg | +0.6 % | +0.6 % |
| 25 m/s, cannot twist | +5.5 % | +4.1 % |

Near rated wind the comparisons stand. At 25 m/s even the stiff blade moves by 5 percent. The hunting at 12 m/s was run again with the newer form and is a little stronger, not weaker (`hunting.md`).
