// Like for like: the whole rotor at a prescribed speed and pitch, steady wind without shear, our twisting blade against BeamDyn's and our twist-locked blade against ElastoDyn's (validation/openfast/twist.csv).
// Nothing is tuned. Their tower is rigid, ours leans a few decimetres; that moves rotor and tower wall together. Written after the twist fix of 2026-12-24T03:24Z: a check, not a prediction.
// Usage: node beamdyn.mjs   writes beamdyn.csv (40 s of running, means over the last whole turn)
import { readFileSync, writeFileSync } from 'node:fs'; import { dirname, join } from 'node:path'; import { fileURLToPath } from 'node:url'; import { createSim } from '../../model/sim.js';
const here = dirname(fileURLToPath(import.meta.url)), d = JSON.parse(readFileSync(join(here, '../../build/derived.json'))), stiff = structuredClone(d); stiff.blade.GJ = stiff.blade.GJ.map(x => x * 100);
const L = readFileSync(join(here, '../openfast/twist.csv'), 'utf8').trim().split('\n').slice(1).map(l => l.split(','));
function ours(d, V, rpm, pitch) {
  const sim = createSim(d, { site: { V, TI: 0, shear: 0, Hs: 0, Tp: 8 }, turbulence: false }), s = sim.s, w = rpm * Math.PI / 30, held = T => { const e = s.t + T; while (s.t < e) { sim.internals.xd[0] = w; const gap = pitch - s.pitch[0]; sim.hand({ pitchRate: Math.max(-2, Math.min(2, 3 * gap)) }); sim.step(); } }; held(40);
  const m = { thrust_aero_MN: 0, power_aero_MW: 0, tip_out_of_plane_mean_m: 0, root_flap_moment_mean_MNm: 0, tip_twist_mean_deg: 0 }, e = s.t + 60 / rpm; let n = 0, gap = 99; while (s.t < e) { held(1e-9); sim.publish(); n++; m.thrust_aero_MN += s.thrust / 1e6; m.power_aero_MW += s.powerAero / 1e6; m.tip_out_of_plane_mean_m += s.blade[0].tipOOP; m.root_flap_moment_mean_MNm += s.blade[0].rootFlap / 1e6; m.tip_twist_mean_deg += s.blade[0].tipTwist; gap = Math.min(gap, s.clearance.now); }
  for (const k in m) m[k] /= n; m.tip_tower_clearance_min_m = gap; m.held = [s.rpm, s.pitch[0], s.mode]; return m;
}
const out = ['wind_m_s,rotor_speed_rpm,pitch_deg,quantity,beamdyn_can_twist,ours_can_twist,difference_pct,elastodyn_cannot_twist,ours_twist_locked,difference_pct_locked'], seen = new Set(), pct = (a, b) => Math.abs(b) > 1e-6 ? (100 * (a / b - 1)).toFixed(1) : '';
for (const r of L) { const key = r[0]; if (seen.has(key)) continue; seen.add(key); const a = ours(d, +r[0], +r[1], +r[2]), b = ours(stiff, +r[0], +r[1], +r[2]); console.log(key, 'm/s, held at', a.held.join(' '));
  for (const q of L.filter(x => x[0] === key)) if (q[3] in a) { out.push([...q.slice(0, 4), q[5], a[q[3]].toFixed(3), pct(a[q[3]], +q[5]), q[4], b[q[3]].toFixed(3), pct(b[q[3]], +q[4])].join(',')); console.log(out.at(-1)); } }
writeFileSync(join(here, 'beamdyn.csv'), out.join('\n') + '\n');
