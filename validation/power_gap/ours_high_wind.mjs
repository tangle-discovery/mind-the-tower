// Our model at 20 and 25 m/s beside ccblade_high_wind.csv, same terms on and off. 'prebend held' keeps the prebend in the rotor's
// fore-aft plane when the blade pitches, as CCBlade does; the real blade carries its prebend round with it, as ours does. Writes high_wind.csv
import { readFileSync, writeFileSync } from 'node:fs'; import { dirname, join } from 'node:path'; import { fileURLToPath } from 'node:url';
import { buildBeam, makeState, kinematics } from '../../model/blade.js'; import { createRotorAero, tablesByThickness, steadyRotor } from '../../model/aero.js';
const here = dirname(fileURLToPath(import.meta.url)), d = JSON.parse(readFileSync(join(here, '../../build/derived.json'))), D = Math.PI / 180, om = 7.5175 * Math.PI / 30, n = 24, tables = {};
export function run({ V, pitch, cone = 4, prebend = true, held = false, wind = {} }) {
  const p = pitch * D, bl = { ...d.blade, prebend_m: d.blade.prebend_m.map(x => prebend ? x : 0) }, twist = d.blade.twist_deg.map(t => held ? t + pitch : t); bl.twist_deg = twist;
  const b = buildBeam(bl, d.geometry.blade_length_m, { n, nModes: 2 }), st = makeState(b), z = new Float64Array(3), q = new Float64Array(2); kinematics(b, st, q, q, z, z, z, z);
  const c = cone * D, T = tables.t ||= tablesByThickness(d.airfoils, b.rthick), Rc = 120.97 * Math.cos(c), A = createRotorAero({ tables: T, chord: b.chord, twist: b.twist, R: Rc, hubR: 3.97 * Math.cos(c) });
  return steadyRotor(A, { rm: st.rm, R9: st.R, ds: b.ds, hubR: 3.97, cone: c, rTip: (3.97 + st.r[3 * n + 2]) * Math.cos(c) + st.r[3 * n] * Math.sin(c) }, V, om, held ? 0 : p, 400, wind);
}
const W = { tilt: 6 * D, shear: 0.12, sectors: 4 }, cc = readFileSync(join(here, 'ccblade_high_wind.csv'), 'utf8').trim().split('\n').slice(1).map(l => l.trim().split(',')), out = ['wind_m_s,pitch_deg,case,ours_P_MW,ccblade_P_MW,P_diff_pct,ours_T_MN,ccblade_T_MN,T_diff_pct'];
const cases = [['flat', { cone: 0, prebend: false }], ['cone', { prebend: false }], ['prebend', { cone: 0 }], ['prebend held', { cone: 0, held: true }, 'prebend'], ['cone_prebend', {}], ['cone_prebend held', { held: true }, 'cone_prebend'], ['table', { wind: W }], ['table, prebend held', { wind: W, held: true }, 'table']];
for (const [V, pitch] of [[20.0299, 17.767], [25, 22.829]]) {
  for (const [name, o, ref] of cases) { const s = run({ V, pitch, ...o }), c = cc.find(r => Math.abs(r[0] - V) < 1e-3 && r[2] === (ref || name)); out.push([V, pitch, name.replace(',', ''), (s.P / 1e6).toFixed(3), (+c[3]).toFixed(3), (100 * (s.P / 1e6 / c[3] - 1)).toFixed(2), (s.T / 1e6).toFixed(4), (+c[4]).toFixed(4), (100 * (s.T / 1e6 / c[4] - 1)).toFixed(2)].join(',')); }
  const target = 15.674e6; let lo = -1, hi = 1; for (let i = 0; i < 30; i++) { const m = (lo + hi) / 2; if (run({ V, pitch: pitch + m, wind: W }).P > target) lo = m; else hi = m; } const s1 = run({ V, pitch: pitch - 0.1, wind: W }).P, s0 = run({ V, pitch, wind: W }).P; console.log(`${V} m/s: pitch offset that gives rated power ${lo.toFixed(3)} deg; 0.1 deg is worth ${(100 * (s1 / s0 - 1)).toFixed(2)} % of power`);
}
writeFileSync(join(here, 'high_wind.csv'), out.join('\n') + '\n'); console.log(out.join('\n'));
