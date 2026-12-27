# What is already known, and where the map ends

Searched on 24 December 2026. Two questions: what stops a turbine from growing, and what shakes this one when it stands still.
"Read" means the document was opened and the number seen there. "Abstract" and "excerpt" mean only that much was seen.

## Short answers

1. **Has anyone ranked all eight limits together?** We did not find it. The eight are tip clearance, edgewise gravity fatigue, flutter, parked vibration, main bearing, pitch bearing, leading edge erosion and crane. The nearest thing is a 2026 risk ranking of blade failures by Kolios and others. Its abstract names erosion, spar cap, glue, lightning and instability, and names no bearing, crane or tower clearance. We could not open the paper, so this is the one to check before claiming anything new.
2. **Is parked vibration of the IEA 15 MW settled?** No. At least three groups have computed it. They agree that it happens and disagree on what drives it. We found no measurement from a real machine of this size.

## Part 1. What stops it growing

### Who said what comes first

| Who | Machine | What stopped it | Number | How seen |
|---|---|---|---|---|
| Putnam 1948 | 1.25 MW, 53 m | money | best size about 200 ft (61 m) and 1.5 MW | read |
| Ormiston 1973 | any | own weight | wind stress stays the same with size, gravity stress grows with radius, power per weight falls | read, page 83 |
| Boeing on MOD-2, 1979 | 2.5 MW, 91 m | nothing met yet | 300 ft "may well be the practical size limit of the future wind turbines even though no specific restraints were encountered" | read, page 343 |
| NASA workshop blade panel, 1979 | any | own weight, unless something practical comes first | no number: "at this time we cannot adequately say where this limit is" | read, pages 430 and 433 |
| UpWind 2011 | 20 MW, up to about 250 m | nothing absolute | "A 20 MW turbine is feasible" | read, cover and summary |
| Sieros and others 2012 | 5 to 20 MW | own weight, then local buckling in their stress sums | buckling limit does not change with scale, weight stress does | read in part |
| Sandia 100 m series, 2011 to 2014 | 13.2 MW | flutter and mass on the first glass blade | margin about 1.0, later 1.30 or 1.94 for the same blade | 2013 paper read, 2011 report not on file |
| Ashuri and others 2016 | 5, 10, 20 MW | cost, through blade mass from tower clearance and gravity edgewise load | edgewise moment by simple scaling goes with the fourth power of radius, flapwise with the third | read, pages 5 and 12 |
| Ashuri and others, 20 MW model | 20 MW | three together | tip 18.1 of 18.3 m, root edgewise fatigue 0.70 of 0.70, tower base fatigue 0.70 of 0.70 | read, Table 10 |
| IEA 15 MW, 2020 | 15 MW, 240 m | tip clearance | worst tip deflection 22.8 m against 30.0 m clearance; full blade fatigue not done | read |
| Yao and others 2022 | 50 MW, 250 m blades, downwind, two blades | inboard edgewise fatigue, then flutter | first design under 20 years at the root | read in part |
| IEA 22 MW, 2024 | 22 MW, 284 m | tip deflection and flap moment | 20 m deflection limit active, strain not active | read, PDF pages 22 and 25 |
| Mehta and others 2024 | 10 to 20 MW in a North Sea farm | money | cheapest at 16 MW and 236 m | read, abstract and results |
| Big Adaptive Rotor 2021 | 5 MW on land, 206 m | road and rail | blades over 75 m do not travel by usual means | read |

### What the table says

- **Upwind machines meet the tower first**, and they say so themselves: the 15, 20 and 22 MW designs were all shaped by tip clearance. That is partly a choice. The designers wrote the clearance limit into the optimiser and left other limits out.
- **Edgewise fatigue is the one left undone on this machine.** The report says so in its own summary. In the only 20 MW study we found that carried both limits, it was reached together with clearance.
- **Flutter is argued over inside one laboratory.** See the row `one-blade-three-flutter-answers`. The one full scale test we found, on a 7 MW Siemens machine, found an edgewise instability and not the textbook one.
- **Money may stop it first.** The 2024 optimum is 16 MW and 236 m, almost this machine.
- **We never saw these in the same optimiser as the others**: parked vibration, main bearing, pitch bearing, leading edge erosion, crane.

### The square-cube law, first author

For wind turbines the oldest use we read is Ormiston, June 1973. He puts the name in quotation marks, as something his readers knew already. The general idea is far older. Who first used it for windmills: not on file.

### Not opened, worth opening

- Kolios, Dimitrov, Fajar, Capaldo, Technology qualification plan for very large wind turbine blades, Energy Reports 2026, https://doi.org/10.1016/j.egyr.2026.109704. Abstract only.
- Advancing Offshore Wind Capacity Through Turbine Size Scaling, Energies 19, 1625, 2026, https://www.mdpi.com/1996-1073/19/7/1625. Excerpt: returns may thin above about 15 to 18 MW.
- Ashuri, Beyond Classical Upscaling, thesis, Delft 2012, https://doi.org/10.4233/uuid:d10726c1-693c-408e-8505-dfca1810a59a.
- INNWIND final reports. The link we tried is dead.
- Molly, Maximum economic size of wind energy converters, 1989. Cited by Ashuri. Not found.

## Part 2. Standing still in a side wind

### Published numbers for the IEA 15 MW

| Who | Tool | Case | Result | How seen |
|---|---|---|---|---|
| Höning and others 2026 | flow simulation with flexible blades, isolated | 35 m/s, one blade at 60 degrees pitch, yaw swept 0 to 90 at 0.17 degrees per second | shaking between 30 and 43 degrees yaw, up to 3.5 m | read |
| same | same | yaw held at 37 degrees | limit cycle 9.5 m at 180 s, edgewise, 0.68 Hz | read, page 1539 |
| same | same | yaw held at 60 degrees | stable; wake near 2 Hz, Strouhal 0.15 on 2.6 m | read |
| same | same | 60 degrees, 11.77 m/s | small vibration only, though the shedding frequency matched | read, page 1549 |
| Loubeyres and others 2022 | OpenFAST and DeepLines | idling, strong cross wind | large vibration in two sectors; very sensitive to lift curves; codes agree with each other | abstract |
| Meng and others 2025 | HAWC2 family | with and without vortex generators | unstable yaw 11.39 to 32.26 degrees; generators shrink the sector by about 23 percent | excerpt |
| Cacciola and others 2026 | about ten codes | running, not parked | frequencies agree within about 5 percent; the spread in turbine damping is as large as the damping | read |
| Vlastos and others 2026 | lift oscillator on the tower | idling, tower shedding | higher tower bending swings | abstract |

Structural damping in these: 3 percent log decrement edgewise, which is 0.48 percent of critical. It was assumed, not measured. See the row `how-fast-do-i-ring-down`.

### The smaller sister, IEA 10 MW

- Isolated blade: about 1.18 m with structural damping and about 1.6 m without (Grinderslev and others, Wind Energy Science 7, 2201, 2022, read). The same wind gave several different final swings depending on the start.
- Whole turbine free: almost 17 m at 1300 s, in the 0.55 Hz yaw mode, damping 0.26 percent of critical (Pirrung and others 2024, read).
- So the tower's twist, not the blade alone, set the size. **Nobody we found has done this for the 15 MW.** Höning's referee asked about it and the authors named it as future work.
- Flow programs from DTU and Siemens Gamesa agree well when wind runs along the blade and disagree when it crosses it square (Grinderslev and others, Wind Energy Science 8, 1625, 2023, read).

### The two sides, and a test that could separate them

- **Wake locks to the blade.** Höning, and DTU for the 10 MW.
- **Stall takes the damping away.** The engineering codes.
- A check anyone can do: at Strouhal 0.15 and 35 m/s, shedding at 0.68 Hz needs a chord of 7.7 m, or 6.7 m if only the wind across a blade leaning 30 degrees counts. The widest chord here is 5.76 m. Plain shedding is too fast to be the cause at storm speed. Höning says the same from the flow pictures. At 11.8 m/s it fits a 2.6 m chord, and there the wind was too weak to build a swing.
- **Test.** Hold the angle and raise the wind. A wake that locks makes a window, with an upper edge. Stall makes a floor, with no upper edge. Then change the lift curves by 20 percent: only stall moves.
- We found no paper that has swept wind speed at fixed angle on this blade and reported the upper edge. That is a small, new, doable thing.

### The other parked shake: the tower

A 14 MW machine at Østerild shook in its second tower mode at about 28.5 m/s with the rotor idling (Kurniawati 2026, read). By our rough beam sum this tower has its second mode at 1.25 Hz, close to that machine's 1.19. Its wind would be 30 to 40 m/s. We found no study of the second tower mode for the IEA 15 MW.

## Where we searched

- OpenAlex, by title and abstract, several queries each on scaling limits, rankings and standstill.
- OSTI and NASA NTRS, by keyword. Copernicus journals, with their open reviews. DTU's open files. University archives at Bochum, Hannover, Delft, Michigan, Illinois, Aalborg and Strathclyde.
- General web search in English, Danish, German, French, Japanese and Russian.

## Doors that stayed shut

HAL, OpenEdition, IOP, ScienceDirect, MDPI, Wiley and La Houille Blanche are closed to automated readers, and we left them closed. A person with a browser can open most of them in a minute. First to open: the Kolios paper, the Loubeyres paper, and the 2026 thesis on stall vibration of the IEA 15 MW on HAL (tel-05627487).
