# Lives: what wears out, and when

Every number is computed unless it says otherwise. One table holds them all: `fatigue/lives.csv`, for three states of the same 15 MW machine.

| State | Tower top | Tower and pile | Used for |
|---|---|---|---|
| published | 948 t, the 2020 report | the report's walls, clamped at the seabed | comparing with the report and with OpenFAST |
| drawn | 1,246 t, our own drawings | the report's walls, standing in sand | showing what the real weights do |
| corrected | 1,246 t | our own thicker walls, sand, the damper swinging in the tower top | the machine we present |

| File | What it does | Time |
|---|---|---|
| `fatigue/run.mjs` | reads saved runs, counts cycles (rainflow), adds damage (Miner), writes `lives.csv`, `del.csv`, `summary.json`, `spectra_*.json` | 1 min |
| `fatigue/count.mjs` | the counting itself: rainflow, steel lines with two slopes, laminate with mean stress (Goodman) | |
| `main_bearing.py` | one number for the main bearings, and why the earlier ones differ | 1 s |
| `pile_weld.py` | one weld, every sum: support designer, this folder, OpenFAST's load | 1 s |
| `check.py` | 18 headline numbers worked out again in Python from the stored cycles; leaves with an error if one drifts | 2 s |
| `page_life.mjs` | writes `page/assets-src/life.json` | 1 s |
| `erosion/`, `energy/`, `capacity/` | rain on the leading edge, a year's energy, the strengths with their sources | |

## How a life is made

1. The team model runs 11 wind speeds from 4 to 24 m/s with the turbulence of IEC class B and the sea that goes with each wind.
2. Rainflow counts the swings of each load. Each wind speed gets its share of 25 years from the site's wind (Weibull, `machine.json`).
3. Miner adds the damage. Slopes: steel 3 then 5, glass 10, carbon 14, rolling bearings 10/3.
4. The printed life comes from the mean damage of all wind seeds. Beside it stand the lives of the single seeds, and the shortest and longest life when loads move 10 percent either way and each uncertain strength goes to both ends of its range, one at a time (`../edge/ranges.mjs`).

Raw runs are not in the repository, they are 20 MB each. To make them again:

```
node model/derive.mjs
node analysis/edge/sweep.mjs lives_corrected '[[241.94,{"masses":"as_built","tower":"corrected"},1,"fatigue"]]' 600 /some/folder
node analysis/life/fatigue/run.mjs corrected=/some/folder/lives_corrected_241.94_1.json
```

`published` is the design `{}`, `drawn` is `{"masses":"as_built","tower":"as_drawn","copyTower":1}`. The number after the design is the wind seed.
