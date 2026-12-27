// Does a headline move with the number of blade shapes, elements or steps? Steady wind 10.66 m/s, no waves, controller on. Mean and swing over 24 s after 100 s.
import { readFileSync } from 'node:fs'; import { fileURLToPath } from 'node:url'; import { dirname, join } from 'node:path';
const root = process.env.REPO || join(dirname(fileURLToPath(import.meta.url)), '../..'); const { createSim } = await import(join(root, 'model/sim.js'));
const d = JSON.parse(readFileSync(join(root, 'build/derived.json')));
for (const o of JSON.parse(process.argv[2] || '[{},{"modes":6},{"modes":10},{"modes":12},{"modes":16},{"modes":20}]')) {
  const sim = createSim(d, { turbulence: false, trim: false, ...o, site: { V: 10.66, shear: 0.11, Hs: 0.01, ...(o.site || {}) } }); for (let i = 0; i < 100 / sim.dt; i++) sim.step();
  const m = {}, lo = {}, hi = {}, n = Math.round(24 / sim.dt); for (let i = 0; i < n; i++) { sim.step(); sim.publish(); const s = sim.s, b = s.blade[0], v = { P: s.powerAero / 1e6, T: s.thrust / 1e6, pitch: s.pitch[0], oop: b.tipOOP, tw: b.tipTwist, flap: b.rootFlap / 1e6, edge: b.rootEdge / 1e6 }; for (const k in v) { m[k] = (m[k] || 0) + v[k] / n; lo[k] = Math.min(lo[k] ?? 1e9, v[k]); hi[k] = Math.max(hi[k] ?? -1e9, v[k]); } }
  console.log(JSON.stringify(o).padEnd(26), 'freqs', sim.beam.freq.slice(0, 8).map(f => f.toFixed(2)).join(' '), '|', Object.entries(m).map(([k, v]) => `${k} ${v.toFixed(3)}`).join('  '), '| twist swing', (hi.tw - lo.tw).toFixed(2), 'edge swing', (hi.edge - lo.edge).toFixed(2), 'gap', sim.s.clearance.lastPass.toFixed(2)); }
