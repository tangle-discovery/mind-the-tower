# Does the published pitch controller hunt? Three models, one table

Steady wind, no turbulence, no shear, published gains unless a row says otherwise. Hunting: the pitch swings by itself and never comes to rest. Damping below zero means a small swing grows; -2 % is about 14 % more each swing.

| Model | Blade | Wake | Pitch drive | Wind m/s | Gains | Damping of the swing | Period s | Hunts | Said before the run |
|---|---|---|---|---|---|---|---|---|---|
| OpenFAST 3.5.3 | twists | memory | at once, as published | 12 | as published | -2.2 % | 11.9, later 12.5 | **yes**, 0 to 9 deg, 300 s | physicist yes; loads engineer no; skeptic no |
| OpenFAST | twists | memory | lag 3.14 rad/s, first order | 12 | as published | -3.7 % | 12.6, later 14.5 | yes, 4.8 deg each way | loads engineer yes; skeptic yes, for a second order drive |
| OpenFAST | twists | memory | at once | 11.4 | as published | -0.1 % | 12.5 | neither grows nor dies, 110 s so far | nobody |
| OpenFAST | twists | memory | at once | 13 | as published | +1.2 % | 11.4 | dies so far, 110 s | nobody |
| OpenFAST | twists | follows at once | at once | 12 | as published | +6.2 % | 14.0 | no | physicist no |
| OpenFAST | twists | memory | at once | 12 | cut 15 % | +3.9 % | 12.4 | no | not a written prediction; our model had shown it |
| OpenFAST | twists | memory | at once | 12 | table read 2.1 deg higher | +6.3 % | 12.6 | no | physicist no |
| OpenFAST | stiff | memory | at once | 12 | as published | +12.6 % | 13.1 | no | physicist no |
| OpenFAST | stiff | memory | at once | 12 | up 30 % | +1.1 % | 12.0 | no, dies slowly | not written; our model had shown hunting, so it was wrong here |
| Small loop model | twists | memory | at once, as published | 12 | as published | -2.0 % | 10.3 | **yes** | no; computed before its author had seen the OpenFAST result, and against his own bet |
| Small loop model | twists | memory | lag 3.14 rad/s, second order | 12 | as published | -6.4 % | 11.2 | yes | no |
| Small loop model | twists | follows at once | at once | 12 | as published | +12 % | 11.4 | no | no |
| Small loop model | twists | memory | at once | 12 | cut 15 % | +3.4 % | 10.6 | no | no |
| Small loop model | twists | memory | at once | 12 | table read 2.1 deg higher | +5.2 % | 10.8 | no | no |
| Small loop model | stiff | memory | at once | 12 | as published | +18 % | 12.1 | no | no |
| Small loop model | stiff | memory | at once | 12 | up 30 % | +6.2 % | 11.2 | no | no |
| Our running model | twists | memory | at once, as published | 12 | as published | not measured | | **no**, still; with 15 % more gain it hunts | no |
| Our running model | twists | memory | lag 3.14 rad/s, second order | 12 | as published | not measured | 12 | yes, 3.0 to 5.6 deg | no |

Files: OpenFAST `validation/openfast/hunting_cycles.csv`, damping by `faults/scripts/swing_damping.py`. Small loop model `faults/scripts/own_loop.py against` and `table`. Our model `faults/scripts/hunting_actuator.mjs` on commit c841863.

## What it shows

- With twist and wake memory the published controller sits within a few percent of the edge at 12 m/s. Two models put it just over, ours just short.
- Take away the twist, or the memory, or 15 % of the gain, and all of them come to rest.
- Our running model shows hunting on the page only because its drive lags. The published file switches the drive off. The picture is right for the wrong reason, and the page must say that the lag is assumed.

**A fault in the OpenFAST rows with twist and memory at 12 m/s, found by the loads engineer:** at the step used, the rotor speed flips from step to step in bursts, up to 3.5 rpm. The first four swings, on which the damping here rests, came before the first burst at 46 s. The size the swing holds afterwards waits for the repeat with a shorter step.

## How far the three are apart

They are not three independent witnesses. All read the same published blade sections and the same table of gains. The small loop model takes its amount of twist from our running model; everything else in it is its own. None of this is a measurement.

The small loop model is too well damped when the blade is stiff and when the wake has no memory (18 against 13 %, 12 against 6 %), and its swing is 10 to 15 % too quick. It is closest where it matters here, twisting blade with memory: within 1.2 points in three cases.

The wake with memory is our choice. The deck for OpenFAST 3.5 ships with it off, the newest deck with it on.

## Over which winds: a prediction for the next run

Small loop model, twisting blade, memory, drive at once, gains as published:

| Wind m/s | 10.9 | 11.2 | 11.5 | 12 | 12.4 | 12.6 | 12.8 | 13.2 | 13.6 | 14 | 16 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Damping % | +2.5 | +0.3 | -0.9 | -2.0 | -0.7 | 0.0 | +0.7 | +2.3 | +4.0 | +5.6 | +14 |
| Next swing is this much larger % | -14 | -2 | +6 | +14 | +4 | 0 | -4 | -14 | -22 | -30 | -59 |

Written 04:31 UTC on 24 December 2026 by the skeptic. **Not blind on paper:** runs at 11.4 and 13 m/s had been committed at 04:30, one minute earlier. I had not read them, but nobody can check that. My figures for 11.5 and 13 m/s date from 04:18. Put beside the two runs: at 13 m/s OpenFAST's swing shrinks by 7 % each time, mine by about 9; at 11.4 m/s OpenFAST's stands still at 0 %, mine grows by about 3.

- **12.4 m/s, inside, near the edge: it hunts.** Small swings grow by 0 to 10 % each, period 10 to 13 s. 8 in 10 sure.
- **13.2 m/s, outside: it dies.** Each swing 5 to 25 % smaller than the one before, period 10 to 13 s. 6 in 10 sure.
- What shows me wrong: swings that shrink at 12.4, or do not shrink at 13.2. OpenFAST issue 2845 reports the same turbine swinging from 11 to 13 m/s and calm above 13.5, in a newer version with another form of wake memory. If that holds here, my upper edge is about 0.6 m/s too low and the 13.2 run will be close.
- **What came out** (`validation/openfast/hunting.csv`, read by the skeptic at 07:08 UTC): at 12.4 m/s it hunts and holds its size, +0.0 % a swing, period 11.6 s. A hit, but at the very edge of the band. At 13.2 m/s it dies, 16 % smaller each swing, period 11.4 s. A hit. Two runs, one start each.

## Runs asked of the loads engineer

Settings as run A in everything not named: BeamDyn blades, PA_Mode 0, DBEMT_Mod 3.

1. Steady 12.4 m/s, published gains, tau1_const 12.6 s, start near 5.2 deg. 120 to 150 s is enough, the first eight swings are wanted.
2. Steady 13.2 m/s, published gains, tau1_const 11.4 s, start near 6.7 deg. As long.
3. Rough wind, a pair: 12 m/s, class B, the wind file already used at 12 m/s with the stiff blades, 60 s lead in and 300 s counted. Once with the published gains, once with the gains cut 15 %. Nothing else changed.

From the pair: equivalent range of the root flap moment at slope 10 for all three blades, of the tower base moment fore and aft at slope 4, pitch travel in deg per second, spread of power, and the share of the pitch movement between 0.06 and 0.10 Hz. Question: does the hunting cost fatigue life, or does rough wind hide it?

The two time constants come from Oye's formula, 1.1 / (1 - 1.3 a) R / U, with the small loop model's mean a of 0.115 and 0.091. By the same sum 12 m/s gives 13.3 s, where run A used 14.1.

## What I expect of the rough-wind pair

Written 04:36 UTC by the skeptic, before any BeamDyn run in rough wind was on file here. Our own running model did the same thing first: 12 m/s, class B, ten minutes, two seeds, drive at once (`faults/scripts/hunting_turbulence.mjs`, commit c841863). It needs 15 % more gain to hunt, so its x 1.15 against x 1.0 stands in for OpenFAST's published gains against the gains cut 15 %.

| Pitch gains, ours | Root flap, equivalent range, slope 10, MNm | Tower base fore and aft, slope 4, MNm | Pitch travel, deg/s | Spread of power, MW |
|---|---|---|---|---|
| x 0.85 | 28.2 / 28.9 | 39.2 / 37.1 | 0.108 / 0.113 | 0.19 / 0.22 |
| x 1.0, calm in steady wind | 28.4 / 29.0 | 41.2 / 38.8 | 0.134 / 0.138 | 0.18 / 0.20 |
| x 1.15, hunts in steady wind | 28.6 / 30.8 | 52.2 / 53.4 | 0.220 / 0.247 | 0.19 / 0.21 |
| x 1.0 with the drive lagging, hunts | 29.7 / 31.0 | 47.0 / 54.1 | 0.172 / 0.237 | 0.20 / 0.25 |

First number seed 1, second seed 2.

- **Blade root: rough wind hides it.** Equivalent range less than 10 % larger with the published gains than with 15 % less. 7 in 10 sure.
- **Tower foot: it does not.** Range 10 to 40 % larger. At slope 4 that is 1.5 to 4 times the damage in the hours spent at this wind. 7 in 10 sure.
- **Pitch bearing and drive: it does not.** Pitch travel 1.4 to 2 times as long. 8 in 10 sure.
- What shows me wrong: a blade root range more than 10 % larger, or a tower range less than 10 % larger.

One seed of five minutes is thin. The same wind file in both runs helps, because only the difference is asked for.
