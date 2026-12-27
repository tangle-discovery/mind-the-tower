// A small honest stand-in for model/sim.js with the same names. One bending mode per blade, quasi-steady lift at 0.8 R,
// a momentum-theory induction, a real drive limit on pitch. Good enough to draw with, not to quote from.
export function createSim(m, opt = {}) {
  const site = { V: 14, TI: .14, shear: .11, Hs: 3, Tp: 9, seed: 1, yawErrorDeg: 0, ...opt.site }, target = { ...site };
  const dt = opt.dt || .02, G = m.geometry, B = m.blade, n = B.span.length, L = G.blade_length_m, R = G.rotor_diameter_m / 2, d2r = Math.PI / 180;
  const ct = Math.cos(G.tilt_deg * d2r), st = Math.sin(G.tilt_deg * d2r), hub = [-G.overhang_m * ct, 0, G.hub_height_m];
  let seed = site.seed * 7919 + 13; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const modes = Array.from({ length: 28 }, () => { const l = 12 * Math.pow(26, rnd()), a = 2 * Math.PI * rnd(); return { kx: 2 * Math.PI / l, ky: 2 * Math.PI / l * .8 * Math.cos(a), kz: 2 * Math.PI / l * .8 * Math.sin(a), p: 6.28 * rnd(), pw: 6.28 * rnd(), a: Math.pow(l / 300, .36) } });
  const nm = Math.sqrt(2 / modes.reduce((s, q) => s + q.a * q.a, 0));
  const F = () => new Float32Array(n), fa = new Float32Array(24), ss = new Float32Array(24);
  const s = { t: 0, azimuth: 0, omega: m.rating.rated_omega_rad_s, rpm: 0, pitch: [0, 0, 0], pitchDemand: 0, handOnPitch: false, torqueGen: 0, power: 0, powerAero: 0, thrust: 0, torqueAero: 0, windHub: site.V, windRotor: site.V,
    blade: [0, 1, 2].map(() => ({ oop: F(), ip: F(), tw: F(), fn: F(), ft: F(), alpha: F(), a: F(), rootFlap: 0, rootEdge: 0 })), tower: { fa, ss, topFA: 0, topSS: 0, topPitch: 0 },
    clearance: { now: 30, lastPass: 30, minEver: 30, passes: [] }, loads: {}, wear: {}, mode: 'run', broken: null };
  const q = [0, 0, 0], qd = [0, 0, 0]; let adv = 0, hand = null, integ = 0, gust = null, rem = 0, a0 = .3, vf = site.V, tq = 0, tqd = 0, Vt = site.V;
  const shape = B.span.map(x => x * x * (1.75 - .75 * x)), rootAz = [0, 1, 2].map(b => b * 2 * Math.PI / 3);
  const gustAt = x => { if (!gust) return 0; const T = gust.duration, tt = s.t - gust.t0 - (x + 0) / site.V; if (tt < 0 || tt > T) return 0; return -.37 * gust.amplitude * Math.sin(3 * Math.PI * tt / T) * (1 - Math.cos(2 * Math.PI * tt / T)); };
  const inflow = (x, y, z, o) => {
    const zz = Math.max(z, 2), sh = Math.pow(zz / G.hub_height_m, site.shear), xi = x - adv, sg = site.TI * (.75 * site.V + 5.6) * .8; let u = 0, w = 0;
    for (const k of modes) { const f = k.kx * xi + k.ky * y + k.kz * z + k.p; u += k.a * Math.sin(f); w += k.a * Math.sin(f + k.pw); }
    o[0] = site.V * sh + u * nm * sg + gustAt(x); o[1] = w * nm * sg * .5; o[2] = w * nm * sg * .5; return o;
  };
  const vort = [], tmp = [0, 0, 0];
  const wind = (x, y, z, o) => {
    inflow(x, y, z, o); const dx = x - hub[0], ry = y, rz = z - hub[2] - dx * -.0, r = Math.hypot(ry, rz), D = 2 * R;
    const ind = dx < 0 ? a0 * (1 + dx / Math.hypot(dx, R)) : a0 * (1 + dx / Math.hypot(dx, R)) * (1 / (1 + Math.pow(Math.max(dx, 0) / (9 * D), 2)));
    const edge = R * (dx < 0 ? 1 : 1 + .12 * Math.min(1, dx / D)), mask = 1 / (1 + Math.exp((r - edge) / (dx < 0 ? 26 + .1 * -dx : 3.5 + .06 * dx)));
    o[0] -= site.V * ind * mask * (r < 8 && dx > 0 ? .3 : 1);
    const ex = site.V * a0 * .32 * Math.exp(-Math.pow(dx / (R * .9), 2)) * Math.min(1, r / R) * Math.exp(-Math.max(0, r - R) / 60); if (r > 1) { o[1] += ry / r * ex; o[2] += rz / r * ex; }
    for (const v of vort) { const ax = x - v.x, az = z - v.z, d2 = ax * ax + az * az; if (d2 < 1600 && Math.abs(y - v.y) < 40) { const g = v.g / (2 * Math.PI) / (d2 + 6) * (1 - d2 / 1600); o[0] += az * g * v.s; o[2] -= ax * g * v.s; } }
    if (z < 145) { const rt = 4.2, ax = x + 0, r2 = ax * ax + y * y + 1; o[0] -= site.V * rt * rt * (ax * ax - y * y) / (r2 * r2 + 80); o[1] -= site.V * rt * rt * 2 * ax * y / (r2 * r2 + 80); }
    if (z < 3) o[2] = Math.max(o[2], 0); return o;
  };
  const v = [0, 0, 0]; let lastAz = 0;
  function step() {
    s.t += dt; const rate = 1 - Math.exp(-dt / 2.5); for (const k of ['V', 'TI', 'shear', 'Hs', 'Tp']) site[k] += (target[k] - site[k]) * rate; adv += site.V * dt;
    inflow(hub[0], 0, hub[2], v); s.windHub = v[0]; vf += (v[0] - vf) * dt / 1.5;
    let T = 0, Q = 0; const th = s.pitch[0], om = s.omega;
    for (let b = 0; b < 3; b++) {
      const psi = s.azimuth + rootAz[b], r = .78 * R, y = -r * Math.sin(psi), z = hub[2] + r * Math.cos(psi); inflow(hub[0], y, z, v);
      const dam = z < 145 ? 1 - .1 * Math.exp(-(y * y) / 60) : 1, un = v[0] * dam * (1 - a0) - qd[b] * .62, ut = om * r, phi = Math.atan2(un, ut), al = phi / d2r - s.pitch[b] + .3 + 3.4;
      let cl = .108 * al; if (cl > 1.55) cl = 1.55 - .04 * Math.min(15, al - 14.3); if (cl < -1) cl = -1; const W2 = un * un + ut * ut, f = .5 * 1.225 * W2 * 2.9 * cl;
      const qs = f * 1.27e-3 * (1), w0 = 2 * Math.PI * .56; qd[b] += (w0 * w0 * (qs - q[b]) - 2 * .03 * w0 * qd[b]) * dt; q[b] += qd[b] * dt;
      const Bb = s.blade[b]; for (let i = 0; i < n; i++) { Bb.oop[i] = q[b] * shape[i]; Bb.ip[i] = -.12 * q[b] * shape[i] + .9 * Math.sin(psi) * shape[i]; Bb.tw[i] = -.12 * q[b] * B.span[i]; Bb.fn[i] = f * B.span[i] * 1.25; Bb.a[i] = a0; Bb.alpha[i] = al - 3.4; }
      Bb.rootFlap = f * L * L * .36; T += f * L * .62; Q += (f * Math.sin(phi) - .5 * 1.225 * W2 * 2.9 * .009) * L * .62 * r * .72;
    }
    const cta = Math.min(.95, Math.max(0, T / (.5 * 1.225 * Math.PI * R * R * vf * vf))); a0 += (.5 * (1 - Math.sqrt(1 - cta)) - a0) * dt / 3;
    s.thrust = T; s.torqueAero = Q; const rated = m.rating.rated_torque_Nm, wr = m.rating.rated_omega_rad_s;
    s.torqueGen = s.mode === 'run' ? Math.min(rated, rated * Math.pow(om / wr, 2)) : 0; s.omega = Math.max(0, om + (Q - s.torqueGen) / 3.2e8 * dt); s.power = s.torqueGen * om * .9576; s.powerAero = Q * om; s.rpm = s.omega * 30 / Math.PI;
    const e = s.omega - wr; let rt; s.handOnPitch = !!hand;
    if (hand) { rt = hand.pitchRate; integ = Math.max(0, s.pitch[0] - 70 * e); s.pitchDemand = s.pitch[0]; }
    else if (s.mode !== 'run') { s.pitchDemand = 89; rt = 2; } else { const gs = 1 / (1 + s.pitch[0] / 12); integ = Math.min(40, Math.max(0, integ + e * 22 * gs * dt)); s.pitchDemand = Math.max(0, integ + 95 * e * gs); rt = (s.pitchDemand - s.pitch[0]) / .3; }
    rt = Math.max(-2, Math.min(2, rt)); for (let b = 0; b < 3; b++) s.pitch[b] = Math.min(90, Math.max(-4, s.pitch[b] + rt * dt));
    const w = 2 * Math.PI * .17; tqd += (w * w * (T * 2.9e-7 - tq) - 2 * .06 * w * tqd) * dt; tq += tqd * dt; for (let i = 0; i < 24; i++) { const x = i / 23; fa[i] = tq * x * x * (1.5 - .5 * x); } s.tower.topFA = tq; s.tower.topPitch = tq / 95;
    s.azimuth += s.omega * dt;
    for (let b = 0; b < 3; b++) { // passes
      const a = (s.azimuth + rootAz[b]) % (2 * Math.PI), p = (a - s.omega * dt + 2 * Math.PI) % (2 * Math.PI), tipOop = q[b], x = hub[0] + tq - st * R + (tipOop - 4) * ct - R * Math.sin(G.cone_deg * d2r) * ct, z = hub[2] - ct * R, gap = -x - 5 + .1 * tq;
      if (Math.cos(a) < -.93) s.clearance.now = gap;
      if (p < Math.PI && a >= Math.PI) { s.clearance.lastPass = gap; s.clearance.minEver = Math.min(s.clearance.minEver, gap); s.clearance.passes.push({ t: s.t, blade: b, gap, z }); if (s.clearance.passes.length > 64) s.clearance.passes.shift();
        if (gap <= 0 && !s.broken) { s.broken = { what: 'blade', why: 'tip touched the tower', blade: b, span: .72, t: s.t }; s.mode = 'broken'; } }
    }
    // the slice of the tip vortices through the plane y = 0: one shed each time a blade passes top or bottom
    const seg = Math.floor(s.azimuth / (Math.PI / 3)); if (seg !== lastAz) { lastAz = seg; const up = seg % 2 === 0; vort.push({ x: hub[0], y: 0, z: hub[2] + (up ? 1 : -1) * ct * R * .985, g: 420 * Math.max(.05, a0 / .3), s: up ? 1 : -1, t: s.t }); if (vort.length > 26) vort.shift(); }
    for (const k of vort) { inflow(k.x, k.y, k.z, tmp); k.x += (tmp[0] * (1 - a0)) * dt; k.z += (tmp[2] * .5 + (k.s > 0 ? 1 : -1) * 1.1 * Math.exp(-(k.x + 12) / 120)) * dt; k.g *= 1 - dt / 22; }
  }
  const comps = []; { const N = 28; for (let i = 0; i < N; i++) { const f = .055 * Math.pow(6, i / (N - 1)), w = 2 * Math.PI * f, k = w * w / 9.81, fp = 1 / site.Tp, S = Math.pow(f, -5) * Math.exp(-1.25 * Math.pow(f / fp, -4)) * Math.pow(3.3, Math.exp(-Math.pow(f / fp - 1, 2) / (2 * .0064 + .0036))), df = f * Math.log(6) / (N - 1), th = (rnd() - .5) * 1.5 * (.5 + i / N); comps.push({ a: Math.sqrt(2 * S * df), kx: k * Math.cos(th), ky: k * Math.sin(th), w, ph: 6.28 * rnd() }); } const h = 4 * Math.sqrt(comps.reduce((q, c) => q + c.a * c.a / 2, 0)); for (const c of comps) c.a *= site.Hs / h; }
  return { s, site, sea: { components: comps, eta: (x, y, t) => comps.reduce((q, c) => q + c.a * Math.cos(c.kx * x + c.ky * y - c.w * t + c.ph), 0) }, wind,
    advance(d) { rem += d; let k = 0; while (rem >= dt && k++ < 400) { step(); rem -= dt; } }, set(o) { Object.assign(target, o); }, gust(o = {}) { gust = { type: 'EOG', amplitude: 10, duration: 10.5, ...o, t0: s.t - 0 }; }, hand(h) { hand = h; }, feather() { s.mode = 'feather'; }, start() { s.mode = 'run'; s.broken = null; }, gridLoss() { s.mode = 'feather'; } };
}
