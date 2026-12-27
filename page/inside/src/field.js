// The magnetic field in the generator, solved here in the page when the visitor first comes near it.
// One tooth pitch is enough: every tooth sees the same magnets a little later. Each wave of the magnets and of the currents is one solution, and turning the rotor only turns their phases,
// so the whole field can be put together again for every picture from the angle and the torque of the live model.
// Angles in radians round the shaft, growing the way the rotor turns; radii in metres. The steel's reluctivity is held at its value for rated load (check_field.mjs finds it from the designers' curve).
export const FACE = { tooth0: .75 * Math.PI / 180, pole0: .9 * Math.PI / 180 }; // where the CAD has the middle of a tooth and of a pole at azimuth zero
export const GE = { ri: 4.880906, rb: 4.927426, rt: 5.068726, rm: 5.078886, ro: 5.137276, re: 5.264586, bt: .072, bm: .12764, Br: 1.171, mur: 1.05, L: 2.17, slots: 240, poles: 200, cu: [.004, .0265, .0035, .0245], turns: 13, amps: 462.382, torque: 19.9484e6 };
export const TAU1 = 2 * Math.PI / GE.slots, MU0 = 4e-7 * Math.PI, NX = 36, ROWS = [[GE.ri, GE.rb, 9], [GE.rb, GE.rt, 46], [GE.rt, GE.rm, 6], [GE.rm, GE.ro, 18], [GE.ro, GE.re, 13]], NY = ROWS.reduce((a, r) => a + r[2], 0);
export const QS = [1, 3, 5, 7, 9, 11], CS = [5, 11], NM = QS.length + CS.length;
const PH = [0, 0, 2, 2, 1, 1, 0, 0, 2, 2, 1, 1], SE = [1, -1, -1, 1, 1, -1, -1, 1, 1, -1, -1, 1], D = Math.PI / 180, ANG = [-15, 225, 105];
export const R = (() => { const o = [GE.ri]; for (const [a, b, n] of ROWS) for (let i = 1; i <= n; i++) o.push(a + (b - a) * i / n); return o; })();
// reluctivity of the steel parts relative to air at rated load, from the bottom of the yoke to the top of the tooth, then the rotor rim: filled in by check_field.mjs
export const STEEL = { yoke: .0026, tooth: [.0030, .0021, .0014, .0011, .0010, .0011, .0014, .0020], rim: .0016 };
const inTooth = r => Math.asin(GE.bt / 2 / r);
export function cells(steel = STEEL, nu = new Float64Array(NX * NY)) { // steel may also be a function (row, cell) -> relative reluctivity
  const h = TAU1 / 2 / NX, f = typeof steel === 'function' ? steel : (j, r) => { if (r < GE.rb) return steel.yoke; if (r > GE.ro) return steel.rim; const T = steel.tooth, q = Math.min(.9999, (r - GE.rb) / (GE.rt - GE.rb)) * (T.length - 1), i = Math.floor(q); return T[i] + (T[i + 1] - T[i]) * (q - i); };
  for (let j = 0; j < NY; j++) { const r = (R[j] + R[j + 1]) / 2, e = inTooth(r) / h; for (let i = 0; i < NX; i++) { let v = 1; if (r < GE.rb || r > GE.ro) v = f(j, r, i); else if (r < GE.rt) { const w = Math.min(1, Math.max(0, e - i)); v = w ? 1 / (w / f(j, r, i) + (1 - w)) : 1; } else if (r > GE.rm) v = 1 / GE.mur; nu[j * NX + i] = v; } } return nu; }
// unknowns of a node: real and imaginary part; on the tooth's middle line the imaginary part is zero, on the slot's middle line both follow one number
const nU = 2 * NX, idx = (i, j, c) => { const b = (j - 1) * nU; return i === 0 ? (c ? -1 : b) : i === NX ? b + nU - 1 : b + 2 * i - 1 + c; };
export function* solve(nu = cells()) {
  const h = TAU1 / 2 / NX, n = nU * (NY - 1), bw = nU + 3, out = Array.from({ length: NM }, () => new Float64Array((NX + 1) * (NY + 1) * 2)), jobs = [];
  QS.forEach((q, m) => jobs.push({ m, deg: 150 * q % 360, q })); CS.forEach((v, k) => jobs.push({ m: QS.length + k, deg: 30 * v, cur: 1 }));
  for (const half of [30, 90, 150]) { const js = jobs.filter(o => o.deg === half || 360 - o.deg === half), cs = Math.cos(half / 2 * D), sn = Math.sin(half / 2 * D), A = new Float64Array(n * (bw + 1));
    const put = (i, j, c) => (i === NX ? c ? sn : cs : 1);
    for (let j = 0; j < NY; j++) { const hs = Math.log(R[j + 1] / R[j]); for (let i = 0; i < NX; i++) { const v = nu[j * NX + i], a = v * hs / h / 6, b = v * h / hs / 6, ii = [i, i + 1, i, i + 1], jj = [j, j, j + 1, j + 1];
      for (let p = 0; p < 4; p++) for (let q = 0; q < 4; q++) { if (jj[p] === 0 || jj[p] === NY || jj[q] === 0 || jj[q] === NY) continue; const dx = (p & 1) === (q & 1), ds = (p >> 1) === (q >> 1), k = a * (dx ? 1 : -1) * (ds ? 2 : 1) + b * (ds ? 1 : -1) * (dx ? 2 : 1);
        for (let c = 0; c < 2; c++) { const r = idx(ii[p], jj[p], c), s = idx(ii[q], jj[q], c); if (r < 0 || s < 0 || s > r) continue; A[r * (bw + 1) + s - r + bw] += k * put(ii[p], jj[p], c) * put(ii[q], jj[q], c); } } } }
    for (let r = 0; r < n; r++) { const l = Math.max(0, r - bw), Rr = r * (bw + 1) - r + bw; for (let c = l; c <= r; c++) { const Rc = c * (bw + 1) - c + bw; let s = A[Rr + c]; for (let k = Math.max(l, c - bw); k < c; k++) s -= A[Rr + k] * A[Rc + k]; A[Rr + c] = c === r ? Math.sqrt(s) : s / A[Rc + c]; } if (r % 160 === 0) yield; }
    for (const o of js) { const sg = o.deg === half ? 1 : -1, f = new Float64Array(n), add = (i, j, c, x) => { if (j === 0 || j === NY) return; const k = idx(i, j, c); if (k >= 0) f[k] += x * put(i, j, c); };
      for (let j = 0; j < NY; j++) { const r = (R[j] + R[j + 1]) / 2, hs = Math.log(R[j + 1] / R[j]); if (o.q ? r < GE.rm || r > GE.ro : r < GE.rb + GE.cu[0] - 1e-9 || r > GE.rb + GE.cu[0] + .1105) continue;
        if (o.q) { const k = GE.poles / 2 * o.q, al = GE.bm / 2 / r, br = GE.Br * 4 * Math.sin(k * al) / (Math.PI * o.q) / GE.mur; // the source is i times the magnets' wave, so the real part stays even about the tooth
          for (let i = 0; i < NX; i++) { const x0 = i * h, x1 = x0 + h, u = (Math.cos(k * x1) - Math.cos(k * x0)) / k / h, w = (Math.sin(k * x1) - Math.sin(k * x0)) / k / h; for (const jn of [j, j + 1]) { const g = br * r * hs / 2; add(i, jn, 0, -u * g); add(i + 1, jn, 0, u * g); add(i, jn, 1, -sg * w * g); add(i + 1, jn, 1, sg * w * g); } } }
        else { const x0 = (GE.bt / 2 + .0025) / r, x1 = x0 + .022 / r, J = MU0 / (.022 * .1105); for (let i = 0; i < NX; i++) { const w = Math.max(0, Math.min(x1, (i + 1) * h) - Math.max(x0, i * h)); if (w > 0) for (const jn of [j, j + 1]) for (const ii of [i, i + 1]) add(ii, jn, 1, sg * J * w * hs * r * r / 4); } } }
      for (let r = 0; r < n; r++) { const l = Math.max(0, r - bw), Rr = r * (bw + 1) - r + bw; let s = f[r]; for (let k = l; k < r; k++) s -= A[Rr + k] * f[k]; f[r] = s / A[Rr + r]; }
      for (let r = n - 1; r >= 0; r--) { const Rr = r * (bw + 1) - r + bw; const v = f[r] /= A[Rr + r]; for (let k = Math.max(0, r - bw); k < r; k++) f[k] -= A[Rr + k] * v; }
      const a = out[o.m]; for (let j = 1; j < NY; j++) for (let i = 0; i <= NX; i++) for (let c = 0; c < 2; c++) { const k = idx(i, j, c); a[(j * (NX + 1) + i) * 2 + c] = k < 0 ? 0 : f[k] * put(i, j, c) * (c ? sg : 1); } yield; } }
  return out;
}
// the phases that turn the solutions into the field of this moment. rot: angle of a north pole's middle from the middle of tooth 0; amp: current as a share of rated. Returns for every tooth and wave the two factors of real and imaginary part
const C = CS.map(v => { let a = 0, b = 0; for (let j = 0; j < 12; j++) { const t = ANG[PH[j]] * D - 2 * Math.PI * v * j / 12; a += SE[j] * Math.cos(t) / 12; b += SE[j] * Math.sin(t) / 12; } return [a, b]; });
export const PSI = { v: Math.PI / 2 }; // generator: the pull on the stator points the way the rotor turns, the pull on the rotor against it
export function phases(rot, amp, out = new Float32Array(12 * NM * 2)) { const w = GE.poles / 2 * rot, I = amp * GE.turns * GE.amps * Math.SQRT2; for (let j = 0; j < 12; j++) for (let m = 0; m < NM; m++) { let c, s; // factor times -i
    if (m < QS.length) { const t = QS[m] * (150 * D * j - w); c = Math.sin(t); s = -Math.cos(t); } else { const [a, b] = C[m - QS.length], t = 30 * D * CS[m - QS.length] * j - w + PSI.v, x = Math.cos(t), y = Math.sin(t), p = a * x - b * y, q = a * y + b * x; c = I * q; s = -I * p; }
    out[(j * NM + m) * 2] = c; out[(j * NM + m) * 2 + 1] = -s; } return out; } // field = sum c * re - (-s)... : Re[(re + i im)(c' + i s')] with c' = c, s' = s
// the vector potential at a node, for the checks
export function node(sol, F, t, i, j) { const m = i < 0 ? -1 : 1, k = (j * (NX + 1) + Math.abs(i)) * 2; let A = 0; for (let q = 0; q < NM; q++) A += sol[q][k] * F[(t * NM + q) * 2] + m * sol[q][k + 1] * F[(t * NM + q) * 2 + 1]; return A; }
