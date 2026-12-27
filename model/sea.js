// A sea from the JONSWAP spectrum as a sum of waves with fixed phases, and the load it puts on the pile (Morison, with depth).
import { rng } from './wind.js';
const G = 9.80665, RHO = 1025;
export function dispersion(w, h) { let k = w * w / G; for (let i = 0; i < 40; i++) { const t = Math.tanh(k * h), f = G * k * t - w * w, df = G * t + G * k * h * (1 - t * t); k -= f / df; } return k; }
export function jonswap(w, Hs, Tp) { const wp = 2 * Math.PI / Tp, r = Tp / Math.sqrt(Math.max(Hs, 0.01)), gam = r <= 3.6 ? 5 : r >= 5 ? 1 : Math.exp(5.75 - 1.15 * r), s = w <= wp ? 0.07 : 0.09, A = 1 - 0.287 * Math.log(gam); return A * 5 / 16 * Hs * Hs * wp ** 4 / w ** 5 * Math.exp(-1.25 * (wp / w) ** 4) * gam ** Math.exp(-0.5 * ((w - wp) / (s * wp)) ** 2); }
export function buildSea({ Hs = 1.4, Tp = 7.9, h = 30, dirDeg = 0, spread = 12, n = 40, seed = 1 }) {
  // no water, no sea; in shallow water the waves break: we allow a significant height of 0.55 times the depth (assumed, common rule of thumb; a wave buoy at the site would settle it)
  if (!(h > 0)) return { Hs: 0, Tp, h: 0, components: [], level: 1, eta: () => 0, push: new Float64Array(0), load: (T, t, vel, out) => { out.fill(0); } };
  Hs = Math.min(Hs, 0.55 * h);
  const rnd = rng(seed * 7 + 3), wp = 2 * Math.PI / Tp, sea = { Hs, Tp, h, components: [], level: 1 };
  for (let i = 0; i < n; i++) { // equal steps in log frequency, each wave at a random place inside its band
    const w0 = 0.55 * wp * (6.5) ** (i / n), w1 = 0.55 * wp * (6.5) ** ((i + 1) / n), w = w0 + (w1 - w0) * (0.15 + 0.7 * rnd()), a = Math.sqrt(2 * jonswap((w0 + w1) / 2, Hs, Tp) * (w1 - w0)), k = dispersion(w, h), th = (dirDeg + spread * (rnd() + rnd() + rnd() - 1.5) * 2 / 1.5 * (0.5 + 0.5 * w / wp / 2)) * Math.PI / 180;
    sea.components.push({ a, kx: k * Math.cos(th), ky: k * Math.sin(th), w, ph: 2 * Math.PI * rnd(), k }); }
  const e = sea.components.reduce((s, c) => s + c.a * c.a / 2, 0), f = e > 0 && Hs > 0 ? Hs / 4 / Math.sqrt(e) : 0; for (const c of sea.components) { c.a *= f; c.sh = 1 / Math.sinh(Math.min(300, c.k * h)); }
  sea.eta = (x, y, t) => { let s = 0; for (const c of sea.components) s += c.a * Math.cos(c.kx * x + c.ky * y - c.w * t + c.ph); return s * sea.level; };
  // generalised wave force on the pile shapes: out[k] fore-aft, out[nm + k] side
  sea.load = (T, t, vel, out, Cm = 2, Cd = 0.9) => {
    const nm = T.nModes; out.fill(0); let n = 0; sea.push ||= new Float64Array(2 * T.wet.length);
    for (const s of T.wet) { let ux = 0, uy = 0, ax = 0, ay = 0; const zz = s.z + h;
      for (const c of sea.components) { const g = c.a * c.w * sea.level * Math.cosh(Math.min(300, c.k * zz)) * c.sh, p = -c.w * t + c.ph, cs = Math.cos(p) * g, sn = Math.sin(p) * g * c.w, kx = c.kx / c.k, ky = c.ky / c.k; ux += cs * kx; uy += cs * ky; ax += sn * kx; ay += sn * ky; }
      const mi = Cm * RHO * Math.PI / 4 * s.D * s.D * s.L; let vx = 0, vy = 0; for (let k = 0; k < nm; k++) { const p = (T.phi[k][s.e] + T.phi[k][s.e + 1]) / 2; vx += p * vel[k]; vy += p * vel[nm + k]; }
      const rx = ux - vx, ry = uy - vy, dr = 0.5 * RHO * Cd * s.D * s.L * Math.sqrt(rx * rx + ry * ry), Fx = mi * ax + dr * rx, Fy = mi * ay + dr * ry;
      for (let k = 0; k < nm; k++) { const p = (T.phi[k][s.e] + T.phi[k][s.e + 1]) / 2; out[k] += p * Fx; out[nm + k] += p * Fy; } out[2 * nm] += Fx; out[2 * nm + 1] += Fx * zz; out[2 * nm + 2] += Fy; out[2 * nm + 3] += Fy * zz; sea.push[n++] = Fx; sea.push[n++] = Fy; }
  };
  return sea;
}
