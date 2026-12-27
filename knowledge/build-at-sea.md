# Building it at sea: the order, the hours, the limits

For the assembly designer (`build.json`). Written 24 December 2026 by the second old hand.

Each number says who said it. **Published** means I read it in the document named. **Computed** means I worked it out from published numbers and show how. **Not on file** means I looked and could not read a source.

## Read this first

1. **Nobody publishes hour by hour times for a real 15 MW machine.** The step times below are the defaults of an open cost model (ORBIT) and a developer's guide written for 10 MW machines. The real 15 MW campaigns give only a pace: about six days a turbine, weather and port calls included.
2. **The waves stop the blade lift before the wind does.** On a monopile the tower top sways with the sea while the blade hangs nearly still. This was measured at Trianel Windpark Borkum II (row `blade-mating-waves`).
3. **The first blade is the heaviest turn.** One blade held out level pulls the rotor round with 19.7 MN m. Rated torque is 19.8 MN m. The turning gear must hold about full generator torque while the crew bolts (computed below).
4. **Wet nuts brought down a tower.** Bolts have a clock and a roof: keep them dry, and do not leave a flange half tight (row `wet-nut-lemnhult`).

## The machine being lifted

| Piece | Mass, t | Source |
|---|---|---|
| Monopile, 10 m across, 45 m in the seabed | 1,318 | IEA 15 MW report, Table 1-1, page 5 |
| Transition piece, 15 m above the sea | 100 | same report, page 21 ("100 t for the transition piece") |
| Tower, 10 m across at the base | 860 | same, Table 1-1 |
| Nacelle with generator and hub | 821 | same, Table 5-1, page 26 (820.888 t) |
| Nacelle without hub | 631 | same, Table 5-1 (630.888 t) |
| Each blade | 65 | same, Table 1-1 |
| Rotor and nacelle together | 1,017 | same, Table 1-1 |

The current reference files in this repository give slightly different masses (blade 67.9 t, tower 853 t, monopile 1,310 t, rotor and nacelle 946 t). Use `build/derived.json` for the model. The table shows what the 2020 report printed.

The nacelle with its hub is the lift that picks the ship. The first commercial 15 MW machines were set by a jack-up whose new main crane lifts 1,600 t (Heavy Lift News, 25 April 2025). Another ship on the same site carries a 2,200 t crane (The Energy Data, on the last He Dreiht turbine).

## The order

Order of the tower, nacelle and blades: published in the BVG Associates guide, page 97, which calls nacelle plus hub first and then three single blade lifts "current preferred practice". The same order is in Oelker and others 2021, Figure 6, page 8. Seabed steps: same guide, page 81.

| Step | Waits for | Hours | Who says | Limit |
|---|---|---|---|---|
| 1. Ship arrives, jacks up or holds position | seabed survey, leg check | 4 jack-up, 2 floating | BVG guide p. 81 | see "Legs" below |
| 2. Prepare | 1 | 1 | BVG guide p. 81 | |
| 3. Upend the pile and stand it in the gripper | 2 | 1 | BVG guide p. 81 | |
| 4. Drive the pile | 3 | 6 (guide, piles up to 10 m across). ORBIT default: 20 m an hour, so 2.25 h for our 45 m, driving only (computed) | BVG guide p. 81; ORBIT defaults file | |
| 5. Set the transition piece | 4 | release 2 | ORBIT report Table 4, p. 21 | |
| 6a. Bolt it | 5 | 4 | ORBIT report Table 4, p. 21 | |
| 6b. or grout it | 5 | pump 2, cure 24 | ORBIT report Table 4, p. 21 | |
| 7. Second ship arrives with towers, nacelles, blades. Jacks up | 6, cable work clear | position 2, survey 1 | ORBIT report Table 4, p. 21 | |
| 8. Tower, in one piece or two | 7, clean dry flange | per lift: release 3, hoist at 100 m an hour, attach 6 | ORBIT report Table 5, p. 27, and p. 7 | crane 15 m/s in ORBIT's example ship |
| 9. Nacelle with hub | 8, tower flange at least snug all round | release 3, hoist 1.5, attach 6, crane change 1 | same | same |
| 10. Blade 1 | 9, hub turned and pinned | release 1, hoist 1.5, attach 3.5 | same | 12 to 13 m/s; Hs 1.0 m bare, 1.6 m with a damper |
| 11. Turn the hub 120 degrees, pin it, blade 2 | 10 | as 10 | same | same |
| 12. Turn again, pin it, blade 3 | 11 | as 10 | same | same |
| 13. Final bolt passes, cables, inspection | 12 | not on file | | |
| 14. Legs up, ship leaves | 12 or 13 | about 3 | Guachamin-Acero and others 2020, Table 1, p. 5 | |
| 15. Commission | 13, array cable | not on file | | |
| 16. First bolt check | running | see "Bolts" | | |

**Sum, computed.** Steps 8 to 12 with ORBIT's defaults, two tower lifts, 150 m hub: tower 20.25 h, nacelle 11.5 h, blades 19.0 h. That is 50.75 h of work with no weather at all.

**That does not agree with the guide.** The guide says a turbine takes "about 24 hours" from the ship taking position to leaving (page 97). ORBIT's own defaults say twice that. The gap is mostly the attach times: 6 h for each tower piece and the nacelle. A crew bolts one flange while the crane fetches the next piece, and ORBIT lays the steps end to end. Use 24 h as the good day and 51 h as the plain sum. Measured blades sit between: 4 h each at Borkum II, 2.5 h with a damper.

## The real 15 MW pace

- **He Dreiht, German North Sea.** 64 machines of 15 MW, hub at 142 m, rotor 236 m. Started April 2025 (Heavy Lift News, 25 April 2025). Two ships in turn (The Energy Data).
- **Baltic Power, Poland.** 76 of the same machine. The first was reported up on 7 July 2025 (Baird Maritime) and all 76 were reported done on 7 October 2026 (Offshore Source). That is 457 days, so **6.0 days a turbine**, port calls, weather and winter included, with two ships used during the job. Computed from report dates, so good to a few days in the total.

A visitor who hears "24 hours" and "six days" is hearing both truths. The lifts are one day. The sea takes the other five.

## Wind and wave limits

| What | Limit | Who says |
|---|---|---|
| Blade lift, normal maximum | 13 m/s at hub height | BVG guide p. 97 |
| Blade lift, used in the Borkum II simulation | 12 m/s | Oelker and others 2021, Table 1, p. 8 |
| Blade lift, bare tower on a monopile | Hs 1.0 m | same, p. 9 |
| Blade lift, tuned mass damper in the nacelle | Hs 1.6 m | same, p. 9 |
| Setting a jack-up's legs | Hs 1 to 2.5 m by period and heading; 2.0 m used in practice; worst near a 9 s wave | Guachamin-Acero and others 2020, p. 13 |
| Installation ships in general | Hs 1.5 to 3.2 m, wind 12 to 30 m/s | ORBIT report, p. 6 |
| Shaking of parts on deck | about 0.5 g, set by the turbine maker | BVG guide p. 97 |

Our site has a mean significant wave of 1.4 m at the mean wind (`machine.json`). So on an ordinary day at our site **the bare tower limit of 1.0 m is already passed, and the damped limit of 1.6 m is not**. The damper is not a luxury here. The designer should show it.

## The unbalanced rotor, computed

Blade 65,250 kg, centre of mass 26.8 m from the root (IEA report, Table 2-1, page 8), hub radius 3.97 m.

- Torque of one blade held level: 65,250 x 9.81 x 30.77 = **19.7 MN m**.
- With two blades on and the third flange level, the other two stand 120 degrees either side. Their moments add up to the same 19.7 MN m.
- Rated torque: 15 MW / 0.957 / 0.792 rad/s = **19.8 MN m**.

So the rotor lock pins and the turning gear are sized by the build, not by the wind. If the generator is used as the turning motor, it needs about rated torque at standstill, with the same few coils carrying the peak current all the while. Check their heating. Some lifting yokes take the blade at an angle, so the rotor need not turn at all (Jiang 2021, page 16, on the Blade Dragon yoke).

## Blade to hub: what the crew sees

The root carries a ring of studs. A few guide pins are longer and find their holes first. Jiang 2021, page 16: the "long guide pin will enter a flange hole before other bolts". The same page reports that knocks at the root "can lead to damaged guide pins and delayed offshore operations". Guachamin-Acero and others 2020, page 1, put the gap at "only a few millimeters".

## The bare tower

A tower without its nacelle sheds vortices and has almost nothing to damp them.

- GE's strake patent US 11585321 says the sway "can reach upwards of +/- 2 m amplitude in the field, making continued installation of the tower and machine head essentially impossible". The patent gives no measurement behind it.
- Three risky places: standing on the quay, standing on the ship, and standing on the pile before the nacelle. Livanos's thesis (TU Delft), page 2, says the last window "is short" and the nacelle's mass then helps.
- Rule for `build.json`: step 9 follows step 8 in the same weather window. A maker's written limit for how long a bare tower may stand is **not on file**.

## Legs

A jack-up stands on the seabed by pressing each leg in with more load than it will ever see. If a stiff layer lies over a soft one, the leg can drop through. In July 2021 the converted platform Shengping 001 did this off Huizhou while pressing its legs in. It tilted and sank: one dead, three missing. Source: a 2026 paper in *Processes* 14(21) 3501 that draws on the investigation. I could not open the official report.

So step 1 is not "park". It is a load test of the seabed, one leg at a time, before anything is lifted.

## Bolts

| Joint | Count and size | Who says |
|---|---|---|
| Pile to transition piece, a Belgian farm | 84 of M72, class 10.9 | Vanden Haute and Pire 2020, p. 1 |
| Pile to tower, a 15 MW machine | **not on file** | |
| Tower flange of a 3 MW land machine | 100 of M64 | Lemnhult report RO 2017:01, pp. 37 and 48 |

**For our 10 m tower base, computed.** On a 9.7 m bolt circle at a pitch of 2.2 to 2.5 bolt diameters: 169 to 192 bolts of M72, or 152 to 173 of M80. Preload at 70% of tensile strength: 2,420 kN for M72 and 3,040 kN for M80. The designer's number comes from the flange load, not from this. This is only what fits.

**M72 or M80.** The Empire Engineering guide, page 17, says "Most designers consider the M72 HV bolts ... to be inadequate" for the next machines, and that M80 is on sale but outside the standards everybody designs to. A study for a rival joint (C1 Connections, 2025, page 8) says of 15 MW and up that "the capacity of the bolted L-flange is near to its limits or exceeded". They sell the alternative, so weigh it.

**Tightening order that the investigators found was needed** (Lemnhult):
- Keep bolts and nuts under a roof until the moment they go in. The wax on the nut is spent after one tightening. Do not reuse it.
- Nothing between the flanges. At Lemnhult the fitter saw ice squeeze out as he tightened (page 37).
- The maker allowed at most seven days between the first pass and full torque. The fallen tower stood about three weeks (page 95).
- A second go with the torque wrench proves nothing if the thread has rusted. The wrench clicks and the bolt is still slack (page 96).

**After it runs.** On 4,200 M72 bolts with tension indicating nuts, about 5% had fallen below 70% of yield in the first round, 3% in the second and 1% in the third (Vanden Haute and Pire 2020, page 2). Loose ones sat anywhere on the ring, with no link to wind or wave direction (page 3).

## What I could not find

- An hour by hour log for any 15 MW turbine.
- The bolt count and size of a real 15 MW tower base.
- A maker's written limit for a bare tower.
- Hammer blows and energy for a 10 m pile of this mass.

## Sources

- Gaertner and others 2020, NREL/TP-5000-75698, https://docs.nlr.gov/docs/fy20osti/75698.pdf
- BVG Associates 2019, Guide to an Offshore Wind Farm, https://cms.ore.catapult.org.uk/wp-content/uploads/2019/04/BVGA-5238-Guide-r2.pdf
- Nunemaker and others 2020, ORBIT, NREL/TP-5000-77081, https://docs.nlr.gov/docs/fy20osti/77081.pdf, and defaults at commit ed8f76c of https://github.com/WISDEM/ORBIT
- Oelker and others 2021, Energies 14, 3778, https://doi.org/10.3390/en14133778
- Jiang 2021, Renewable and Sustainable Energy Reviews 139, 110576, https://tethys.pnnl.gov/sites/default/files/publications/Jiang-2021.pdf
- Guachamin-Acero and others 2020, Wind Energy, https://docs.wind-watch.org/offshore-blade-replacement.pdf
- Vanden Haute and Pire 2020, Results in Engineering 5, 100064, https://www.vliz.be/imisdocs/publications/380053.pdf
- Statens haverikommission 2017, RO 2017:01, https://shk.se/download/18.2d6f089b18faca29dc819f7a/1698926730927/RO2017_01-Slutrapport-Lemnhult.pdf
- Empire Engineering 2023, Guide to Offshore Wind Foundations
- C1 Connections and JBO 2025, 25A514-JBO-1001-DRCD-04
- Livanos, Investigation of Vortex Induced Vibrations on Wind Turbine Towers, TU Delft
- US 11585321 B2, https://patents.google.com/patent/US11585321B2/en
- Heavy Lift News 25 April 2025; Baird Maritime 7 July 2025; Offshore Source 7 October 2026; The Energy Data on He Dreiht
