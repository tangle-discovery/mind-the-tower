# Edge search: pitch bearing sweep and main bearing life above 10 MW

Searched on 24 December 2026. The question: has anybody published how far the pitch bearing of the IEA 15 MW rocks, what that does to its raceway, or how long its main bearings last?

**Short answer.** We found no published pitch bearing wear or life study for the IEA 15 MW, and no published life for its main bearings as drawn in the 2020 report. "We found none" is what the searches below support. It does not prove that none exists.

## Pitch bearing: what is in print

"Whole sweep" means from one end of the swing to the other. x/2b is the ball's travel on the raceway divided by the contact width.

| Source | Machine or bearing | Sweep and x/2b | What happened |
|---|---|---|---|
| Behnke and Schleich 2023, pp. 294 to 299 | 2.6 m ball bearings, rig | rocking 0.8 deg whole sweep, x/2b 2.9 to 3.6 | wear in every steady test |
| same | same | 2.0 deg whole sweep, x/2b 8.1 | worst wear of the amplitudes tried |
| same | same | one 8 deg whole sweep every 10 or 50 cycles | no wear seen after 40,000 cycles |
| same | same | the same sweep every 100 cycles | a first mark |
| same | same | one 1.6 deg whole sweep every 50 cycles | rusted all the same |
| Bartschat and others 2023, p. 1501 | 7.5 MW reference machine with individual pitch, scaled and real bearings | 0.7 deg most often, 3 deg at most; x/2b about 5, up to 25 | mild wear after a 13.7 h sequence |
| Stammler 2023, p. 1830 | 5 m ball bearing | sweep of about 4 deg, x/2b 30, every 30 cycles | partly protected |
| NREL guide DG03 of 2024, p. 41 | field experience, mostly four point ball bearings | not given | raceway wear has rarely put a bearing out of use |

**A trap in the numbers.** Behnke and Schleich give half the sweep. Their Table 3 shows it: 0.8 deg/s at 0.32 Hz fits a half sweep of 0.4 deg. Stammler's 4 deg at x/2b 30 on a 5 m bearing fits a whole sweep. The 2024 NREL guide uses the whole sweep and says some references define it differently (p. 4). Numbers copied across without this step are wrong by a factor of two.

## The IEA 15 MW: our estimate, not a published result

Hummel and others 2025 simulated this machine on a monopile at 15 m/s with 8 percent turbulence. They print actuator duty, the mean pitch rate divided by 2 deg/s (p. 2019):

- duty 0.055 with 16.4 percent of the extra effort of full individual pitch, for half of the load relief
- duty 0.094 with 50 percent of the extra effort, for 87 percent of the relief

A straight line through those two points gives 0.036 with no individual pitch and 0.152 at full effort. If all of the travel were one even swing per turn at 7.56 rpm (0.126 Hz), then whole sweep = mean rate / (2 x 0.126):

| Case | Mean rate | Whole sweep | Ball travel on a 5 m circle | x/2b at 2.8 mm |
|---|---|---|---|---|
| half effort | 0.19 deg/s | 0.75 deg | 16 mm | 6 |
| full effort | 0.30 deg/s | 1.2 deg | 26 mm | 9 |

So full individual pitch on this machine sits close to x/2b 8, where the 2.6 m tests wore worst, and far below the 29 and more that protected.

What is soft in this estimate:

- The travel is not all at one swing per turn, so the once per turn sweep is smaller than shown and there are other cycles on top.
- One wind speed, one turbulence level and one controller.
- The bearing is not in the 2020 report as far as we could find. The 5 m circle and the 2.8 mm contact width are assumed, from the 5.2 m root and from the contact width implied by the 2.6 m tests at 2.55 GPa.
- A three row roller bearing has line contacts. The ball bearing results may not carry over.

**What our model can add.** Run the published controller over the full wind range, count every sweep on the raceway in x/2b, and count how many small sweeps go by without a protecting one. We found nobody who has printed that for this machine.

## Main bearing: what is in print

| Source | Machine | Number | Note |
|---|---|---|---|
| Gupta and Nejad 2026, preprint, pdf p. 24 | IEA 15 MW drivetrain on a tension leg floater | L10 of 5.3 h and 13.9 h when sized for ultimate load only; target 219,150 h | the authors' own shaft, not the one in the 2020 report |
| IEA report 2020, p. 27 | IEA 15 MW | tapered double outer bearing upwind, spherical roller downwind, "with a basic lifetime estimation for ultimate loads" | no catalogue load and no life printed |
| Reference model files, commit 28ae083 | IEA 15 MW | mb1Type CARB, mb2Type SRB | does not agree with the report |
| Quick and others 2026, pp. 493 and 502 | 10 MW, farm of 32 | wakes cost 16 percent of rated life on average, 20 to 25 percent at most | lives still "far exceed" 20 to 30 years by this sum |
| Ishihara and others 2025, as retold by Quick p. 495 | not checked | 144 years falls to 39 with clearance, 9.7 with inertia as well | secondary; Quick and others doubt how it was done |
| NREL 94160 (waked 15 MW floater) | IEA 15 MW, floating | damage only relative: twice the upstream machine at one position in stable air | no life in years |
| WES 10, 2903, 2025 (wind veer) | 15 and 22 MW, floating | loads and relative change | no life in years found |
| Hart and others 2023, pp. 4 to 5 | 7,707 turbines, mostly geared and on land | one in ten replaced by 10.5 years | no direct drive result can be read from it |

**What our model can add.** One named bearing, its catalogue load, the fixed machine, all winds, and hours printed with the method. For 25 years at 7.56 rpm the catalogue load must be about four times the mean working load, because (C/P)^(10/3) must reach 99 million turns.

## Where we looked

- Wind Energy Science, by search and by opening the papers listed here.
- NREL reports on docs.nlr.gov. The old docs.nrel.gov address failed.
- Web searches in English for the IEA 15 MW with pitch bearing, blade bearing, wear, life, raceway, duty cycle, main bearing, L10 and ISO 16281.
- Web searches in German for blade bearing rigs and grease runs, and in Japanese for pitch bearing and brake accidents.
- Fraunhofer IWES press release of January 2021 on the 6.5 m blade bearing rig: it says wear was reproduced and prints no sweep or cycle numbers.

## What we could not open

- Stammler and others 2020 on load reduction and bearing movement (doi 10.1002/we.2428), behind a paywall. A search extract says most individual pitch cycles on the 7.5 MW machine lie beyond 1.55 deg, x/2b 10 to 15, and that the authors expect no extra false brinelling. We have not read it. It is the most important paper to get for this question.
- Schwack and others 2022 (doi 10.1002/we.2693), behind a paywall.
- Krathe and others 2025, the earlier paper on the good side of a wake.
- Maker data on any bearing above 10 MW. Not on file.

## Links

- Behnke and Schleich 2023: <https://wes.copernicus.org/articles/8/289/2023/wes-8-289-2023.pdf>
- Bartschat and others 2023: <https://wes.copernicus.org/articles/8/1495/2023/wes-8-1495-2023.pdf>
- Stammler 2023: <https://wes.copernicus.org/articles/8/1821/2023/wes-8-1821-2023.pdf>
- NREL DG03, 2024: <https://docs.nlr.gov/docs/fy24osti/89161.pdf> and 2009: <https://docs.nlr.gov/docs/fy10osti/42362.pdf>
- Hummel and others 2025: <https://wes.copernicus.org/articles/10/2005/2025/wes-10-2005-2025.pdf>
- Gupta and Nejad 2026: <https://wes.copernicus.org/preprints/wes-2026-105/wes-2026-105.pdf>
- IEA 15 MW report 2020: <https://docs.nlr.gov/docs/fy20osti/75698.pdf>
- Quick and others 2026: <https://wes.copernicus.org/articles/11/493/2026/wes-11-493-2026.pdf>
- Hart and others 2023: <https://docs.nlr.gov/docs/fy23osti/86228.pdf>
- WES 10, 2903, wind veer, read from the OSTI copy: <https://www.osti.gov/pages/servlets/purl/3014929>
- Waked 15 MW floater, NREL copy: <https://docs.nlr.gov/docs/fy25osti/94160.pdf>
- Fraunhofer IWES 2021: <https://www.energie.fraunhofer.de/de/presse-medien/aktuelle-presseinformationen/presseinformationen-2021/PI-210113-fraunhofer-iwes-rotorblattlager-erfolgreich-getestet-pruefstand-beweist-sich-im-regelbetrieb.html>
