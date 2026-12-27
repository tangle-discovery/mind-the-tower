#!/usr/bin/env node
// Does the tower get the gust it was sized for? Peak bending at the tower foot, the seabed and the tower top in the turning gust (IEC 61400-1, +15 m/s in 10 s while the wind turns by 720 / V degrees), for three states of the machine.
// The support designer sizes with 461 MNm at the foot, which OpenFAST gives for the published machine (analysis/loads/design_loads.json). Writes gust_foot.csv, MNm, no load factor. usage: node gust_foot.mjs   (20 s)
import { writeFileSync } from 'node:fs';
import { createSim } from '../../model/sim.js'; import { makeMachine } from './machine.mjs';
const out = [['machine', 'wind m/s', 'turn', 'foot MNm', 'seabed MNm', 'tower top MNm']], cases = { published: {}, as_drawn: { masses: 'as_built', tower: 'as_drawn' }, corrected: { masses: 'as_built', tower: 'corrected' } };
for (const [n, des] of Object.entries(cases)) for (const [V, sign] of [[10.64, 1], [10.64, -1], [12.64, 1]]) {
  const m = makeMachine(241.94, des); m.limits = { ...m.limits, tower_yield_Pa: 1e12 }; const sim = createSim(m, { dt: 0.02, long: true, ultimateRootMoment: 1e15, turbulence: false, site: { V, TI: 0.001, shear: m.site.shear_exponent, Hs: 1.6, Tp: 7.6, seed: 1, yawErrorDeg: 0 } }), S = sim.s, dt = sim.dt;
  const st = []; for (let i = 0; i < 3 / dt; i++) sim.step(); let b0 = S.loads.towerBaseFA / 1e6;
  sim.gust({ type: 'ECG', amplitude: 15, duration: 10, lead: 14 }); for (let i = 0; i < 12 / dt; i++) sim.step(); const all = sign * Math.min(180, 720 / V), w = Math.PI / 10; const pk = { base: [0, 0, 0], mud: [0, 0], top: [0, 0] };
  for (let i = 0; i < 40 / dt; i++) { const t = i * dt; if (t < 13) { const u = Math.max(0, Math.min(10, t - 2)); sim.set({ yawErrorDeg: all / 2 * (1 - Math.cos(w * u) + 4 * w * Math.sin(w * u)) }); } sim.step(); const L = S.loads, B = Math.hypot(L.towerBaseFA, L.towerBaseSS) / 1e6, M = Math.hypot(L.mudlineFA, L.mudlineSS) / 1e6, T = Math.hypot(L.towerTopFA, L.towerTopSS) / 1e6; if (B > pk.base[0]) pk.base = [B, t, L.towerBaseFA / 1e6]; if (M > pk.mud[0]) pk.mud = [M, t]; if (T > pk.top[0]) pk.top = [T, t]; }
  out.push([n, V, sign > 0 ? 'one way' : 'the other way', pk.base[0].toFixed(0), pk.mud[0].toFixed(0), pk.top[0].toFixed(0)]); console.log(out.at(-1).join('  '));
}
writeFileSync(new URL('gust_foot.csv', import.meta.url), out.map(r => r.join(',')).join('\n') + '\n');
