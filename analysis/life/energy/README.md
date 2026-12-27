# Energy in a year

**67.9 GWh a year at the site of the reference report, before losses. The report prints 77.4. That number belongs to another wind: with the IEC class I wind (10 m/s mean) the published power curve gives 77.8.**

| case | GWh a year | of 77.4 |
|---|---|---|
| this site (A 9.767, k 2.12, mean 8.65 m/s), our curve | 67.9 | 0.88 |
| this site, the published table | 67.9 | 0.88 |
| this site, table lifted to the report's rotor Cp 0.489 | 69.6 | 0.90 |
| class I wind (mean 10, k 2), the published table | 77.8 | 1.01 |

The power coefficient explains about 2 GWh of the gap. The wind explains the rest. The report does not say which wind it used, so this is our inference from the match, not a quotation.
After losses we assume (wake 8%, availability 95%, cables 3%) about 57.5 GWh reaches the shore. Those three are **assumed**; the farm layout and a service record settle them.

By hand: full power needs 10.7 m/s. The site is above that 30% of the time, which gives 0.30 x 131.5 = 39 GWh, and the climb from 3 to 10.7 m/s adds about 29.

`energy.mjs`: `annualEnergy(machine, {A, k})` for any coast, `power(machine, V, tipLimit)` for the curve. `run.mjs` writes `energy.csv` and `summary.json`.
