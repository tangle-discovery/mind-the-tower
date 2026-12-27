# Gap between tip and tower, and how long a blade takes to pass

## Budget, rated wind, blade pointing down

Distances upwind of the tower axis, at the tip:

| Item | Arithmetic | m |
|---|---|---|
| Hub in front of the tower | 12.10 x cos 6 deg | +12.0 |
| Tilt 6 deg and cone 4 deg lean the blade away | 120.97 x sin 10 deg | +21.0 |
| Prebend | 4.0 x cos 10 deg | +3.9 |
| Unloaded tip in front of the axis | | 36.9 |
| Tower radius 32 m above the sea | 10.0 / 2 | -5.0 |
| **Gap at rest** | | **31.9** |
| Blade bends at rated wind | 14.2 x cos 10 deg | -14.0 |
| Tower top moves downwind | 1.05 | -1.05 |
| and nods back, which swings the lower blade away | 1.05 x 0.0112 rad/m x 122 | +1.4 |
| Tower wall itself moves at that height | | -0.1 to -0.2 |
| **Gap at rated wind** | | **18.1** |

Our model 17.8 m in steady wind, OpenFAST 17.7 m. Gap of the hand value 2 %; the model also takes off half the blade's thickness and tries leading and trailing edge.
In turbulence, waves and gusts the model's smallest value is in `validation/gap_sweep.csv`.

**What would it take to hit?** 31.9 m of bending, 2.2 times the rated value, so in a slow overload 2.2 times the rated load. At rated wind the laminate is at 0.22 of its strength in our model, which leaves a factor 4.5 before the first section fails. By this sum a blade that is pushed slowly touches the tower before it breaks. Whether the wind can push that hard with the pitch stuck is a question for the running model: `validation/gap_sweep.csv`.

## Passing time

- Three blades at 7.5 rpm: 60 / (3 x 7.5) = **2.67 s** between passes (0.375 Hz).
- The tip crosses the tower's 10 m width in 10 / 95 = **0.105 s**.
- At 23 m in front of the axis the tower slows the air by (5 / 23)^2 = 4.7 %, over a width of about 2 x 23 m: 46 / 95 = 0.5 s.
- Flap period 1 / 0.56 = 1.8 s: the blade has passed before it can answer.
- 0.375 Hz lies 2.2 times above the tower's 0.172 Hz, and one turn (0.125 Hz) lies 1.4 times below it. At the slowest speed, 5 rpm, the passes come at 0.25 Hz, 1.45 times above.
