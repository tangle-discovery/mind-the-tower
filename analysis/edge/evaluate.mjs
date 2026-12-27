#!/usr/bin/env node
// Every limit state of one machine, as a utilisation: load times its factor over strength over its factor. 1.0 is the limit.
// Two halves: loads(task) runs one piece of the simulator, assess(machine, pieces) turns the pieces into utilisations.
// usage: node evaluate.mjs <diameter m> [design json] [out.json] [seconds per wind speed] [seed]
// Time step 0.02 s at the reference size and scaled with size, because blade frequencies fall as 1/size. 0.04 s is unstable from 12 m/s up (found the hard way).
import { writeFileSync } from 'node:fs'; import { Worker, isMainThread, parentPort } from 'node:worker_threads'; import { createSim, aeroStamp } from '../../model/sim.js';
import { makeMachine, cap, sectionAt } from './machine.mjs'; import { interp } from '../../model/machine.js';
import { rainflow, steelDamage, laminateDamage, utilisation } from '../life/fatigue/count.mjs';
import { erosionLife } from '../life/erosion/erosion.mjs'; import { sideDamage } from './pile.mjs';
const D2R = Math.PI / 180, wrap = o => o.value, YEAR = 8766 * 3600;
const SEA = [[4, 1.102, 8.515], [6, 1.179, 8.31], [8, 1.316, 8.006], [10, 1.537, 7.651], [12, 1.836, 7.441], [14, 2.188, 7.461], [16, 2.598, 7.643], [18, 3.061, 8.047], [20, 3.617, 8.521], [22, 4.027, 8.987], [24, 4.516, 9.452], [40, 9.686, 16.654], [50, 11.307, 18.505]]; // NREL/TP-5000-75698 table 6-2
const sea = V => { let i = 1; while (i < SEA.length - 1 && SEA[i][0] < V) i++; const f = Math.max(0, Math.min(1, (V - SEA[i - 1][0]) / (SEA[i][0] - SEA[i - 1][0]))); return { Hs: SEA[i - 1][1] + f * (SEA[i][1] - SEA[i - 1][1]), Tp: SEA[i - 1][2] + f * (SEA[i][2] - SEA[i - 1][2]) }; };
const TE_AT = [0.15, 0.2, 0.25, 0.3, 0.4], CAP_AT = [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8], ANG = [0, 30, 60, 90, 120, 150].map(a => a * D2R);

const VS = [4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24], bigMoment = { ultimateRootMoment: 1e15 };
const ntm = (m, V) => m.site.turbulence_Iref * (0.75 * V + 5.6) / V, etm = (m, V) => 2 * m.site.turbulence_Iref * (0.072 * (m.site.weibull_A_m_s * 0.8862 / 2 + 3) * (V / 2 - 4) + 10) / V;
const ratedWind = m => Math.cbrt(m.rating.power_W / 0.95756 / (0.5 * 1.225 * Math.PI * m.geometry.rotor_diameter_m ** 2 / 4 * 0.4616));

// the pieces of work for one machine; each is one simulator run and can go to any worker
export function taskList(D, design, { T = 150, seed = 1, dt = 0.02, seeds = 3, winds = 1 } = {}) { // winds: how many wind seeds for the fatigue runs, seeds: for the rough wind extremes
  const m = makeMachine(D, design), Vr = ratedWind(m), k = { D, design, T, seed, dt: dt * m.scale }, l = Array.from({ length: winds }, (_, j) => VS.map(V => ({ ...k, kind: 'fatigue', V, seed: seed + j }))).flat();
  for (let j = 0; j < seeds; j++) for (const V of [Vr, Vr + 3]) l.push({ ...k, kind: 'etm', V, seed: seed + j, secs: 200 });
  for (const V of [Vr - 2, Vr, Vr + 2]) for (const sign of [1, -1]) l.push({ ...k, kind: 'ecg', V, sign }); // IEC 61400-1 load case 1.4: rated wind and 2 m/s either side
  for (const V of [Vr, Vr + 2, 25]) for (const ph of [0, 2.7, 5.3]) l.push({ ...k, kind: 'eog', V, ph });
  for (const yaw of [0, 8, 30]) l.push({ ...k, kind: 'storm', V: 50, yaw });
  return l;
}
const tables = {};
export function loads(a) {
  const m = makeMachine(a.D, a.design), s = m.scale, key = JSON.stringify([a.D, a.design]); if (tables[key]) m.precomputed = { cq: { ...tables[key], stamp: aeroStamp(m) } };
  const base = site => ({ dt: a.dt, long: true, ...bigMoment, site: { shear: m.site.shear_exponent, yawErrorDeg: 0, seed: a.seed, ...site } }), calmAir = { TI: 0.001 };
  if (['ecg', 'eog', 'etm'].includes(a.kind)) m.limits = { ...m.limits, tower_yield_Pa: 1000 * m.limits.tower_yield_Pa }; // in the gusts the tower stays elastic past yield, so that the size of the overload can be read
  let sim; if (a.kind === 'fatigue') sim = createSim(m, base({ V: a.V, TI: ntm(m, a.V), ...sea(a.V) })); else if (a.kind === 'etm') sim = createSim(m, base({ V: a.V, TI: etm(m, a.V), ...sea(a.V) }));
  else if (a.kind === 'storm') sim = createSim(m, base({ V: a.V, TI: 0.11, ...sea(a.V), yawErrorDeg: a.yaw })); else sim = createSim(m, { ...base({ V: a.V, ...calmAir, ...sea(a.V) }), turbulence: false });
  const dt = sim.dt; // the model never steps longer than it knows to be stable, whatever was asked for
  if (!tables[key] && sim.internals.cq) { const c = sim.internals.cq; tables[key] = { lams: c.lams, pits: c.pits, v: c.v }; }
  const B = sim.beam, N = B.nModes, S = sim.s, el = e => { let k = 0; while (k < B.n - 1 && Math.abs(B.etaMid[k + 1] - e) < Math.abs(B.etaMid[k] - e)) k++; return k; }, teE = TE_AT.map(el), cpE = CAP_AT.map(el);
  const teY = teE.map(e => sectionAt('te_reinf_dist_m', B.etaMid[e], s)), cpY = cpE.map(e => sectionAt('cap_dist_m', B.etaMid[e], s));
  const kap = (b, e) => { const q = sim.internals.q[b]; let kx = 0, ky = 0; for (let k = 0; k < N; k++) { kx += q[k] * B.psi[(e * N + k) * 3]; ky += q[k] * B.psi[(e * N + k) * 3 + 1]; } const c = Math.cos(B.stw[e]), n = Math.sin(B.stw[e]); return [kx * c - ky * n, kx * n + ky * c]; }; // edge, flap curvature in the section's own axes
  const frame = { freq: Array.from(B.freq).slice(0, 7), tower: Array.from(sim.towerModel.freqGuess), zTip: 0, teEta: teE.map(e => B.etaMid[e]), capEta: cpE.map(e => B.etaMid[e]) }; const g = m.geometry; frame.zTip = g.hub_height_m - g.rotor_diameter_m / 2 * Math.cos(10 * D2R); frame.odTip = sim.towerModel.od(frame.zTip); frame.odBase = sim.towerModel.od(g.tower_base_m + 0.1); frame.odMud = sim.towerModel.od(-g.water_depth_m);
  if (a.kind === 'fatigue') {
    for (let i = 0; i < 15 * s / dt; i++) sim.step(); // on top of the simulator's own settling
    const T = a.T * s, r = { V: a.V, T, flap: [[], [], []], edge: [[], [], []], te: teE.map(() => [[], [], []]), cp: cpE.map(() => [[], [], []]), tb: [], mb: [], pit: [], P: [[0, 0], [0, 0], [0, 0]], R: [[0, 0], [0, 0], [0, 0]], revs: 0, nP: 0, power: 0, thrust: 0 }, every = Math.max(1, Math.round(0.12 * s / dt)), Y = wrap(cap.main_bearing.Y), hubW = t => (t * s ** 3 * 1000 - m.masses.hub_kg) * 9.81 * Math.cos(6 * D2R) / 1e6, Y1 = wrap(cap.main_bearing.Y1), cosT = Math.cos(g.tilt_deg * D2R), half = wrap(cap.main_bearing.team_half_spread_m) * s, row = (b, h, W) => ({ a: b.front_m - h, gap: b.rear_m - b.front_m + 2 * h, w: b.hung.reduce((t, q) => t + q.kg, 0) * 9.81 * cosT / 1e6, wx: b.hung.reduce((t, q) => t + q.kg * q.at_m, 0) * 9.81 * cosT / 1e6, W }), lay = [row(m.bearings.reference, 0, hubW(wrap(cap.main_bearing.hub_mass_t_at_ref))), row(m.bearings.drawn, half, m.mass_set === 'as_built' ? 0 : hubW(wrap(cap.main_bearing.hub_mass_t_drawn))), row(m.bearings.drawn, half, hubW(wrap(cap.main_bearing.hub_mass_t_at_ref)))];
    for (let i = 0; i < T / dt; i++) {
      sim.step(); if (i % every) continue;
      for (let b = 0; b < 3; b++) { const o = S.blade[b]; r.flap[b].push(o.rootFlap / 1e6); r.edge[b].push(o.rootEdge / 1e6); teE.forEach((e, j) => r.te[j][b].push(kap(b, e)[0] * teY[j])); cpE.forEach((e, j) => r.cp[j][b].push(kap(b, e)[1] * cpY[j])); }
      r.tb.push(S.loads.towerBaseFA / 1e6); r.mb.push(S.loads.mudlineFA / 1e6); r.pit.push(S.pitch[0]);
      // Bearing forces: the same balance as in model/sim.js, over three layouts at once, with the hub mass each one has to carry (the model's own hub is the 69 t of the reference deck, or the drawn one when the masses are as built: then nothing is added).
      // Two layouts at once: as published (tapered pair in front takes the thrust, spherical behind) and the two tapered rows we drew. Back to back tapered rows act where their contact lines meet the shaft, half the pitch circle outside each row.
      const w = S.omega, q = S.loads, F0 = q.hubFz / 1e6, Ka = Math.abs(q.hubFx) / 1e6; lay.forEach((l, j) => { const Fz = F0 - l.W, z2 = (q.hubMy / 1e6 + l.wx + l.a * (Fz - l.w)) / l.gap, z1 = l.w - Fz - z2, y2 = (l.a * q.hubFy - q.hubMz) / 1e6 / l.gap, y1 = -q.hubFy / 1e6 - y2, R1 = Math.hypot(y1, z1), R2 = Math.hypot(y2, z2);
        const p1 = j ? R1 : Ka > 0.26 * R1 ? 0.67 * R1 + Y * Ka : R1 + Y1 * Ka, p2 = j ? Math.max(R2, 0.4 * R2 + 0.4 * (1.25 * R1 + Ka)) : R2; r.P[j][0] += w * p1 ** (10 / 3); r.P[j][1] += w * p2 ** (10 / 3); r.R[j][0] += R1; r.R[j][1] += R2; });
      r.revs += w; r.nP++; r.power += S.power / 1e6; r.thrust += S.thrust / 1e6; if (S.broken) break;
    }
    r.R = r.R.map(l => l.map(x => x / r.nP)); r.power /= r.nP; r.thrust /= r.nP; r.broken = S.broken ? S.broken.what : null; return { ...a, frame, r };
  }
  // the coherent gust: 15 m/s more in 10 s while the wind turns by 720 / V degrees, both along the same half cosine. The model follows an ordered direction with a lag of 4 s, so the order runs ahead by that much
  let secs = a.secs || 120, turn = null; if (a.kind === 'ecg') { sim.gust({ type: 'ECG', amplitude: 15, duration: 10, lead: 10 + 4 * s + (a.ph || 0) * s }); for (let i = 0; i < (8 + 4 * s + (a.ph || 0) * s) / dt; i++) sim.step(); secs = 40; const all = a.sign * Math.min(180, 720 / a.V); turn = t => { const w = Math.PI / 10, u = Math.max(0, Math.min(10, t - 2)); return all / 2 * (1 - Math.cos(w * u) + 4 * w * Math.sin(w * u)); }; }
  if (a.kind === 'eog') { const s1 = m.site.turbulence_Iref * (0.75 * a.V + 5.6), amp = Math.min(1.35 * (0.8 * 1.4 * 50 - a.V), 3.3 * s1 / (1 + 0.1 * a.D / 42)); sim.gust({ type: 'EOG', amplitude: amp, duration: 10.5, lead: 6 + a.ph * s }); secs = 35; }
  let root = 0, tower = 0, towerZ = 0; const capBy = cpE.map(() => 0); S.clearance.minEver = 99; S.clearance.minAnywhere = 99; for (let i = 0; i < secs / dt; i++) { if (turn && i * dt < 13) sim.set({ yawErrorDeg: turn(i * dt) }); sim.step(); if (S.tower.utilisation > tower) { tower = S.tower.utilisation; towerZ = S.tower.worstZ; } for (let b = 0; b < 3; b++) { root = Math.max(root, Math.hypot(S.blade[b].rootFlap, S.blade[b].rootEdge)); if (i % 3 === 0) cpE.forEach((e, j) => { capBy[j] = Math.max(capBy[j], Math.abs(kap(b, e)[1]) * cpY[j]); }); } if (S.broken) break; }
  return { ...a, frame, gap: S.broken && S.broken.what === 'tower strike' ? 0 : S.clearance.minEver, gapAny: S.clearance.minAnywhere, root: root / 1e6, ...(a.kind === 'storm' ? {} : { tower: 1000 * tower, towerZ }), cap: Math.max(...capBy) * 1e6, capBy: capBy.map(x => x * 1e6), broken: S.broken ? S.broken.what : null };
}

// a small pool: jobs is an array of tasks, answer in the same order
export function pool(jobs, n = 4) { return new Promise((ok, bad) => { const out = Array(jobs.length); let next = 0, done = 0; if (!jobs.length) return ok(out); for (let w = 0; w < Math.min(n, jobs.length); w++) { const W = new Worker(new URL(import.meta.url)), feed = () => { if (next < jobs.length) { const i = next++; W.once('message', r => { out[i] = r; if (++done === jobs.length) ok(out); feed(); }); W.postMessage(jobs[i]); } else W.terminate(); }; W.on('error', bad); feed(); } }); }
if (!isMainThread && parentPort) parentPort.on('message', a => parentPort.postMessage(loads(a)));

// one stud of thread d mm: its endurance curve and the stress in its thread per kN of blade pull on one stud pitch (for M48 stiffness ratios; the pull is spread over the thread area by the caller)
export function studRule(d) { const c = cap.stud, k = wrap(c.size_exponent), sc = wrap(c.detail_category_MPa) * (d > 30 ? (30 / d) ** k : 1) * (d > 72 ? (72 / d) ** 0.25 : 1) / wrap(c.gm), knee = wrap(c.knee_cycles), sn = { a1: Math.log10(2e6) + 3 * Math.log10(sc), m1: 3, knee, m2: 5 };
  sn.a2 = Math.log10(knee) + 5 * (sn.a1 - Math.log10(knee)) / 3; const kb = Math.min(1, Math.max(0.5, 0.5 + 0.5 * Math.log(d / 36) / Math.log(150 / 36))) * wrap(c.bending_counted); return { sn, perkN: wrap(c.pull_MPa_per_kN) + kb * wrap(c.bending_MPa_per_kN), kb }; }
export const counted = new WeakMap(); // cycles already counted for a set of pieces, so that moving a strength does not count them again
// loadFactor moves every load, for lives with loads that are a little wrong
export function assess(D, design, pieces, { mat = {}, only = null, loadFactor: lf = 1 } = {}) {
  const want = (...k) => !only || k.includes(only), ut = (name, g) => want(name) ? utilisation(g) : 0, store = counted.get(pieces) || counted.set(pieces, {}).get(pieces);
  const m = makeMachine(D, design), s = m.scale, g = m.geometry, R = D / 2, fr = pieces[0].frame, bins = pieces.filter(p => p.kind === 'fatigue').map(p => p.r), xs = pieces.filter(p => p.kind !== 'fatigue'), out = { D, scale: s, design, rated_MW: m.rating.power_W / 1e6, blade_t: m.blade.mass_kg / 1000, seconds_per_wind_speed: pieces[0].T, seed: pieces[0].seed };
  const A = m.site.weibull_A_m_s, k = m.site.weibull_k; const Vs = [...new Set(bins.map(r => r.V))], hw = Vs.length > 1 ? (Vs[1] - Vs[0]) / 2 : 1; for (const r of bins) r.w = 1 / bins.filter(q => q.V === r.V).length * ( // several wind seeds share the hours of their wind speed
    Math.exp(-((Math.max(0, r.V - hw) / A) ** k)) - Math.exp(-(((r.V + hw) / A) ** k))) * YEAR * m.life_years / r.T;
  const a10 = (g.cone_deg + g.tilt_deg) * D2R, pre = m.blade.prebend_m.at(-1), c0 = g.overhang_m * Math.cos(g.tilt_deg * D2R) + R * Math.sin(a10) - pre * Math.cos(a10) - fr.odTip / 2; out.free_gap_m = c0; out.blade_freq_Hz = fr.freq; out.tower_freq_Hz = fr.tower[0]; out.broken = pieces.filter(p => p.broken || p.r && p.r.broken).map(p => `${p.kind} ${p.V.toFixed(1)}: ${p.broken || p.r.broken}`);
  const cyc = (f, name) => name && store[name] ? store[name] : store[name || '_'] = bins.map(r => { const c = []; for (const x of f(r)) for (const y of rainflow(x)) c.push([y[0], y[1], y[2] * r.w / f(r).length]); return c; }).flat();
  const U = out.U = {}, life = out.damage = {}, mm = cap.safety, gb = wrap(mm.gm_laminate_fatigue), gs = wrap(mm.gm_laminate_static), lamOf = n => ({ ...cap.laminate[n], ...(mat[n] || {}), gMa: gs, gMb: mat.gMb || gb });
  // trailing edge near the widest chord, strain from edge bending
  const te = fr.teEta.map((eta, j) => { const c = cyc(r => r.te[j], 'te' + j), M = lamOf('glass_uni_te'); return { eta, U: ut('edge_fatigue_trailing_edge', f => laminateDamage(c, M, f)), D: laminateDamage(c, M, lf), max: Math.max(...c.map(x => x[0])) / 2 * 1e6 }; }), w = te.reduce((a, b) => b.U > a.U ? b : a); U.edge_fatigue_trailing_edge = w.U; life.edge_fatigue_trailing_edge = w.D; out.te_worst_eta = w.eta; out.te_strain_amplitude_microstrain = w.max; out.te_by_station = te;
  { const u = fr.capEta.map((e, j) => { const c = cyc(r => r.cp[j], 'cp' + j), M = lamOf('carbon_cap'); return ut('spar_cap_fatigue', f => laminateDamage(c, M, f)); }); U.spar_cap_fatigue = Math.max(...u); { const j = u.indexOf(U.spar_cap_fatigue), c = cyc(r => r.cp[j], 'cp' + j); life.spar_cap_fatigue = laminateDamage(c, lamOf('carbon_cap'), lf); out.cap_worst_eta = fr.capEta[j]; } }
  // root laminate and root studs, round the circle
  const Dr = g.root_diameter_m, n0 = wrap(cap.stud.count_at_ref), EIr = m.blade.EI_edge[0], rosette = a => cyc(r => r.edge.map((x, b) => x.map((v, i) => v * Math.cos(a) + r.flap[b][i] * Math.sin(a))), 'ros' + a.toFixed(3));
  const ros = ANG.map(rosette), lam = lamOf('glass_triax_root');
  life.edge_fatigue_root_laminate = laminateDamage(ros[0], lam, lf * 1e6 * Dr / 2 / EIr); life.fatigue_root_laminate_worst = Math.max(...ros.map(c => laminateDamage(c, lam, lf * 1e6 * Dr / 2 / EIr)));
  U.edge_fatigue_root_laminate = ut('edge_fatigue_root_laminate', f => laminateDamage(ros[0], lam, f * 1e6 * Dr / 2 / EIr)); U.fatigue_root_laminate_worst = Math.max(...ros.map(c => ut('fatigue_root_laminate_worst', f => laminateDamage(c, lam, f * 1e6 * Dr / 2 / EIr))));
  // studs, IEC 61400-6 amendment 1 (2025), 6.7.5.4: pull plus a share of the bending, category 50, knee at 2 million, size factor. "same": size stays M48 and the count grows with the circle. "scaled": the stud grows with the blade.
  const dSt = wrap(cap.stud.thread), As = wrap(cap.stud.stress_area_mm2), stud = (n, d) => { const { sn, perkN } = studRule(d), kf = 1e6 * 4 / (n * Dr * wrap(cap.stud.bolt_circle_over_root)) / 1000 * perkN * (dSt / d) ** 2; if (d === dSt) life.root_studs_same_bolt = Math.max(...ros.map(c => steelDamage(c, sn, lf * kf))); return Math.max(...ros.map(c => ut(d === dSt ? 'root_studs_same_bolt' : 'root_studs_scaled_bolt', f => steelDamage(c, sn, f * kf)))); };
  const nCircle = n0 * (Dr / 5.2); U.root_studs_same_bolt = stud(nCircle, dSt); U.root_studs_scaled_bolt = Math.abs(s - 1) < 1e-9 ? U.root_studs_same_bolt : stud(nCircle / s, dSt * s);
  // tower and pile welds
  const od = z => { const q = m.tower.sections; let i = 1; while (i < q.length - 1 && q[i].z_m < z) i++; return [(z < 0 ? fr.odMud : fr.odBase), q[i].wall_mm / 1000]; }, weld = (series, z, c, lim, gm) => { const [o, t] = od(z), W = Math.PI / 32 * (o ** 4 - (o - 2 * t) ** 4) / o, th = Math.max(1, (t * 1000 / c.tref_mm) ** c.k), kf = th / W * gm, cy = cyc(r => [r[series]], series); return [ut(series === 'tb' ? 'tower_base_weld' : 'pile_weld_mudline', f => steelDamage(cy, c, f * kf) / lim), steelDamage(cy, c, lf * kf)]; };
  [U.tower_base_weld, life.tower_base_weld] = weld('tb', g.tower_base_m + 0.1, cap.weld.tower_D_air, 1, wrap(mm.gm_steel_fatigue)); [U.pile_weld_mudline, life.pile_weld_mudline] = weld('mb', -g.water_depth_m, cap.weld.pile_D_seawater_cp, wrap(cap.weld.damage_limit_pile), 1); // out of reach under water: threefold damage margin instead of a factor on stress
  { const z = cap.pile_side, zeta = (wrap(z.damping_across_the_wind_pct) + (m.design.damper || m.tower.damper ? wrap(z.damping_from_damper_pct) : 0)) / 100, d = sideDamage(m, { zeta, fix: wrap(z.clamped_below_seabed_in_diameters), firm: wrap(z.ground_stiffness), curve: cap.weld.pile_D_seawater_cp, directions: wrap(z.wave_directions_deg_and_share) }); U.pile_weld_side_waves = ut('pile_weld_side_waves', f => d(f) / wrap(cap.weld.damage_limit_pile)); life.pile_weld_side_waves = d(lf); }
  // main bearing: basic rating life
  { const revs = bins.reduce((a, r) => a + r.w * r.T * r.revs / r.nP / 2 / Math.PI, 0), e = 9 / 8; out.revolutions = revs; [['main_bearing_as_published', 'C_MN_at_ref'], ['main_bearing_two_tapered_rows', 'team_C_MN_at_ref'], ['main_bearing_two_tapered_rows_light_hub', 'team_C_MN_at_ref']].filter((_, j) => bins[0].P[j]).forEach(([name, key], j) => { const C = wrap(cap.main_bearing[key]) * s ** wrap(cap.main_bearing.size_exponent), rv = bins.reduce((a, r) => a + r.w * r.revs, 0), P = [0, 1].map(k => (bins.reduce((a, r) => a + r.w * r.P[j][k], 0) / rv) ** 0.3), L = P.map(x => (C / x / lf) ** (10 / 3) * 1e6 / revs * m.life_years), all = L.reduce((a, y) => a + y ** -e, 0) ** (-1 / e); out[name] = { P_MN: P, L10_years: L, both_rows_years: all, C_MN: C }; U[name] = (m.life_years / all) ** 0.3 / lf; life[name] = m.life_years / all; }); }
  // pitch bearing: how it moves
  const Dw = wrap(cap.pitch_bearing.ball_mm_at_ref) * s, Zb = Math.floor(0.9 * Math.PI * Dr * 1000 / Dw), ball = wrap(cap.pitch_bearing.roller_pitch_deg); { let n = 0, small = 0, vsmall = 0, tr = 0, trS = 0; const h = {}; for (const [r, , c] of cyc(r => [r.pit])) { if (r < 0.02) continue; n += c; tr += c * r; if (r < ball) { small += c; trS += c * r; } const b = [0.1, 0.25, 0.5, 1, 2, 4, 8, 90].findIndex(x => r < x); h[b] = (h[b] || 0) + c; } const half2b = 2.8 * s, free = 4 * 30 * half2b / (Dr * 1000) * 180 / Math.PI; let nW = 0, nU = 0, sU = 0, nFcount = 0; const lo = 0.3 * free; for (const [r, , c] of cyc(r => [r.pit])) { if (r >= free) nFcount += c; else if (r >= free / 30) nW += c; if (r >= lo) { nU += c; sU += c * (r - lo); } }
    // a run of minutes holds one or two sweeps this long, so they are not counted but read off the tail: the number above three tenths of that sweep, falling off exponentially with their mean excess
    const nF = nU > 0 && sU > 0 ? nU * Math.exp(-(free - lo) * nU / sU) : 0, ratio = nF > 0 ? nW / nF : NaN;
    out.pitch = { roller_pitch_deg: ball, cycles: n, travel_deg_per_year: 2 * tr / m.life_years, share_of_cycles_below_one_roller_pitch: small / n, share_of_travel_below_one_roller_pitch: trS / tr, sweep_that_renews_grease_deg: free, small_sweeps_per_renewing_sweep: ratio, same_by_counting: nFcount > 0 ? nW / nFcount : null, histogram_edges_deg: [0.1, 0.25, 0.5, 1, 2, 4, 8, 90], histogram: [0, 1, 2, 3, 4, 5, 6, 7].map(i => (h[i] || 0) / n) }; U.pitch_bearing_wear = ratio / wrap(cap.pitch_bearing.small_sweeps_allowed); }

  // ---- extremes ----
  if (!xs.length) return out; // fatigue only, for more wind seeds
  const gf = wrap(mm.gf_extreme), run = xs.filter(x => x.kind !== 'storm'), low = run.reduce((a, b) => b.gap < a.gap ? b : a), calmSide = xs.filter(x => !(x.kind === 'storm' && Math.abs(x.yaw) > 10)), rootX = Math.max(...calmSide.map(x => x.root)) * 1e6, capX = Math.max(...calmSide.map(x => x.cap)) / 1e6, side = xs.find(x => x.kind === 'storm' && Math.abs(x.yaw) > 10); // storm from the side is its own limit: see stability.py
  if (side) { out.storm_from_30_deg = { root_MNm: side.root, cap_microstrain: side.cap }; U.storm_from_the_side_root = gf * side.root * 1e6 * Dr / 2 / EIr / (cap.laminate.glass_triax_root.Rc / gs); }
  out.extremes = xs.map(x => [`${x.kind} ${x.V.toFixed(1)} m/s ${x.kind === 'etm' ? 'seed ' + x.seed : x.kind === 'ecg' ? 'turn ' + x.sign : x.kind === 'eog' ? 'phase ' + x.ph : 'yaw ' + x.yaw}`, +x.gap.toFixed(2), +x.root.toFixed(1), +x.cap.toFixed(0), x.broken || '']); out.smallest_gap_m = low.gap; out.largest_root_moment_MNm = rootX / 1e6; out.rated_wind = ratedWind(m);
  U.tower_clearance = gf * wrap(mm.gm_deflection) * (c0 - low.gap) / c0; U.tower_clearance_no_factors = (c0 - low.gap) / c0;
  U.spar_cap_strain = gf * capX / (cap.laminate.carbon_cap.Rc / wrap(mm.gm_carbon_static)); U.flapwise_ultimate_root = gf * rootX * Dr / 2 / EIr / (cap.laminate.glass_triax_root.Rc / gs);
  // tower shell in the worst gust: stress over yield from the model (weight and bending both ways), a buckling factor for the slenderness of that can from the support designer's hand checks (EN 1993-1-6, bending only, twist left out)
  { const w = run.filter(x => x.tower).reduce((a, b) => b.tower > (a ? a.tower : 0) ? b : a, null); if (w) { const q = m.tower.sections, i = Math.max(1, q.findIndex(c => c.z_m > w.towerZ + 0.02)), dt = q[i].od_m * 1000 / q[i].wall_mm, l = wrap(cap.tower_shell.reduction_by_slenderness), chi = interp(dt, l.map(c => c[0]), l.map(c => c[1])); out.tower_shell = { over_yield: w.tower, at_m: w.towerZ, D_over_t: dt, chi, case: `${w.kind} ${w.V.toFixed(1)} ${w.sign || ''}` }; U.tower_shell_gust = gf * wrap(cap.tower_shell.gm) * w.tower / chi; } }
  { const sa = Math.sin(45 * D2R), Q = gf * 4 * rootX / (Dr * Zb * 2 * sa), Q0 = 58 * Dw * Dw; U.pitch_bearing_static = Q / Q0; out.pitch_bearing_stress_MPa = 4200 * Math.cbrt(Q / Q0); }

  // ---- tower frequency between once and three times a turn ----
  const f1 = out.tower_freq_Hz, p1 = m.rating.rated_omega_rad_s / 2 / Math.PI, p3 = 3 * m.rating.min_omega_rad_s / 2 / Math.PI; out.P1_Hz = p1; out.P3_low_Hz = p3; U.tower_above_1P = p1 * wrap(cap.tower.margin_1P) / f1; U.tower_below_3P = f1 / (p3 * wrap(cap.tower.margin_3P));
  // ---- what does not come from the loads ----
  U.erosion_speed = 0; { const y = erosionLife({ tipSpeed: m.dial.tip_speed_m_s, rotorRadius: R, minTipSpeed: m.rating.min_omega_rad_s * R, stations: [1] }).tipYears; out.erosion_years = y; U.erosion_speed = (wrap(cap.erosion.target_years) / y) ** (1 / 9); }
  { const lift = ((m.masses.nacelle_kg + m.masses.hub_kg) / 1000) * wrap(cap.crane.dynamic_factor), hook = g.hub_height_m + wrap(cap.crane.rigging_above_hub_m) * s - wrap(cap.crane.deck_above_sea_m), best = cap.crane.best_turbine_vessels.value.at(-1); out.crane = { lift_t: lift, hook_m: hook }; U.crane_weight = lift / best.t; U.crane_height = hook / best.hook_above_deck_m; }
  U.root_on_a_road = Dr / wrap(cap.road.max_root_diameter_m);
  out.bins = bins.map(r => ({ V: r.V, power_MW: +r.power.toFixed(2), thrust_MN: +r.thrust.toFixed(3), bearings_MN: r.R.map(l => l.map(x => +x.toFixed(2))) })); return out;
}
if (isMainThread && process.argv[1] && import.meta.url.endsWith(process.argv[1].split('/').pop())) {
  const [, , D = 241.94, des = '{}', file, T = 150, seed = 1] = process.argv, t = performance.now(), jobs = taskList(+D, JSON.parse(des), { T: +T, seed: +seed }), r = assess(+D, JSON.parse(des), await pool(jobs)); r.compute_seconds = Math.round((performance.now() - t) / 1000);
  if (file && file !== '-') writeFileSync(file, JSON.stringify(r, (k, v) => typeof v === 'number' ? +v.toPrecision(5) : v)); else console.log(JSON.stringify(r, null, 1));
}
