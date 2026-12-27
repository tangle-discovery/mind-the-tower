# Who said it first?

Five things on our page sound new. Before we say them we looked for whoever said them before us. A predecessor found is a good result: the credit goes to them.

How to read this. "Found" means a page was opened and the words below were read in it. "Not found" means only that: we did not find it with the words and in the places listed, on 24 December 2026. It never proves that nobody said it. Paywalled journals, the makers' own papers and the talk at conferences are out of reach from here.

Engines used throughout: a general web search, a second one that searches full text (Exa and Parallel), GitHub's own list of every issue and comment, and the public servers of NLR (formerly NREL), OSTI, DTU Orbit, Copernicus, IOP, MDPI, arXiv, Wiley and ScienceDirect as far as they open without a login. "Read" means the document itself, not a summary.

| | Claim | Said before? | Credit |
|---|---|---|---|
| 1 | The hub (21.4 t) and bedplate (50 mm) in the published files are lighter than a real part can be | **Not found in one sentence. All the pieces are in print, most of them by the authors themselves.** | NREL 2015 for the rule and the real weights, two users of the files (2022, 2026), the reference team for saying openly what was left out |
| 2 | On real soil the tower is softer than the published 0.17 Hz; with the drawn weight and scour it meets the rotor's own beat | **Found, for soil and for scour. Not found: the drawn weight on top of both.** | Patra and Haldar (March 2022) and Padron and others (August 2022) for soil; Bozyigit, Bozyigit and Prendergast (2024) for scour under this turbine; van der Tempel, Zaaijer and Subroto (2004) for scour and the rotor's beat |
| 3 | Just above rated wind the published controller hunts when the blades give way, and a pitch drive that lags makes it worse | **Found, both halves, on this very turbine.** | M. H. Hansen (2011) for the soft machine at 12 m/s; Merz (2016) for the twist; an engineer on the NLR forum and the controller's author (March and April 2021) for the drive |
| 4 | The gust that bends the blade furthest towards the tower comes near rated wind; in the storm the gap is wide | **Found, all of it, fifty years deep.** | General Electric for NASA (1976, 1984) for the loads; a Vestas patent (1999) and the *Wind Energy Handbook* (2001) for the clearest words; Sandia (2013) for the cleanest pair of numbers |
| 5 | At this size the first limit is not the thing everybody names (the blade's weight, the road) | **Found for every part except one.** Nobody found who puts the thin tower shell first, as our sum now does. | Griffin (2001) for gravity at the widest chord and not at the root; the German aerospace centre DLR (2019, 2022) for the root bolts; Gupta and Nejad (2026) for the bearings of this very turbine; Ormiston (1973) and Stiesdal (2012) for the weight |

---

## 1. The hub and the bedplate are too light for a real part

**What we say.** The files list a hub casting of 21.4 t. On a ball 7.94 m across that is a wall of about 13 mm. The tool sizes it for one thing, the twist of an emergency stop, and never bends it with a blade. The bedplate is an elbow with a 50 mm wall, sized as a beam; as a shell it goes oval under its own load.

**Verdict: nobody found who says "too light for a real part" about the hub or bedplate of this turbine.** One journalist read the weights the other way round. But every step of the argument was in print before us.

### Who said the pieces

**The same laboratory, five years earlier.** Y. Guo, T. Parsons, R. King, K. Dykes and P. Veers, *An Analytical Formulation for Sizing and Estimating the Dimensions and Weight of Wind Turbine Hub and Drivetrain Components*, NREL/TP-5000-63008, June 2015, <https://docs.nlr.gov/docs/fy15osti/63008.pdf>. Read.

- Page 5: "the hub thickness is assumed to be 1/10th the hub radius. These relationships are based from existing hub designs". A tenth of the radius on this turbine is about 290 mm, not 13. Their printed formula gives about 85 t with this blade root (our arithmetic).
- Page 26, table 8: the hub of the 5 MW reference turbine is 56,424 kg in their solid model. A machine a third the power has a hub more than twice as heavy as the 21.4 t in the newer files.
- Page 26, figure 12: real hubs from 40 to 141 m of rotor; the largest is above 80 t.

**The same tool, another drawer.** WISDEM still carries the older rule drawn from real machines, <https://wisdem.readthedocs.io/en/master/wisdem/nrelcsm/theory.html>. Read. Hub casting = 2.3 x blade mass + 1,320 kg; bedplate = rotor diameter to the power 2.2. For this turbine that is 151 t and about 172 t (our arithmetic). One tool, two answers, a factor of seven apart for the hub.

**The next reference turbine says it aloud.** *Definition of the IEA Wind 22-Megawatt Offshore Reference Wind Turbine*, DTU Wind E-0243, 2024, pages 26 and 27, <https://iea-wind.org/wp-content/uploads/2024/04/iea-22-280-rwt-report.pdf>. Read. "No aerodynamic forcing is included in the calculations." "The resulting thickness of the hub shell is estimated to be 21 mm." The shell is 40 t. The bedplate "followed the same process adopted during the design of the 15 MW RWT" (page 33), and its wall came out at 100 mm. There is no remark that the 15 MW parts were light.

**A user, 6 October 2022**, issue 74 of the turbine's repository, <https://github.com/IEAWindSystems/IEA-15-240-RWT/issues/74>. Read. The first we know of who put the two hub weights side by side: the files have 69,360 kg, "however, this is not consistent with the 190t for the Table 5-1 of the fixed wind turbine report". The answer: "The old report values in Table 5-1 should not be considered at all." So the heavier number was withdrawn and the lighter one stayed.

**Another user, 27 November 2026**, WISDEM issue 746, <https://github.com/NLRWindSystems/WISDEM/issues/746>. Read. In the direct-drive layout the rotor's torque never reaches the bedplate in the sizing run: "the shaft-torque reaction M_torq is never applied to the nose/bedplate frame". A maintainer the next day: "Wow, that is a critical miss at the intersection of two functions." This is the nearest thing to our claim about the bedplate, four weeks before us. It is about a missing load, not about the wall going oval.

**The reference team itself**, wiki page "Frequently Asked Questions" of the repository, <https://github.com/IEAWindSystems/IEA-15-240-RWT/wiki/Frequently-Asked-Questions-(FAQ)>. Read.

- "No detailed fatigue load analysis was performed in the report."
- "Table 5-1 is inaccurate and updated in the tabular Excel documentation".
- On the pile: "We acknowledge that D:t ratios in the range of 80-160 are more realistic." Theirs is about 250.
- In issue 199 (26 April 2024) a maintainer writes that the detailed drawing of the nacelle "had a number of issues that were raised later" and that since then they "do not have a detailed CAD model of the nacelle".

**Why a beam cannot see it.** Bent tubes go oval and give more than a beam sum says. A. Bantlin measured it in 1910 and Th. von Karman explained it in 1911, both in *Zeitschrift des Vereines deutscher Ingenieure*. We read later papers that give them the credit, for example <https://www.sciencedirect.com/science/article/abs/pii/S0263823102000836>, not the originals. The flattening is 115 years old. Only its place on this elbow is ours.

### What real parts weigh

| Part | Weight | Who prints it |
|---|---|---|
| Hub for 14 MW and more, Shandong | "重量超过百吨、壁厚超半米": over 100 t, wall over half a metre | Binzhou Daily, 28 February 2026, <https://binzhou.iqilu.com/bzyaowen/2026/0228/5894568.shtml> |
| Hub and frame for 18 MW, Dalian | "单件最大重量达70吨": heaviest single piece 70 t, over 6.5 m high (the text does not say which of the two) | Heilongjiang industry office, 5 December 2022, <https://gxt.hlj.gov.cn/gxt/c107048/202212/c00_31448518.shtml> |
| Hub of the 12 MW Haliade-X | "an estimated hub mass of 60 tonnes" | Windpower Monthly, 4 March 2019, <https://www.windpowermonthly.com/article/1577816/haliade-x-uncovered-ge-aims-14mw> |
| Offshore hubs of 8 MW and more | 40 to 50 t of cast iron | NREL, *Large Castings for Wind Turbines*, 2023, table 1, <https://docs.nlr.gov/docs/fy23osti/84438.pdf> |
| Frame of the Enercon E-126 | walls up to 300 mm, 47.5 t | konstruktionspraxis, 5 February 2010, <https://www.konstruktionspraxis.vogel.de/maschinentraeger-der-superlative-fuer-die-windenergie-a-249074/> |

All five were read. They do not agree with each other: at 18 MW the heaviest piece is 70 t, at 14 MW a hub is over 100 t. So a real hub of this size is somewhere from 60 to a little over 100 t. Ours was drawn at 133 t: heavy, not proof. No foundry gives a number near 21 t.

### Who took the other side

Windpower Monthly, *Digital 15MW turbine offers help in scaling up*, 1 May 2020, <https://www.windpowermonthly.com/article/1682050/windtech-digital-15mw-turbine-offers-help-scaling>. Read. It compares the weight on the tower top, 1,017 t, with the Haliade-X and says of the frame: "Considering, for instance, the current simplified main carrier casting shape, there appears potential to further reduce mass in the future". Lighter, then, not heavier. A Greek reference study (ELETAEN, September 2023, page 15, <https://eletaen.gr/wp-content/uploads/2024/07/2024-07-02-Task-1.1-Deliverable-Report-ELETAEN.pdf>) scaled the parts by a second method and got 194 t for the hub and 58 t for the bedplate against the report's 190 and 70: "quite close". They checked the withdrawn number.

### How to say it on the page

Not "nobody noticed". Rather: *the authors never claimed these were castings. Their own rule from 2015 asks for a wall twenty times thicker, a user saw two hub weights in 2022, another found the missing torque in November 2026. We drew the parts and bent them.*

### Where we looked

- Every issue and comment of both reference repositories (15 MW: 326 numbers, 917 comments; 22 MW: 177 and 229), searched by pattern: hub mass, hub shell, bedplate, too light, lighter, unrealistic, underestimate. The same for the 700 newest WISDEM issues and pull requests and 700 of their comments. Both wikis. The titles only of the 22 MW repository's eight discussions.
- Read: both definition reports (hub, bedplate, mass tables), the 2015 sizing report, the WISDEM pages and source for hub and bedplate, COREWIND D1.1, MADE4WIND D2.1, the Greek study, one paper with a full parts list of this turbine (Wind 2023, 3, 20: hub 190 t, bedplate 70 t, taken over from the report).
- Searched, English: "IEA 15 MW reference wind turbine bedplate finite element analysis stress mass too light redesign"; "hub mass unrealistic low shell thickness"; "hub shell thickness 15 MW finite element ductile cast iron redesign fatigue blade root bending"; "WISDEM DrivetrainSE hub shell mass underestimates blade root bending not considered"; "reference wind turbine hub mass too low compared with industry castings criticism"; "thesis nacelle bedplate main frame IEA 15 MW direct drive" with Delft, DTU, NTNU, Politecnico; "elliptical curved bedplate ovalization beam theory". German: "Referenzanlage IEA 15 MW Maschinentraeger Nabe Masse zu leicht Masterarbeit", "Siempelkamp Nabe Offshore Tonnen". Chinese: "IEA 15MW 参考风机 轮毂 有限元 强度 壁厚", "海上风电 轮毂 铸件 重量 吨 球墨铸铁", "风电 主机架 铸件 16MW 18MW 单件重量".
- Not reached: theses behind university logins, ResearchGate, papers sold by the page. No thesis on the bedplate or hub of this turbine came up at all.

---

## 2. The published 0.17 Hz is a tower in concrete

**What we say.** The published first swing, 0.17 Hz, is that of a tower held solid at the seabed. Clamped we get 0.172. On measured dense sand 0.156. With the weight of the parts as drawn 0.137. With 15 m of sand washed away 0.125, and that is the rotor's own turn, 7.5 a minute. (`analysis/support/frequency.py`, `scour_curve_reference_drawn.csv`)

**Verdict: found.** Soil was put under this turbine two years after it was published, and the softer figure has been printed at least seven times. Scour under this turbine is in print too. We found nobody who added the weight of the parts as they would really be built.

### Who said it, in order

| When | Who | Clamped | On soil |
|---|---|---|---|
| March 2022 | S. K. Patra and S. Haldar, *Seismic Performance of Multimegawatt Offshore Wind Turbines in Liquefiable Soil under Horizontal and Vertical Motions*, International Journal of Geomechanics 22(3), <https://ascelibrary.org/doi/10.1061/(ASCE)GM.1943-5622.0002281> | | 0.157 Hz in sand that can liquefy. The paper is behind a paywall; the number is as quoted in the Surrey thesis below, page 200 |
| August 2022 | L. A. Padron, S. Carbonari, F. Dezi, M. Morici, J. D. R. Bordon and G. Leoni, *Seismic response of large offshore wind turbines on monopile foundations including dynamic soil-structure interaction*, Ocean Engineering 257, 111653, table 5, <https://iris.univpm.it/retrieve/5554e8c4-cf06-4ce8-824e-2f0672e11e1a/draft3.pdf> | 0.172 | **0.164**. The first we could read, on the published turbine and the published sand |
| July 2023 | C. Medina, G. M. Alamo and L. A. Padron, Ocean Engineering, <https://www.sciencedirect.com/science/article/pii/S0029801823011629> | 0.163 | 0.151 to 0.154 on four soils (as quoted in the Surrey thesis, page 199) |
| 2023 | S. Amani, *Seismic Analysis and Design of Offshore Wind Turbines*, thesis, University of Surrey, pages 199 to 201, <https://doi.org/10.15126/thesis.900896> | | 0.139 with the sand turned liquid by an earthquake |
| December 2024 | Leng Ping, Lü Na, Lai Yongqing, He Ben and Yang Yang, *Renewable Energy Resources* (Chinese) 42(12), 1635, table 1, <https://castjournals.cast.org.cn/joweb/kzsny/EN/PDF/1154428674653803096> | 0.170 | 0.141 and 0.139 by two programs, with the report's own soil figures as springs at the seabed. With the same figures along the pile we get 0.171, so where the springs sit matters more than the sand |
| February 2025 | A. J. Romero-Monzon, C. Romero-Sanchez, G. M. Alamo and L. A. Padron, Applied Sciences 15(3), 1633, <https://www.mdpi.com/2076-3417/15/3/1633> | 0.1717 | 0.1617 |
| 2025 | A. Tombari and others, Soil Dynamics and Earthquake Engineering, <https://strathprints.strath.ac.uk/92511/1/Tombari-etal-SDEE-2025-Stiffness-proportional-foundation-damping-to-linearise-soil-monopile.pdf> | 0.170 | 0.164 |

Almost all of them are earthquake engineers. They needed the soil for the shaking and printed the softer swing on the way.

**The reference team knew.** Issue 151 of the repository, 19 June 2023, a maintainer: "We are using a simplistic (linear) soil model for the IEA 15 MW which we know is unrealistic, but I think it is fine to do so." The next report says it in the text (22 MW, DTU Wind E-0243, page 36): "Note that soil is assumed stiff."

**The makers know best.** A. Nernheim and others, Siemens Gamesa and TU Delft, *Soil modelling impact on the natural frequency of offshore wind turbines with reference to in-field measurements*, ISFOG 2025, <https://www.issmge.org/uploads/publications/132/133/ISFOG2025-403.pdf>. Read. "in some cases the natural frequency starts to approach the rotor 1P frequency, which may trigger an increase in (wind) fatigue loading due to resonance effects." That is our sentence, from people with 47 real towers in the paper.

**Scour.** J. van der Tempel, M. B. Zaaijer and H. Subroto, *The effects of Scour on the design of Offshore Wind Turbines*, MAREC 2004, <https://ocw.tudelft.nl/wp-content/uploads/Scour___MAREC_2004.pdf>, read, drew the swing against the scour depth with the rotor's band beside it, for 2.75 MW, and found it harmless there: 13 m of scour "does not seriously affect the dynamics and fatigue of the structure in this case". L. J. Prendergast, K. Gavin and P. Doherty, Ocean Engineering 101 (2015), are the ones later papers cite. Under this turbine: B. Bozyigit, I. Bozyigit and L. J. Prendergast, *Rapid assessment of seismic performance of large monopile-supported offshore wind turbines under scour*, European Journal of Mechanics A 109 (2025), online September 2024, <https://www.sciencedirect.com/science/article/pii/S0997753824002316>, with 5, 10 and 15 m washed away, the same steps as ours. Their table 10 holds the numbers and is behind a paywall: **we have not read it, so we cannot say whether they reached the rotor's turn before us.** A Korean group did the same with water inside the pile (Kim, You and Sun, Ocean Engineering, 2025, <https://www.sciencedirect.com/science/article/pii/S0029801825016130>, abstract and introduction read).

### Who took the other side

The same Siemens Gamesa paper, and it is a strong other side: "the measured frequency is higher than the design frequency in all cases." Design figures are "approx. 85 and 97 %" of what the finished towers do. Real sand holds better than the sum. But also: "the measured frequencies are systematically lower than the clamped frequencies." So the truth lies between our 0.156 and the published 0.172, and 0.137 with scour is a bad case, not the expected one.

One paper went down on purpose: a COMPDYN 2025 study (<https://files.eccomasproceedia.org/papers/compdyn-2025/C25_25851.pdf>) thins this same tower until it swings at 0.14 Hz and saves 19 percent of the steel, with a damper to hold it.

### How to say it on the page

*The published 0.17 Hz is a tower cast in rock. Padron and his colleagues printed the softer figure in 2022, on the published sand. We added what the parts really weigh and what the sea can wash away, and the first swing slides down to one turn of the rotor. Measured towers stand stiffer than such sums say.*

### Where we looked

- About twenty papers, whole or in part, one thesis, the threads 130, 147, 151 and 326 of the repository, both reference reports, and the Borssele sizing study (J. Phys. Conf. Ser. 2018, 012025).
- Searched, English: "IEA 15 MW monopile natural frequency soil-structure interaction scour"; "first natural frequency 0.17 Hz fixed base PISA soil springs 0.15 Hz"; "scour IEA 15 MW monopile resonance 1P 0.126 Hz"; "p-y curves soft clay first mode 0.14 Hz"; "OpenFAST SubDyn coupled springs soil stiffness first tower frequency"; "foundation stiffness KL KR KLR ratio 15 MW"; "master thesis 2021 IEA 15 MW monopile" with NTNU, Delft, Stavanger; "monopile measured natural frequency higher than design". Chinese: "IEA 15 MW 参考风机 单桩 冲刷 自振频率 1P 共振 土-结构相互作用"; "冲刷 15MW 单桩 海上风机 一阶自振频率 下降"; "下一代大型海上风力机 SSI 动力学响应特性".
- Not reached: the body of the papers sold by Elsevier and ASCE, HAWC2 users, the soil runs of the makers. Somebody may have printed a softer figure in 2020 or 2021.

---

## 3. The controller that hunts just above rated wind

**What we say.** In steady 12 m/s wind the published controller swings the blades from 0 to 9 degrees every 12.5 s once the blades may twist and the wake has memory. With a pitch drive that lags the swing is larger and slower, 4.8 degrees each way every 14.5 s. The drive does not cause it in OpenFAST; in our own model it does. (`validation/openfast/hunting.md`)

**Verdict: found, and nearer than we thought.** An engineer had the same swing on this same turbine, with this same controller, in this same steady 12 m/s, in March 2021. He made the drive fast and it went away.

### Who said it, in order

**2011. M. H. Hansen**, *Closed-loop aero-servo-elastic analysis*, chapter 5 of *Aeroelastic Optimization of MW Wind Turbines*, Risoe-R-1803(EN), December 2011, page 44, <https://www.osti.gov/etdeweb/servlets/purl/1035223>. Read. The 5 MW reference turbine, tuned on a stiff model, then set free:

> The closed-loop damping of the speed regulator mode is dramatically decreased by the flexibility of the turbine.

> the flexibility of the blades will cause a phase difference between the rotor speed measured at the generator and the aerodynamic rotor torque obtained by the pitch action, which is not included in the tuning model.

And a lag in the loop tips it over: with the speed filter lowered from 0.7 to 0.5 Hz "the closed-loop damping of the speed regulator mode even becomes negative at operation at 12 m/s". Same wind, same swing, a lag as the last push. The lag is the filter's and not the drive's. This is the earliest and the clearest we found.

**2016. K. O. Merz**, *Basic controller tuning for large offshore wind turbines*, Wind Energy Science 1, 153, <https://wes.copernicus.org/articles/1/153/2016/>. Read before, quoted in `validation/openfast/hunting.md`. He names the twist: damping +0.296 with blades stiff in torsion, +0.012 and -0.019 with blades that twist, at 11.5 m/s. His turbine has no drive: "Since the NREL 5 MW wind turbine includes no pitch actuator dynamics, the saturation of the blade pitch at 0 degrees was essentially instantaneous" (he writes the sign for degrees).

**March and April 2021. NLR forum, topic 2428**, "IEA-15MW Turbine - ROSCO Controller Oscillations", <https://forums.nlr.gov/t/iea-15mw-turbine-rosco-controller-oscillations/2428>. Read whole. A design engineer had built the IEA 15 MW in Bladed with the published controller and saw it hunt between 8 and 16 m/s. He cut the case down to steady 12 m/s, no shear, no tower shadow.

- With soft blades the pitch kept swinging, slowly dying; with the blades a thousand times stiffer in flap it settled.
- One of the controller's authors, 29 March: "I don't believe this specific ROSCO tuning has been tested extensively for an IEA15MW turbine model with a blade pitch actuator model included". "Although small, the phase delay introduced by the actuator model could be causing some problems here."
- The engineer, 9 April: "by making it act extremely fast (with no acceleration or rate limits), these oscillations I was seeing in the pitch do go away."
- The author, the same day: "the tuning of ROSCO for the IEA15MW might need to be improved for a model implemented in Bladed, or maybe even just a turbine with a pitch actuator model included."
- His blades could bend but not twist: "I am not modelling the torsional or axial stiffness and these are set as rigid in Bladed".

So the drive's lag as a cause was named, tested and answered on this turbine five years ago. Nobody wrote it up. A year later the controller got its optional drive model (ROSCO pull request 123, April 2022), and the published file still ships with it switched off.

**June 2025. OpenFAST issue 2845**, <https://github.com/OpenFAST/openfast/issues/2845>, read before: the same swing with twisting blades, 11 to 13 m/s, no drive in it, no cause confirmed.

### What is left that is ours

The three together: twist, wake with memory and drive, switched on and off one at a time on the published files, with the size of the swing each time. And that two programs stand on opposite sides of the edge: ours needs the lag, OpenFAST does not. That is a measurement of how thin the margin is, not a new cause.

### Who took the other side

The reference's own wiki: "The instability is probably numerical, but at the moment we do not know for certain." It speaks of simulations going unstable in general, not of this slow swing. And our own first answer, "the hunting was the drive", stood in our notes for twenty minutes.

### How to say it on the page

*An engineer saw it first, in March 2021, and asked on a public forum. Hansen had shown in 2011 why a soft machine does this.* No names for the forum: say "an engineer" and "one of the controller's authors".

### Where we looked

- All 419 issues and pull requests of the ROSCO repository and 500 of its comments (actuator, PA_Mode, torsion, BeamDyn): nobody there reports the swing with the drive as a cause. All threads of both reference repositories (pitch with oscillation, actuator, unstable; limit cycle; hunting). NLR forum topics 2428, 9951, 9952 in full.
- Read: Risoe-R-1803 chapter 5, Merz 2016. Seen as abstract only: Hawari and others, *Stability Margin Analysis for PI Pitch Controllers on Large Wind Turbines*, 2022 (10 MW). Not opened: Hansen and others, Risoe-R-1500 (2005), which lets the blades follow with a 0.2 s lag.
- Searched, English: "pitch actuator bandwidth blade torsion controller instability near rated wind speed limit cycle"; "influence of pitch actuator dynamics lag on closed-loop stability speed controller torsional flexibility HAWCStab2"; "pitch actuator time constant destabilizes speed regulator above rated 10 MW 15 MW 20 MW gain margin"; "IEA 15 MW pitch oscillation near rated blade torsion HAWC2 Bladed OpenFAST retuning ROSCO"; "DNV Bladed model IEA 15 MW ROSCO retuned verification report".
- Not reached: DNV's report on its Bladed model of this turbine, for which "The ROSCO controller parameters were re-tuned" according to the wiki. DNV may well have known. Bladed and HAWC2 user groups; theses.

---

## 4. The worst gust comes near rated wind, not in the storm

**What we say.** Near rated wind the blades still stand flat to the wind and carry their greatest thrust. A gust arrives before the pitch can answer, and the blade comes closest to the tower. In our own runs the narrowest gap of a wind sweep is 14.9 m at 10 m/s, and in a 50 m/s storm with the blades turned edge on it is 25.1 m (`validation/gap_sweep.csv`).

**Verdict: found. Every designer knows it.** It is written in load tables from the 1970s, in plain words from 1999. We have it from others and must not tell it as a discovery.

### Who said it, in order

**December 1976. General Electric for NASA**, *Design Study of Wind Turbines 50 kW to 3000 kW for Electric Utility Applications*, volume II, NASA CR-134935, section 5.2.5.2, PDF page 151, <https://ntrs.nasa.gov/citations/19780009519>. Read by eye. The half of it that is steady wind:

> At wind velocities above rated the blade angle is changed to maintain a constant output power. This results in reducing the loads on the blade

and, further up, the tip then moves the other way. Their rotor ran behind the tower, so for them the narrow gap came at the highest wind and not at rated.

**1979. R. H. Poor and R. B. Hobbs, General Electric**, *The General Electric MOD-1 Wind Turbine Generator Program*, page 44, table II, <https://ntrs.nasa.gov/citations/19800008196>. Read by eye. Case 2 of the blade design loads: "Initially at rated power, wind speed increase from rated to 60 mph in 1/4 sec, no pitch change, rotor overspeed 25%". Case 5 is the storm: feathered blades lying level in 120 mph from any side. The gust that outruns the pitch is a design case of its own, beside the storm.

**August 1984. General Electric**, *MOD-5A Wind Turbine Generator Program Design Report*, volume I, NASA CR-174734, page 35, table 7, <https://ntrs.nasa.gov/citations/19860018236>. Read by eye. The whole claim in two lines of a table: the hurricane, 130 mph at the hub, is "tower bending and foundation critical"; the "99.99th percentile gust at rated wind speed, 25% over-speed" is "outboard blade critical". The storm is for the tower, the gust at rated is for the blade.

**November 1999. Vestas**, patent US 6,619,918, priority 3 November 1999, <https://patents.google.com/patent/US6619918B1/en>. Read. The plainest words, and the tower in the same document ("the safety distance between the tower and the tips of the blades"):

> the load is increasing with increasing wind speed until the point where nominal power is generated whereafter the blades are pitched out of the wind and the mechanical load is reduced correspondingly.

> If the wind turbine is producing energy close to the point where the pitching out of the wind is started, gusty wind conditions will provide a mechanical load which is higher than the maximum of the curve A

**2001. T. Burton, D. Sharpe, N. Jenkins, E. Bossanyi**, *Wind Energy Handbook*, Wiley, page 398. Read. The best explanation, with the sum beside it: a gust the pitch cannot follow adds about 8 m/s, and the bending is "over 50 percent greater than that occurring in a steady 12 m/s wind".

> Thus the extreme flapwise bending moment during operation occurs at winds around rated rather than around the upper cut-out speed - a phenomenon which is a normal feature of pitch-regulated machines.

**2013. B. R. Resor, Sandia**, *Definition of a 5MW/61.5m Wind Turbine Blade Reference Model*, SAND2013-2569, page 42, table 32, <https://www.osti.gov/servlets/purl/1095962>. Read. The cleanest pair of numbers in print: the tip moves 6.03 m out of the rotor plane in the gust at rated speed and 0.06 m in the fifty year storm.

Others who say the same: ECN-C--03-087 (2004), page 32, the smallest gap at 9 m/s; Sandia SAND2014-3136, page 48: "the driving loads and responses were experienced in the vicinity of rated wind speed where speed and pitch control are active at the same time"; Ning and Petch on rotors behind the tower: "The out-of-plane blade tip deflection is maximum near rated speed."

### Who took the other side

They have a point, and it changes our sentence.

- **The same handbook, one page later** (page 399): "Extreme non-operational loads tend to govern blade out-of-plane bending on pitch-regulated machines". A parked blade hit flat by a fifty year gust can carry the greater moment.
- **The same Sandia report** (pages 37 and 40): the greatest strain and the greatest moment at the root both come in the fifty year storm, 15 degrees off the wind: 22,740 kNm against 18,120 in the gust at rated. The blade is loaded hardest in the storm. But it is feathered, so it bends along the rotor plane and not towards the tower.
- **UpWind, ECN-E--11-017** (2011), page 43, table 6.2, a 20 MW blade: 21 m in the gust at rated, but 24 to 28 m when all blades run to the wrong pitch, and 25 m when it starts up in a gust. The worst is a fault, not a gust.

### How to say it on the page

Not "bends the blade most". Say *bends the blade furthest towards the tower*. In a storm the blade may be loaded harder, but sideways, along the rotor. And give it away: *Every designer knows this. The first load tables with it are from the 1970s.*

### Where we looked

- NASA's report server (MOD-1, MOD-5A, the 1976 design study; the MOD-2 reports not opened), OSTI, Sandia, NREL's WindPACT rotor study (SR-500-32495), ECN and UpWind reports, Google Patents, the handbook's first edition in full text.
- Searched, English: "blade tip deflection tower clearance extreme operating gust rated wind speed governing load case"; "variable pitch wind turbine rated wind gust maximum flap bending thrust peak rated tower clearance NASA MOD-2 MOD-5B"; "wind turbine storm side wind parked idling blade 50-year gust governs flapwise ultimate load rather than operation". German: "Windkraftanlage Böe bei Nennwindgeschwindigkeit größtes Schlagbiegemoment Blattdurchbiegung Turmfreigang"; "Hau Windkraftanlagen Böe Rotorblatt größte Biegung Nennwind Turmabstand Pitchregelung zu langsam". Danish: "Risø rapport vindmølle pitchreguleret vinge største flapvis moment ved nominel vindhastighed vindstød". Nothing older or clearer in either language; the German standard work (Hau) and the reports on Growian, Nibe and Tjæreborg were not opened, and any of them may have it earlier in Europe.
- Not opened: the DOWEC 6 MW reports, the certifiers' rule books of the 1980s and 1990s.

---

## 5. The first limit is not the one everybody names

**What we say.** The claim changed while we were looking. It began as "the root studs or the bearings". The studs fell out when the joint was redrawn with 160 studs and sleeves. The present result (`edge.md`, 04:45) is: at 242 m the worst part is the tower shell, 21 mm thick, folding in a gust that turns; the main bearings and the trailing edge are what growing brings next; the blade root under its own weight is at a quarter of its limit.

**Verdict: every rival has had its advocate for years, except the tower shell.** The ranking of all of them together we did not find. That is "not found", not "never done".

### Who named what

**The blade's own weight: the classic.**

- R. A. Ormiston, June 1973, workshop of the National Science Foundation and NASA, proceedings NSF/RA/W-73-006, PDF page 93. Read. Power grows with the square and blade weight with the cube: "This is an example of the "square-cube law" that will eventually limit wind turbine size". The oldest we have for wind turbines.
- H. Stiesdal, then technical head of wind at Siemens, National Geographic, July 2012, <https://www.nationalgeographic.com/news/energy/2012/07/120720-bigger-wind-turbines-greener-study-says/>. Read. "The weight goes up cubed, but the energy capture only goes up squared". The same man in the same piece on his own forecasts: "In 1985, I said [commercially viable] turbines wouldn't get much bigger than 120 kilowatts. In 1990, I stood at a conference and said that 500 kilowatts was the limit". Honest men get this question wrong.

**Its own weight, but at the widest chord and not at the root: D. A. Griffin, April 2001**, *WindPACT Turbine Design Scaling Studies Technical Area 1*, NREL/SR-500-29492, pages 23 and 24 (PDF 31 and 32), <https://docs.nlr.gov/docs/fy01osti/29492.pdf>. Read.

> the only station at which edge-fatigue loading exceeded the section capability was at 25% span.

A quarter out is where that blade is widest. He then adds glass at the trailing edge to cure it. His blade reached the wall at a radius of 55 m, about 4 MW. This is our finding about the trailing edge, 25 years earlier and ten years before the ECN report that `edge.md` credits. He also warns that the size at which it happens would shift with the plan of the blade.

**The road: K. Smith, June 2001**, the same series, NREL/SR-500-29439, page 64 of the PDF, <https://docs.nlr.gov/docs/fy01osti/29439.pdf>. Read. Of transport, assembly and cranes, "transportation limitations and associated costs have the largest impact". On land. Ours goes by ship.

**The root bolts.**

- TPI Composites for Sandia, May 2004, SAND2004-0074, page 22, <https://www.osti.gov/servlets/purl/918296/>. Read. On a root with many T-bolts: "there appears to be a packing limitation".
- L. Beyland, DLR, *Ingenieurspiegel* 4/2019, pages 26 to 28, abstract, <https://elib.dlr.de/131104/>. Abstract read. "Die Verschraubung des Rotorblatts mit der Nabe, der sogenannte Blattanschluss, wächst überproportional mit der Länge des Rotorblatts." In English: the bolting of blade to hub grows faster than the blade gets longer.
- DLR, 2022, <https://www.dlr.de/en/sy/research-transfer/technical-article/2022/a-stronger-root-connection-for-wind-turbine-blades>. Read. "Conventional blade root connections reach their limit at a blade length of approximately 100 metres." The same page gives the other half: the real wall is the 4 m root under a motorway bridge, and "For offshore rotor blades, this is not an issue". So the clearest voice for the root bolts is a voice for roads.
- The sister machine of 22 MW, 2024, page 11 of the PDF: "details regarding the bolted interface to the hub were not considered". In the report of our own machine the word "bolt" does not occur.

**The main bearings.**

- J. Torsvik and others, June 2018, Journal of Physics 1037, 042020, page 5. Read. On studies of 10 to 20 MW: "few bearing-related considerations are presented. Availability of bearings for the largest turbines are questioned, however not linked to specific size limitations".
- WEG and Raytheon for the US Department of Energy, July 2022, page 15, <https://www.osti.gov/servlets/purl/1893330>. Read. For a 15 MW machine: "an upper limit of 4.0m was established through conversations with Timken". A limit of making, not of life.
- V. Gupta and A. R. Nejad, June 2026, preprint wes-2026-105, page 24, <https://wes.copernicus.org/preprints/wes-2026-105/>. Read. The nearest to us and on this turbine: sized for strength alone, as the reference tool does it, their shaft's two bearings last 5.3 and 13.9 hours against 219,150 wanted. They conclude that "these type of machines are highly and critically driven by fatigue". It is their own shaft, on a floating machine with a gearbox, not the pair drawn in 2020.

**The tower shell: nobody found.** The word "buckling" does not occur in the 2020 report either. The 22 MW report says its tower "is driven by the constraint on global buckling" (page 39 of the PDF). A public answer by one of its authors in May 2024 gives the moments at the tower top it was sized with, none above 13.3 MNm (<https://github.com/IEAWindSystems/IEA-22-280-RWT/issues/80>). Our turning gust puts 105 MNm on the smaller machine. Two different machines, but it shows where a thin ring near the top can come from: a tower sized without the turning gust.

### Who took the other side

- **On bearings, the maker.** An engineer of Rothe Erde, the ring maker, to Windpower Monthly, 1 March 2017, <https://www.windpowermonthly.com/article/1425165/windtech-thinking-big-turbine-bearings>. Read. "For Rothe Erde there is no real maximum limit to size". "In fact, we scale down existing products to sizes required for wind turbines." Two makers, two answers: 4 m and no limit.
- **On any wall at all, UpWind, 2011**: "A 20 MW turbine is feasible" (read by a teammate, `knowledge/edge-search-structures.md`). The same project found a plain copy of a small machine at 20 MW "almost impossible to manufacture, and uneconomic" (as reported by Renewable Energy World, July 2012).
- **Money first**: Putnam 1948; Mehta and others 2024 (`knowledge/edge-search-structures.md`).

### How to say it on the page

*Not the weight at the root, as everybody says. Griffin saw in 2001 that gravity bites further out, where the blade is widest. DLR says bolts, two Norwegians say bearings. Our sum says a ring of tower steel, and we found nobody who had said that.* The last sentence only as long as the sum stands: the ring is the newest and least checked number of all.

### Where we looked

- The two earlier search notes of the team, WindPACT areas 1 and 2, UpWind, both reference reports in full text, all threads of both reference repositories (buckling), DLR's library, Sandia, OSTI, Windpower Monthly, Google Patents.
- Searched, English: "what limits wind turbine size upscaling main bearing blade root bolts not blade weight"; "blade root bolted connection limiting factor larger rotors 15 MW 20 MW"; "IEA 15 MW reference tower shell buckling utilization exceeds limit upper tower"; "large wind turbine tower top section shell buckling governs yaw moment direction change gust". German: "Blattwurzel Schraubverbindung begrenzt Rotorblattlänge Hauptlager Grenze Größenwachstum". Chinese: "叶根螺栓 叶片大型化 瓶颈 叶根连接 承载能力 百米叶片"; "风电主轴承 大兆瓦 瓶颈 卡脖子 机组大型化". Chinese papers and press name both the root joint and the main bearing as the bottleneck of large machines, the bearing mostly for reasons of supply; we could open only one abstract and quote none of them.
- Not reached: a data set on buckling of three reference towers, this one among them, put on Zenodo in the days before this search (record 25369911). The server refused us. **It may hold the answer on the tower shell and should be read before that sentence is printed.** Also not opened: a 2025 conference paper on buckling of a floating 15 MW machine (OMAE2025-155319), mostly about the floater; its search summary gives a highest use of 0.33 in connection with the tower, far below ours.
