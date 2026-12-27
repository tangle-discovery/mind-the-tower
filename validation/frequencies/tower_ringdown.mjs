// First tower frequency of the whole running model (three flexible blades, nacelle, tower, pile in still water): parked, blades feathered, no wind; the top is pulled 0.5 m and let go.
import { readFileSync, writeFileSync } from 'node:fs'; import { dirname, join } from 'node:path'; import { fileURLToPath } from 'node:url'; import { createSim } from '../../model/sim.js';
const here = dirname(fileURLToPath(import.meta.url)), d = JSON.parse(readFileSync(join(here, '../../build/derived.json'))), of = readFileSync(join(here, '../openfast/modes.csv'), 'utf8').split('\n').filter(l => l.startsWith('"tower and monopile')), out = ['direction,ours_Hz,openfast_deck_Hz,report_Hz,ours_against_openfast_pct,ours_against_report_pct'];
for (const [name, i, key] of [['fore-aft', 1, 'fore-aft'], ['side to side', 3, 'side-side']]) {
  const sim = createSim(d, { site: { V: 0.01, TI: 0, shear: 0, Hs: 0.001, Tp: 8 }, turbulence: false, settle: 0 }), { x, xd } = sim.internals; sim.feather(); sim.s.mode = 'parked'; xd[0] = 0; x[i] = 0.5; for (const k of [0, 1, 2]) sim.s.pitch[k] = 90;
  for (let t = 0; t < 60; t += sim.dt) sim.step(); const x0 = x[i], c = []; let mean = 0, n = 0, prev = 0; const tr = []; for (let t = 0; t < 120; t += sim.dt) { sim.step(); tr.push(x[i]); mean += x[i]; n++; } mean /= n;
  tr.forEach((v, k) => { const w = v - mean; if (prev < 0 && w >= 0) c.push((k - w / (w - prev)) * sim.dt); prev = w; }); const f = (c.length - 1) / (c.at(-1) - c[0]), o = +(of.find(l => l.includes(key)).split(',').slice(-10).find(v => /^0\.1/.test(v))); out.push([name, f.toFixed(4), o, 0.17, (100 * (f / o - 1)).toFixed(1), (100 * (f / 0.17 - 1)).toFixed(1)].join(','));
}
writeFileSync(join(here, 'tower_ringdown.csv'), out.join('\n') + '\n'); console.log(out.join('\n'));
