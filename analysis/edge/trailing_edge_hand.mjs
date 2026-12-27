#!/usr/bin/env node
// Second method for the trailing edge: weight only, no wind, no simulator. The blade held level is a cantilever; once a turn its own weight bends it one way and back.
// strain = weight moment outboard of the section x distance from the bending axis / stiffness. Same for the root laminate. usage: node trailing_edge_hand.mjs
import { writeFileSync } from 'node:fs'; import { makeMachine, cap, sectionAt } from './machine.mjs'; import { interp } from '../../model/machine.js';
const L = cap.laminate, gb = cap.safety.gm_laminate_fatigue.value, gs = cap.safety.gm_laminate_static.value, YEAR = 8766 * 3600;
const use = (amp, { Rt, Rc, m }, turns) => amp * 2 * gb * turns ** (1 / m) / (Rt + Rc - Math.abs(Rc - Rt)); // zero mean strain, straight Goodman lines, damage 1 at 1/use times the load
export function weightOnly(D, design = {}) {
  const M = makeMachine(D, design), b = M.blade, len = M.geometry.blade_length_m, s = M.scale, g = 9.81 * Math.cos(6 * Math.PI / 180), n = 400, at = (k, x) => interp(x, b.span, b[k]), turns = M.rating.rated_omega_rad_s / 2 / Math.PI * 25 * YEAR * 0.79; // 0.79: mean speed over rated through the site's winds, from the runs (75 of 95 million)
  const moment = e0 => { let q = 0; for (let i = 0; i < n; i++) { const e = e0 + (i + .5) / n * (1 - e0); q += at('mass_kg_m', e) * (e - e0) * len * (1 - e0) * len / n; } return q * g; };
  let best = { U: 0 }; for (let e = 0.1; e <= 0.45; e += 0.01) { const eps = moment(e) * sectionAt('te_reinf_dist_m', e, s) / at('EI_edge', e), U = use(eps, L.glass_uni_te, turns); if (U > best.U) best = { U, e, eps }; }
  const er = moment(0) * M.geometry.root_diameter_m / 2 / b.EI_edge[0]; return { D, turns, te: best, root: { eps: er, U: use(er, L.glass_triax_root, turns) }, blade_t: b.mass_kg / 1000 };
}
if (process.argv[1].endsWith('trailing_edge_hand.mjs')) {
  const rows = [['diameter_m', 'turns_million', 'worst_station_share_of_span', 'trailing_edge_strain_amplitude_microstrain', 'use_trailing_edge_weight_only', 'root_strain_amplitude_microstrain', 'use_root_laminate_weight_only', 'blade_t']];
  for (const D of [120, 150, 180, 210, 241.94, 270, 300, 340, 400, 600, 1000]) { const r = weightOnly(D); rows.push([D, (r.turns / 1e6).toFixed(1), r.te.e.toFixed(2), (r.te.eps * 1e6).toFixed(0), r.te.U.toFixed(3), (r.root.eps * 1e6).toFixed(0), r.root.U.toFixed(3), r.blade_t.toFixed(0)]); }
  writeFileSync(new URL('trailing_edge_hand.csv', import.meta.url), rows.map(r => r.join(',')).join('\n') + '\n'); for (const r of rows) console.log(r.join(' '));
}
