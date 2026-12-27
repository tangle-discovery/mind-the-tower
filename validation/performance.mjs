// Power, thrust, pitch and speed against the published 50 point table (reference/iea15.json, from the tabular.xlsx of the reference turbine).
// Rigid blades, model/aero.js. Two definitions: the one WISDEM used for that table (tilt 6 deg, shear 0.12, 4 sectors) and the plain one (wind along the shaft).
// Writes performance.csv and performance_summary.csv
import { readFileSync, writeFileSync } from 'node:fs'; import { dirname, join } from 'node:path'; import { fileURLToPath } from 'node:url';
import { buildBeam, makeState, kinematics } from '../model/blade.js'; import { createRotorAero, tablesByThickness, steadyRotor } from '../model/aero.js';
const here = dirname(fileURLToPath(import.meta.url)), main = process.argv[1] === fileURLToPath(import.meta.url), d = JSON.parse(readFileSync(join(here, '../build/derived.json'))), rows = JSON.parse(readFileSync(join(here, '../reference/iea15.json'))).performance.rows, D = Math.PI / 180;
const b = buildBeam(d.blade, d.geometry.blade_length_m, { n: 24, nModes: 4 }), st = makeState(b), z = new Float64Array(3), q = new Float64Array(4); kinematics(b, st, q, q, z, z, z, z);
const cone = d.geometry.cone_deg * D, hubR = d.geometry.hub_radius_m, R = (hubR + d.geometry.blade_length_m) * Math.cos(cone), g = { rm: st.rm, R9: st.R, ds: b.ds, hubR, cone, rTip: (hubR + st.r[3 * b.n + 2]) * Math.cos(cone) + st.r[3 * b.n] * Math.sin(cone) };
const A = createRotorAero({ tables: tablesByThickness(d.airfoils, b.rthick), chord: b.chord, twist: b.twist, R, hubR: hubR * Math.cos(cone) });
// for model/headlines.mjs: percent differences at every table point, at the table's own pitch and speed
export const compare = () => rows.map(([V, pit, , , CPa, rpm, , T]) => { const s = steadyRotor(A, g, V, rpm * Math.PI / 30, pit * D, 300, { tilt: 6 * D, shear: 0.12, sectors: 4 }); return { V, P: 100 * (s.P / (CPa * 0.5 * 1.225 * Math.PI * R * R * V ** 3) - 1), T: 100 * (s.T / 1e6 / T - 1) }; });
if (main) {
const defs = { table: { tilt: 6 * D, shear: 0.12, sectors: 4 }, aligned: {} }, out = ['definition,wind_m_s,rpm,pitch_table_deg,P_aero_table_MW,P_aero_ours_MW,P_diff_pct,T_table_MN,T_ours_MN,T_diff_pct,pitch_ours_for_rated_deg,T_ours_at_own_pitch_MN,T_own_diff_pct'], sum = ['definition,region,points,mean_P_diff_pct,worst_P_diff_pct,at_m_s,mean_T_diff_pct,worst_T_diff_pct,at_m_s,worst_pitch_diff_deg,worst_T_diff_at_own_pitch_pct'];
for (const [name, w] of Object.entries(defs)) {
  const acc = { 'below 5 m/s': [], '5 m/s to rated': [], 'above rated': [] };
  for (const r of rows) {
    const [V, pit, , , CPa, rpm, , T] = r, om = rpm * Math.PI / 30, Pt = CPa * 0.5 * 1.225 * Math.PI * R * R * V ** 3, s = steadyRotor(A, g, V, om, pit * D, 300, w); let own = NaN, To = NaN;
    if (V > 10.67) { let lo = pit - 3, hi = pit + 3; for (let i = 0; i < 25; i++) { const m = (lo + hi) / 2; if (steadyRotor(A, g, V, om, m * D, 300, w).P > Pt) lo = m; else hi = m; } own = (lo + hi) / 2; To = steadyRotor(A, g, V, om, own * D, 300, w).T; }
    const e = { V, P: 100 * (s.P / Pt - 1), T: 100 * (s.T / 1e6 / T - 1), dp: own - pit, To: 100 * (To / 1e6 / T - 1) }; acc[V < 5 ? 'below 5 m/s' : V < 10.67 ? '5 m/s to rated' : 'above rated'].push(e);
    out.push([name, V.toFixed(3), rpm.toFixed(3), pit.toFixed(3), (Pt / 1e6).toFixed(3), (s.P / 1e6).toFixed(3), e.P.toFixed(2), T.toFixed(4), (s.T / 1e6).toFixed(4), e.T.toFixed(2), isNaN(own) ? '' : own.toFixed(3), isNaN(To) ? '' : (To / 1e6).toFixed(4), isNaN(To) ? '' : e.To.toFixed(2)].join(','));
  }
  for (const [reg, a] of Object.entries(acc)) { const w1 = k => a.reduce((m, e) => Math.abs(e[k]) > Math.abs(m[k]) ? e : m), mean = k => a.reduce((s, e) => s + e[k], 0) / a.length, up = reg === 'above rated'; sum.push([name, reg, a.length, mean('P').toFixed(2), w1('P').P.toFixed(2), w1('P').V.toFixed(2), mean('T').toFixed(2), w1('T').T.toFixed(2), w1('T').V.toFixed(2), up ? w1('dp').dp.toFixed(2) : '', up ? w1('To').To.toFixed(2) : ''].join(',')); }
}
writeFileSync(join(here, 'performance.csv'), out.join('\n') + '\n'); writeFileSync(join(here, 'performance_summary.csv'), sum.join('\n') + '\n'); console.log(sum.join('\n'));
}
