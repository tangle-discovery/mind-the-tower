# Hand calculation, 240 slot / 200 pole outer rotor generator

Run `python hand.py` for every number below. P = published in NREL/TP-5000-75698 table 5-4, C = computed, A = assumed.

## 1. Winding

12 slots and 10 poles repeat 20 times. Neighbouring teeth are 150 electrical degrees apart, coil order A+ A- C- C+ B+ B- A- A+ C+ C- B- B+.

- distribution factor 0.966, coil pitch factor sin(75 deg) = 0.966, **winding factor 0.933** (C)

## 2. What the published table says about itself

| check | result | reading |
|---|---|---|
| sqrt3 x 4770 V x 1084.55 A | 8.96 MVA | cannot carry 15 MW, so 4770 V is not line to line |
| 3 x 4770 V x 1084.55 A | 15.52 MW | equals 15 / 0.9655 = 15.54 MW: 4770 V is **per phase**, at unity power factor |
| 21.03 MNm x 0.792 rad/s | 16.66 MW | 7 % more than that power; 21.03 MNm is the 60 kPa stress target (21.1 MNm), not a result of the voltage and current |
| 4.44 f N kw flux, with 1.06 T as fundamental | 3902 V | the field model gives 3891 V |
| the same with 1.06 T as flat top of a square wave, x 1.211 | 4726 V | close to 4770 V: the table assumes no fringing over a 70 mm magnetic gap |
| 320 mm2 x 960 turns x 4.71 m of copper | 12.9 t, 0.107 ohm at 100 C | table: 9.01 t and 0.16 ohm, which do not fit each other either |

## 3. Gap field and voltage

Magnets on iron, slab solution at the fundamental, k = pi / pole pitch = 19.7 per metre, Carter factor on the full magnetic gap of 65 mm:

    B1 = Br / sqrt(mu) x 4/pi sin(0.8 x 90 deg) x sinh(k hm) / sinh(k (hm + g'))

| | published design | our design |
|---|---|---|
| Br, magnet temperature | 1.28 T (P), 20 C | 1.171 T, N40SH at 85 C (C) |
| Carter factor | 1.069 | 1.076 |
| B1 | 1.076 T (field model 1.10 T at the stator face) | 0.982 T |
| turns in series, systems | 320, one | 130, four |
| phase EMF at rated speed | 3960 V | 1456 V |

## 4. Torque

T = 3 E I / omega per system, current in phase with the EMF.

- published design at 1084.55 A: **16.3 MNm** by hand, 14.3 MNm in the field model. The gap is 14 %, above the 10 % rule. Reason: the hand sum
  leaves out saturation. The coil in a 400 mm deep slot drives leakage flux across the slot that is 78 % of the magnet linkage, it all returns through the teeth, and the magnet linkage falls by 11 %.
- our design needs 896 A by hand and 925 A in the field model for 19.95 MNm (3 %).

## 5. Reactance and power factor

Gap harmonics as current sheets, with the slot opening factor and x / tanh(x) for the depth of the gap; slot permeance h/3b + top/b, times 14/16 because
half the slots hold two phases; end winding permeance 0.5 (A).

| per phase, mH | published design | our design |
|---|---|---|
| working harmonic | 5.3 | 3.5 |
| other gap harmonics | 4.3 | 2.7 |
| slot | 29.9 | 8.6 |
| end | 0.3 | 0.2 |
| total | 39.7 | 14.9 |
| power factor | 0.75 | 0.80 |

The field model gives 31.4 mH (published design) and 13.1 mH (ours) under load. The hand value is 26 % and 14 % high, again because the teeth saturate.
The two columns have different turns, so compare the slot permeance: 2.44 against 1.06. The published slot leaks 2.3 times as much and holds half the copper.

## 6. Losses by hand, our design

- copper 174 mm2 per path (two strips of 22 x 4 mm), 2.6 A/mm2: 401 kW at 100 C including 4.7 % on the slot part for strip eddies (Dowell). The field model finds 45 kW of eddies,
  half of it in the top turn from magnet flux in the open slot, which Dowell does not see.
- iron 58 kW with building factor 1.7 (A)
- magnet and rotor yoke eddies: no useful hand formula; see `em2d.py`

## 7. Slot build, radial, from the slot bottom

pad 1.5, ground wall 2.0, 13 turns x (2 x (4.0 + 0.1) + 0.4) = 111.8, ground wall 2.0, air channel 14, wedge 8, recess 2: **141.3 mm**.
Across at the bottom, half slot: liner 0.5, wall 2.0, strip 22.0, wall 2.0, half slit 2.0: 28.5 mm.

Bending the 22 mm wide strip on edge about a 38.5 mm inside radius stretches the outer edge by 22 / (2 x 38.5 + 22) = 22 %. Soft copper takes that (more than
35 % at break is usual, A); the strip maker's bend test settles it.
