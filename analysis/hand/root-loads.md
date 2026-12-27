# What the blade root feels

Blade in ten strips of 11.7 m, mass per metre from the turbine's blade file: 3189, 1685, 672, 489, 454, 406, 331, 234, 131, 52, 6 kg/m at 0, 10 ... 100 % span.

## Gravity

First moment about the root, sum of mass x distance: 1.85e6 kg m by hand in ten strips, 1.89e6 with fine ones. Centre of mass 1.89e6 / 68,500 = 27.6 m from the root.
Blade level: 1.89e6 x 9.807 = **18.5 MN m**, reversing every turn: at rated speed without a stop, 7.5 x 525,960 minutes x 25 years = 99 million times.
Our model, amplitude of the edgewise root moment at rated wind: 18.50. OpenFAST 18.46. Gap 0.

## Centrifugal force

First moment about the shaft: 1.89e6 + 68,500 x 3.97 = 2.16e6 kg m. Rated speed 95 / 120.97 = 0.785 rad/s.
Force = 2.16e6 x 0.785^2 = **1.33 MN**, the weight of the blade twice over.
Our model at rated: mean axial force at the root 1.24 MN. Gap -7 %, explained: the bent blade leans back, so part of the lift pushes it towards the hub. Load times slope over the strips of `tip-deflection.md` sums to 0.13 MN; the prebend starts the blade leaning the other way, which takes 0.04 off. 1.33 - 0.09 = 1.24 MN.

**One blade missing**: 1.33 MN no longer balanced at rated speed, turning with the rotor. At the 10.3 rpm that matches the tower's own 0.172 Hz it is 2.16e6 x 1.079^2 = 2.5 MN.

## Gyroscopic moment

Inertia about the shaft: 3 x 1.17e8 (blades, fine strips) + 2.8e6 = 3.53e8 kg m2. Angular momentum 3.53e8 x 0.785 = 2.77e8 N m s.

- Yawing at the published 0.25 deg/s (0.00436 rad/s): 2.77e8 x 0.00436 = **1.2 MN m** of nodding moment. Small beside turbulence: in a five minute run of our model at 10.66 m/s, class B, the nodding moment at the hub has a standard deviation of 7.9 MN m.
- Tower swinging 0.5 m at 0.172 Hz: the top nods at up to 0.0114 rad/s, so the rotor pushes sideways round the yaw bearing with 2.77e8 x 0.0114 = 3.2 MN m.
  Our model in a near vacuum gives 4.3. Gap +35 %. The blades are not rigid: seen from a turning blade this load comes at 0.125 + 0.172 = 0.297 Hz, and a blade that rings at 0.54 Hz enlarges it by 1 / (1 - (0.297 / 0.54)^2) = 1.43, which gives 4.5. With blades made 30 times stiffer the model gives 6.0 against 5.6 by hand for the larger nod of that run, 8 % apart.
