#!/usr/bin/env node
// The turning gust with the head free to slip. Called by slip.py:  node analysis/nacelle/yaw/gust.mjs '{"I":..,"C":..,"cases":[{"H":..,"f":..,"c":..}]}'
// Dry friction holds the head until the moment passes H, then rubs at 0.9 H. The wind angle the rotor sees falls by the angle slipped. C is the air damping of the swinging rotor.
import { readFileSync } from 'node:fs'; import { dirname, join } from 'node:path'; import { fileURLToPath } from 'node:url';
const here = dirname(fileURLToPath(import.meta.url)), root = join(here, '../../..'), { createSim } = await import(join(root, 'model/sim.js')), D = JSON.parse(readFileSync(join(root, 'build/derived.json'))), A = JSON.parse(process.argv[2]);
const m = JSON.parse(JSON.stringify(D)); for (const k of ['flap_strain', 'edge_strain', 'root_strain', 'tower_yield_Pa', 'overspeed_ratio']) if (m.limits?.[k]) m.limits[k] *= 1e3; m.rating.cut_out_m_s = 40;
const V0 = D.rating?.rated_wind_m_s ?? 10.7, D2R = Math.PI / 180, out = [];
for (const c of A.cases) for (const sg of [1, -1]) {
  const sim = createSim(m, { long: true, site: { V: V0, TI: 0, shear: .2, yawErrorDeg: 0, Hs: Math.max(.6, .12 * V0 + .2), Tp: 7 }, turbulence: false }), dt = sim.dt; let th = 0, w = 0, path = 0, E = 0, far = 0, wm = 0, n = 0, top = 0, t0 = 0; const trace = [];
  for (let i = 0; i < 90 / dt; i++) { const t = i * dt - 30;
    let V = V0, e = 0, de = 0; if (t >= 5) { const u = Math.min((t - 5) / 10, 1); const f = .5 * (1 - Math.cos(Math.PI * u)), df = u < 1 ? .05 * Math.PI * Math.sin(Math.PI * u) : 0; V = V0 + 15 * (f + 4 * df); e = sg * 720 / V0 * f; de = sg * 720 / V0 * df; }
    if (t >= 5) sim.set({ V, yawErrorDeg: e - th / D2R + 4 * (de - w / D2R) });      // the model follows its weather with a lag of 4 s; this undoes the lag
    sim.step ? sim.step() : sim.advance(dt); if (t < 0) continue;
    const M = c.f * sim.s.loads.yawMoment; top = Math.max(top, Math.abs(M - c.c * A.C * w)); if (w === 0 && Math.abs(M) > c.H) { w = 1e-9 * Math.sign(M); n++; }
    if (w !== 0) { const a = (M - c.c * A.C * w - .9 * c.H * Math.sign(w)) / A.I, w2 = w + a * dt; if (w2 * w <= 0) w = 0; else { w = w2; th += w * dt; path += Math.abs(w * dt); E += .9 * c.H * Math.abs(w * dt); t0 += dt; far = Math.max(far, Math.abs(th)); wm = Math.max(wm, Math.abs(w)); } }
    if (i % Math.round(.1 / dt) === 0) trace.push([+(M / 1e6).toFixed(1), +(th / D2R).toFixed(2)]); }
  out.push({ ...c, side: sg > 0 ? 'left' : 'right', slips: n, turned_deg: +(th / D2R).toFixed(2), farthest_deg: +(far / D2R).toFixed(2), path_deg: +(path / D2R).toFixed(2), seconds: +t0.toFixed(2), fastest_deg_s: +(wm / D2R).toFixed(2), heat_MJ: +(E / 1e6).toFixed(2), wind_moment_max_MNm: +(top / 1e6).toFixed(1), trace: c.keep ? trace : undefined }); }
console.log(JSON.stringify(out));
