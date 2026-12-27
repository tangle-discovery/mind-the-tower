# What each part can take

`capacity.csv` lists 59 strengths, factors and limits, each marked published, computed or assumed, with its source, its range and what would settle it. It is written by `python3 table.py` from `analysis/edge/capacity.json`, which every life and limit sum in this project reads.

The ones that decide something:

| Strength | Value | Why it matters |
|---|---|---|
| Glass laminate fatigue | slope 10, factor 1.8 on strength (range 1.35 to 2.0) | sets the trailing edge |
| Carbon in the worst gust | 9,144 microstrain in compression, factor 2.205 (range 1.74 to 2.43) | sets the spar cap |
| M48 stud in the blade root | category 50: 43.4 MPa range at 2 million turns of load, 21.0 at 75 million, with factors | says whether the blades stay on |
| Main bearings, two tapered rows | 26.75 MN each, by hand (ISO 281) | life falls with the 10/3 power of the load |
| Pitch bearing | 4,200 MPa contact stress; one long sweep for every 100 small ones | the second comes from rig tests on 2.6 m bearings, ours is 5.2 m |
| Weld at the pile | DNV curve D in sea water, a third of the damage allowed | nobody can inspect it |

## The stud: one rule, with its page

[IEC 61400-6, amendment 1, final draft of 2025](https://www.aresca.us/wp-content/uploads/2025/02/88_1088e_FDIS.pdf), clause 6.7.5.4, page 25:

- Stress range = pull + 0.60 x bending for an M48. The share comes from formula 43 and grows with the bolt.
- Category 50, slopes 3 and 5 that meet at 2 million cycles, size factor (30/d)^0.1, material factor 1.1.
- "Higher detail categories may be used, e.g. for bolts which are rolled after heat treatment or when using other corrosion protection systems, where they are substantiated by testing or where approvals/certificates exist."

Our stud is rolled after heat treatment and coated with zinc flake. No test or approval of it is on file, so it gets category 50.
Category 71 is what the GL offshore guideline of 2012 allowed for black bolts. Tests on M36 bolts agree with it ([Schaumann and Eichstaedt, 2015](https://www.stahlbau.uni-hannover.de/fileadmin/stahlbau/publications/15TPC-1376Schaumann.pdf), PDF page 5). It stays in our tables only as the upper end of the range.

The stress in the thread per kN of blade pull is 0.0382 MPa from pull and 0.0303 from bending, for 160 studs with a 300 mm steel sleeve under each nut (rotor designer, `root_sector_n160_sleeve300_fine.json`). The joint before 03:47 UTC had 144 studs, no sleeve, and 0.0659 plus 0.0469. Until 03:15 UTC this project used 0.2005, which was a misreading of that older model. It is gone from every sum.

**Withdrawn:** an earlier version said the German rule VDI 2230 is "nearly five times kinder" to this stud. Its formula was quoted from memory. The rule itself is not open to us, so the claim is dropped. What an open source does say: GL 2012 does not let an offshore turbine use the flat endurance limit of VDI 2230 (same paper, PDF page 3).

The fatigue and static factors on glass laminate were read in a book chapter that quotes the GL guideline, not in the guideline. The carbon factor is written out term by term in the [IEA 22 MW report](https://iea-wind.org/wp-content/uploads/2024/04/iea-22-280-rwt-report.pdf), table 5: 1.35 x 1.35 ageing x 1.1 heat x 1.1 process x 1.0 cured after = 2.205.
