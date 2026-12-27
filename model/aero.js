// Blade element momentum theory with memory. One call per blade and time step, no iteration:
// the induced wind is a state that relaxes towards its momentum balance (Oye's dynamic inflow), and the separation
// point of each section is a state that lags the angle of attack (Oye's dynamic stall).
// Works for any rotor: the 15 MW machine and the wind tunnel rotors in validation/ run this same file.

const PI = Math.PI, D2R = PI / 180, R2D = 180 / PI;
const NA = 1441, A0 = -PI, DA = 2 * PI / (NA - 1); // polar tables on an even 0.25 degree grid

// polar: {alpha_deg[], cl[], cd[], cm[]} -> table [cl, cd, cm, f, clInv, clSep] on the even grid
export function polarTable(p, { stall = true } = {}) {
  const T = new Float64Array(NA * 6), a = p.alpha_deg, n = a.length; let j = 1;
  const cl = new Float64Array(NA);
  for (let i = 0; i < NA; i++) {
    const x = (A0 + i * DA) * R2D; while (j < n - 1 && a[j] < x) j++;
    const f = Math.min(1, Math.max(0, (x - a[j - 1]) / (a[j] - a[j - 1] || 1)));
    T[6 * i] = cl[i] = p.cl[j - 1] + f * (p.cl[j] - p.cl[j - 1]); T[6 * i + 1] = p.cd[j - 1] + f * (p.cd[j] - p.cd[j - 1]); T[6 * i + 2] = p.cm ? p.cm[j - 1] + f * (p.cm[j] - p.cm[j - 1]) : 0;
  }
  separation(T, cl, stall);
  return T;
}
function separation(T, cl, stall) {
  // attached line: steepest slope through zero lift near small angles
  const i0 = Math.round(-A0 / DA), deg = Math.round(D2R / DA); let slope = 0, az = 0, best = 0;
  for (let i = i0 - 8 * deg; i < i0 + 8 * deg; i++) if (cl[i] <= 0 && cl[i + 1] > 0) { az = A0 + (i + (0 - cl[i]) / (cl[i + 1] - cl[i])) * DA; best = i; }
  if (best) for (let i = best; i < best + 7 * deg; i++) { const x = A0 + i * DA - az; if (x > 1.5 * D2R) slope = Math.max(slope, cl[i] / x); }
  const thick = !best || slope < 2 || !stall;
  let lo = best, hi = best; const fAt = i => { const x = A0 + i * DA - az; if (Math.abs(x) < 1e-6) return 1; const r = Math.max(0, cl[i] / (slope * x)), f = 2 * Math.sqrt(r) - 1; return f <= 0 ? 0 : Math.min(1, f * f); };
  if (!thick) { while (hi < NA - 1 && fAt(hi) > 1e-4 && A0 + hi * DA < 60 * D2R) hi++; while (lo > 0 && fAt(lo) > 1e-4 && A0 + lo * DA > -60 * D2R) lo--; }
  for (let i = 0; i < NA; i++) {
    const o = 6 * i, x = A0 + i * DA - az;
    if (thick || i >= hi || i <= lo) { T[o + 3] = 0; T[o + 4] = thick ? cl[i] : slope * x; T[o + 5] = cl[i]; if (thick) { T[o + 3] = 1; } continue; }
    const f = fAt(i); T[o + 3] = f; T[o + 4] = slope * x; T[o + 5] = f > 0.999 ? slope * x / 2 : (cl[i] - slope * x * f) / (1 - f);
  }
}
export function mixTables(A, B, w) { const T = new Float64Array(NA * 6); for (let i = 0; i < T.length; i++) T[i] = A[i] * (1 - w) + B[i] * w; return T; }

// airfoils: [{rthick, alpha_deg, cl, cd, cm}] ; returns one table per station by relative thickness
export function tablesByThickness(airfoils, rthick, opt) {
  const S = [...airfoils].sort((a, b) => a.rthick - b.rthick), n = 361 * 4 + 1;
  const base = S.map(p => polarTable(p, opt));
  return Array.from(rthick, t => {
    let j = 1; while (j < S.length - 1 && S[j].rthick < t) j++;
    const w = Math.min(1, Math.max(0, (t - S[j - 1].rthick) / (S[j].rthick - S[j - 1].rthick)));
    // mix the measured coefficients, then find the separation point of the mixed curve
    const T = mixTables(base[j - 1], base[j], w), cl = new Float64Array(NA); for (let i = 0; i < NA; i++) cl[i] = T[6 * i]; separation(T, cl, true); return T;
  });
}

// A turning blade holds its lift longer than the same section in a still wind tunnel. Snel, Houwink and Bosschers (ECN-C--93-052):
// lift moves towards the attached line by 3 (c/r)^2. Whole up to 30 deg, faded out at 50 deg (the end of the fade as in Lindenburg, ECN-C--03-025 p. 63).
// Off in the 15 MW model; an option to show how much a stalled blade depends on it. cr: chord over radius per station.
export function rotatingTables(tables, cr) {
  return tables.map((T0, j) => { const T = Float64Array.from(T0), cl = new Float64Array(NA), k = Math.min(1, 3 * cr[j] * cr[j]);
    for (let i = 0; i < NA; i++) { const a = (A0 + i * DA) * R2D, w = a < 0 || a > 50 ? 0 : a < 30 ? 1 : (50 - a) / 20; cl[i] = T[6 * i] += w * k * Math.max(0, T[6 * i + 4] - T[6 * i]); } separation(T, cl, true); return T; });
}

// Local thrust coefficient -> axial induction. Momentum theory, then Buhl's empirical curve above a = 0.4 (NREL/TP-500-36834).
export function inductionFromCT(CT, F) {
  if (CT <= 0.96 * F) return CT < -0.8 * F ? -0.17 : 0.5 * (1 - Math.sqrt(1 - CT / F));
  return Math.min(0.95, (18 * F - 20 - 3 * Math.sqrt(Math.max(0, CT * (50 - 36 * F) + 12 * F * (3 * F - 4)))) / (36 * F - 50));
}

export function createRotorAero({ nBlades = 3, tables, chord, twist, acOffset, R, hubR, rho = 1.225, dynInflow = true, dynStall = true, skew = true, noLoss = false }) {
  const n = chord.length, B = nBlades, mk = () => Array.from({ length: B }, () => new Float64Array(n));
  const A = {
    n, B, R, hubR, rho, noLoss, dynInflow, dynStall, skew, chord, twist,
    a: mk(), at: mk(), alpha: mk(), fn: mk(), ft: mk(), F: Array.from({ length: B }, () => new Float64Array(3 * n)), M: Array.from({ length: B }, () => new Float64Array(3 * n)), vrel: mk(), cl: mk(), cd: mk(), tl: mk(),
    Wn: mk(), Wt: mk(), In: mk(), It: mk(), Qn: mk(), Qt: mk(), fs: mk(), gam: mk(), brake: mk(), Uref: 10, aRef: 0.3, wakePsi: 0, tanChi: 0, started: false,
  };
  for (const f of A.fs) f.fill(1);
  const ac = acOffset || new Float64Array(n);
  // b: blade; rm, R9, v: position, frame and velocity of each element in the root frame; wind: undisturbed wind at the elements, root frame;
  // d: shaft direction downwind (root frame); apex: vector from blade root to the rotor centre (root frame); pre: twist of the airfoils built in
  // spin: how fast each element twists about its own axis, rad/s, nose up positive. A twisting section feels the flow angle at three quarters of its chord, gets the lift of the air it stirs, and a moment
  // about the quarter chord that brakes it: -(pi/4) (chord x spin / speed) (Theodorsen, NACA report 496, slow oscillation). Scaled with the attached share of the flow (assumed; a stalled section test would settle it).
  A.blade = function (b, dt, rm, R9, v, wind, dx, dy, dz, apx, apy, apz, rTip, spin = null) {
    const a = A.a[b], at = A.at[b], al = A.alpha[b], fn = A.fn[b], ftt = A.ft[b], Fo = A.F[b], Mo = A.M[b], Vr = A.vrel[b], Wn = A.Wn[b], Wt = A.Wt[b], In = A.In[b], It = A.It[b], Qn = A.Qn[b], Qt = A.Qt[b], fs = A.fs[b], CL = A.cl[b], CD = A.cd[b], TL = A.tl[b], G = A.gam[b], BR = A.brake[b];
    const Uref = Math.max(2, A.Uref), tau1 = 1.1 / (1 - 1.3 * Math.min(0.5, A.aRef)) * R / Uref, RT = rTip;
    for (let i = 0; i < n; i++) {
      const i3 = 3 * i, o = 9 * i, px = rm[i3] - apx, py = rm[i3 + 1] - apy, pz = rm[i3 + 2] - apz, pd = px * dx + py * dy + pz * dz;
      let ex = px - pd * dx, ey = py - pd * dy, ez = pz - pd * dz; const r = Math.max(0.05 * R * 0.5, Math.sqrt(ex * ex + ey * ey + ez * ez)); ex /= r; ey /= r; ez /= r;
      const tx = dy * ez - dz * ey, ty = dz * ex - dx * ez, tz = dx * ey - dy * ex; // direction the blade moves in
      const wx = wind[i3], wy = wind[i3 + 1], wz = wind[i3 + 2], U = wx * dx + wy * dy + wz * dz;
      // skewed wake: more induction on the side the wake is blown to (Pitt and Peters, as in Glauert's correction)
      const rr = Math.min(1, r / RT); let wn = Wn[i]; if (A.skew && A.tanChi > 1e-4) wn *= 1 + 15 * PI / 32 * rr * A.tanChi * (A.sx * ex + A.sy * ey + A.sz * ez);
      const wt = Wt[i]; // negative: the air behind turns against the rotor, so the blade meets it faster
      const Vx = wx - v[i3] - wn * dx + wt * tx, Vy = wy - v[i3 + 1] - wn * dy + wt * ty, Vz = wz - v[i3 + 2] - wn * dz + wt * tz;
      // section axes, twisted against the untwisted blade frame
      const ct = Math.cos(twist[i]), st = Math.sin(twist[i]);
      const Xx = ct * R9[o] - st * R9[o + 1], Xy = ct * R9[o + 3] - st * R9[o + 4], Xz = ct * R9[o + 6] - st * R9[o + 7], Yx = st * R9[o] + ct * R9[o + 1], Yy = st * R9[o + 3] + ct * R9[o + 4], Yz = st * R9[o + 6] + ct * R9[o + 7], Zx = R9[o + 2], Zy = R9[o + 5], Zz = R9[o + 8];
      const vn = Vx * Xx + Vy * Xy + Vz * Xz, vc = Vx * Yx + Vy * Yy + Vz * Yz, V2 = vn * vn + vc * vc, V = Math.sqrt(V2) + 1e-6, c = chord[i], tw = spin ? spin[i] : 0, alpha = Math.atan2(vn + tw * (ac[i] + 0.5 * c), vc), hat = tw ? c * tw / Math.max(V, 5) * (A.dynStall ? fs[i] : 1) : 0;
      let q = (alpha - A0) / DA, k = q | 0; if (k >= NA - 1) k = NA - 2; q -= k; const T = tables[i], k6 = 6 * k, g = 1 - q;
      let cl = g * T[k6] + q * T[k6 + 6], cd = g * T[k6 + 1] + q * T[k6 + 7]; const cm = g * T[k6 + 2] + q * T[k6 + 8];
      if (A.dynStall) {
        const fst = g * T[k6 + 3] + q * T[k6 + 9], ci = g * T[k6 + 4] + q * T[k6 + 10], cf = g * T[k6 + 5] + q * T[k6 + 11], f0 = fst + (fs[i] - fst) * Math.exp(-dt * V / (4 * c)); fs[i] = f0;
        if (Math.abs(alpha) < 0.8) { const cs = cl; cl = f0 * ci + (1 - f0) * cf; if (f0 !== fst) cd += Math.max(-0.02, Math.min(0.1, (cl - cs) * (Math.sqrt(Math.max(fst, 0)) - Math.sqrt(f0)) * 0.25)); }
      }
      const qq = 0.5 * rho * V * c, L = qq * (cl + PI / 2 * hat), D = qq * cd; // per unit speed: multiply by the velocity components
      const FX = L * vc + D * vn, FY = -L * vn + D * vc; // along section normal (suction side) and chord
      const fx = FX * Xx + FY * Yx, fy = FX * Xy + FY * Yy, fz = FX * Xz + FY * Yz;
      Fo[i3] = fx; Fo[i3 + 1] = fy; Fo[i3 + 2] = fz;
      // moment about the pitch axis: section moment about the aerodynamic centre plus lift at its offset (towards the trailing edge)
      BR[i] = qq * V * c * PI / 4 * c / Math.max(V, 5) * (A.dynStall ? fs[i] : 1); // moment against twisting per rad/s, for the implicit step
      const m = qq * V * c * (cm - PI / 4 * hat) - ac[i] * FX; Mo[i3] = m * Zx; Mo[i3 + 1] = m * Zy; Mo[i3 + 2] = m * Zz;
      const cosk = Math.max(0.3, Math.abs(Zx * ex + Zy * ey + Zz * ez)), fd = (fx * dx + fy * dy + fz * dz) / cosk, ff = (fx * tx + fy * ty + fz * tz) / cosk;
      al[i] = alpha * R2D; fn[i] = fd * cosk; ftt[i] = ff * cosk; Vr[i] = V; CL[i] = cl; CD[i] = cd;
      // momentum balance of the annulus
      const vax = Math.abs(Vx * dx + Vy * dy + Vz * dz), sphi = Math.max(0.02, vax / (Math.sqrt(Vx * Vx + Vy * Vy + Vz * Vz) + 1e-6));
      const ftip = B / 2 * Math.max(0, RT - r) / (r * sphi), fhub = B / 2 * Math.max(0, r - hubR) / (hubR * sphi);
      const F = A.noLoss ? 1 : Math.max(0.02, (2 / PI) * Math.acos(Math.exp(-Math.min(30, ftip))) * (2 / PI) * Math.acos(Math.exp(-Math.min(30, fhub)))); TL[i] = F;
      const Ua = Math.abs(U) < 0.5 ? 0.5 : U, ring = 2 * PI * r;
      let CT = B * fd / (0.5 * rho * Ua * Math.abs(Ua) * ring); CT = Math.max(-1, Math.min(2.5, CT));
      const aq = inductionFromCT(CT, F), wnq = aq * Ua, wtq = -Math.max(-0.5 * Math.abs(r * 1), Math.min(6, B * ff / (2 * ring * rho * F * Math.max(0.3 * Math.abs(Ua), Math.abs(Ua) * (1 - a[i])))));
      if (A.dynInflow && dt < 5) {
        const t2 = (0.39 - 0.26 * rr * rr) * tau1, e1 = Math.exp(-dt / tau1), e2 = Math.exp(-dt / t2), kk = 0.6;
        if (!A.started) { Qn[i] = wnq; Qt[i] = wtq; }
        let H = wnq + kk * tau1 * (wnq - Qn[i]) / dt; In[i] = H + (In[i] - H) * e1; Wn[i] = In[i] + (Wn[i] - In[i]) * e2; Qn[i] = wnq;
        H = wtq + kk * tau1 * (wtq - Qt[i]) / dt; It[i] = H + (It[i] - H) * e1; Wt[i] = It[i] + (Wt[i] - It[i]) * e2; Qt[i] = wtq;
      } else { Wn[i] += 0.25 * (wnq - Wn[i]); Wt[i] += 0.25 * (wtq - Wt[i]); In[i] = Qn[i] = Wn[i]; It[i] = Qt[i] = Wt[i]; }
      a[i] = Math.max(-0.5, Math.min(0.95, Wn[i] / Ua)); at[i] = Wt[i]; G[i] = 0.5 * V * c * cl;
    }
  };
  // direction in which the wake is blown sideways, in root axes, and the tangent of half its skew
  A.setSkew = function (sx, sy, sz, tanHalfChi) { A.sx = sx; A.sy = sy; A.sz = sz; A.tanChi = tanHalfChi; };
  A.setSkew(0, 0, 0, 0);
  return A;
}

// Steady loads on a rigid rotor: the same blade() run until nothing moves, at one or more azimuths, each with its own wind
// (tilt in rad, power law shear about hubH). g: {rm, R9 (root frame), ds, hubR, cone, rTip}. Returns power, thrust, torque, flap moment.
export function steadyRotor(A, g, U, omega, pitch, iters = 120, { tilt = 0, shear = 0, hubH = 150, sectors = 1 } = {}) {
  const n = A.n, B = A.B, v = new Float64Array(3 * n), w = new Float64Array(3 * n), save = [A.dynInflow, A.dynStall]; A.dynInflow = false; A.dynStall = false;
  const cc = Math.cos(g.cone), sc = Math.sin(g.cone), cb = Math.cos(pitch), sb = Math.sin(pitch), dt = 1e3;
  // pitched root axes: d is the shaft, er radial, et the way the blade moves
  const rot = (x, y, z) => [cb * x - sb * y, sb * x + cb * y, z], [dx, dy, dz] = rot(cc, 0, -sc), [ex, ey, ez] = rot(sc, 0, cc), [tx, ty, tz] = rot(0, -1, 0), ct = Math.cos(tilt), st = Math.sin(tilt); let ST = 0, SQ = 0, SM = 0, left = 0;
  for (let k = 0; k < sectors; k++) {
    const psi = 2 * PI * k / sectors, cp = Math.cos(psi), sp = Math.sin(psi), wd = ct, wr = st * cp, wt = -st * sp;
    for (let i = 0; i < n; i++) {
      const x = g.rm[3 * i], y = g.rm[3 * i + 1], z = g.rm[3 * i + 2] + g.hubR, r = x * ex + y * ey + z * ez, Ul = shear ? U * Math.pow(Math.max(1, hubH + r * cp * ct) / hubH, shear) : U;
      w[3 * i] = Ul * (wd * dx + wr * ex + wt * tx); w[3 * i + 1] = Ul * (wd * dy + wr * ey + wt * ty); w[3 * i + 2] = Ul * (wd * dz + wr * ez + wt * tz);
      v[3 * i] = omega * (dy * z - dz * y); v[3 * i + 1] = omega * (dz * x - dx * z); v[3 * i + 2] = omega * (dx * y - dy * x);
    }
    let T = 0, Q = 0, Mf = 0, old = 0; A.a[0].fill(0.2); A.Wn[0].fill(0.2 * U); A.Wt[0].fill(0);
    for (let it = 0; it < iters; it++) {
      A.blade(0, dt, g.rm, g.R9, v, w, dx, dy, dz, 0, 0, -g.hubR, g.rTip); T = Q = Mf = 0; const F = A.F[0];
      for (let i = 0; i < n; i++) { const fx = F[3 * i] * g.ds[i], fy = F[3 * i + 1] * g.ds[i], fz = F[3 * i + 2] * g.ds[i], x = g.rm[3 * i], y = g.rm[3 * i + 1], z = g.rm[3 * i + 2] + g.hubR; T += fx * dx + fy * dy + fz * dz; Q += (y * fz - z * fy) * dx + (z * fx - x * fz) * dy + (x * fy - y * fx) * dz; Mf += g.rm[3 * i + 2] * (fx * cb + fy * sb) - fz * (x * cb + y * sb); }
      left = Math.abs(Q - old); if (it > 15 && left < 1e-7 * (Math.abs(Q) + 1)) break; old = Q;
    }
    ST += T / sectors; SQ += Q / sectors; SM += Mf / sectors;
  }
  [A.dynInflow, A.dynStall] = save;
  return { T: B * ST, Q: B * SQ, P: B * SQ * omega, Mflap: SM, residual: left / (Math.abs(SQ) + 1) };
}
