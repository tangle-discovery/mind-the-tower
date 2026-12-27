// The blade as a geometrically exact beam that bends by curvature.
// Elements of constant curvature and twist rate; frames are integrated from the root outward, so the tip really
// moves inward when it bends, gravity and the spin act on the bent shape, and lift on a bent blade twists it.
// The curvature is a sum of a few of the beam's own natural shapes, computed here from the published stiffness and mass.
// Root frame: z along the blade, x towards the suction side (downwind), y towards the trailing edge.
import { interp } from './machine.js';

export function cosineGrid(n, a = 0, b = 1, p = 0.75) { // denser at both ends, p = 1 full cosine, 0 even
  const g = new Float64Array(n + 1);
  for (let i = 0; i <= n; i++) { const e = i / n, c = 0.5 - 0.5 * Math.cos(Math.PI * e); g[i] = a + (b - a) * (p * c + (1 - p) * e); }
  return g;
}

export function beamStamp(b) { let h = b.L * 1000 + b.n + 0.2; for (const a of [b.m, b.E, b.GJ, b.Ip, b.cx, b.cy, b.ex, b.ey, b.k0y]) for (const v of a) h = (h * 31 + v * 1000) % 1e9; return Math.round(h * 1e4) / 1e4; }
export function shapesForStorage(b) { return { stamp: b.stamp, n: b.n, nModes: b.nModes, w2: Array.from(b.w2), psi: Array.from(b.psi), modes: b.modes }; }
export function buildBeam(blade, L, { n = 24, nModes = 10, pre = null } = {}) {
  const s = blade.span, at = (key, x) => interp(x, s, blade[key]);
  const eta = cosineGrid(n), D2R = Math.PI / 180;
  const b = { n, L, ds: new Float64Array(n), sMid: new Float64Array(n), eta, etaMid: new Float64Array(n), m: new Float64Array(n), Ip: new Float64Array(n), cx: new Float64Array(n), cy: new Float64Array(n), ex: new Float64Array(n), ey: new Float64Array(n), k0x: new Float64Array(n), k0y: new Float64Array(n), theta0y: 0, E: new Float64Array(n * 3), GJ: new Float64Array(n), twist: new Float64Array(n), stw: new Float64Array(n), chord: new Float64Array(n), rthick: new Float64Array(n) };
  const slope = x => { const h = 0.01, a = Math.max(0, x - h), c = Math.min(1, x + h); return (at('prebend_m', c) - at('prebend_m', a)) / ((c - a) * L); };
  const sl = Array.from(eta, x => slope(x));
  b.theta0y = Math.atan(sl[0]);
  for (let i = 0; i < n; i++) {
    const ds = (eta[i + 1] - eta[i]) * L, em = (eta[i] + eta[i + 1]) / 2; b.ds[i] = ds; b.etaMid[i] = em; b.sMid[i] = em * L;
    // average of a property over the element by 5-point sampling, so that steps in the tables are not missed
    const avg = key => { let q = 0; for (let k = 0; k < 5; k++) q += at(key, eta[i] + (k + 0.5) / 5 * (eta[i + 1] - eta[i])); return q / 5; };
    const inv = key => { let q = 0; for (let k = 0; k < 5; k++) q += 1 / at(key, eta[i] + (k + 0.5) / 5 * (eta[i + 1] - eta[i])); return 5 / q; };
    b.m[i] = avg('mass_kg_m') * ds; b.Ip[i] = avg('i_plr') * ds;
    b.twist[i] = at('twist_deg', em) * D2R; b.stw[i] = at('struct_twist_deg', em) * D2R; b.chord[i] = at('chord_m', em); b.rthick[i] = at('rthick', em);
    // centre of mass offset is given in the twisted section; turn it into the untwisted blade frame
    const c = Math.cos(b.stw[i]), q = Math.sin(b.stw[i]), ox = avg('cm_x'), oy = avg('cm_y'); b.cx[i] = c * ox + q * oy; b.cy[i] = -q * ox + c * oy;
    // the point the section twists about (shear centre), same frame. Zero if the machine does not say
    if (blade.sc_x) { const ux = avg('sc_x'), uy = avg('sc_y'); b.ex[i] = c * ux + q * uy; b.ey[i] = -q * ux + c * uy; }
    b.k0y[i] = (Math.atan(sl[i + 1]) - Math.atan(sl[i])) / ds; b.k0x[i] = 0;
    // bending stiffness as a 2x2 in the untwisted frame. curvature ky (about y) is flap, kx (about x) is edge.
    const Ef = inv('EI_flap'), Ee = inv('EI_edge');
    // principal flap axis: rotation vector along the twisted y axis Ys = (s, c); edge along Xs = (c, -s)
    b.E[3 * i] = Ee * c * c + Ef * q * q; b.E[3 * i + 1] = Ee * q * q + Ef * c * c; b.E[3 * i + 2] = (Ef - Ee) * q * c; b.GJ[i] = inv('GJ');
  }
  b.mass = b.m.reduce((a, x) => a + x, 0);
  // natural shapes: taken from the build if they were made for exactly this blade, else computed here
  b.stamp = beamStamp(b);
  if (pre && (pre.stamp === b.stamp || pre.stamp === 'similar') && pre.n === n && pre.nModes === nModes) { b.nModes = nModes; b.w2 = Float64Array.from(pre.w2); b.psi = Float64Array.from(pre.psi); b.modes = pre.modes; b.freq = pre.modes.map(m => m.f); } else modes(b, nModes);
  return b;
}

// Straight-out Jacobian of the unbent (prebent) blade with respect to every element curvature, then eigen shapes by subspace iteration.
export function fullMatrices(b) {
  const n = b.n, N = 3 * n, st = makeState(b, N, (i, j, c) => (j === 3 * i + c ? 1 : 0)); // identity basis
  const q = new Float64Array(N), qd = new Float64Array(N); kinematics(b, st, q, qd, ZERO3, ZERO3, ZERO3, ZERO3);
  const M = new Float64Array(N * N), K = new Float64Array(N * N);
  for (let i = 0; i < n; i++) for (let j = 0; j < N; j++) { const a = (i * N + j) * 3; for (let k = j; k < N; k++) { const d = (i * N + k) * 3; M[j * N + k] += b.m[i] * (st.Pc[a] * st.Pc[d] + st.Pc[a + 1] * st.Pc[d + 1] + st.Pc[a + 2] * st.Pc[d + 2]) + b.Ip[i] * axial(st, i, a) * axial(st, i, d); } }
  for (let j = 0; j < N; j++) for (let k = 0; k < j; k++) M[j * N + k] = M[k * N + j];
  for (let i = 0; i < n; i++) { const o = 3 * i, d = b.ds[i]; K[o * N + o] = b.E[3 * i] * d; K[(o + 1) * N + o + 1] = b.E[3 * i + 1] * d; K[o * N + o + 1] = K[(o + 1) * N + o] = b.E[3 * i + 2] * d; K[(o + 2) * N + o + 2] = b.GJ[i] * d; }
  return { N, M, K };
}
function axial(st, i, a) { const R = st.R, o = 9 * i; return st.Th[a] * R[o + 2] + st.Th[a + 1] * R[o + 5] + st.Th[a + 2] * R[o + 8]; }

function modes(b, m) {
  const { N, M } = fullMatrices(b), n = b.n, ns = Math.min(N, m + 6);
  // K is block diagonal (2x2 + 1): apply its inverse directly
  const Ki = (v, out) => { for (let i = 0; i < n; i++) { const o = 3 * i, d = b.ds[i], a = b.E[o] * d, c = b.E[o + 1] * d, e = b.E[o + 2] * d, det = a * c - e * e; out[o] = (c * v[o] - e * v[o + 1]) / det; out[o + 1] = (a * v[o + 1] - e * v[o]) / det; out[o + 2] = v[o + 2] / (b.GJ[i] * d); } };
  let X = Array.from({ length: ns }, (_, k) => Float64Array.from({ length: N }, (_, j) => Math.cos((k + 1) * (j % 3 + 1) * 1.7 + (j / 3 | 0) * (0.13 + 0.21 * k)) * 1e-3));
  const mul = v => { const o = new Float64Array(N); for (let i = 0; i < N; i++) { let q = 0; for (let j = 0; j < N; j++) q += M[i * N + j] * v[j]; o[i] = q; } return o; };
  let w2 = [];
  for (let it = 0; it < 40; it++) {
    const Y = X.map(v => { const o = new Float64Array(N); Ki(mul(v), o); return o; });
    // Rayleigh Ritz in the subspace: K y = l M y
    const MY = Y.map(mul), A = new Float64Array(ns * ns), B = new Float64Array(ns * ns);
    for (let a = 0; a < ns; a++) for (let c = 0; c < ns; c++) { let q = 0; for (let j = 0; j < N; j++) q += Y[a][j] * MY[c][j]; B[a * ns + c] = q; let r = 0; for (let i = 0; i < n; i++) { const o = 3 * i, d = b.ds[i], u = Y[a], v = Y[c]; r += d * (b.E[o] * u[o] * v[o] + b.E[o + 1] * u[o + 1] * v[o + 1] + b.E[o + 2] * (u[o] * v[o + 1] + u[o + 1] * v[o]) + b.GJ[i] * u[o + 2] * v[o + 2]); } A[a * ns + c] = r; }
    const { val, vec } = genEig(A, B, ns); const old = w2; w2 = val;
    X = val.map((_, k) => { const o = new Float64Array(N); for (let a = 0; a < ns; a++) for (let j = 0; j < N; j++) o[j] += vec[a * ns + k] * Y[a][j]; return o; });
    if (it > 4 && old.slice(0, m).every((x, k) => Math.abs(x - w2[k]) < 1e-9 * w2[k])) break;
  }
  // The lowest natural shapes hold bending well but a steady twist badly (8 of them overshoot the twist at 10 m/s by 40 %). So the last two are replaced by the twist that a section moment spread like the air's makes
  // (chord squared times radius squared, and the same tilted from root to tip), cleaned of what the natural shapes hold already, and the set is made orthogonal again.
  if (m >= 6) {
    const st = makeState(b, N, (i, j, c) => (j === 3 * i + c ? 1 : 0)), z = new Float64Array(N), keep = X.slice(0, m - 2); kinematics(b, st, z, z, ZERO3, ZERO3, ZERO3, ZERO3);
    for (const g of [() => 1, e => e - 0.7]) {
      const f = new Float64Array(N), v = new Float64Array(N); for (let i = 0; i < n; i++) { const w = (b.chord[i] * b.etaMid[i]) ** 2 * g(b.etaMid[i]) * b.ds[i]; for (let j = 0; j < N; j++) f[j] += axial(st, i, (i * N + j) * 3) * w; }
      Ki(f, v); for (let pass = 0; pass < 2; pass++) for (const u of keep) { const mu = mul(u); let a = 0, c = 0; for (let j = 0; j < N; j++) { a += mu[j] * v[j]; c += mu[j] * u[j]; } for (let j = 0; j < N; j++) v[j] -= a / c * u[j]; }
      const mv = mul(v); let c = 0; for (let j = 0; j < N; j++) c += mv[j] * v[j]; keep.push(v.map(x => x / Math.sqrt(c)));
    }
    const MY = keep.map(mul), A = new Float64Array(m * m), B = new Float64Array(m * m);
    for (let a = 0; a < m; a++) for (let c = 0; c < m; c++) { let q = 0, r = 0; for (let j = 0; j < N; j++) q += keep[a][j] * MY[c][j]; for (let i = 0; i < n; i++) { const o = 3 * i, d = b.ds[i], u = keep[a], v = keep[c]; r += d * (b.E[o] * u[o] * v[o] + b.E[o + 1] * u[o + 1] * v[o + 1] + b.E[o + 2] * (u[o] * v[o + 1] + u[o + 1] * v[o]) + b.GJ[i] * u[o + 2] * v[o + 2]); } B[a * m + c] = q; A[a * m + c] = r; }
    const { val, vec } = genEig(A, B, m); w2 = val; X = val.map((_, k) => { const o = new Float64Array(N); for (let a = 0; a < m; a++) for (let j = 0; j < N; j++) o[j] += vec[a * m + k] * keep[a][j]; return o; });
  }
  b.nModes = m; b.w2 = Float64Array.from(w2.slice(0, m)); b.freq = Array.from(b.w2, x => Math.sqrt(x) / 2 / Math.PI);
  b.psi = new Float64Array(n * m * 3); // unit modal mass: K = diag(w2)
  b.modes = [];
  for (let k = 0; k < m; k++) {
    const v = X[k]; let tx = 0, ty = 0, tw = 0, t0x = 0, t0y = 0;
    for (let i = 0; i < n; i++) { const d = b.ds[i]; tx += (t0x + v[3 * i] * d / 2) * d; ty += (t0y + v[3 * i + 1] * d / 2) * d; t0x += v[3 * i] * d; t0y += v[3 * i + 1] * d; tw += v[3 * i + 2] * d; }
    // tip: flap displacement x = +ty, edge displacement y = -tx. orient so that the larger one is positive
    const flap = ty, edge = -tx, big = Math.abs(flap) > Math.abs(edge) ? flap : edge, sg = Math.abs(tw) * b.chord[0] > 3 * Math.abs(big) ? Math.sign(tw) : Math.sign(big);
    for (let i = 0; i < n; i++) for (let c = 0; c < 3; c++) b.psi[(i * m + k) * 3 + c] = v[3 * i + c] * sg;
    b.modes.push({ f: b.freq[k], tipFlap: flap * sg, tipEdge: edge * sg, tipTwist: tw * sg });
  }
}

// Generalised symmetric eigenproblem A x = l B x by Cholesky and cyclic Jacobi. Small sizes only.
export function genEig(A, B, n) {
  const L = new Float64Array(n * n);
  for (let i = 0; i < n; i++) for (let j = 0; j <= i; j++) { let s = B[i * n + j]; for (let k = 0; k < j; k++) s -= L[i * n + k] * L[j * n + k]; L[i * n + j] = i === j ? Math.sqrt(Math.max(s, 1e-300)) : s / L[j * n + j]; }
  const Li = new Float64Array(n * n); for (let c = 0; c < n; c++) for (let i = c; i < n; i++) { let s = i === c ? 1 : 0; for (let k = c; k < i; k++) s -= L[i * n + k] * Li[k * n + c]; Li[i * n + c] = s / L[i * n + i]; }
  const T = new Float64Array(n * n), S = new Float64Array(n * n);
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) { let s = 0; for (let k = 0; k <= i; k++) s += Li[i * n + k] * A[k * n + j]; T[i * n + j] = s; }
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) { let s = 0; for (let k = 0; k <= j; k++) s += T[i * n + k] * Li[j * n + k]; S[i * n + j] = s; }
  const V = new Float64Array(n * n); for (let i = 0; i < n; i++) V[i * n + i] = 1;
  for (let sw = 0; sw < 30; sw++) {
    let off = 0, dia = 0; for (let i = 0; i < n; i++) { dia += S[i * n + i] ** 2; for (let j = 0; j < i; j++) off += S[i * n + j] ** 2; } if (off < 1e-26 * dia) break;
    for (let p = 0; p < n; p++) for (let q = p + 1; q < n; q++) {
      const apq = S[p * n + q]; if (apq === 0) continue; const th = (S[q * n + q] - S[p * n + p]) / (2 * apq), t = Math.sign(th || 1) / (Math.abs(th) + Math.sqrt(th * th + 1)), c = 1 / Math.sqrt(t * t + 1), s = t * c;
      for (let k = 0; k < n; k++) { const a = S[k * n + p], b = S[k * n + q]; S[k * n + p] = c * a - s * b; S[k * n + q] = s * a + c * b; }
      for (let k = 0; k < n; k++) { const a = S[p * n + k], b = S[q * n + k]; S[p * n + k] = c * a - s * b; S[q * n + k] = s * a + c * b; }
      for (let k = 0; k < n; k++) { const a = V[k * n + p], b = V[k * n + q]; V[k * n + p] = c * a - s * b; V[k * n + q] = s * a + c * b; }
    }
  }
  const ord = Array.from({ length: n }, (_, i) => i).sort((a, b) => S[a * n + a] - S[b * n + b]), vec = new Float64Array(n * n);
  ord.forEach((o, k) => { for (let i = 0; i < n; i++) { let s = 0; for (let j = i; j < n; j++) s += Li[j * n + i] * V[j * n + o]; vec[i * n + k] = s; } });
  return { val: ord.map(o => S[o * n + o]), vec };
}

const ZERO3 = new Float64Array(3);
export function makeState(b, N = b.nModes, basis = null) {
  const n = b.n, st = { N, r: new Float64Array(3 * (n + 1)), rm: new Float64Array(3 * n), R: new Float64Array(9 * n), v: new Float64Array(3 * n), w: new Float64Array(3 * n), a: new Float64Array(3 * n), al: new Float64Array(3 * n), P: new Float64Array(3 * n * N), Th: new Float64Array(3 * n * N), Pc: new Float64Array(3 * n * N), rc: new Float64Array(3 * n), vEnd: new Float64Array(3 * (n + 1)), RT: new Float64Array(9), psi: b.psi, phi: new Float64Array(n), phd: new Float64Array(n), kx: new Float64Array(n), ky: new Float64Array(n), E: new Float64Array(6 * N) };
  if (basis) { st.psi = new Float64Array(3 * n * N); for (let i = 0; i < n; i++) for (let j = 0; j < N; j++) for (let c = 0; c < 3; c++) st.psi[(i * N + j) * 3 + c] = basis(i, j, c); }
  return st;
}
// Second order rotation update R <- R * exp(h), column convention: R = [X Y Z] stored by rows
function rotTo(R, o, out, p, hx, hy, hz) {
  // exp(h) for small h, to third order, close enough to a rotation for element angles below 0.1 rad
  const t2 = hx * hx + hy * hy + hz * hz, a = 1 - t2 / 6, c = 0.5 - t2 / 24;
  const e0 = 1 - c * (hy * hy + hz * hz), e1 = c * hx * hy - a * hz, e2 = c * hx * hz + a * hy, e3 = c * hx * hy + a * hz, e4 = 1 - c * (hx * hx + hz * hz), e5 = c * hy * hz - a * hx, e6 = c * hx * hz - a * hy, e7 = c * hy * hz + a * hx, e8 = 1 - c * (hx * hx + hy * hy);
  const r0 = R[o], r1 = R[o + 1], r2 = R[o + 2], r3 = R[o + 3], r4 = R[o + 4], r5 = R[o + 5], r6 = R[o + 6], r7 = R[o + 7], r8 = R[o + 8];
  out[p] = r0 * e0 + r1 * e3 + r2 * e6; out[p + 1] = r0 * e1 + r1 * e4 + r2 * e7; out[p + 2] = r0 * e2 + r1 * e5 + r2 * e8;
  out[p + 3] = r3 * e0 + r4 * e3 + r5 * e6; out[p + 4] = r3 * e1 + r4 * e4 + r5 * e7; out[p + 5] = r3 * e2 + r4 * e5 + r5 * e8;
  out[p + 6] = r6 * e0 + r7 * e3 + r8 * e6; out[p + 7] = r6 * e1 + r7 * e4 + r8 * e7; out[p + 8] = r6 * e2 + r7 * e5 + r8 * e8;
}
const W = new Float64Array(9);
// Positions, frames, velocities, accelerations (without the unknown ones) and partial velocities, all in the root frame.
// w0, v0, al0, a0: spin, velocity and the known part of the accelerations of the root itself.
export function kinematics(b, st, q, qd, w0, v0, al0, a0) {
  const n = b.n, N = st.N, psi = st.psi, { r, rm, R, v, w, a, al, P, Th, Pc, rc, vEnd, phi, E, kx: KX, ky: KY } = st;
  const cy = Math.cos(b.theta0y), sy = Math.sin(b.theta0y); W[0] = cy; W[1] = 0; W[2] = sy; W[3] = 0; W[4] = 1; W[5] = 0; W[6] = -sy; W[7] = 0; W[8] = cy;
  E.fill(0); let rx = 0, ry = 0, rz = 0, vx = v0[0], vy = v0[1], vz = v0[2], wx = w0[0], wy = w0[1], wz = w0[2], ax = a0[0], ay = a0[1], az = a0[2], lx = al0[0], ly = al0[1], lz = al0[2], ph = 0, pd = 0;
  r[0] = r[1] = r[2] = 0; vEnd[0] = vx; vEnd[1] = vy; vEnd[2] = vz;
  for (let i = 0; i < n; i++) {
    let kx = b.k0x[i], ky = b.k0y[i], kz = 0, dx = 0, dy = 0, dz = 0; const o = i * N * 3, ds = b.ds[i], h = ds / 2, R9 = 9 * i, i3 = 3 * i;
    for (let j = 0; j < N; j++) { const p = o + 3 * j, qj = q[j], u = qd[j]; kx += psi[p] * qj; ky += psi[p + 1] * qj; kz += psi[p + 2] * qj; dx += psi[p] * u; dy += psi[p + 1] * u; dz += psi[p + 2] * u; }
    KX[i] = kx - b.k0x[i]; KY[i] = ky - b.k0y[i];
    const t0x = W[2], t0y = W[5], t0z = W[8];
    rotTo(W, 0, R, R9, kx * h, ky * h, kz * h);
    const R0 = R[R9], R1 = R[R9 + 1], R2 = R[R9 + 2], R3 = R[R9 + 3], R4 = R[R9 + 4], R5 = R[R9 + 5], R6 = R[R9 + 6], R7 = R[R9 + 7], R8 = R[R9 + 8];
    rotTo(R, R9, W, 0, kx * h, ky * h, kz * h);
    const gx = h * (t0x + R2) / 2, gy = h * (t0y + R5) / 2, gz = h * (t0z + R8) / 2, fx = h * (R2 + W[2]) / 2, fy = h * (R5 + W[5]) / 2, fz = h * (R8 + W[8]) / 2;
    rm[i3] = rx + gx; rm[i3 + 1] = ry + gy; rm[i3 + 2] = rz + gz; rx += gx + fx; ry += gy + fy; rz += gz + fz; r[i3 + 3] = rx; r[i3 + 4] = ry; r[i3 + 5] = rz;
    phi[i] = ph + kz * h; ph += kz * ds; st.phd[i] = pd + dz * h; pd += dz * ds;
    // spin rate added over half the element, in root axes
    const sx = h * (R0 * dx + R1 * dy + R2 * dz), syy = h * (R3 * dx + R4 * dy + R5 * dz), sz = h * (R6 * dx + R7 * dy + R8 * dz);
    // first half
    let ox = wx + sx / 2, oy = wy + syy / 2, oz = wz + sz / 2; // mean spin over the half
    let bx = oy * sz - oz * syy, by = oz * sx - ox * sz, bz = ox * syy - oy * sx; // acceleration of the added spin
    let mx = lx + bx / 2, my = ly + by / 2, mz = lz + bz / 2;
    let ux = oy * gz - oz * gy, uy = oz * gx - ox * gz, uz = ox * gy - oy * gx;
    vx += ux; vy += uy; vz += uz; ax += my * gz - mz * gy + oy * uz - oz * uy; ay += mz * gx - mx * gz + oz * ux - ox * uz; az += mx * gy - my * gx + ox * uy - oy * ux;
    wx += sx; wy += syy; wz += sz; lx += bx; ly += by; lz += bz;
    v[i3] = vx; v[i3 + 1] = vy; v[i3 + 2] = vz; w[i3] = wx; w[i3 + 1] = wy; w[i3 + 2] = wz; a[i3] = ax; a[i3 + 1] = ay; a[i3 + 2] = az; al[i3] = lx; al[i3 + 1] = ly; al[i3 + 2] = lz;
    // second half
    ox = wx + sx / 2; oy = wy + syy / 2; oz = wz + sz / 2; bx = oy * sz - oz * syy; by = oz * sx - ox * sz; bz = ox * syy - oy * sx; mx = lx + bx / 2; my = ly + by / 2; mz = lz + bz / 2;
    ux = oy * fz - oz * fy; uy = oz * fx - ox * fz; uz = ox * fy - oy * fx;
    vx += ux; vy += uy; vz += uz; ax += my * fz - mz * fy + oy * uz - oz * uy; ay += mz * fx - mx * fz + oz * ux - ox * uz; az += mx * fy - my * fx + ox * uy - oy * ux;
    wx += sx; wy += syy; wz += sz; lx += bx; ly += by; lz += bz; vEnd[i3 + 3] = vx; vEnd[i3 + 4] = vy; vEnd[i3 + 5] = vz;
    // centre of mass
    const ccx = b.cx[i], ccy = b.cy[i], qx = R0 * ccx + R1 * ccy, qy = R3 * ccx + R4 * ccy, qz = R6 * ccx + R7 * ccy; rc[i3] = rm[i3] + qx; rc[i3 + 1] = rm[i3 + 1] + qy; rc[i3 + 2] = rm[i3 + 2] + qz;
    // the section twists about its shear centre, not about the pitch axis: a twist t moves the pitch axis point by t x (axis - centre). The centre lies 0.08 to 0.17 m ahead, so lift twists the blade less nose up
    const ex = b.ex[i], ey = b.ey[i], ux0 = -(R0 * ex + R1 * ey), uy0 = -(R3 * ex + R4 * ey), uz0 = -(R6 * ex + R7 * ey);
    // partial velocities: E holds [P, Theta] at the element's inboard end for each shape
    for (let j = 0; j < N; j++) {
      const p = o + 3 * j, e = 6 * j, c0 = psi[p], c1 = psi[p + 1], c2 = psi[p + 2];
      const jx = h * (R0 * c0 + R1 * c1 + R2 * c2), jy = h * (R3 * c0 + R4 * c1 + R5 * c2), jz = h * (R6 * c0 + R7 * c1 + R8 * c2);
      let hx = E[e + 3] + jx / 2, hy = E[e + 4] + jy / 2, hz = E[e + 5] + jz / 2;
      const px = E[e] + hy * gz - hz * gy, py = E[e + 1] + hz * gx - hx * gz, pz = E[e + 2] + hx * gy - hy * gx, tx = E[e + 3] + jx, ty = E[e + 4] + jy, tz = E[e + 5] + jz;
      const Px = px + ty * uz0 - tz * uy0, Py = py + tz * ux0 - tx * uz0, Pz = pz + tx * uy0 - ty * ux0; P[p] = Px; P[p + 1] = Py; P[p + 2] = Pz; Th[p] = tx; Th[p + 1] = ty; Th[p + 2] = tz;
      Pc[p] = Px + ty * qz - tz * qy; Pc[p + 1] = Py + tz * qx - tx * qz; Pc[p + 2] = Pz + tx * qy - ty * qx;
      hx = tx + jx / 2; hy = ty + jy / 2; hz = tz + jz / 2;
      E[e] = px + hy * fz - hz * fy; E[e + 1] = py + hz * fx - hx * fz; E[e + 2] = pz + hx * fy - hy * fx; E[e + 3] = tx + jx; E[e + 4] = ty + jy; E[e + 5] = tz + jz;
    }
  }
  st.RT.set(W);
}
