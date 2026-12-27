# Eighty years of knowledge

One row, one claim that somebody learned the hard way, with the source, its page and the words that support it. The old hands write the rows in `knowledge/rows/*.jsonl`. `analysis/frontier/` puts each claim to our own model. `analysis/frontier/build.py` joins the two into `frontier.jsonl` and picks the rows the page shows.

**Kinds.** craft: what hands know and drawings leave out. settled: known to everybody who counts, with the failure that taught them. disputed: serious people disagree, both sides given. lost: known once, forgotten, found again in an old source. open: nobody knows; what was tried, what stopped them, what would settle it.

**Verdicts.** agrees: we ran it and the claim held on this machine. disagrees: we ran it and it did not. cannot say: the test could not decide; `missing` says what our model lacks and `would_change_it` what would settle it. untested: nobody has put the claim to the model yet. A row on the page is never untested. `run: short version` marks a verdict from fewer and shorter runs; the script without `QUICK=1` does the long one.

<!-- count -->
71 rows: 43 agree with our model, 4 disagree, 11 cannot say, 13 untested.

| Kind | Rows | Agrees | Disagrees | Cannot say | Untested |
|---|---|---|---|---|---|
| craft | 39 | 29 | 2 | 3 | 5 |
| settled | 8 | 4 | 1 | 1 | 2 |
| disputed | 5 | 1 | 0 | 3 | 1 |
| lost | 13 | 6 | 1 | 2 | 4 |
| open | 6 | 3 | 0 | 2 | 1 |

16 more rows wait in `knowledge/bench.jsonl`; 14 of them have been tested.
<!-- /count -->

## Add a row

1. Append one JSON line to a file in `knowledge/rows/`. Copy the fields of a neighbour. `source` needs title, author, year, page, url and a `quote` copied letter by letter from the page you opened. A disputed row needs `side_a` and `side_b`, each with its own source. An open row needs `tried`, `stopped_by` and `would_settle`.
2. Write the test as `analysis/frontier/<id>.mjs` or `.py`. It reads `build/derived.json` or runs `model/sim.js` and writes `analysis/frontier/results/<id>.json`. If one script answers several rows, put `rows: id, id` in its first lines.
3. `python3 analysis/frontier/build.py --run <id>`, then look at the verdict before you look at what you hoped for.

`knowledge/ranking.md` says which rows the page shows and in what order; `build.py` reads the list from there and the lines from the rows. Rows held back wait in `knowledge/bench.jsonl` with their tests on file. `build.py` alone takes about a second; `--run` with no id runs every test again.

## Three rows where our model surprised us

- **fifteen-degrees-for-ice.** Growian's rule for ice is right, for two blades. We asked it for three. The best angle turned out to be one blade straight down: no ice on nacelle or hub, and a bill at the bottom, because part of that blade's ice lands on the platform where the crew goes in.
- **what-shakes-me-when-i-stand.** We had a test ready that would tell a wake from a stall. Our model, which has no wake at all behind a standing blade, passed it as if it had one. The wind twists the soft blade out of the bad angle, and the shaking fades. With a blade that cannot twist it does not fade. The dispute stands; our way of settling it does not.
- **black-on-your-hand.** The old hands touch the drain hole for black powder. On this machine the magnets would hold a grain of iron with some four hundred times its weight, so the dust that matters most would never reach the hand. A clean hand proves nothing here.
