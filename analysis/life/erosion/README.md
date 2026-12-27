# Rain on the leading edge

**The tip of this blade runs at 95 m/s. With a good polyurethane topcoat the rain at Nantucket starts to break it after about 3 years (range 1.8 to 3.1 with the published strength spread, 2.8 by the second method). Bare gelcoat lasts about four months. A new polyurethane tape should stand 11 years or more in rain alone, but tapes in service mostly peel first.**

Slow to 70 m/s whenever it rains harder than 2 mm/h: 88 hours a year, 322 MWh a year (0.47% of the energy), and the tip lasts 7.2 years instead of 3.1. That is about 80 MWh a year for each extra year of life.

| file | what |
|---|---|
| `erosion.mjs` | the model, live on the page: `erosionLife({tipSpeed, rain, coating, slow})` |
| `run.mjs` | writes the CSV files and `summary.json` |
| `check.py` | second method: other language, the measured joint table of wind and rain instead of fitted curves, fine steps |
| `rain_fit.py`, `rain_nantucket.json` | 8.9 years of hourly rain and wind (measured) |
| `erosion_span.csv` | radius, speed, years for each coating |
| `erosion_sensitivity.csv` | speed exponent, strength, tip speed, rain, site |
| `slow_in_rain.csv` | the trade: threshold, speed, years, hours, MWh |

## By hand
1 m of rain a year falls at about 6 m/s, so a surface moving at 95 m/s meets 95/6 = 16 times as much: 16 m of water a year on the nose if it ran at full speed all year. The rotor is at full speed for a bit over half of the wet hours, weighted by damage: about 9 m a year. The topcoat stands 24.4 x (100/95)^9.58 = 40 m at 95 m/s, less at the top of the turn where the falling drop adds its own 6 m/s: about 30 m. 30 / 9 = 3.3 years. The code says 3.1.

## Where the strength comes from
- Polyurethane topcoat, **published**: whirling arm tests with four drop sizes at 90 to 150 m/s, Bech et al. 2022, doi 10.1016/j.renene.2022.06.127. Numbers of the law as printed in Barfknecht and von Terzi 2025, Wind Energ. Sci. 10, 315, eqs 5 to 8.
- Conventional coating, **published**: H = 5.8 m at 100 m/s, exponent 7.69. Hawkins and Nyboe 2019, as tabulated in Caboni et al. 2025, Wind Energ. Sci. 10, 1123, table 2. The same table shows exponents from 5.7 to 18.8 for polymer coatings.
- Bare gelcoat, **computed** as an upper bound: one polyester gelcoat sample was worn through to the glass in 60 minutes at 123 to 157 m/s in 30 to 35 mm/h (Haag, shown in Keegan et al. 2013, J. Phys. D 46, 383001, fig. 4). That is 0.6 m of water at 123 m/s, so at most 3 m at 100 m/s with exponent 7.7.
- Tape, **computed** as a lower bound: the same rig, 6 hours, tape still protecting (fig. 5 there): 4.4 m at 150 m/s. The same tape after 1000 h of ultraviolet light failed. 3M gives more than 6 h for its W8607 tape at UDRI without stating the speed.
- Springer's 1976 formula with the reference's own gelcoat strength (74 MPa) says 170 to 67,000 m at 95 m/s. The rig says about 4. We do not use it. `check.json` has the numbers.

## Checks we did not tune to
| check | published | ours | verdict |
|---|---|---|---|
| Anholt and London Array, 120 m rotors at 82 m/s, opened 2013, blades taken down for new leading edges from April 2018 | 4.6 years to the repair campaign | 3.7 years with a conventional coating, 1.9 bare gelcoat, 25 with the modern topcoat | hit only if the blades had an ordinary coating. Which coating they had is **not on file**, so this test cannot separate the materials |
| Same turbine as ours at two Danish sites with 0.6 m of rain a year, 2.38 mm law (Bech 2022) | 2.8 (Skagen), 5.0 (Aalborg) | 3.1 windy, 4.0 calmer | hit |
| Life with the drop size law over life with the 2.38 mm law | 2.35 on average over 18 sites | 1.72 | miss by 27% |
| Life bought for 1% of the energy | x7 (threshold on wind only) to x13 (optimal), Barfknecht 2025 | x5.9 with one threshold and one speed | low, as a cruder rule should be. We also leave out the drop slowing down |

Sources for Anholt: Orsted interim report Q1 2018, page 3; offshore-energy.biz, 26 April 2018. Rotor speed 5 to 13 rpm: Siemens data sheet for the SWT-3.6-120.

## What the model leaves out, and which way it pushes
- Hail, sand, salt, sunlight, bubbles and bad bonding: shorter life. Not computed.
- The drop slows in the air piled in front of the nose: longer life, x2.0 to 2.3 by the published estimate. Left out because the rig that gave the strength has the same effect in part.
- Hourly rain hides the peaks: shorter life.
- The weakest input is the **coating strength at 95 m/s**. The tests that define it lie mostly above 100 m/s. Turning the exponent from 8 to 11 about the middle of the tests moves the answer from 1.9 to 4.2 years. A rig test at 90 to 100 m/s that runs for about 100 hours would settle it.
