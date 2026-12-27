// The same definitions as ccblade_terms.py, run through model/aero.js. Rigid rotor, TSR 9, pitch 0, 10 m/s.
import { readFileSync, writeFileSync } from 'node:fs'; import { dirname, join } from 'node:path'; import { fileURLToPath } from 'node:url';
import { buildBeam, makeState, kinematics } from '../../model/blade.js'; import { createRotorAero, tablesByThickness, steadyRotor } from '../../model/aero.js';
const root = join(dirname(fileURLToPath(import.meta.url)), '../..'), d = JSON.parse(readFileSync(join(root, 'build/derived.json')));
export function ours({ n = 24, cone = 4, prebend = true, tip = 1, cd0 = false, U = 10, tsr = 9, Rarea, ...wind } = {}) {
  const bl = { ...d.blade, prebend_m: d.blade.prebend_m.map(x => prebend ? x : 0) }, b = buildBeam(bl, d.geometry.blade_length_m, { n, nModes: 4 }), st = makeState(b), z = new Float64Array(3), q = new Float64Array(4); kinematics(b, st, q, q, z, z, z, z);
  const af = d.airfoils.map(a => ({ ...a, cd: a.cd.map(x => cd0 ? 0 : x) })), c = cone * Math.PI / 180, Rc = 120.97 * Math.cos(c), rTip = (3.97 + st.r[3 * n + 2]) * Math.cos(c) + st.r[3 * n] * Math.sin(c);
  const A = createRotorAero({ tables: tablesByThickness(af, b.rthick), chord: b.chord, twist: b.twist, R: Rc, hubR: 3.97 * Math.cos(c), noLoss: !tip });
  const s = steadyRotor(A, { rm: st.rm, R9: st.R, ds: b.ds, hubR: 3.97, cone: c, rTip }, U, tsr * U / (Rarea || Rc), 0, 400, wind), k = 0.5 * 1.225 * Math.PI * (Rarea || Rc) ** 2 * U ** 2;
  return { CP: s.P / k / U, CT: s.T / k, rTip };
}
if (import.meta.url === `file://${process.argv[1]}`) {
  const tilt = 6 * Math.PI / 180, cases = [['A1', 'no tilt, no shear, cone and prebend', {}], ['A7', 'as A1, no cone', { cone: 0 }], ['A8', 'as A1, no prebend', { prebend: false }], ['A8c', 'flat rotor', { cone: 0, prebend: false }], ['A8d', 'flat, no tip or hub loss', { cone: 0, prebend: false, tip: 0 }], ['A8e', 'flat, no tip or hub loss, no drag', { cone: 0, prebend: false, tip: 0, cd0: true }], ['A10', 'as A1, tilt 6', { tilt, sectors: 8 }], ['A11', 'as A1, shear 0.12', { shear: 0.12, sectors: 8 }], ['W1', 'WISDEM definition: tilt 6, shear 0.12, 4 sectors', { tilt, shear: 0.12, sectors: 4 }], ['S1', 'ROSCO definition: tilt 6, shear 0.20, 8 sectors, no prebend, R 120.97 (our polars)', { tilt, shear: 0.2, sectors: 8, prebend: false, Rarea: 120.97 }]];
  const cc = {}; for (const l of readFileSync(new URL('ccblade_terms.csv', import.meta.url), 'utf8').split('\n').slice(1)) { const m = l.trim().match(/^"?(\w+) .*,([\d.]+),([\d.]+)$/); if (m) cc[m[1]] = [+m[2], +m[3]]; }
  const out = ['id,definition,ours_CP,ccblade_CP,CP_diff_pct,ours_CT,ccblade_CT,CT_diff_pct'];
  for (const [id, name, o] of cases) { const r = ours(o), c = cc[id === 'A7' || id === 'A8' || id === 'A10' || id === 'A11' ? id : id] || [NaN, NaN], p = (a, b) => (100 * (a / b - 1)).toFixed(2); out.push([id, `"${name}"`, r.CP.toFixed(4), c[0], p(r.CP, c[0]), r.CT.toFixed(4), c[1], p(r.CT, c[1])].join(',')); console.log(out.at(-1)); }
  writeFileSync(new URL('ours_against_ccblade.csv', import.meta.url), out.join('\n') + '\n');
}
