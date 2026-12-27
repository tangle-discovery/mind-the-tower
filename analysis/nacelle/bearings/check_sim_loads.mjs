#!/usr/bin/env node
// Replays the 11 turbulent runs behind the main bearing number of analysis/edge (same wind speeds, seed, time step, 150 s each) and works out
// the two bearing forces twice: with the formula in model/sim.js, and with the lever law about the rotor apex. Reads the simulator, changes nothing in it.
// usage: node check_sim_loads.mjs <label> [folder of another checkout]   writes under that label into check_sim_loads.json (about 20 s)
import { readFileSync, writeFileSync, existsSync } from 'node:fs'; import { dirname, resolve } from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const here = dirname(fileURLToPath(import.meta.url)), label = process.argv[2], root = resolve(process.argv[3] || here + '/../../..'); if (!label) throw new Error('give a label');
const load = f => import(pathToFileURL(`${root}/${f}`).href), { createSim } = await load('model/sim.js'), { makeMachine } = await load('analysis/edge/machine.mjs');
const SEA = { 4: [1.102, 8.515], 6: [1.179, 8.31], 8: [1.316, 8.006], 10: [1.537, 7.651], 12: [1.836, 7.441], 14: [2.188, 7.461], 16: [2.598, 7.643], 18: [3.061, 8.047], 20: [3.617, 8.521], 22: [4.027, 8.987], 24: [4.516, 9.452] }; // copied from evaluate.mjs
const m = makeMachine(241.94, {}), dt = 0.02, q = 10 / 3, a2 = m.shaft.mb_to_mb_m, a1 = m.geometry.hub_radius_m + m.shaft.hub_to_mb_m, cdf = v => 1 - Math.exp(-((v / m.site.weibull_A_m_s) ** m.site.weibull_k));
const law = L => { const z2 = (L.hubMy + a1 * L.hubFz) / a2, y2 = (a1 * L.hubFy - L.hubMz) / a2; return [Math.hypot(L.hubFz + z2, L.hubFy + y2), Math.hypot(z2, y2)]; }; // what the shaft puts on the upwind and the downwind bearing
const sum = { formula: [0, 0], lever_law: [0, 0] }, bins = []; let turns = 0;
for (const V of Object.keys(SEA).map(Number)) {
  const sim = createSim(m, { dt, long: true, ultimateRootMoment: 1e15, site: { shear: m.site.shear_exponent, yawErrorDeg: 0, seed: 1, V, TI: m.site.turbulence_Iref * (0.75 * V + 5.6) / V, Hs: SEA[V][0], Tp: SEA[V][1] } }), L = sim.s.loads, w = cdf(V + 1) - cdf(V - 1), keep = [];
  for (let i = 0; i < 15 / dt; i++) sim.step();
  for (let i = 0; i < 150 / dt; i++) {
    sim.step(); if (i % 6) continue; const o = sim.s.omega * w, r = law(L), ax = 3.8 * Math.abs(L.hubFx); turns += o; keep.push([L.hubFx, L.hubMy, L.hubMz, L.mainBearingRadial1, r[0]]);
    [[sum.formula, L.mainBearingRadial1, L.mainBearingRadial2], [sum.lever_law, ...r]].forEach(([s, f1, f2]) => { s[0] += o * (f1 / 1e6) ** q; s[1] += o * ((0.67 * f2 + ax) / 1e6) ** q; });
  }
  const mean = j => keep.reduce((s, x) => s + x[j], 0) / keep.length / 1e6, sd = j => Math.sqrt(keep.reduce((s, x) => s + (x[j] / 1e6 - mean(j)) ** 2, 0) / keep.length), f = x => +x.toFixed(3);
  bins.push({ wind_m_s: V, hubFx_mean_MN: f(mean(0)), hubFx_std_MN: f(sd(0)), hubMy_mean_MNm: f(mean(1)), hubMy_std_MNm: f(sd(1)), hubMz_mean_MNm: f(mean(2)), hubMz_std_MNm: f(sd(2)), upwind_formula_mean_MN: f(mean(3)), upwind_lever_law_mean_MN: f(mean(4)) });
}
// weight only: the same machine in air a million times thinner
m.site = { ...m.site, air_density_kg_m3: 1e-6 }; const sim = createSim(m, { dt, long: true, ultimateRootMoment: 1e15, turbulence: false, site: { shear: 0, yawErrorDeg: 0, seed: 1, V: 10, TI: 0.001, Hs: 0.1, Tp: 8 } }), L = sim.s.loads, c = [0, 0, 0, 0]; let n = 0;
for (let i = 0; i < 3000; i++) { sim.step(); if (i > 1000) { [L.hubFz, L.hubMy, L.mainBearingRadial1, law(L)[0]].forEach((x, j) => c[j] += x / 1e6); n++; } }
const P = s => s.map(x => +((x / turns) ** 0.3).toFixed(4)), file = here + '/check_sim_loads.json', all = existsSync(file) ? JSON.parse(readFileSync(file)) : {};
all[label] = { kind: 'computed', P_formula_MN: P(sum.formula), P_lever_law_MN: P(sum.lever_law), weight_only: { hubFz_MN: c[0] / n, hubMy_MNm: c[1] / n, upwind_formula_MN: c[2] / n, upwind_lever_law_MN: c[3] / n }, bins };
writeFileSync(file, JSON.stringify(all, null, 1)); console.log(label, all[label].P_formula_MN, all[label].P_lever_law_MN, all[label].weight_only);
