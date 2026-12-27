# The edge question: what sets the limit first?

The answer is in `/edge.md`. This folder makes the numbers.

| File | What it does |
|---|---|
| `machine.mjs` | one machine of any diameter: plain copy first, then design changes one by one, published or drawn weights, published or own tower |
| `evaluate.mjs` | runs one machine through 35 load cases (more with more wind seeds) and turns them into utilisations: load times its factor over strength over its factor, 1.0 is the limit |
| `capacity.json` | every strength, rating and factor with its source, its range and what would settle it |
| `ranges.mjs` | the uncertain inputs at both ends |
| `sweep.mjs` | many machines in a row, raw runs saved outside the repository |
| `results.mjs <folder>` | saved runs to `sizes.csv`, `crossings.csv`, `ranges.csv`, `results.json`, `sizes.svg` |
| `order.mjs` | draws all uncertain inputs at once, 20,000 times: `order.csv`, `order.json` |
| `limits.mjs [diameter]` | the short version for whatever machine is in `machine.json`: about a minute, writes `build/limits.json`, worst first |

Second methods, so that nothing that decides stands on one sum: `trailing_edge_hand.mjs` (blade weight by hand), `pile.mjs` and `pile_check.mjs` (waves by spectrum, no time runs), `check_tower.mjs` (tower frequency), `section.py` (blade section by thin walls), `spar_cap.py` (carbon strain from the section), `gap_phases.mjs` (where the blade stands when the gust arrives), `stability.py` (flutter and parked shaking, from published work).

`runs/` keeps the older passes as they were: `first_pass_*` (published weights, the first model), `second_pass_*` (before the tower rows were put right), `third_pass_*` (eight blade shapes, bearing rows of 26.75 MN).
