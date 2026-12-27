// The aero code of the 15 MW model (model/aero.js, unchanged) on a rotor somebody measured: NREL Unsteady Aerodynamics
// Experiment Phase VI, 10.06 m, two blades, 72 rpm, 3 deg tip pitch, upwind, no cone, no yaw, NASA Ames 80 x 120 ft wind tunnel, 2000.
// Machine, blade and section data: Hand et al., NREL/TP-500-29955, 2001 (blade table A-1 p. 64; S809 tables A-4 p. 70, A-7 p. 73, A-8 p. 74; cone and tilt p. 62).
// Measured torque and flap moment: marks in figures 6.2 and 6.3, p. 63, of Lindenburg, ECN-C--03-025, 2003, read from the vector drawing (0.002 kNm).
// Tip pitch 3 deg refers to the section at r = 5.0 m (same, p. 90). Air density per campaign: same, p. 62.
import { readFileSync, writeFileSync } from 'node:fs'; import { dirname, join } from 'node:path'; import { fileURLToPath } from 'node:url';
import { createRotorAero, steadyRotor, tablesByThickness, rotatingTables } from '../../model/aero.js';
const here = dirname(fileURLToPath(import.meta.url)), D = Math.PI / 180, csv = f => readFileSync(join(here, f), 'utf8').trim().split('\n').slice(1).map(l => l.replace(/"[^"]*"/g, '').split(',').map(x => x === '' ? NaN : isNaN(+x) ? x : +x));
const lin = (x, X, Y) => { if (x <= X[0]) return Y[0]; for (let i = 1; i < X.length; i++) if (x <= X[i]) return Y[i - 1] + (x - X[i - 1]) / (X[i] - X[i - 1]) * (Y[i] - Y[i - 1]); return Y.at(-1); };
const drag = r => isNaN(r[3]) ? r[2] : r[3], delft = csv('s809_delft_1M.csv'), ohio = csv('s809_ohio_1M.csv'), colorado = csv('s809_colorado_500k.csv'), row = (r, shift = 0) => [r[0] + shift, r[1], drag(r), isNaN(r[4]) ? -0.05 : r[4]];
const parts = { delft: delft.map(r => row(r)), ohio: ohio.map(r => row(r)), ohioShift: ohio.map(r => row(r, -0.53)), colorado: colorado.map(r => row(r)) };
const between = (a, lo, hi) => a.filter(r => r[0] > lo && r[0] < hi), RT = 5.029, HUB = 0.508, OMEGA = 72 * Math.PI / 30;
// Viterna and Corrigan (NASA CP-2230, 1982) from the last measured angle on, for a blade of finite length
function viterna(p) { const [a0, cl0, cd0] = p.at(-1), a = a0 * D, AR = RT / 0.457, cdm = 1.11 + 0.018 * AR, s = Math.sin(a), c = Math.cos(a), A2 = (cl0 - cdm * s * c) * s / (c * c), B2 = (cd0 - cdm * s * s) / c, o = [...p]; for (let x = Math.ceil(a0 / 2 + 1) * 2; x <= 90; x += 2) { const y = x * D; o.push([x, cdm / 2 * Math.sin(2 * y) + A2 * Math.cos(y) ** 2 / Math.sin(y), cdm * Math.sin(y) ** 2 + B2 * Math.cos(y), -0.3]); } return o; }
// close the circle: mirrored flat plate behind 90 deg and below the last negative angle; the blades never go there in these runs
const round = p => { const up = p.filter(r => r[0] <= 90), neg = up[0][0]; return [[-180, 0, 0.02, 0], [-90, 0, 2, 0], [Math.min(neg - 10, -30), -0.8, 0.6, 0], ...up, [180, 0, 0.02, 0]]; };
const sets = {
  'measured, 3 tunnels': [...between(parts.ohioShift, -30, -1.5), ...between(parts.delft, -2, 17.3), ...between(parts.ohioShift, 17.4, 30), ...between(parts.colorado, 27, 95)],
  'Ohio only': [...parts.ohio, ...between(parts.colorado, 27, 95)], 'Colorado only': parts.colorado,
  'Delft and Ohio, then Viterna': viterna([...between(parts.ohioShift, -30, -1.5), ...between(parts.delft, -2, 17.3), ...between(parts.ohioShift, 17.4, 30)]),
};
const B = csv('blade.csv'), rr = B.map(r => r[0]), at = (k, r) => lin(r, rr, B.map(q => q[k]));
function rotor(set, { snel = false, n = 40, cylinder = 1.2 } = {}) {
  const ds = (RT - HUB) / n, r = Array.from({ length: n }, (_, i) => HUB + (i + 0.5) * ds), chord = r.map(x => at(1, x)), twist = Float64Array.from(r, x => (at(2, x) + 1.775) * D), p = round(sets[set]);
  const f = { rthick: 0.2095, alpha_deg: p.map(q => q[0]), cl: p.map(q => q[1]), cd: p.map(q => q[2]), cm: p.map(q => q[3]) }, round1 = { rthick: 1, alpha_deg: [-180, 180], cl: [0, 0], cd: [cylinder, cylinder], cm: [0, 0] };
  const plain = tablesByThickness([f, round1], r.map(x => Math.max(0.2095, at(3, x)))), tables = snel ? rotatingTables(plain, r.map((x, i) => chord[i] / x)) : plain; // the correction for turning blades is the one in model/aero.js
  const A = createRotorAero({ nBlades: 2, tables, chord: Float64Array.from(chord), twist, R: RT, hubR: HUB }), rm = new Float64Array(3 * n), R9 = new Float64Array(9 * n); for (let i = 0; i < n; i++) { rm[3 * i + 2] = r[i] - HUB; R9[9 * i] = R9[9 * i + 4] = R9[9 * i + 8] = 1; }
  return { A, r, ds, g: { rm, R9, ds: new Float64Array(n).fill(ds), hubR: HUB, cone: 0, rTip: RT } };
}
const rho = U => lin(U, [10, 13.1, 15.1, 20.1, 25.1], [1.246, 1.227, 1.224, 1.221, 1.220]);
function run(R, U) { R.A.rho = rho(U); const o = steadyRotor(R.A, R.g, U, OMEGA, 3 * D, 600); let M = 0; for (let i = 0; i < R.r.length; i++) M += R.A.F[0][3 * i] * R.ds * (R.r[i] - 0.432); return { Q: o.Q / 1e3, M: M / 1e3, T: o.T / 1e3, res: o.residual, alpha: Array.from(R.A.alpha[0]) }; }
const meas = csv('measured.csv');
// for model/headlines.mjs: percent error at every measured point, section data as named beforehand
export const errors = (o = {}) => { const R = rotor('measured, 3 tunnels', o); return meas.map(([q, U, m]) => { const x = run(R, U); return { q, U, measured: m, ours: q === 'shaft_torque' ? x.Q : x.M, err: 100 * ((q === 'shaft_torque' ? x.Q : x.M) / m - 1) }; }); };
if (process.argv[1] === fileURLToPath(import.meta.url)) {
const cases = [...Object.keys(sets).map(s => [s, {}]), ['measured, 3 tunnels', { snel: true }], ['Delft and Ohio, then Viterna', { snel: true }], ['measured, 3 tunnels', { n: 80 }], ['measured, 3 tunnels', { cylinder: 0.6 }]];
const out = ['section_data,rotation_correction,elements,root_drag,quantity,wind_m_s,measured_kNm,ours_kNm,error_pct,alpha_at_30pct_deg,alpha_at_63pct_deg,alpha_at_95pct_deg,residual'], show = {};
for (const [s, o] of cases) { const R = rotor(s, o), name = `${s}${o.snel ? ' + Snel' : ''}${o.n ? ' n80' : ''}${o.cylinder ? ' cd0.6' : ''}`; show[name] = [];
  for (const [q, U, m] of meas) { const x = run(R, U), v = q === 'shaft_torque' ? x.Q : x.M, al = f => lin(f * RT, R.r, x.alpha).toFixed(1); out.push([`"${s}"`, o.snel ? 'Snel' : 'none', o.n || 40, o.cylinder || 1.2, q, U, m, v.toFixed(3), (100 * (v / m - 1)).toFixed(1), al(0.3), al(0.63), al(0.95), x.res.toExponential(1)].join(',')); show[name].push((100 * (v / m - 1)).toFixed(0)); } }
writeFileSync(join(here, 'phase6.csv'), out.join('\n') + '\n');
console.log('error in percent; torque then flap'.padEnd(40), meas.map(m => String(m[1]).padStart(5)).join('')); for (const k in show) console.log(k.padEnd(40), show[k].map(x => x.padStart(5)).join(''));
}
