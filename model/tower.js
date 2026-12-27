// Tower and monopile: bending finite elements (cubic, Euler Bernoulli) from the published cans, with the weight above
// softening them, reduced to a few natural shapes each way. The rotor and nacelle are not in the reduced mass: sim.js carries them.
import { interp } from './machine.js';
import { genEig } from './blade.js';
const G = 9.80665, ESTEEL = 200e9;

export function buildTower(d, { nModes = 2, foundation = d.tower.soil || 'clamped', el = 5, pre = null } = {}) {
  const S = d.tower.sections, z0 = -d.geometry.water_depth_m, zt = d.geometry.tower_top_m, m = d.masses, E = d.tower.E_Pa || ESTEEL;
  const zs = S.map(r => r.z_m), od = z => interp(z, zs, S.map(r => r.od_m)), wall = (za, zb) => { const z = (za + zb) / 2; return interp(z, zs, S.map(r => r.wall_mm)) / 1000; };
  // element ends: seabed, waterline, tower foot and top exactly where they are, then every can joint that is not on top of one of those (nearer than 10 cm at scale 1), long cans cut in pieces.
  // The waterline has to be a joint because an element is either wet or dry; two joints a millimetre apart would spoil the stiffness matrix.
  const gapMin = 0.1 * d.scale, cuts = [z0, zt]; for (const c of [0, d.geometry.tower_base_m, ...zs]) if (c > z0 && c < zt && cuts.every(q => Math.abs(q - c) > gapMin)) cuts.push(c); cuts.sort((a, b) => a - b); const z = [];
  for (let i = 0; i < cuts.length - 1; i++) { const n = Math.max(1, Math.round((cuts[i + 1] - cuts[i]) / el)); for (let k = 0; k < n; k++) z.push(cuts[i] + k / n * (cuts[i + 1] - cuts[i])); } z.push(zt);
  const nn = z.length, N = 2 * nn, use = pre && pre.phi.length === nModes && pre.phi[0].length === nn && el === 5 && foundation === 'clamped', M = use ? null : new Float64Array(N * N), K = use ? null : new Float64Array(N * N), rnaMass = m.hub_kg + m.nacelle_kg + m.yaw_bearing_kg + 3 * d.blade.mass_kg;
  const rho = d.tower.density_kg_m3 || 7800, mu = [], EI = [], lumps = [{ z: Math.min(d.geometry.tower_base_m, zt), m: (d.tower.transition_piece_kg ?? 100000 * d.scale ** 3) }, ...(d.tower.extras || []).filter(e => e.z_m > z0 && e.z_m <= zt).map(e => ({ z: e.z_m, m: e.m }))]; if (d.tower.damper) lumps.push({ z: d.tower.damper.z_m, m: d.tower.damper.kg, hangs: true }); // a pendulum: its weight presses on the tower, its mass swings by itself (sim.js)
  for (let e = 0; e < nn - 1; e++) { const D = od((z[e] + z[e + 1]) / 2), t = wall(z[e], z[e + 1]), di = D - 2 * t, A = Math.PI / 4 * (D * D - di * di); mu.push(rho * A); EI.push(E * Math.PI / 64 * (D ** 4 - di ** 4)); }
  let above = rnaMass * G; const Ax = new Array(nn - 1);
  for (let e = nn - 2; e >= 0; e--) { const L = z[e + 1] - z[e]; for (const l of lumps) if (l.z > z[e] && l.z <= z[e + 1]) above += l.m * G; Ax[e] = above + mu[e] * L * G / 2; above += mu[e] * L * G; }
  const wet = []; for (let e = 0; e < nn - 1; e++) { const zm = (z[e] + z[e + 1]) / 2; if (zm < 0) wet.push({ e, z: zm, L: z[e + 1] - z[e], D: od(zm) }); }
  const T = { z, nn, nModes, EI, mu, od, wall, E, rnaMass, freqGuess: [], phi: [], slope: [], m: new Float64Array(nModes * nModes), k: new Float64Array(nModes * nModes), wet, topPhi: [], topSlope: [] };
  if (use) { T.freqGuess = pre.freq; for (let k = 0; k < nModes; k++) { T.phi.push(Float64Array.from(pre.phi[k])); T.slope.push(Float64Array.from(pre.slope[k])); T.topPhi.push(1); T.topSlope.push(pre.slope[k][nn - 1]); } T.m.set(pre.m); T.k.set(pre.k); }
  else { // find them
  const add = (e, k, A) => { for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) A[(2 * e + i) * N + 2 * e + j] += k[i][j]; };
  const Kt = new Float64Array(N * N);
  for (let e = 0; e < nn - 1; e++) {
    const L = z[e + 1] - z[e], a = EI[e] / L ** 3, w = mu[e] * L / 420, g = Ax[e] / (30 * L);
    add(e, [[12 * a, 6 * L * a, -12 * a, 6 * L * a], [6 * L * a, 4 * L * L * a, -6 * L * a, 2 * L * L * a], [-12 * a, -6 * L * a, 12 * a, -6 * L * a], [6 * L * a, 2 * L * L * a, -6 * L * a, 4 * L * L * a]], K);
    add(e, [[-36 * g, -3 * L * g, 36 * g, -3 * L * g], [-3 * L * g, -4 * L * L * g, 3 * L * g, L * L * g], [36 * g, 3 * L * g, -36 * g, 3 * L * g], [-3 * L * g, L * L * g, 3 * L * g, -4 * L * L * g]], K);
    add(e, [[156 * w, 22 * L * w, 54 * w, -13 * L * w], [22 * L * w, 4 * L * L * w, 13 * L * w, -3 * L * L * w], [54 * w, 13 * L * w, 156 * w, -22 * L * w], [-13 * L * w, -3 * L * L * w, -22 * L * w, 4 * L * L * w]], M);
  }
  const node = zz => { let b = 0; for (let i = 0; i < nn; i++) if (Math.abs(z[i] - zz) < Math.abs(z[b] - zz)) b = i; return b; };
  for (const l of lumps) if (!l.hangs) { const i = 2 * node(l.z); M[i * N + i] += l.m; }
  // water moving with the pile: the added mass of a cylinder in still water, coefficient 1
  for (const w of wet) for (const i of [2 * w.e, 2 * w.e + 2]) M[i * N + i] += 1025 * Math.PI / 4 * w.D * w.D * w.L / 2;
  const kx = foundation.kx || 0, kr = foundation.kr || 0, clamp = foundation === 'clamped';
  if (!clamp) { const kxr = foundation.kxr || 0; K[0] += kx; K[N + 1] += kr; K[1] += kxr; K[N] += kxr; } // sideways, turning, and the two together, as the pile answers at the seabed
  // full matrices with the rotor and nacelle on top, only to find good shapes
  const f = clamp ? 2 : 0, n = N - f, A = new Float64Array(n * n), B = new Float64Array(n * n), h = 4.6 * d.scale, Irna = 3.2e8 * d.scale ** 5;
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) { A[i * n + j] = K[(i + f) * N + j + f]; B[i * n + j] = M[(i + f) * N + j + f]; }
  const it = n - 2, ir = n - 1; B[it * n + it] += rnaMass; B[it * n + ir] += rnaMass * h; B[ir * n + it] += rnaMass * h; B[ir * n + ir] += rnaMass * h * h + Irna;
  const { val, vec } = lowest(A, B, n, nModes + 3);  T.freqGuess = val.slice(0, nModes).map(x => Math.sqrt(x) / 2 / Math.PI);
  for (let k = 0; k < nModes; k++) {
    const v = new Float64Array(N), s = vec[it * (nModes + 3) + k]; for (let i = 0; i < n; i++) v[i + f] = vec[i * (nModes + 3) + k] / s; // 1 m at the top
    T.phi.push(Float64Array.from({ length: nn }, (_, i) => v[2 * i])); T.slope.push(Float64Array.from({ length: nn }, (_, i) => v[2 * i + 1])); T.topPhi.push(1); T.topSlope.push(v[N - 1]);
  }
  const full = (k, X) => { const o = new Float64Array(N); for (let i = 0; i < N; i++) for (let j = Math.max(0, i - 3); j < Math.min(N, i + 4); j++) o[i] += X[i * N + j] * (j % 2 ? T.slope[k][j >> 1] : T.phi[k][j >> 1]); return o; };
  for (let a = 0; a < nModes; a++) { const Mv = full(a, M), Kv = full(a, K); for (let b = 0; b < nModes; b++) { let mm = 0, kk = 0; for (let i = 0; i < N; i++) { const p = i % 2 ? T.slope[b][i >> 1] : T.phi[b][i >> 1]; mm += Mv[i] * p; kk += Kv[i] * p; } T.m[a * nModes + b] = mm; T.k[a * nModes + b] = kk; } }
  }
  // what a cut at height zc carries from the tower above it: per shape, moment per unit acceleration and per unit displacement (weight that has moved sideways)
  T.cut = zc => { const I = new Float64Array(nModes), W = new Float64Array(nModes), at = k => interp(zc, z, T.phi[k]); let N = 0; const put = (m, zm, w, hangs = false) => { if (zm <= zc) return; if (w) N += m * G; for (let k = 0; k < nModes; k++) { const p = interp(zm, z, T.phi[k]); if (!hangs) I[k] += m * p * (zm - zc); if (w) W[k] += m * G * (p - at(k)); } };
    for (let e = 0; e < nn - 1; e++) { const lo = Math.max(z[e], zc); if (z[e + 1] > lo) put(mu[e] * (z[e + 1] - lo), (z[e + 1] + lo) / 2, true); } for (const l of lumps) put(l.m, l.z, true, l.hangs); for (const w of wet) put(1025 * Math.PI / 4 * w.D * w.D * w.L, w.z, false);
    return { z: zc, I, W, N, phi: Float64Array.from({ length: nModes }, (_, k) => at(k)), wet: wet.map(w => Math.max(0, w.z - zc)) }; };
  T.shape = (k, zz) => interp(zz, z, T.phi[k]); T.slopeAt = (k, zz) => interp(zz, z, T.slope[k]);
  return T;
}
// lowest few eigenpairs of a symmetric pencil by subspace iteration with a dense Cholesky factor
export function lowest(A, B, n, m) {
  const L = Float64Array.from(A), bw = n;
  for (let j = 0; j < n; j++) { for (let k = Math.max(0, j - 3); k < j; k++) { const f = L[j * n + k]; if (f) for (let i = j; i < Math.min(n, j + 4); i++) L[i * n + j] -= L[i * n + k] * f; } const p = Math.sqrt(L[j * n + j]); if (!(p > 0)) throw new Error('Tower stiffness is not positive: it would buckle under the rotor and nacelle'); for (let i = j; i < Math.min(n, j + 4); i++) L[i * n + j] /= p; }
  let X = Array.from({ length: m }, (_, k) => Float64Array.from({ length: n }, (_, i) => i % 2 ? 0 : Math.sin((k + 0.5) * Math.PI * i / n) + 0.01 * k)), val = [];
  for (let it = 0; it < 30; it++) {
    const Y = X.map(x => { const y = new Float64Array(n); for (let i = 0; i < n; i++) for (let j = Math.max(0, i - 3); j < Math.min(n, i + 4); j++) y[i] += B[i * n + j] * x[j]; for (let i = 0; i < n; i++) { for (let k = Math.max(0, i - 3); k < i; k++) y[i] -= L[i * n + k] * y[k]; y[i] /= L[i * n + i]; } for (let i = n - 1; i >= 0; i--) { for (let k = i + 1; k < Math.min(n, i + 4); k++) y[i] -= L[k * n + i] * y[k]; y[i] /= L[i * n + i]; } return y; });
    const a = new Float64Array(m * m), b = new Float64Array(m * m);
    for (let p = 0; p < m; p++) { const Ay = new Float64Array(n), By = new Float64Array(n); for (let i = 0; i < n; i++) for (let j = Math.max(0, i - 3); j < Math.min(n, i + 4); j++) { Ay[i] += A[i * n + j] * Y[p][j]; By[i] += B[i * n + j] * Y[p][j]; } for (let q = 0; q < m; q++) { let s = 0, t = 0; for (let i = 0; i < n; i++) { s += Ay[i] * Y[q][i]; t += By[i] * Y[q][i]; } a[p * m + q] = s; b[p * m + q] = t; } }
    const e = genEig(a, b, m), was = val; val = e.val; const done = was.length && Math.abs(val[1] / was[1] - 1) < 1e-13 && Math.abs(val[0] / was[0] - 1) < 1e-13; X = val.map((_, k) => { const o = new Float64Array(n); for (let p = 0; p < m; p++) for (let i = 0; i < n; i++) o[i] += e.vec[p * m + k] * Y[p][i]; return o; });
    if (done) break;
  }
  const vec = new Float64Array(n * m); for (let k = 0; k < m; k++) for (let i = 0; i < n; i++) vec[i * m + k] = X[k][i]; return { val, vec };
}
