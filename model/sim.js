// The running machine. Contract: model/API.md. One call of step() moves everything by dt:
// wind -> loads on three bent blades -> one coupled set of accelerations (blade shapes, spin, tower) -> controller, drives, wear, breaks.
import { buildBeam, makeState, kinematics } from './blade.js';
import { createRotorAero, tablesByThickness, rotatingTables, steadyRotor } from './aero.js';
import { buildTower } from './tower.js';
import { mannBox, mannBoxParts, sampleBox, gustShape } from './wind.js';
import { buildSea } from './sea.js';
import { createController } from './control.js';
import { interp, withMasses, withSupport } from './machine.js';
import { aeroStamp, machineStamp } from './stamps.js'; export { aeroStamp, machineStamp };
const G = 9.80665, PI = Math.PI, D2R = PI / 180, R2D = 180 / PI, TAU = 2 * PI;

// Torque coefficient of the rigid rotor over tip speed ratio and pitch, from this model's own aerodynamics; the controller's wind estimator reads it
export function torqueTable(d, beam, aero, geom) {
  const lams = [], pits = []; for (let l = 1.5; l <= 15.01; l += 0.75) lams.push(l); for (const p of [-2, 0, 2, 4, 7, 10, 14, 18, 22, 26, 32, 40, 60, 90]) pits.push(p);
  const v = new Float64Array(lams.length * pits.length), R = geom.R, A = PI * R * R;
  lams.forEach((l, i) => pits.forEach((p, j) => { const U = 10, w = l * U / R, s = steadyRotor(aero, geom, U, w, p * D2R, 60); v[i * pits.length + j] = s.Q / (0.5 * aero.rho * A * R * U * U); }));
  return tableFrom(lams, pits, v, d);
}
function tableFrom(lams, pits, v, d) {
  const np = pits.length, nl = lams.length, l0 = lams[0], dl = lams[1] - lams[0];
  const at = (l, p) => { let x = (l - l0) / dl; if (x < 0) x = 0; if (x > nl - 1.001) x = nl - 1.001; const i = x | 0, f = x - i; let j = 1; while (j < np - 1 && pits[j] < p) j++; const g = Math.max(0, Math.min(1, (p - pits[j - 1]) / (pits[j] - pits[j - 1]))), a = i * np + j; return (1 - f) * ((1 - g) * v[a - 1] + g * v[a]) + f * ((1 - g) * v[a - 1 + np] + g * v[a + np]); };
  const lam = d.control.tsr; return { at, lams, pits, v, cpOpt: at(lam, 0) * lam };
}

export function createSim(d, opts = {}) {
  if (opts.support && opts.support !== 'published') d = withSupport(d, opts.support); else if (opts.masses) d = withMasses(d, opts.masses); // our own towers carry our own tower top
  const g = d.geometry, rt = d.rating, ms = d.masses, dt = Math.min(opts.dt || 0.02, 0.02 * Math.min(1, d.scale) * Math.min(1, 95 / d.dial.tip_speed_m_s)), nEl = opts.elements || 24, nM = opts.modes || 10, nT = 2, nS = 1 + 2 * nT;
  if (g.hub_height_m - d.dial.rotor_diameter_m / 2 < 10) throw new Error(`The blade tip would pass ${(g.hub_height_m - d.dial.rotor_diameter_m / 2).toFixed(1)} m above the water: raise hub_height_m or shrink the rotor`);
  const site = { V: 10, TI: d.site.turbulence_Iref, shear: d.site.shear_exponent, Hs: d.site.Hs_at_mean_m, Tp: d.site.Tp_at_mean_s, seed: 1, yawErrorDeg: 0, waveDirDeg: 0, ...(opts.site || {}) };
  const beam = buildBeam(d.blade, g.blade_length_m, { n: nEl, nModes: nM, pre: d.precomputed && d.precomputed.shapes }), nE = beam.n, N = beam.nModes, pre = d.precomputed && d.precomputed.stamp === machineStamp(d) ? d.precomputed : {}, tw = buildTower(d, { nModes: nT, foundation: opts.foundation || d.tower.soil || 'clamped', pre: opts.trim === false ? null : pre.tower });
  const nJ = d.masses.nacelle_iner_kgm2 || [0, 0]; // the reference deck gives the nacelle no inertia about its own centre for tilting
  const bw = d.bearings, bn = opts.bearings || (bw && bw.use); if (!bw || !bw[bn] || !bw[bn].hung) throw new Error(`main bearing rows "${bn}" are not in the derived machine; there are ${bw ? Object.keys(bw).filter(k => bw[k].hung).join(', ') : 'none, run node model/derive.mjs'}`);
  const brg = { ...bw[bn], kg: bw[bn].hung.reduce((t, h) => t + h.kg, 0) };
  const cone = g.cone_deg * D2R, tilt = g.tilt_deg * D2R, cc = Math.cos(cone), sc = Math.sin(cone), Rh = g.hub_radius_m, Rtip = (Rh + g.blade_length_m) * cc;
  const tables0 = tablesByThickness(d.airfoils, beam.rthick), tables = opts.aero && opts.aero.rotation === 'snel' ? rotatingTables(tables0, Array.from(beam.chord, (c, i) => c / ((Rh + beam.sMid[i]) * cc))) : tables0, acOff = Float64Array.from(beam.etaMid, (e, i) => beam.chord[i] * (0.25 + acShift(beam.rthick[i])) - interp(e, d.blade.span, d.blade.pitch_axis_offset_m));
  function acShift(t) { return t > 0.9 ? 0.25 : 0; }
  const rho = d.site.air_density_kg_m3, aero = createRotorAero({ nBlades: 3, tables, chord: beam.chord, twist: beam.twist, acOffset: acOff, R: Rtip, hubR: Rh * cc, rho, ...(opts.aero || {}) });
  const st = [0, 1, 2].map(() => makeState(beam)), z3 = new Float64Array(3), zN = new Float64Array(N); kinematics(beam, st[0], zN, zN, z3, z3, z3, z3);
  const rigid = { rm: Float64Array.from(st[0].rm), R9: Float64Array.from(st[0].R), ds: beam.ds, hubR: Rh, cone, rTip: (Rh + st[0].r[3 * nE + 2]) * cc + st[0].r[3 * nE] * sc, R: Rtip };
  const cqp = d.precomputed && d.precomputed.cq, cq = cqp && cqp.stamp === aeroStamp(d) ? tableFrom(cqp.lams, cqp.pits, cqp.v, d) : torqueTable(d, beam, createRotorAero({ nBlades: 3, tables, chord: beam.chord, twist: beam.twist, R: Rtip, hubR: Rh * cc, rho }), rigid);
  cq.k = cq.cpOpt * 0.5 * rho * PI * Rtip ** 5 / d.control.tsr ** 3;
  // rotor inertia of the unbent machine, used by the controller only
  let Jr = ms.hub_iner_kgm2 + ms.gen_iner_kgm2; for (let i = 0; i < nE; i++) Jr += 3 * beam.m[i] * ((Rh + beam.sMid[i]) * cc) ** 2;
  const ctl = createController(d, cq, Jr, Rtip);
  let boxGain = 1; const boxOpts = { seed: site.seed, L: 33.6, dy: Math.max(10 * d.scale, 5), dz: Math.max(10 * d.scale, 5), ...(opts.box || {}) }, makeBox = () => mannBox(boxOpts); let boxParts = null; let box = opts.turbulence === false || opts.turbulence === 'later' ? null : makeBox(), sea = buildSea({ Hs: site.Hs, Tp: site.Tp, h: g.water_depth_m, dirDeg: site.waveDirDeg, seed: site.seed });
  const tgt = { ...site }, W = { V: site.V, TI: site.TI, shear: site.shear, yaw: site.yawErrorDeg }, gusts = [];

  // --- state ---
  const q = [0, 1, 2].map(() => new Float64Array(N)), qd = q.map(() => new Float64Array(N)), qa = q.map(() => new Float64Array(N)), qp = q.map(() => new Float64Array(N)), qv = q.map(() => new Float64Array(N));
  const x = new Float64Array(nS), xd = new Float64Array(nS), xa = new Float64Array(nS), xp = new Float64Array(nS), xv = new Float64Array(nS);
  const pit = new Float64Array(3), pitV = new Float64Array(3), pitA = new Float64Array(3), dmg = [null, null, null]; // broken stub per blade: element index of the break
  const mEl = [0, 1, 2].map(() => Float64Array.from(beam.m)), alive = [0, 1, 2].map(() => new Uint8Array(nE).fill(1));
  const f32 = n => new Float32Array(n), span = d.blade.span, nSp = span.length;
  const s = {
    t: 0, azimuth: 0, omega: 0, rpm: 0, pitch: [0, 0, 0], pitchDemand: 0, pitchRate: [0, 0, 0], handOnPitch: false, torqueGen: 0, power: 0, powerAero: 0, thrust: 0, torqueAero: 0, windHub: 0, windRotor: 0,
    blade: [0, 1, 2].map(() => ({ oop: f32(nSp), ip: f32(nSp), tw: f32(nSp), fn: f32(nSp), ft: f32(nSp), alpha: f32(nSp), a: f32(nSp), rootFlap: 0, rootEdge: 0, rootTorsion: 0, rootAxial: 0, utilisation: 0, worstSpan: 0, tipOOP: 0, tipIP: 0, tipTwist: 0, brokenAt: 1, tip: { x: 0, y: 0, z: 0, wx: 0, wy: 0, wz: 0, gap: 1e3, endX: 0, endY: 0, endZ: 0 } })),
    tower: { fa: f32(24), ss: f32(24), topFA: 0, topSS: 0, topPitch: 0, topRoll: 0, accFA: 0, accSS: 0, damperFA: 0, damperSS: 0, damperHits: 0, utilisation: 0, worstZ: 0, yielded: null }, clearance: { now: 99, lastPass: 99, minEver: 99, lastTip: 99, anywhere: 99, lastAnywhere: 99, minAnywhere: 99, passes: Array.from({ length: 64 }, () => ({ t: 0, blade: 0, gap: 99, z: 0, tipGap: 99, tipZ: 0, gapAnywhere: 99, zAnywhere: 0 })), count: 0 },
    loads: { hubFx: 0, hubFy: 0, hubFz: 0, hubMx: 0, hubMy: 0, hubMz: 0, mainBearingRadial1: 0, mainBearingRadial2: 0, mainBearingAxial: 0, yawMoment: 0, towerBaseFA: 0, towerBaseSS: 0, mudlineFA: 0, mudlineSS: 0, towerTopFA: 0, towerTopSS: 0, waveForce: 0 },
    wear: { pitchTravel: 0, damage: { bladeRoot: 0, towerBase: 0, mainBearing: 0 }, rainImpactsTip: 0 }, mode: 'run', broken: null, breaks: [], gridLost: false, gustETA: 0, wave: 0, estimatedWind: 0, minPitch: 0,
  };
  // interpolation from elements to the contract's span stations
  const spI = new Int32Array(nSp), spF = new Float64Array(nSp), enI = new Int32Array(nSp), enF = new Float64Array(nSp);
  for (let i = 0; i < nSp; i++) { let k = 0; while (k < nE - 2 && beam.etaMid[k + 1] < span[i]) k++; spI[i] = k; spF[i] = Math.max(0, Math.min(1, (span[i] - beam.etaMid[k]) / (beam.etaMid[k + 1] - beam.etaMid[k]))); k = 0; while (k < nE - 1 && beam.eta[k + 1] < span[i]) k++; enI[i] = k; enF[i] = (span[i] - beam.eta[k]) / (beam.eta[k + 1] - beam.eta[k]); }

  // --- geometry of the moment ---
  const Bm = [0, 1, 2].map(() => new Float64Array(9)), root = [0, 1, 2].map(() => new Float64Array(3)), top = new Float64Array(3), apex = new Float64Array(3), dw = new Float64Array(3), ys = new Float64Array(3), zs = new Float64Array(3), wN = new Float64Array(3), er = [0, 1, 2].map(() => new Float64Array(3));
  function pose(xx, pp) {
    let fa = 0, ss = 0, tf = 0, ts = 0; for (let k = 0; k < nT; k++) { fa += tw.topPhi[k] * xx[1 + k]; ss += tw.topPhi[k] * xx[1 + nT + k]; tf += tw.topSlope[k] * xx[1 + k]; ts += tw.topSlope[k] * xx[1 + nT + k]; }
    top[0] = fa; top[1] = ss; top[2] = g.tower_top_m; // nacelle turned by tf about y and -ts about x
    const rot = (vx, vy, vz, o) => { const n = Math.sqrt(1 + tf * tf + ts * ts); const a = vx + tf * vz, b = vy + ts * vz, c = vz - tf * vx - ts * vy; const l = Math.sqrt((a * a + b * b + c * c) / (vx * vx + vy * vy + vz * vz)); o[0] = a / l; o[1] = b / l; o[2] = c / l; };
    rot(Math.cos(tilt), 0, -Math.sin(tilt), dw); rot(Math.sin(tilt), 0, Math.cos(tilt), zs); ys[0] = zs[1] * dw[2] - zs[2] * dw[1]; ys[1] = zs[2] * dw[0] - zs[0] * dw[2]; ys[2] = zs[0] * dw[1] - zs[1] * dw[0];
    const t2 = g.twr2shaft_m, oh = -g.overhang_m; apex[0] = top[0] + tf * t2 + oh * dw[0]; apex[1] = top[1] + ts * t2 + oh * dw[1]; apex[2] = top[2] + t2 + oh * dw[2];
    for (let b = 0; b < 3; b++) {
      const psi = xx[0] + b * TAU / 3, c = Math.cos(psi), sn = Math.sin(psi), e = er[b], B = Bm[b], cp = Math.cos(pp[b]), sp = Math.sin(pp[b]);
      for (let k = 0; k < 3; k++) e[k] = c * zs[k] - sn * ys[k];
      const Zx = cc * e[0] - sc * dw[0], Zy = cc * e[1] - sc * dw[1], Zz = cc * e[2] - sc * dw[2], Xx = cc * dw[0] + sc * e[0], Xy = cc * dw[1] + sc * e[1], Xz = cc * dw[2] + sc * e[2], Yx = Zy * Xz - Zz * Xy, Yy = Zz * Xx - Zx * Xz, Yz = Zx * Xy - Zy * Xx;
      B[0] = cp * Xx - sp * Yx; B[3] = cp * Xy - sp * Yy; B[6] = cp * Xz - sp * Yz; B[1] = sp * Xx + cp * Yx; B[4] = sp * Xy + cp * Yy; B[7] = sp * Xz + cp * Yz; B[2] = Zx; B[5] = Zy; B[8] = Zz;
      root[b][0] = apex[0] + Rh * Zx; root[b][1] = apex[1] + Rh * Zy; root[b][2] = apex[2] + Rh * Zz;
    }
  }
  const mulT = (B, vx, vy, vz, o, p = 0) => { o[p] = B[0] * vx + B[3] * vy + B[6] * vz; o[p + 1] = B[1] * vx + B[4] * vy + B[7] * vz; o[p + 2] = B[2] * vx + B[5] * vy + B[8] * vz; };

  // --- wind at a point without the rotor's own influence ---
  const w3 = new Float64Array(3); let travel = 0, windTime = 0;
  const twrFA = zz => { let v = 0; for (let k = 0; k < nT; k++) v += tw.shape(k, zz) * x[1 + k]; return v; }, twrSS = zz => { let v = 0; for (let k = 0; k < nT; k++) v += tw.shape(k, zz) * x[1 + nT + k]; return v; };
  const zTab = 40, twX = new Float64Array(zTab + 1), twY = new Float64Array(zTab + 1), twR = new Float64Array(zTab + 1), zA = 0, dzT = (g.tower_top_m - zA) / zTab, shp = Array.from({ length: nT }, (_, k) => Float64Array.from({ length: zTab + 1 }, (_, i) => tw.shape(k, zA + i * dzT)));
  for (let i = 0; i <= zTab; i++) twR[i] = tw.od(zA + i * dzT) / 2;
  function bendTable() { for (let i = 0; i <= zTab; i++) { let a = 0, b = 0; for (let k = 0; k < nT; k++) { a += shp[k][i] * x[1 + k]; b += shp[k][i] * x[1 + nT + k]; } twX[i] = a; twY[i] = b; } }
  function windAt(px, py, pz, o, p, dam = true) {
    const zz = pz < 1 ? 1 : pz; let U = W.V * Math.pow(zz / g.hub_height_m, W.shear);
    for (let i = 0; i < gusts.length; i++) { const h = gusts[i]; U += gustShape(h.type, h.a, h.T, s.t - h.t0 - (px + 13) / Math.max(3, W.V)) * h.k; }
    const yr = W.yaw * D2R; o[p] = U * Math.cos(yr); o[p + 1] = U * Math.sin(yr); o[p + 2] = 0;
    if (box) sampleBox(box, px, py, pz, W.TI * W.V * boxGain, o, p);
    if (dam && pz < g.tower_top_m + 2) { // potential flow round the bent tower
      let f = (pz - zA) / dzT; f = f < 0 ? 0 : f > zTab - 1e-6 ? zTab - 1e-6 : f; const i = f | 0; f -= i; const X = px - (twX[i] + f * (twX[i + 1] - twX[i])), Y = py - (twY[i] + f * (twY[i + 1] - twY[i])), r = twR[i] + f * (twR[i + 1] - twR[i]), d2 = Math.max(X * X + Y * Y, r * r), k = r * r / (d2 * d2), u = o[p], v = o[p + 1];
      o[p] = u - k * (u * (X * X - Y * Y) + 2 * v * X * Y); o[p + 1] = v - k * (2 * u * X * Y - v * (X * X - Y * Y)); }
  }

  // --- the step ---
  const wind = new Float64Array(3 * nE), Mqq = new Float64Array(N * N), MqA = new Float64Array(3 * N), Mqa = new Float64Array(3 * N), Qq = new Float64Array(N), QA = new Float64Array(3), Qa = new Float64Array(3), JA = new Float64Array(3 * nS), Ja = new Float64Array(3 * nS);
  const rq = [0, 1, 2].map(() => new Float64Array(N)), Mqs = [0, 1, 2].map(() => new Float64Array(N * nS)), rig = [0, 1, 2].map(() => new Float64Array(10)), keep = [0, 1, 2].map(() => ({ QA: new Float64Array(3), Qa: new Float64Array(3), MqA: new Float64Array(3 * N), Mqa: new Float64Array(3 * N), JA: new Float64Array(3 * nS), Ja: new Float64Array(3 * nS) }));
  const Mss = new Float64Array(nS * nS), Qs = new Float64Array(nS), waveQ = new Float64Array(2 * nT + 4), velT = new Float64Array(2 * nT), w0 = new Float64Array(3), v0 = new Float64Array(3), al0 = new Float64Array(3), a0 = new Float64Array(3), tmp3 = new Float64Array(3), Jw = new Float64Array(6 * nS);
  const zeta = opts.bladeDamping || 0.0048, zT = opts.towerDamping || 0.01, // shapes that swing in less than about seven steps cannot be followed, only their slow answer counts (the two twist shapes at 7 and 12 Hz): they get up to half of critical damping, or they shake by themselves once the rotor runs away
    Cb = Float64Array.from(beam.w2, w => { const o = Math.sqrt(w); return 2 * o * Math.max(zeta * Math.max(1, o / Math.sqrt(beam.w2[0])), 0.5 * Math.min(1, (o * dt - 0.75) * 4)); }), gam = 0.52, bet = 0.27;
  const Ct = new Float64Array(nT * nT); { const wn = Array.from({ length: nT }, (_, k) => TAU * tw.freqGuess[k]); const b1 = 2 * zT / wn[0]; for (let i = 0; i < nT * nT; i++) Ct[i] = b1 * tw.k[i]; if (nT > 1) for (let i = 0; i < nT; i++) for (let j = 0; j < nT; j++) if (i !== 0 || j !== 0) Ct[i * nT + j] *= wn[0] / wn[1]; }
  let Tgen = 0, demand = 0, first = true, hand = null, passMin = [99, 99, 99], passZ = [0, 0, 0], inPass = [false, false, false], feathering = false, parkBrake = false;

  // pitch drive: 'lag' (default) answers like a second order system at the corner speed in the published controller file; 'instant' follows the order at once, up to its top speed, which is how the published
  // controller file is set (PA_Mode 0) and how OpenFAST ran, so every comparison uses it. A number sets the corner speed in rad/s
  const pd = opts.pitch_drive ?? 'lag', drive = pd === 'instant' ? 0 : pd === 'lag' ? Math.max(d.control.pitch_act_rad_s, 3.14) : pd; if (!(drive >= 0)) throw new Error(`pitch_drive: "${pd}" is not known, use lag, instant or a corner speed in rad/s`);
  function solveLDL(A, n, rhs, m) { // in place Cholesky, rhs n x m
    for (let j = 0; j < n; j++) { let p = A[j * n + j]; for (let k = 0; k < j; k++) p -= A[j * n + k] * A[j * n + k]; p = Math.sqrt(p); A[j * n + j] = p; for (let i = j + 1; i < n; i++) { let v = A[i * n + j]; for (let k = 0; k < j; k++) v -= A[i * n + k] * A[j * n + k]; A[i * n + j] = v / p; } }
    for (let c = 0; c < m; c++) { for (let i = 0; i < n; i++) { let v = rhs[i * m + c]; for (let k = 0; k < i; k++) v -= A[i * n + k] * rhs[k * m + c]; rhs[i * m + c] = v / A[i * n + i]; } for (let i = n - 1; i >= 0; i--) { let v = rhs[i * m + c]; for (let k = i + 1; k < n; k++) v -= A[k * n + i] * rhs[k * m + c]; rhs[i * m + c] = v / A[i * n + i]; } }
  }
  // the pendulum in the tower top: position and speed, downwind and to the left; it swings free up to free_m from the tower's axis, then buffers take it, reaching stop_N at stop_m
  const dm = d.tower.damper || null, phD = dm ? tw.phi.map((_, k) => tw.shape(k, dm.z_m)) : null, dp = new Float64Array(2), dv = new Float64Array(2), dF = new Float64Array(2), dmW = dm ? TAU * dm.f_Hz : 0, dmK = dm ? dm.stop_N / (dm.stop_m - dm.free_m) : 0; let touching = false;
  function hang() {
    let ux = 0, uy = 0, vx = 0, vy = 0; for (let k = 0; k < nT; k++) { ux += phD[k] * xp[1 + k]; uy += phD[k] * xp[1 + nT + k]; vx += phD[k] * xv[1 + k]; vy += phD[k] * xv[1 + nT + k]; }
    if (settling) { dp[0] = ux; dp[1] = uy; dv.fill(0); dF.fill(0); return; }
    const rx = dp[0] - ux, ry = dp[1] - uy, r = Math.sqrt(rx * rx + ry * ry), b = r > dm.free_m ? dmK * (r - dm.free_m) / r : 0, c = 2 * dm.damping_ratio * dmW * dm.kg, k0 = dmW * dmW * dm.kg; if (b > 0 && !touching) s.tower.damperHits++; touching = b > 0;
    dF[0] = (k0 + b) * rx + c * (dv[0] - vx); dF[1] = (k0 + b) * ry + c * (dv[1] - vy); for (let i = 0; i < 2; i++) { dv[i] -= dt * dF[i] / dm.kg; dp[i] += dt * dv[i]; } s.tower.damperFA = rx; s.tower.damperSS = ry;
    for (let k = 0; k < nT; k++) { Qs[1 + k] += phD[k] * dF[0]; Qs[1 + nT + k] += phD[k] * dF[1]; }
  }
  // wind on the tower itself, from the sea up: drag coefficient 0.5 as in the published AeroDyn deck (its tower starts at the transition piece). The nacelle's own drag is left out, there and here
  const twCd = opts.towerDrag ?? 0.5, dr = [[0, g.tower_base_m, 1], [g.tower_base_m, g.tower_top_m, 6]].flatMap(([a, b, n]) => Array.from({ length: n }, (_, i) => { const L = (b - a) / n, z = a + (i + 0.5) * L; return { z, A: 0.5 * rho * twCd * tw.od(z) * L, phi: tw.phi.map((_, k) => tw.shape(k, z)), x: 0, y: 0 }; })), wT = new Float64Array(3);
  function blow() {
    for (let i = 0; i < dr.length; i++) { const e = dr[i]; let vx = 0, vy = 0; for (let k = 0; k < nT; k++) { vx += e.phi[k] * xv[1 + k]; vy += e.phi[k] * xv[1 + nT + k]; } windAt(0, 0, e.z, wT, 0, false); const u = wT[0] - vx, v = wT[1] - vy, f = e.A * Math.sqrt(u * u + v * v); e.x = f * u; e.y = f * v; for (let k = 0; k < nT; k++) { Qs[1 + k] += e.phi[k] * e.x; Qs[1 + nT + k] += e.phi[k] * e.y; } }
  }
  const TD = new Float64Array(N), AA = new Float64Array(N * N), RH = new Float64Array(N * (nS + 1));

  function step() {
    // weather eases towards its target over a few seconds
    const ew = dt / 4; W.V += (tgt.V - W.V) * ew; W.TI += (tgt.TI - W.TI) * ew; W.shear += (tgt.shear - W.shear) * ew; W.yaw += (tgt.yawErrorDeg - W.yaw) * ew;
    travel += W.V * dt; if (boxGain < 1) boxGain = Math.min(1, boxGain + dt / 5); if (box) box.offsetX = travel % (box.nx * box.dx);
    for (let i = gusts.length - 1; i >= 0; i--) if (s.t - gusts[i].t0 > gusts[i].T + 30) { if (gusts[i].type === 'ECG' || gusts[i].type === 'rise') { gusts[i].k = Math.max(0, gusts[i].k - dt / 20); if (gusts[i].k > 0) continue; } gusts.splice(i, 1); }
    control();
    // predictor
    for (let i = 0; i < nS; i++) { xp[i] = x[i] + dt * xd[i] + 0.5 * dt * dt * xa[i]; xv[i] = xd[i] + dt * xa[i]; }
    for (let b = 0; b < 3; b++) for (let k = 0; k < N; k++) { qp[b][k] = q[b][k] + dt * qd[b][k] + 0.5 * dt * dt * qa[b][k]; qv[b][k] = qd[b][k] + dt * qa[b][k]; }
    s.t += dt; pose(xp, pit); bendTable();
    let nx = 0, ny = 0, tvx = 0, tvy = 0; for (let k = 0; k < nT; k++) { ny += tw.topSlope[k] * xv[1 + k]; nx -= tw.topSlope[k] * xv[1 + nT + k]; tvx += tw.topPhi[k] * xv[1 + k]; tvy += tw.topPhi[k] * xv[1 + nT + k]; }
    const Om = xv[0], hx = nx + Om * dw[0], hy = ny + Om * dw[1], hz = Om * dw[2], hbx = ny * Om * dw[2], hby = -nx * Om * dw[2], hbz = nx * Om * dw[1] - ny * Om * dw[0];
    Mss.fill(0); Qs.fill(0); let T = 0, Q = 0, wr = 0, wrA = 0; s.windRotor = 0; let aSum = 0, aN = 0;
    // skewed wake direction: where the in-plane wind blows
    windAt(-1.5 * g.overhang_m, 0, g.hub_height_m, w3, 0, false); s.windHub = Math.hypot(w3[0], w3[1], w3[2]); const wd = w3[0] * dw[0] + w3[1] * dw[1] + w3[2] * dw[2], ipx = w3[0] - wd * dw[0], ipy = w3[1] - wd * dw[1], ipz = w3[2] - wd * dw[2], ipm = Math.sqrt(ipx * ipx + ipy * ipy + ipz * ipz) + 1e-9, chi = Math.atan2(ipm, Math.max(1, wd)) * (1 + 0.6 * aero.aRef), tanH = Math.tan(Math.min(1.2, chi) / 2);
    aero.Uref = uf;
    for (let b = 0; b < 3; b++) {
      const B = Bm[b], ro = root[b], S = st[b], rx = ro[0] - apex[0], ry = ro[1] - apex[1], rz = ro[2] - apex[2], ax = apex[0] - top[0], ay = apex[1] - top[1], az = apex[2] - top[2], Zx = B[2], Zy = B[5], Zz = B[8], pr = pitV[b], pa = pitA[b];
      const wx = hx - pr * Zx, wy = hy - pr * Zy, wz = hz - pr * Zz; mulT(B, wx, wy, wz, w0);
      const avx = tvx + ny * az, avy = tvy - nx * az, avz = nx * ay - ny * ax; const vrx = avx + hy * rz - hz * ry, vry = avy + hz * rx - hx * rz, vrz = avz + hx * ry - hy * rx; mulT(B, vrx, vry, vrz, v0);
      // known accelerations: spin axis carried round by the nacelle, pitch drive, and v = w x r turned again
      const lx = hbx - pa * Zx - pr * (hy * Zz - hz * Zy), ly = hby - pa * Zy - pr * (hz * Zx - hx * Zz), lz = hbz - pa * Zz - pr * (hx * Zy - hy * Zx); mulT(B, lx, ly, lz, al0);
      const n1x = ny * az, n1y = -nx * az, n1z = nx * ay - ny * ax, ux = hy * rz - hz * ry, uy = hz * rx - hx * rz, uz = hx * ry - hy * rx;
      mulT(B, ny * n1z + hby * rz - hbz * ry + hy * uz - hz * uy, -nx * n1z + hbz * rx - hbx * rz + hz * ux - hx * uz, nx * n1y - ny * n1x + hbx * ry - hby * rx + hx * uy - hy * ux, a0);
      kinematics(beam, S, qp[b], qv[b], w0, v0, al0, a0);
      // wind at every element, brought into the root frame
      for (let i = 0; i < nE; i++) { const i3 = 3 * i, X = S.rm[i3], Y = S.rm[i3 + 1], Z = S.rm[i3 + 2]; windAt(ro[0] + B[0] * X + B[1] * Y + B[2] * Z, ro[1] + B[3] * X + B[4] * Y + B[5] * Z, ro[2] + B[6] * X + B[7] * Y + B[8] * Z, w3, 0); const ar = beam.ds[i] * (Rh + beam.sMid[i]) * alive[b][i]; wr += ar * (w3[0] * dw[0] + w3[1] * dw[1] + w3[2] * dw[2]); wrA += ar; mulT(B, w3[0], w3[1], w3[2], wind, i3); }
      mulT(B, dw[0], dw[1], dw[2], tmp3); const ddx = tmp3[0], ddy = tmp3[1], ddz = tmp3[2]; mulT(B, ipx / ipm, ipy / ipm, ipz / ipm, tmp3); aero.setSkew(tmp3[0], tmp3[1], tmp3[2], tanH); mulT(B, -rx, -ry, -rz, tmp3);
      const xt = S.r[3 * nE] - tmp3[0], yt = S.r[3 * nE + 1] - tmp3[1], zt = S.r[3 * nE + 2] - tmp3[2], pd = xt * ddx + yt * ddy + zt * ddz; aero.blade(b, dt, S.rm, S.R, S.v, wind, ddx, ddy, ddz, tmp3[0], tmp3[1], tmp3[2], Math.max(0.5 * Rtip, Math.sqrt(Math.max(1, xt * xt + yt * yt + zt * zt - pd * pd))), S.phd);
      // gather generalised forces and masses
      Mqq.fill(0); MqA.fill(0); Mqa.fill(0); Qq.fill(0); QA.fill(0); Qa.fill(0); let mt = 0, sx = 0, sy = 0, sz = 0, ixx = 0, iyy = 0, izz = 0, ixy = 0, ixz = 0, iyz = 0; const gx = -G * B[6], gy = -G * B[7], gz = -G * B[8], F = aero.F[b], M = aero.M[b], me = mEl[b], lv = alive[b]; let bT = 0, bQ = 0;
      for (let i = 0; i < nE; i++) {
        const i3 = 3 * i, m = me[i]; if (!m) continue; const L = beam.ds[i] * lv[i], X = S.rm[i3], Y = S.rm[i3 + 1], Z = S.rm[i3 + 2], cx = S.rc[i3], cy = S.rc[i3 + 1], cz = S.rc[i3 + 2], qx = cx - X, qy = cy - Y, qz = cz - Z, ox = S.w[i3], oy = S.w[i3 + 1], oz = S.w[i3 + 2], ex = S.al[i3], ey = S.al[i3 + 1], ez = S.al[i3 + 2];
        const wux = oy * qz - oz * qy, wuy = oz * qx - ox * qz, wuz = ox * qy - oy * qx;
        const mx = m * (gx - S.a[i3] - (ey * qz - ez * qy) - (oy * wuz - oz * wuy)), my = m * (gy - S.a[i3 + 1] - (ez * qx - ex * qz) - (oz * wux - ox * wuz)), mz = m * (gz - S.a[i3 + 2] - (ex * qy - ey * qx) - (ox * wuy - oy * wux));
        const fx = F[i3] * L, fy = F[i3 + 1] * L, fz = F[i3 + 2] * L, o9 = 9 * i, tx = S.R[o9 + 2], ty = S.R[o9 + 5], tz = S.R[o9 + 8], Ip = beam.Ip[i] * (m > 0 ? 1 : 0), mom = -Ip * (ex * tx + ey * ty + ez * tz), Mx = M[i3] * L + mom * tx, My = M[i3 + 1] * L + mom * ty, Mz = M[i3 + 2] * L + mom * tz;
        QA[0] += mx + fx; QA[1] += my + fy; QA[2] += mz + fz; Qa[0] += cy * mz - cz * my + Y * fz - Z * fy + Mx; Qa[1] += cz * mx - cx * mz + Z * fx - X * fz + My; Qa[2] += cx * my - cy * mx + X * fy - Y * fx + Mz;
        const rax = X - tmp3[0], ray = Y - tmp3[1], raz = Z - tmp3[2]; bT += fx * ddx + fy * ddy + fz * ddz; bQ += (ray * fz - raz * fy) * ddx + (raz * fx - rax * fz) * ddy + (rax * fy - ray * fx) * ddz + (M[i3] * ddx + M[i3 + 1] * ddy + M[i3 + 2] * ddz) * L;
        mt += m; sx += m * cx; sy += m * cy; sz += m * cz; ixx += m * (cy * cy + cz * cz) + Ip * tx * tx; iyy += m * (cx * cx + cz * cz) + Ip * ty * ty; izz += m * (cx * cx + cy * cy) + Ip * tz * tz; ixy += -m * cx * cy + Ip * tx * ty; ixz += -m * cx * cz + Ip * tx * tz; iyz += -m * cy * cz + Ip * ty * tz;
        const o = i * N * 3, P = S.P, Th = S.Th, Pc = S.Pc; // the air's brake on twisting is stiff against the little inertia of a section, so it is taken at the end of the step (gam dt times it joins the mass)
        const br = gam * dt * aero.brake[b][i] * L, acc = qa[b]; let tq = 0; for (let j = 0; j < N; j++) { const p = o + 3 * j; tq += (TD[j] = Th[p] * tx + Th[p + 1] * ty + Th[p + 2] * tz) * acc[j]; } tq *= br;
        for (let j = 0; j < N; j++) {
          const p = o + 3 * j, a = Pc[p] * m, c = Pc[p + 1] * m, e = Pc[p + 2] * m, tj = TD[j], th = Ip * tj, ti = th + br * tj;
          Qq[j] += Pc[p] * mx + Pc[p + 1] * my + Pc[p + 2] * mz + P[p] * fx + P[p + 1] * fy + P[p + 2] * fz + Th[p] * Mx + Th[p + 1] * My + Th[p + 2] * Mz + tq * tj;
          MqA[3 * j] += a; MqA[3 * j + 1] += c; MqA[3 * j + 2] += e; Mqa[3 * j] += cy * e - cz * c + th * tx; Mqa[3 * j + 1] += cz * a - cx * e + th * ty; Mqa[3 * j + 2] += cx * c - cy * a + th * tz;
          for (let k = 0; k <= j; k++) { const r = o + 3 * k; Mqq[j * N + k] += a * Pc[r] + c * Pc[r + 1] + e * Pc[r + 2] + ti * TD[k]; }
        }
      }
      T += bT; Q += bQ;
      const an = aero.a[b]; for (let i = nE >> 1; i < nE; i++) { aSum += an[i]; aN++; }
      // how the root moves with spin and tower shapes
      const kp = keep[b], jA = kp.JA, ja = kp.Ja; mulT(B, dw[1] * rz - dw[2] * ry, dw[2] * rx - dw[0] * rz, dw[0] * ry - dw[1] * rx, jA, 0); mulT(B, dw[0], dw[1], dw[2], ja, 0); const tx = ro[0] - top[0], ty = ro[1] - top[1], tz = ro[2] - top[2];
      for (let k = 0; k < nT; k++) { const p = tw.topPhi[k], sl = tw.topSlope[k]; mulT(B, p + sl * tz, 0, -sl * tx, jA, 3 * (1 + k)); mulT(B, 0, sl, 0, ja, 3 * (1 + k)); mulT(B, 0, p + sl * tz, -sl * ty, jA, 3 * (1 + nT + k)); mulT(B, -sl, 0, 0, ja, 3 * (1 + nT + k)); }
      // blade block with its own stiffness and damping taken implicitly
      const A = AA, Rr = RH, w2 = beam.w2, m1 = nS + 1; for (let j = 0; j < N; j++) for (let k = 0; k <= j; k++) A[j * N + k] = Mqq[j * N + k]; for (let j = 0; j < N; j++) A[j * N + j] += gam * dt * Cb[j] + bet * dt * dt * w2[j];
      for (let j = 0; j < N; j++) { const r = Qq[j] - Cb[j] * (qd[b][j] + (1 - gam) * dt * qa[b][j]) - w2[j] * (q[b][j] + dt * qd[b][j] + (0.5 - bet) * dt * dt * qa[b][j]); rq[b][j] = r; Rr[j * m1 + nS] = r; for (let c = 0; c < nS; c++) { const v = MqA[3 * j] * jA[3 * c] + MqA[3 * j + 1] * jA[3 * c + 1] + MqA[3 * j + 2] * jA[3 * c + 2] + Mqa[3 * j] * ja[3 * c] + Mqa[3 * j + 1] * ja[3 * c + 1] + Mqa[3 * j + 2] * ja[3 * c + 2]; Mqs[b][j * nS + c] = v; Rr[j * m1 + c] = v; } }
      solveLDL(A, N, Rr, m1); kp.sol = kp.sol || new Float64Array(N * m1); kp.sol.set(Rr);
      // rigid part carried by the shared coordinates
      for (let c = 0; c < nS; c++) {
        const Ax = jA[3 * c], Ay = jA[3 * c + 1], Az = jA[3 * c + 2], lx2 = ja[3 * c], ly2 = ja[3 * c + 1], lz2 = ja[3 * c + 2];
        const Fx = mt * Ax + ly2 * sz - lz2 * sy, Fy = mt * Ay + lz2 * sx - lx2 * sz, Fz = mt * Az + lx2 * sy - ly2 * sx, Mx = sy * Az - sz * Ay + ixx * lx2 + ixy * ly2 + ixz * lz2, My = sz * Ax - sx * Az + ixy * lx2 + iyy * ly2 + iyz * lz2, Mz = sx * Ay - sy * Ax + ixz * lx2 + iyz * ly2 + izz * lz2;
        Jw[6 * c] = Fx; Jw[6 * c + 1] = Fy; Jw[6 * c + 2] = Fz; Jw[6 * c + 3] = Mx; Jw[6 * c + 4] = My; Jw[6 * c + 5] = Mz;
        Qs[c] += QA[0] * Ax + QA[1] * Ay + QA[2] * Az + Qa[0] * lx2 + Qa[1] * ly2 + Qa[2] * lz2;
        for (let e = 0; e < nS; e++) Mss[e * nS + c] += jA[3 * e] * Fx + jA[3 * e + 1] * Fy + jA[3 * e + 2] * Fz + ja[3 * e] * Mx + ja[3 * e + 1] * My + ja[3 * e + 2] * Mz;
      }
      for (let c = 0; c < nS; c++) { for (let e = 0; e < nS; e++) { let v = 0; for (let j = 0; j < N; j++) v += Mqs[b][j * nS + e] * Rr[j * m1 + c]; Mss[e * nS + c] -= v; } let v = 0; for (let j = 0; j < N; j++) v += Mqs[b][j * nS + c] * Rr[j * m1 + nS]; Qs[c] -= v; }
      kp.QA.set(QA); kp.Qa.set(Qa); kp.MqA.set(MqA); kp.Mqa.set(Mqa); const rg = rig[b]; rg[0] = mt; rg[1] = sx; rg[2] = sy; rg[3] = sz; rg[4] = ixx; rg[5] = iyy; rg[6] = izz; rg[7] = ixy; rg[8] = ixz; rg[9] = iyz;
    }
    aero.started = true; aero.aRef = Math.max(0, Math.min(0.5, aSum / aN)); s.windRotor = wrA ? wr / wrA : 0; uf += dt / 5 * (s.windRotor - uf);
    // hub, nacelle, yaw bearing
    const body = (m, px, py, pz, I, I2 = I) => { for (let k = 0; k < nT; k++) { const p = tw.topPhi[k], sl = tw.topSlope[k], A1x = p + sl * pz, A1z = -sl * px, A2y = p + sl * pz, A2z = -sl * py; Qs[1 + k] -= m * G * A1z; Qs[1 + nT + k] -= m * G * A2z; for (let l = 0; l < nT; l++) { const p2 = tw.topPhi[l], s2 = tw.topSlope[l]; Mss[(1 + k) * nS + 1 + l] += m * (A1x * (p2 + s2 * pz) + A1z * -s2 * px) + I * sl * s2; Mss[(1 + nT + k) * nS + 1 + nT + l] += m * (A2y * (p2 + s2 * pz) + A2z * -s2 * py) + I2 * sl * s2; const c = m * A1z * -s2 * py; Mss[(1 + k) * nS + 1 + nT + l] += c; Mss[(1 + nT + l) * nS + 1 + k] += c; } } };
    body(ms.hub_kg, apex[0] - top[0], apex[1] - top[1], apex[2] - top[2], ms.hub_iner_kgm2); const nc = ms.nacelle_cm_m, tf = zs[0] - Math.sin(tilt); body(ms.nacelle_kg, nc[0] + nc[2] * tf, 0, nc[2] - nc[0] * tf, nJ[1], nJ[0]); body(ms.yaw_bearing_kg, 0, 0, 0, 0);
    const Ispin = ms.hub_iner_kgm2 + ms.gen_iner_kgm2; Mss[0] += Ispin; Qs[0] -= Tgen;
    // tower with water and waves
    for (let k = 0; k < nT; k++) { velT[k] = xv[1 + k]; velT[nT + k] = xv[1 + nT + k]; } sea.load(tw, s.t, velT, waveQ); blow(); if (dm) hang();
    for (let k = 0; k < nT; k++) { let a = waveQ[k], b = waveQ[nT + k]; for (let l = 0; l < nT; l++) { const c = Ct[k * nT + l], kk = tw.k[k * nT + l], i = 1 + l, j = 1 + nT + l; a -= c * (xd[i] + (1 - gam) * dt * xa[i]) + kk * (x[i] + dt * xd[i] + (0.5 - bet) * dt * dt * xa[i]); b -= c * (xd[j] + (1 - gam) * dt * xa[j]) + kk * (x[j] + dt * xd[j] + (0.5 - bet) * dt * dt * xa[j]); const e = tw.m[k * nT + l] + gam * dt * c + bet * dt * dt * kk; Mss[(1 + k) * nS + 1 + l] += e; Mss[(1 + nT + k) * nS + 1 + nT + l] += e; } Qs[1 + k] += a; Qs[1 + nT + k] += b; }
    solveLDL(Mss, nS, Qs, 1);
    // corrector
    for (let i = 0; i < nS; i++) { const an = Qs[i]; x[i] += dt * xd[i] + dt * dt * ((0.5 - bet) * xa[i] + bet * an); xd[i] += dt * ((1 - gam) * xa[i] + gam * an); xa[i] = an; }
    const L = s.loads; let Hx = 0, Hy = 0, Hz = 0, HMx = 0, HMy = 0, HMz = 0;
    for (let b = 0; b < 3; b++) {
      const kp = keep[b], m1 = nS + 1, Bq = qa[b]; for (let j = 0; j < N; j++) { let an = kp.sol[j * m1 + nS]; for (let c = 0; c < nS; c++) an -= kp.sol[j * m1 + c] * xa[c]; q[b][j] += dt * qd[b][j] + dt * dt * ((0.5 - bet) * Bq[j] + bet * an); qd[b][j] += dt * ((1 - gam) * Bq[j] + gam * an); Bq[j] = an; }
      // force and moment the hub feels at the blade root: loads minus mass times acceleration
      let Ax = 0, Ay = 0, Az = 0, lx = 0, ly = 0, lz = 0; for (let c = 0; c < nS; c++) { const v = xa[c]; Ax += kp.JA[3 * c] * v; Ay += kp.JA[3 * c + 1] * v; Az += kp.JA[3 * c + 2] * v; lx += kp.Ja[3 * c] * v; ly += kp.Ja[3 * c + 1] * v; lz += kp.Ja[3 * c + 2] * v; }
      const rg = rig[b], mt = rg[0], sx = rg[1], sy = rg[2], sz = rg[3], ixx = rg[4], iyy = rg[5], izz = rg[6], ixy = rg[7], ixz = rg[8], iyz = rg[9]; let Fx = kp.QA[0] - (mt * Ax + ly * sz - lz * sy), Fy = kp.QA[1] - (mt * Ay + lz * sx - lx * sz), Fz = kp.QA[2] - (mt * Az + lx * sy - ly * sx), Mx = kp.Qa[0] - (sy * Az - sz * Ay + ixx * lx + ixy * ly + ixz * lz), My = kp.Qa[1] - (sz * Ax - sx * Az + ixy * lx + iyy * ly + iyz * lz), Mz = kp.Qa[2] - (sx * Ay - sy * Ax + ixz * lx + iyz * ly + izz * lz);
      for (let j = 0; j < N; j++) { const v = Bq[j]; Fx -= kp.MqA[3 * j] * v; Fy -= kp.MqA[3 * j + 1] * v; Fz -= kp.MqA[3 * j + 2] * v; Mx -= kp.Mqa[3 * j] * v; My -= kp.Mqa[3 * j + 1] * v; Mz -= kp.Mqa[3 * j + 2] * v; }
      const cp = Math.cos(pit[b]), sp = Math.sin(pit[b]), o = s.blade[b]; // unpitched axes: flap bends the tip downwind, edge bends it against the motion
      o.rootFlap = -sp * Mx + cp * My; o.rootEdge = -(cp * Mx + sp * My); o.rootTorsion = Mz; o.rootAxial = Fz;
      const B = Bm[b], fx = B[0] * Fx + B[1] * Fy + B[2] * Fz, fy = B[3] * Fx + B[4] * Fy + B[5] * Fz, fz = B[6] * Fx + B[7] * Fy + B[8] * Fz, mx = B[0] * Mx + B[1] * My + B[2] * Mz, my = B[3] * Mx + B[4] * My + B[5] * Mz, mz = B[6] * Mx + B[7] * My + B[8] * Mz, rx = root[b][0] - apex[0], ry = root[b][1] - apex[1], rz = root[b][2] - apex[2];
      Hx += fx; Hy += fy; Hz += fz; HMx += mx + ry * fz - rz * fy; HMy += my + rz * fx - rx * fz; HMz += mz + rx * fy - ry * fx;
    }
    Hz -= ms.hub_kg * G;
    // into shaft axes: x along the shaft downwind, y horizontal, z up
    const sh = (vx, vy, vz, a) => vx * a[0] + vy * a[1] + vz * a[2]; L.hubFx = sh(Hx, Hy, Hz, dw); L.hubFy = sh(Hx, Hy, Hz, ys); L.hubFz = sh(Hx, Hy, Hz, zs); L.hubMx = sh(HMx, HMy, HMz, dw); L.hubMy = sh(HMx, HMy, HMz, ys); L.hubMz = sh(HMx, HMy, HMz, zs);
    // two main bearings on the nose: balance of the turning shaft under the hub loads and the weight that hangs on it (its own acceleration, about 1 % of that weight, is left out)
    { let F = -L.hubFz, M = L.hubMy; for (const h of brg.hung) { const w = h.kg * G * zs[2]; F += w; M += h.at_m * w; } const r = brg.rear_m - brg.front_m, z2 = (M - brg.front_m * F) / r, y2 = (brg.front_m * L.hubFy - L.hubMz) / r;
      L.mainBearingRadial1 = Math.hypot(F - z2, L.hubFy + y2); L.mainBearingRadial2 = Math.hypot(z2, y2); L.mainBearingAxial = Math.abs(L.hubFx - brg.kg * G * dw[2]); }
    L.yawMoment = HMz + (apex[0] - top[0]) * Hy - (apex[1] - top[1]) * Hx; L.waveForce = waveQ[2 * nT];
    // bending moment at cuts through the tower: everything above the cut, its weight and its inertia (the curvature of two shapes is too coarse at a clamped foot)
    let ahx = 0, ahy = 0, anx = 0, any = 0, atx = 0, aty = 0; const hzz = apex[2] - top[2], nzz = nc[2] - nc[0] * tf, nxo = nc[0] + nc[2] * tf; for (let k = 0; k < nT; k++) { const p = tw.topPhi[k], sl = tw.topSlope[k], a = xa[1 + k], c = xa[1 + nT + k]; ahx += (p + sl * hzz) * a; ahy += (p + sl * hzz) * c; anx += (p + sl * nzz) * a; any += (p + sl * nzz) * c; atx += p * a; aty += p * c; }
    const mh = ms.hub_kg, mn = ms.nacelle_kg, my = ms.yaw_bearing_kg, spinM = Ispin * xa[0];
    for (let i = 0; i < cuts.length; i++) {
      const c = cuts[i], zc = c.z; let u = 0, v = 0, fa = 0, ss = 0; for (let k = 0; k < nT; k++) { u += c.phi[k] * x[1 + k]; v += c.phi[k] * x[1 + nT + k]; fa += c.W[k] * x[1 + k] - c.I[k] * xa[1 + k]; ss += c.W[k] * x[1 + nT + k] - c.I[k] * xa[1 + nT + k]; }
      if (zc < 0) for (let k = 0; k < c.wet.length; k++) { fa += c.wet[k] * sea.push[2 * k]; ss += c.wet[k] * sea.push[2 * k + 1]; }
      fa += HMy - spinM * dw[1] + (apex[2] - zc) * (Hx - mh * ahx) - (apex[0] - u) * Hz - mn * anx * (top[2] + nzz - zc) + mn * G * (top[0] + nxo - u) - my * atx * (top[2] - zc) + my * G * (top[0] - u);
      ss += -(HMx - spinM * dw[0]) + (apex[2] - zc) * (Hy - mh * ahy) - (apex[1] - v) * Hz - mn * any * (top[2] + nzz - zc) + mn * G * (top[1] - v) - my * aty * (top[2] - zc) + my * G * (top[1] - v);
      for (let k = 0; k < dr.length; k++) if (dr[k].z > zc) { fa += dr[k].x * (dr[k].z - zc); ss += dr[k].y * (dr[k].z - zc); }
      if (dm && dm.z_m > zc) { fa += dF[0] * (dm.z_m - zc); ss += dF[1] * (dm.z_m - zc); }
      c.fa = fa; c.ss = ss;
    }
    L.towerBaseFA = cuts[0].fa; L.towerBaseSS = cuts[0].ss; L.mudlineFA = cuts[1].fa; L.mudlineSS = cuts[1].ss; L.towerTopFA = cuts[2].fa; L.towerTopSS = cuts[2].ss;
    s.torqueAero = Q; s.thrust = T; s.powerAero = Q * xd[0]; s.azimuth = ((x[0] % TAU) + TAU) % TAU; s.omega = xd[0]; s.rpm = xd[0] * 30 / PI; s.torqueGen = Tgen; s.power = Tgen * xd[0] * rt.gen_efficiency;
    pose(x, pit); gaps(); if (!settling || s.mode !== 'run') drives(); if (!settling) wearAndBreak();
  }
  const cuts = [g.tower_base_m, -g.water_depth_m, g.tower_top_m - 0.5 * d.scale, ...d.tower.sections.map(r => r.z_m).filter(z => z > -g.water_depth_m + 0.1 && z < g.tower_top_m - 1 && Math.abs(z - g.tower_base_m) > 0.1)].map(z => { const c = tw.cut(z), D = tw.od(z + 0.01), W = tw.wall(z + 0.01, z + 0.03), I = PI / 64 * (D ** 4 - (D - 2 * W) ** 4); c.fa = c.ss = 0; c.my = d.limits.tower_yield_Pa * I / (D / 2); c.n = (c.N + tw.rnaMass * G) / (PI * (D - W) * W) / d.limits.tower_yield_Pa; return c; });
  let uf = site.V, settling = false;

  function control() {
    if (settling && s.mode === 'run') return;
    const w = xd[0]; ctl.step(dt, w, pit[0] * R2D, uf); s.starting = ctl.start; s.estimatedWind = ctl.v; s.minPitch = ctl.minPitch; ctl.vSlow += dt / 15 * (s.windRotor - ctl.vSlow);
    if (s.mode === 'run' && hand === null) { demand = ctl.pitch; if (ctl.vSlow > rt.cut_out_m_s && s.t > 5) { ctl.stormTimer += dt; if (ctl.stormTimer > 3) s.mode = 'feather'; } else ctl.stormTimer = 0; if (w > d.control.overspeed_ratio * rt.rated_omega_rad_s) { s.mode = 'feather'; s.trip = 'overspeed'; } }
    else if (hand !== null) { demand = Math.max(-5, Math.min(90, demand + Math.max(-rt.max_pitch_rate_deg_s, Math.min(rt.max_pitch_rate_deg_s, hand)) * dt)); ctl.Ip = pit[0]; ctl.pitch = pit[0] * R2D; }
    else demand = 90;
    let tq = s.mode === 'run' && !s.gridLost ? ctl.torque : 0; if ((s.mode === 'feather' || s.mode === 'broken') && !s.gridLost) tq = Math.min(ctl.torque, Math.max(0, Tgen - rt.rated_torque_Nm / 10 * dt));  Tgen = Math.max(0, tq); if (w <= 0.02) Tgen = 0;
    s.pitchDemand = demand; s.handOnPitch = hand !== null; if (s.mode === 'feather' && w < 0.03 * rt.rated_omega_rad_s && pit[0] > 1.4) s.mode = 'parked';
  }
  function drives() { // second order lag, 2 deg/s limit, one drive per blade
    const wn = drive, z = d.control.pitch_act_damping, vm = rt.max_pitch_rate_deg_s * D2R; for (let b = 0; b < 3; b++) { const a = wn * wn * (demand * D2R - pit[b]) - 2 * z * wn * pitV[b]; let v = wn ? pitV[b] + a * dt : (demand * D2R - pit[b]) / dt; v = Math.max(-vm, Math.min(vm, v)); pitA[b] = wn ? (v - pitV[b]) / dt : 0; pitV[b] = v; pit[b] += v * dt; s.pitch[b] = pit[b] * R2D; s.pitchRate[b] = v * R2D; s.wear.pitchTravel += Math.abs(v) * R2D * dt / 3; }
  }
  // Distance between the blade and the tower wall. gap: the outer 5 % of the blade, which is what a tip clearance means.
  // gapAnywhere: any part of the outer 40 %, usually well above the tip where the tower is as near and the blade less bent.
  // At each station the leading edge, the trailing edge and the thickest point are tried, so a feathered blade counts its chord.
  const paOff = Float64Array.from({ length: nE + 1 }, (_, i) => interp(beam.eta[i], d.blade.span, d.blade.pitch_axis_offset_m)), chN = Float64Array.from({ length: nE + 1 }, (_, i) => interp(beam.eta[i], d.blade.span, d.blade.chord_m)), thN = Float64Array.from({ length: nE + 1 }, (_, i) => chN[i] * interp(beam.eta[i], d.blade.span, d.blade.rthick)), twN = Float64Array.from({ length: nE + 1 }, (_, i) => interp(beam.eta[i], d.blade.span, d.blade.twist_deg) * D2R);
  const passAll = [99, 99, 99], passAllZ = [0, 0, 0];
  // tip: every step, at every angle, for each blade: the point of the outer 5 % that is nearest to the tower (x, y, z), the point of the wall it faces (wx, wy, wz) and the distance between
  // the two (gap). Above the tower top the wall point is on the top rim; nacelle and hub are not counted. end* is the very tip of the blade axis at the same step.
  const zTop = g.tower_top_m;
  function gaps() {
    let near = 1e3, nearAll = 99;
    for (let b = 0; b < 3; b++) {
      const B = Bm[b], ro = root[b], r = st[b].r, RR = st[b].R, o = s.blade[b].tip; let gT = 1e3, gA = 99, zAll = 0, last = true;
      for (let i = nE; i > 0 && (last || beam.eta[i] > 0.6); i--) {
        if (dmg[b] !== null && i > dmg[b]) continue; const outer = beam.eta[i] >= 0.95 || last; if (!outer && B[8] >= -0.2) break;
        const X = r[3 * i], Y = r[3 * i + 1], Z = r[3 * i + 2], px = ro[0] + B[0] * X + B[1] * Y + B[2] * Z, py = ro[1] + B[3] * X + B[4] * Y + B[5] * Z, pz = ro[2] + B[6] * X + B[7] * Y + B[8] * Z; if (last) { o.endX = px; o.endY = py; o.endZ = pz; last = false; }
        const over = pz > zTop ? pz - zTop : 0; if (over && !outer) continue;
        let f = (pz - zA) / dzT; f = Math.max(0, Math.min(zTab - 1e-6, f)); const k = f | 0; f -= k; const tx = twX[k] + f * (twX[k + 1] - twX[k]), ty = twY[k] + f * (twY[k + 1] - twY[k]), tr = twR[k] + f * (twR[k + 1] - twR[k]);
        const o9 = 9 * Math.min(nE - 1, i), c = Math.cos(twN[i]), n = Math.sin(twN[i]), qx = n * RR[o9] + c * RR[o9 + 1], qy = n * RR[o9 + 3] + c * RR[o9 + 4], qz = n * RR[o9 + 6] + c * RR[o9 + 7], cxw = B[0] * qx + B[1] * qy + B[2] * qz, cyw = B[3] * qx + B[4] * qy + B[5] * qz;
        let gap = 1e3; for (let m = 0; m < 3; m++) { const sc2 = m === 0 ? -paOff[i] : m === 1 ? chN[i] - paOff[i] : 0, th = m === 2 ? thN[i] / 2 : 0, dx = px + cxw * sc2 - tx, dy = py + cyw * sc2 - ty, h = Math.sqrt(dx * dx + dy * dy) || 1e-9; let e;
          if (over) { const out = Math.max(0, h - tr); e = Math.sqrt(out * out + over * over) - th; } else e = (dx > 0 && Math.abs(dy) < tr ? -1 : 1) * h - tr - th; // behind the front wall counts as through it
          if (e < gap) { gap = e; if (outer && e < gT) { gT = e; const w = over ? Math.min(1, tr / h) : tr / h; o.wx = tx + dx * w; o.wy = ty + dy * w; o.wz = over ? zTop : pz; const X1 = tx + dx, Y1 = ty + dy, u = th / (e + th); o.x = X1 - (X1 - o.wx) * u; o.y = Y1 - (Y1 - o.wy) * u; o.z = pz - (pz - o.wz) * u; } } }
        if (!over && gap < gA) { gA = gap; zAll = pz; } if (gap < 0 && !s.broken && !settling) strike(b, i, pz);
      }
      o.gap = gT; if (gT < near) near = gT; if (gA < nearAll) nearAll = gA; if (gT < passMin[b]) { passMin[b] = gT; passZ[b] = o.z; } if (gA < passAll[b]) { passAll[b] = gA; passAllZ[b] = zAll; }
      const phase = ((x[0] + b * TAU / 3) % TAU + TAU) % TAU; if (phase > PI - 0.35 && phase < PI + 0.35) inPass[b] = true;
      else if (inPass[b]) { inPass[b] = false; const c = s.clearance, p = c.passes[c.count % 64]; p.t = s.t; p.blade = b; p.gap = p.tipGap = passMin[b]; p.z = p.tipZ = passZ[b]; p.gapAnywhere = passAll[b]; p.zAnywhere = passAllZ[b]; c.count++; c.lastPass = c.lastTip = passMin[b]; c.lastAnywhere = passAll[b]; if (passMin[b] < c.minEver) c.minEver = passMin[b]; if (passAll[b] < c.minAnywhere) c.minAnywhere = passAll[b]; passMin[b] = passAll[b] = 99; }
      else if (phase < PI - 0.5 || phase > PI + 0.5) passMin[b] = passAll[b] = 99;
    }
    s.clearance.now = near; s.clearance.anywhere = nearAll;
  }
  function snap(b, e) { dmg[b] = e; for (let i = e; i < nE; i++) { alive[b][i] = 0; mEl[b][i] = 0; } s.blade[b].brokenAt = beam.eta[e]; }
  function strike(b, e, z) { const k = Math.min(nE - 1, e - 1), v = st[b].v, sp = Math.hypot(v[3 * k], v[3 * k + 1], v[3 * k + 2]); const at = Math.max(2, Math.round(nE * 0.62)); s.broken = { what: 'tower strike', why: `Blade ${b + 1} hit the tower ${z.toFixed(0)} m above the sea at ${sp.toFixed(0)} m/s`, blade: b, span: beam.eta[at], t: s.t, speed: sp, z }; s.mode = 'broken'; hand = null; snap(b, at); }
  // What breaks: strain in the spar cap and the trailing edge at every section, against the published strength of the laminate; overspeed; steel yield in the tower
  const lim = d.limits, yF = Float64Array.from({ length: nE }, (_, i) => beam.chord[i] * beam.rthick[i] / 2), yE = Float64Array.from({ length: nE }, (_, i) => Math.max(interp(beam.etaMid[i], d.blade.span, d.blade.pitch_axis_offset_m), beam.chord[i] - interp(beam.etaMid[i], d.blade.span, d.blade.pitch_axis_offset_m))), cS = Float64Array.from(beam.stw, Math.cos), sS = Float64Array.from(beam.stw, Math.sin);
  function wearAndBreak() {
    let ut = 0, uz = 0; for (let i = 0; i < cuts.length; i++) { const c = cuts[i], u = Math.sqrt(c.fa * c.fa + c.ss * c.ss) / c.my + c.n; if (u > ut) { ut = u; uz = c.z; } }
    s.tower.utilisation = ut; s.tower.worstZ = uz; if (ut > 1 && !s.tower.yielded) { s.tower.yielded = { t: s.t, z: uz, why: `Bending passed the yield of the tower steel ${uz.toFixed(0)} m above the sea. From here a real tower folds; this model stays elastic and is no longer to be believed` }; if (!s.broken) { s.broken = { what: 'tower', why: s.tower.yielded.why, blade: -1, span: 0, t: s.t }; s.mode = 'broken'; hand = null; } }
    for (let b = 0; b < 3; b++) {
      const S = st[b]; let u = 0, at = 0, kind = ''; const top = dmg[b] === null ? nE : dmg[b];
      for (let i = 1; i < top - 1; i++) { const kf = sS[i] * S.kx[i] + cS[i] * S.ky[i], ke = cS[i] * S.kx[i] - sS[i] * S.ky[i], inRoot = beam.etaMid[i] < lim.root_ends_at_span, a = Math.abs(kf) * yF[i] / (inRoot ? lim.root_strain : lim.flap_strain), e = Math.abs(ke) * yE[i] / (inRoot ? lim.root_strain : lim.edge_strain); if (a > u) { u = a; at = i; kind = 'spar cap'; } if (e > u) { u = e; at = i; kind = 'trailing edge'; } }
      s.blade[b].utilisation = u; s.blade[b].worstSpan = beam.etaMid[at];
      if (u > 1) { snap(b, at); const k = { what: 'blade', why: `Blade ${b + 1}: the ${kind} strain passed the strength of its laminate ${(beam.etaMid[at] * g.blade_length_m).toFixed(0)} m from the root`, blade: b, span: beam.eta[at], t: s.t }; s.breaks.push(k); if (!s.broken) { s.broken = k; s.mode = 'broken'; hand = null; } }
    }
    if (!s.broken && xd[0] > lim.overspeed_ratio * rt.rated_omega_rad_s) { const at = Math.round(nE * 0.6); s.broken = { what: 'overspeed', why: `The rotor reached ${s.rpm.toFixed(1)} rpm, ${lim.overspeed_ratio} times its rated speed (an assumed limit)`, blade: 0, span: beam.eta[at], t: s.t }; s.breaks.push(s.broken); s.mode = 'broken'; hand = null; snap(0, at); }
  }
  // fills the arrays the page draws from. Called once per advance, not per step
  function publish() {
    for (let b = 0; b < 3; b++) { const S = st[b], o = s.blade[b], r = S.r, cp = Math.cos(pit[b]), sp = Math.sin(pit[b]), r0 = rest.r;
      for (let i = 0; i < nSp; i++) { const k = enI[i], f = enF[i], X = r[3 * k] + f * (r[3 * k + 3] - r[3 * k]), Y = r[3 * k + 1] + f * (r[3 * k + 4] - r[3 * k + 1]), X0 = r0[3 * k] + f * (r0[3 * k + 3] - r0[3 * k]), Y0 = r0[3 * k + 1] + f * (r0[3 * k + 4] - r0[3 * k + 1]); o.oop[i] = cp * (X - X0) + sp * (Y - Y0); o.ip[i] = -sp * (X - X0) + cp * (Y - Y0); const m = spI[i], u = spF[i]; o.tw[i] = (S.phi[m] + u * (S.phi[m + 1] - S.phi[m])) * R2D; o.fn[i] = aero.fn[b][m] + u * (aero.fn[b][m + 1] - aero.fn[b][m]); o.ft[i] = aero.ft[b][m] + u * (aero.ft[b][m + 1] - aero.ft[b][m]); o.alpha[i] = aero.alpha[b][m] + u * (aero.alpha[b][m + 1] - aero.alpha[b][m]); o.a[i] = aero.a[b][m] + u * (aero.a[b][m + 1] - aero.a[b][m]); }
      o.tipOOP = o.oop[nSp - 1]; o.tipIP = o.ip[nSp - 1]; o.tipTwist = o.tw[nSp - 1]; }
    const t = s.tower; for (let i = 0; i < 24; i++) { let a = 0, b = 0; for (let k = 0; k < nT; k++) { a += shp24[k][i] * x[1 + k]; b += shp24[k][i] * x[1 + nT + k]; } t.fa[i] = a; t.ss[i] = b; } t.topFA = t.fa[23]; t.topSS = t.ss[23]; let tf = 0, ts = 0, af = 0, as = 0; for (let k = 0; k < nT; k++) { tf += tw.topSlope[k] * x[1 + k]; ts += tw.topSlope[k] * x[1 + nT + k]; af += xa[1 + k]; as += xa[1 + nT + k]; } t.topPitch = tf * R2D; t.topRoll = -ts * R2D; t.accFA = af; t.accSS = as; s.wave = sea.eta(0, 0, s.t);
    s.gustETA = 0; for (const h of gusts) s.gustETA = Math.max(0, h.t0 - s.t);
  }
  const shp24 = Array.from({ length: nT }, (_, k) => Float64Array.from({ length: 24 }, (_, i) => tw.shape(k, -g.water_depth_m + i / 23 * (g.tower_top_m + g.water_depth_m)))), rest = makeState(beam); kinematics(beam, rest, zN, zN, z3, z3, z3, z3);

  // --- a sensible start: spinning at the speed and pitch the published table asks for ---
  function settle(V) {
    const lamW = Math.max(rt.min_omega_rad_s, Math.min(rt.rated_omega_rad_s, d.control.tsr * V / Rtip)); let p = interp(V, d.control.min_pitch.wind_m_s, d.control.min_pitch.pitch_deg);
    if (V > 9) { const need = rt.rated_torque_Nm / (0.5 * rho * PI * Rtip ** 3 * V * V); let best = p; for (let b = p; b < 40; b += 0.25) { if (cq.at(lamW * Rtip / V, b) <= need) { best = b; break; } best = b; } p = best; }
    const storm = V > rt.cut_out_m_s; x[0] = 0.6; xd[0] = storm ? 0.03 : lamW; if (storm) { p = 90; s.mode = 'feather'; } pit.fill(p * D2R); demand = p; ctl.reset(V, xd[0], storm ? 24 : p); Tgen = storm ? 0 : ctl.torque; for (let b = 0; b < 3; b++) { aero.Wn[b].fill(storm ? 0 : 0.25 * V); }
    for (let k = 0; k < 3; k++) s.pitch[k] = p; uf = V; s.windRotor = V;
  }
  // running states stored by derive.mjs for a row of wind speeds: a start is then a look-up instead of a search. Used only for exactly the machine they were made for
  const tr = pre.trim, useTrim = opts.trim !== false && !opts.elements && !opts.modes && !opts.foundation && !opts.aero && tr && site.V >= tr.V[0] && site.V <= Math.min(rt.cut_out_m_s, tr.V.at(-1));
  settle(site.V); pose(x, pit); let settleSteps = Math.round((opts.settle === undefined ? useTrim ? 0.04 : 8 * d.scale : opts.settle) / dt), Q0 = 0;
  if (useTrim && settleSteps) {
    let j = 1; while (j < tr.V.length - 1 && tr.V[j] < site.V) j++; const f = (site.V - tr.V[j - 1]) / (tr.V[j] - tr.V[j - 1]), A = tr.rows[j - 1], B = tr.rows[j]; let k = 0; const nx = () => { const v = A[k] + f * (B[k] - A[k]); k++; return v; };
    x[0] = 0.6; xd[0] = nx(); demand = nx(); Q0 = nx(); pit.fill(demand * D2R); for (let i = 1; i < nS; i++) x[i] = nx() * (tr.k ? tr.k[(i - 1) % nT] / tw.k[((i - 1) % nT) * (nT + 1)] : 1); for (let b = 0; b < 3; b++) for (let i = 0; i < N; i++) { q[b][i] = nx(); qd[b][i] = nx(); }
    for (const arr of [aero.Wn, aero.Wt, aero.fs]) for (let i = 0; i < nE; i++) { const v = nx(); for (let b = 0; b < 3; b++) arr[b][i] = v; } for (let b = 0; b < 3; b++) { aero.In[b].set(aero.Wn[b]); aero.Qn[b].set(aero.Wn[b]); aero.It[b].set(aero.Wt[b]); aero.Qt[b].set(aero.Wt[b]); } pose(x, pit);
  }
  if (opts.standstill) { x.fill(0); xd.fill(0); x[0] = 0.6; for (const a of [...q, ...qd]) a.fill(0); for (const w of [...aero.Wn, ...aero.Wt]) w.fill(0); s.mode = 'parked'; demand = 90; pit.fill(PI / 2); for (let k = 0; k < 3; k++) s.pitch[k] = 90; Tgen = 0; settleSteps = 0; pose(x, pit); }
  if (settleSteps) { // find the running balance before the clock starts: speed held, heavy damping, no turbulence, induction relaxed straight to its steady value, pitch moved until the air gives rated torque
    const C0 = Float64Array.from(Cb), Ct0 = Float64Array.from(Ct), dyn = aero.dynInflow, w0s = xd[0], hold = s.mode === 'run'; let Qf = Q0, p = demand * D2R; if (!Q0) for (let k = 0; k < N; k++) Cb[k] = 1.4 * Math.sqrt(beam.w2[k]); for (let i = 0; i < nT * nT; i++) Ct[i] *= 80; aero.dynInflow = false; boxGain = 0; settling = true;
    const pMin = interp(site.V, d.control.min_pitch.wind_m_s, d.control.min_pitch.pitch_deg) * D2R, wRated = rt.rated_omega_rad_s;
    for (let i = 0; i < settleSteps || (opts.align && ((x[0] - 0.6) % TAU) > w0s * dt * 1.01); i++) {
      if (hold) { pit.fill(p); pitV.fill(0); pitA.fill(0); demand = p * R2D; Tgen = Math.min(rt.rated_torque_Nm, Math.max(0, Qf)); } step();
      if (hold) { xd[0] = w0s; xa[0] = 0; Qf += (s.torqueAero - Qf) * Math.min(1, dt / 0.5); if (!Q0 && i > 0.15 * settleSteps && (w0s > 0.999 * wRated || p > pMin)) p = Math.max(pMin, p + dt * 0.35 * (Qf / rt.rated_torque_Nm - 1) / Math.max(1, p * R2D / 5)); }
    }
    Cb.set(C0); Ct.set(Ct0); aero.dynInflow = dyn; settling = false; if (hold) { ctl.reset(site.V, w0s, p * R2D); ctl.torque = ctl.Iv = Math.min(rt.rated_torque_Nm, Qf); Tgen = ctl.torque; demand = p * R2D; }
    for (let k = 0; k < 3; k++) s.pitch[k] = pit[k] * R2D; s.t = 0; s.wear.pitchTravel = 0; s.clearance.minEver = s.clearance.minAnywhere = 99; s.clearance.count = 0; s.clearance.lastPass = s.clearance.lastTip = s.clearance.lastAnywhere = 99; publish(); }
  // the numbers derive.mjs stores
  const mean3 = (a, i) => (a[0][i] + a[1][i] + a[2][i]) / 3, trimRow = () => { const o = [xd[0], demand, Tgen]; for (let i = 1; i < nS; i++) o.push(x[i]); for (let b = 0; b < 3; b++) for (let i = 0; i < N; i++) o.push(q[b][i], qd[b][i]); for (const a of [aero.Wn, aero.Wt, aero.fs]) for (let i = 0; i < nE; i++) o.push(mean3(a, i)); return o.map(v => +v.toPrecision(5)); };

  let acc = 0;
  const f1 = tw.freqGuess[0], P1 = rt.rated_rpm / 60, P3 = 3 * rt.min_omega_rad_s / TAU, warnings = [...(d.warnings || [])];
  const P0 = rt.min_omega_rad_s / TAU; if (f1 < 1.1 * P1 && f1 > 0.9 * P0) warnings.push(`The tower swings at ${f1.toFixed(3)} Hz and the rotor turns up to ${P1.toFixed(3)} times a second: any imbalance rings the tower. Make the tower stiffer or lower, or turn slower`); if (f1 > P3 / 1.1 && f1 < 3.3 * P1) warnings.push(`The tower swings at ${f1.toFixed(3)} Hz and the blades pass at ${P3.toFixed(3)} Hz at the lowest speed: every pass can ring the tower`);
  const sim = {
    warnings,
    s, machine: d, beam, towerModel: tw, aero, controller: ctl, dt, sea,
    advance(T) { acc += Math.min(T, 0.25 + (opts.long ? 1e9 : 0)); let k = 0; while (acc >= dt - 1e-12) { step(); acc -= dt; k++; } if (k) publish(); return k; },
    step() { step(); }, publish,
    set(o) { for (const k in o) if (k in tgt && k !== 'seed') tgt[k] = o[k]; if (o.Hs !== undefined || o.Tp !== undefined) { sea = buildSea({ Hs: tgt.Hs, Tp: tgt.Tp, h: g.water_depth_m, dirDeg: tgt.waveDirDeg, seed: site.seed }); sim.sea = sea; } },
    gust({ type = 'EOG', amplitude = 10, duration = 10.5, lead = 12 } = {}) { gusts.push({ type, a: amplitude, T: duration, t0: s.t + lead, k: 1 }); },
    hand(o) { if (o === null) { hand = null; ctl.Ip = pit[0]; } else if (s.mode !== 'broken') { if (hand === null) demand = pit[0] * R2D; hand = o.pitchRate || 0; if (s.mode !== 'run') s.mode = 'run'; } },
    feather() { if (s.mode === 'run') s.mode = 'feather'; hand = null; }, start() { if (s.mode !== 'broken') { s.mode = 'run'; s.gridLost = false; hand = null; ctl.vSlow = Math.min(ctl.vSlow, 20); ctl.stormTimer = -20; ctl.reset(uf, Math.max(0, xd[0]), pit[0] * R2D); ctl.begin(); } }, gridLoss() { s.gridLost = true; if (s.mode === 'run') s.mode = 'feather'; hand = null; },
    gusts, weather: W, towerPoint(z, o) { o[0] = twrFA(z); o[1] = twrSS(z); o[2] = z; return o; },
    bladeFrame(b, sp, out) { // the airfoil's own axes at this moment
      const S = st[b], B = Bm[b], ro = root[b]; let k = 0; while (k < nE - 1 && beam.eta[k + 1] < sp) k++; const f = Math.max(0, Math.min(1, (sp - beam.eta[k]) / (beam.eta[k + 1] - beam.eta[k]))), r = S.r, o9 = 9 * k, R = S.R, X = r[3 * k] + f * (r[3 * k + 3] - r[3 * k]), Y = r[3 * k + 1] + f * (r[3 * k + 4] - r[3 * k + 1]), Z = r[3 * k + 2] + f * (r[3 * k + 5] - r[3 * k + 2]), tws = interp(sp, d.blade.span, d.blade.twist_deg) * D2R, c = Math.cos(tws), n = Math.sin(tws);
      const loc = [[R[o9 + 2], R[o9 + 5], R[o9 + 8]], [n * R[o9] + c * R[o9 + 1], n * R[o9 + 3] + c * R[o9 + 4], n * R[o9 + 6] + c * R[o9 + 7]], [c * R[o9] - n * R[o9 + 1], c * R[o9 + 3] - n * R[o9 + 4], c * R[o9 + 6] - n * R[o9 + 7]]], tow = v => [B[0] * v[0] + B[1] * v[1] + B[2] * v[2], B[3] * v[0] + B[4] * v[1] + B[5] * v[2], B[6] * v[0] + B[7] * v[1] + B[8] * v[2]];
      const p = tow([X, Y, Z]); out = out || {}; out.position = [p[0] + ro[0], p[1] + ro[1], p[2] + ro[2]]; out.tangent = tow(loc[0]); out.chordwise = tow(loc[1]); out.normal = tow(loc[2]); return out; },
    wind(px, py, pz, o = new Float64Array(3)) { // what a leaf at this point would feel: free wind, tower, slowed by the rotor, turning behind it
      windAt(px, py, pz, o, 0, true); const dx = px - apex[0], dy = py - apex[1], dz = pz - apex[2], ax = dx * dw[0] + dy * dw[1] + dz * dw[2], cx = dx - ax * dw[0], cy = dy - ax * dw[1], cz = dz - ax * dw[2], r = Math.sqrt(cx * cx + cy * cy + cz * cz), rr = r / Rtip; if (rr > 3) return o;
      const xi = ax / Rtip, grow = 1 + xi / Math.sqrt(1 + xi * xi), edge = 1 / (1 + Math.exp((rr - 1) * 14)); let i = 0; const eta = Math.max(0, Math.min(0.999, (r - Rh) / g.blade_length_m)); while (i < nE - 1 && beam.eta[i + 1] < eta) i++; let ind = 0, sw = 0; for (let b = 0; b < 3; b++) { ind += aero.Wn[b][i] / 3; sw += aero.Wt[b][i] / 3; }
      const rec = Math.exp(-Math.max(0, xi) / 16), u = -ind * grow * edge * rec; o[0] += u * dw[0]; o[1] += u * dw[1]; o[2] += u * dw[2]; if (xi > 0 && r > 1) { const t = 2 * sw * edge * rec, ex = cx / r, ey = cy / r, ez = cz / r; o[0] += t * (dw[1] * ez - dw[2] * ey); o[1] += t * (dw[2] * ex - dw[0] * ez); o[2] += t * (dw[0] * ey - dw[1] * ex); } return o; },
    makeTurbulence() { if (!box) { boxGain = 0; box = makeBox(); } return box; }, // for a page that must move first: createSim(d, { turbulence: 'later' }), then call this after the first pictures
    // the same in slices: call once per picture with the milliseconds you can spare; true when the wind is ready (it then fades in over 5 s)
    growTurbulence(ms = 3) { if (box) return true; boxParts ||= mannBoxParts(boxOpts); const end = performance.now() + ms; let r; do r = boxParts.next(); while (!r.done && performance.now() < end); if (r.done) { boxGain = 0; box = r.value; boxParts = null; } return r.done; },
    get turbulence() { return box; }, internals: { trimRow, Cb, q, qd, x, xd, st, Bm, root, apex, dw, cq, rigid, beam },
  };
  return sim;
}
