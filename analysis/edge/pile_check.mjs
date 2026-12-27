#!/usr/bin/env node
// The pile weld without the simulator, at eight sizes. usage: node pile_check.mjs
import { writeFileSync } from 'node:fs'; import { wave, SEA } from './pile.mjs';
if (process.argv[1].endsWith('pile_check.mjs')) {
  const A = 9.767, K = 2.12, P = v => Math.exp(-(((v - 1) / A) ** K)) - Math.exp(-(((v + 1) / A) ** K)), gam = x => { let s = 0; for (let i = 0; i < 4000; i++) { const t = (i + .5) / 100; s += t ** (x - 1) * Math.exp(-t) / 100; } return s; };
  const rows = [['diameter_m', 'tower_Hz', 'pile_m', 'wave_stress_rms_MPa_12_m_s', 'same_without_tower_swing', 'life_del_m4_wave_only_MPa', 'same_Morison_Cm2']];
  for (const D of [120, 150, 180, 210, 241.94, 270, 300, 340]) { const lifeDel = wide => { let q = 0, p = 0; for (const [V, Hs, Tp] of SEA) { const r = wave(D, V, Hs, Tp, { wide }); q += P(V) * r.f0 * (2 * Math.SQRT2 * r.sigma) ** 4 * gam(3); p += P(V); } return q ** 0.25; }, r = wave(D, 12, 1.836, 7.441), row = [D, r.f1.toFixed(4), r.od.toFixed(2), r.sigma.toFixed(2), r.still.toFixed(2), lifeDel(true).toFixed(2), lifeDel(false).toFixed(2)]; rows.push(row); console.log(row.join(' ')); }
  writeFileSync(new URL('pile_check.csv', import.meta.url), rows.map(r => r.join(',')).join('\n') + '\n');
}
