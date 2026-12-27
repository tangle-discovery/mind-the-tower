// Turbulence with Mann's sheared spectral tensor (J. Mann, Probabilistic Engineering Mechanics 13, 1998; the model in IEC 61400-1 Annex C),
// made by one fast Fourier transform per component, periodic, carried past at the mean wind (Taylor). Gusts ride on the same wind from upwind.
export function rng(seed) { let s = (seed * 2654435761) >>> 0 || 1; return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

// Radix-4 (with one radix-2 pass when needed) inverse transform of one line held in tr, ti. No scaling.
function fftPlan(n) { const c = new Float64Array(n), s = new Float64Array(n), rev = new Uint32Array(n), b = Math.log2(n); if (b % 1) throw new Error('Turbulence box sides must be powers of two'); for (let i = 0; i < n; i++) { c[i] = Math.cos(2 * Math.PI * i / n); s[i] = Math.sin(2 * Math.PI * i / n); let r = 0; for (let k = 0; k < b; k++) if (i >> k & 1) r |= 1 << (b - 1 - k); rev[i] = r; } return { n, c, s, rev, tr: new Float64Array(n), ti: new Float64Array(n) }; }
function fftRun(P) {
  const { n, c, s, tr, ti } = P; let len = 1;
  if (Math.log2(n) % 2) { for (let i = 0; i < n; i += 2) { const a = tr[i], b = ti[i], x = tr[i + 1], y = ti[i + 1]; tr[i] = a + x; ti[i] = b + y; tr[i + 1] = a - x; ti[i + 1] = b - y; } len = 2; }
  for (; len < n; len <<= 2) { const st = n / (4 * len); for (let k = 0; k < len; k++) { const w1 = k * st, w2 = 2 * w1, w3 = 3 * w1, c1 = c[w1], s1 = s[w1], c2 = c[w2], s2 = s[w2], c3 = c[w3], s3 = s[w3];
    for (let i = k; i < n; i += 4 * len) { // bit reversed order: second quarter carries twice the angle
      const i1 = i + len, i2 = i1 + len, i3 = i2 + len, ar = tr[i], ai = ti[i], br = tr[i1] * c2 - ti[i1] * s2, bi = tr[i1] * s2 + ti[i1] * c2, dr = tr[i2] * c1 - ti[i2] * s1, di = tr[i2] * s1 + ti[i2] * c1, er = tr[i3] * c3 - ti[i3] * s3, ei = tr[i3] * s3 + ti[i3] * c3;
      const pr = ar + br, pi = ai + bi, qr = ar - br, qi = ai - bi, ur = dr + er, ui = di + ei, vr = dr - er, vi = di - ei; tr[i] = pr + ur; ti[i] = pi + ui; tr[i2] = pr - ur; ti[i2] = pi - ui; tr[i1] = qr - vi; ti[i1] = qi + vr; tr[i3] = qr + vi; ti[i3] = qi - vr; } } }
}

// Eddy lifetime: beta(k) = Gamma (kL)^(-2/3) / sqrt(2F1(1/3, 17/6; 4/3; -(kL)^-2)), with Euler's integral for 2F1, tabulated in log(kL)
let BT = null; function betaTable() { if (BT) return BT; BT = new Float64Array(400); for (let i = 0; i < 400; i++) { const x = Math.exp(-7 + i * 0.03), z = 1 / (x * x); let s = 0; const N = 400; for (let k = 0; k < N; k++) { const u = (k + 0.5) / N, uu = u * u; /* cluster at 0 */ s += 2 * u * Math.pow(1 + z * uu * uu * uu, -17 / 6); } BT[i] = Math.pow(x, -2 / 3) / Math.sqrt(s / N); } return BT; }

// The whole box at once
export function mannBox(o) { const g = mannBoxParts(o); let r = g.next(); while (!r.done) r = g.next(); return r.value; }
// The same box in some 1500 small pieces (well under a millisecond each once warm), so a page can build it between two pictures
export function* mannBoxParts({ nx = 512, ny = 32, nz = 32, dx = 8, dy = 10, dz = 10, L = 33.6, gamma = 3.9, seed = 1 } = {}) {
  const N = nx * ny * nz, nh = nx / 2, M = ny * nz, H = nh * M, data = new Float32Array(3 * N), T = betaTable(), rnd = rng(seed), gt = new Float32Array(65536);
  for (let i = 0; i < 65536; i += 2) { const r = Math.sqrt(-2 * Math.log(1 - rnd())), p = 2 * Math.PI * rnd(); gt[i] = r * Math.cos(p); gt[i + 1] = r * Math.sin(p); }
  yield; let h = (seed * 40503 + 12345) >>> 0; const g = () => { h ^= h << 13; h ^= h >>> 17; h ^= h << 5; return gt[h >>> 16]; };
  // the field is real, so only the half with k1 > 0 is filled: re, im hold [component][k1][k2][k3]
  const re = [0, 1, 2].map(() => new Float64Array(H)), im = [0, 1, 2].map(() => new Float64Array(H)), d1 = 2 * Math.PI / (nx * dx), d2 = 2 * Math.PI / (ny * dy), d3 = 2 * Math.PI / (nz * dz), dk = Math.sqrt(d1 * d2 * d3), L53 = Math.pow(L, 5 / 3) / (4 * Math.PI);
  const fill = i => { const k1 = i * d1;
    for (let j = 0; j < ny; j++) { const k2 = (j < ny / 2 ? j : j - ny) * d2; if (j === ny / 2) continue; const kh2 = k1 * k1 + k2 * k2, kh = Math.sqrt(kh2);
      for (let l = 0; l < nz; l++) { const k3 = (l < nz / 2 ? l : l - nz) * d3; if (l === nz / 2) continue;
        const k = kh2 + k3 * k3; let q = (0.5 * Math.log(k * L * L) + 7) / 0.03; q = q < 0 ? 0 : q > 398 ? 398 : q; const qi = q | 0, beta = gamma * (T[qi] + (q - qi) * (T[qi + 1] - T[qi]));
        const k30 = k3 + beta * k1, k0 = kh2 + k30 * k30, x = L * L * k0, x1 = 1 + x, c6 = Math.cbrt(Math.sqrt(x1)), amp = Math.sqrt(L53 * c6 / (x1 * x1 * x1)) * L * L * dk; // sqrt(E(k0) / 4 pi) / k0^2, E ~ (kL)^4 / (1 + (kL)^2)^(17/6)
        const C1 = beta * k1 * k1 * (k0 - 2 * k30 * k30 + beta * k1 * k30) / (k * kh2), C2 = k2 * k0 / (kh2 * kh) * Math.atan2(beta * k1 * kh, k0 - k30 * k1 * beta), z1 = C1 - k2 / k1 * C2, z2 = k2 / k1 * C1 + C2, r = k0 / k;
        const a1 = g(), a2 = g(), a3 = g(), b1 = g(), b2 = g(), b3 = g(), o = (i * ny + j) * nz + l, w = k2 * a1 - k1 * a2, wi = k2 * b1 - k1 * b2;
        re[0][o] = amp * (k30 * a2 - k2 * a3 + z1 * w); im[0][o] = amp * (k30 * b2 - k2 * b3 + z1 * wi); re[1][o] = amp * (-k30 * a1 + k1 * a3 + z2 * w); im[1][o] = amp * (-k30 * b1 + k1 * b3 + z2 * wi); re[2][o] = amp * r * w; im[2][o] = amp * r * wi;
      } } };
  yield; for (let i = 1; i < nh; i++) { fill(i); yield; }
  const px = fftPlan(nx), py = fftPlan(ny), pz = fftPlan(nz);
  const crossPlane = (R, I, i) => { let e = i * M;
    for (let j = 0; j < ny; j++, e += nz) { for (let l = 0; l < nz; l++) { const t = e + pz.rev[l]; pz.tr[l] = R[t]; pz.ti[l] = I[t]; } fftRun(pz); for (let l = 0; l < nz; l++) { R[e + l] = pz.tr[l]; I[e + l] = pz.ti[l]; } }
    for (let l = 0; l < nz; l++) { const e = i * M + l; for (let j = 0; j < ny; j++) { const t = e + py.rev[j] * nz; py.tr[j] = R[t]; py.ti[j] = I[t]; } fftRun(py); for (let j = 0, t = e; j < ny; j++, t += nz) { R[t] = py.tr[j]; I[t] = py.ti[j]; } } };
  for (let c = 0; c < 3; c++) for (let i = 1; i < nh; i++) { crossPlane(re[c], im[c], i); if (i % 2) yield; }
  // along x two real fields travel in one complex line: u with v, then w alone
  const { tr, ti, rev } = px, bin = new Float64Array(2 * nx);
  const alongLine = (c, m) => {
    const R = re[c], I = im[c], R2 = c ? null : re[1], I2 = c ? null : im[1]; bin[0] = bin[1] = bin[nx] = bin[nx + 1] = 0;
    for (let i = 1, t = M + m; i < nh; i++, t += M) { const a = R[t], b = I[t], e = c ? 0 : R2[t], f = c ? 0 : I2[t], y = 2 * (nx - i); bin[2 * i] = a - f; bin[2 * i + 1] = b + e; bin[y] = a + f; bin[y + 1] = e - b; }
    for (let i = 0; i < nx; i++) { const t = 2 * rev[i]; tr[i] = bin[t]; ti[i] = bin[t + 1]; } fftRun(px);
    for (let i = 0, t = 3 * m; i < nx; i++, t += 3 * M) { data[t + c] = tr[i]; if (!c) data[t + 1] = ti[i]; } };
  for (let c = 0; c < 3; c += 2) for (let m = 0; m < M; m++) { alongLine(c, m); if (m % 4 === 3) yield; }
  // unit standard deviation of the along-wind component over the box; v and w keep the ratio the tensor gives them
  let s2 = 0; for (let o = 0; o < 3 * N; o += 3) s2 += data[o] * data[o]; const raw = Math.sqrt(s2 / N), f = 1 / raw; for (let o = 0; o < 3 * N; o++) data[o] *= f;
  return { nx, ny, nz, dx, dy, dz, data, offsetX: 0, sigmaRaw: raw, L, gamma, seed };
}
// Samples the box: x is distance along the wind; adds sigma * (u, v, w) to out at o
export function sampleBox(b, x, y, z, sig, out, o) {
  const { nx, ny, nz, data } = b; let fx = (x - b.offsetX) / b.dx, fy = y / b.dy + ny / 2, fz = z / b.dz; fx -= Math.floor(fx / nx) * nx; fy -= Math.floor(fy / ny) * ny; fz -= Math.floor(fz / nz) * nz;
  let i = fx | 0, j = fy | 0, k = fz | 0; fx -= i; fy -= j; fz -= k; if (i >= nx) i = 0; if (j >= ny) j = 0; if (k >= nz) k = 0; const i1 = i + 1 === nx ? 0 : i + 1, j1 = j + 1 === ny ? 0 : j + 1, k1 = k + 1 === nz ? 0 : k + 1;
  const A = 3 * ((i * ny + j) * nz + k), B = 3 * ((i * ny + j) * nz + k1), C = 3 * ((i * ny + j1) * nz + k), D = 3 * ((i * ny + j1) * nz + k1), E = 3 * ((i1 * ny + j) * nz + k), F = 3 * ((i1 * ny + j) * nz + k1), G = 3 * ((i1 * ny + j1) * nz + k), H = 3 * ((i1 * ny + j1) * nz + k1);
  const gx = 1 - fx, gy = 1 - fy, gz = 1 - fz, wA = gx * gy * gz * sig, wB = gx * gy * fz * sig, wC = gx * fy * gz * sig, wD = gx * fy * fz * sig, wE = fx * gy * gz * sig, wF = fx * gy * fz * sig, wG = fx * fy * gz * sig, wH = fx * fy * fz * sig;
  for (let c = 0; c < 3; c++) out[o + c] += wA * data[A + c] + wB * data[B + c] + wC * data[C + c] + wD * data[D + c] + wE * data[E + c] + wF * data[F + c] + wG * data[G + c] + wH * data[H + c];
}

// Discrete gusts: shape against time since the front passed. IEC 61400-1 extreme operating gust, a rise that stays, and a plain bump.
export function gustShape(type, a, T, t) {
  if (type === 'EOG') return t <= 0 || t >= T ? 0 : -0.37 * a * Math.sin(3 * Math.PI * t / T) * (1 - Math.cos(2 * Math.PI * t / T));
  if (type === 'ECG' || type === 'rise') return t <= 0 ? 0 : t >= T ? a : 0.5 * a * (1 - Math.cos(Math.PI * t / T));
  return t <= 0 || t >= T ? 0 : 0.5 * a * (1 - Math.cos(2 * Math.PI * t / T));
}
