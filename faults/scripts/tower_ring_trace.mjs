#!/usr/bin/env node
// The published tower at the ring at 119 m (20.8 mm wall) in the gust that turns, second by second: what bends it, which way, and when.
// Own bookkeeping: the moment at any height from the loads the model gives at the tower top cut and the foot, and the stress the model reports.
// usage: node tower_ring_trace.mjs [V] [sign] [thrust off after s]
import { createSim } from '../../model/sim.js'; import { makeMachine } from '../../analysis/edge/machine.mjs';
const V = +(process.argv[2] || 10.6), sign = +(process.argv[3] || 1), m = makeMachine(241.94, {}); m.limits = { ...m.limits, tower_yield_Pa: 1000 * m.limits.tower_yield_Pa };
const sim = createSim(m, { dt: 0.02, long: true, ultimateRootMoment: 1e15, turbulence: false, site: { shear: m.site.shear_exponent, yawErrorDeg: 0, seed: 1, V, TI: 0.001, Hs: 1.6, Tp: 7.6 } }), S = sim.s;
sim.gust({ type: 'ECG', amplitude: 15, duration: 10, lead: 14 }); for (let i = 0; i < 12 / sim.dt; i++) sim.step();
const all = sign * Math.min(180, 720 / V), w = Math.PI / 10, turn = t => { const u = Math.max(0, Math.min(10, t - 2)); return all / 2 * (1 - Math.cos(w * u) + 4 * w * Math.sin(w * u)); };
const Z = [15, 28, 41, 54, 67, 80, 93, 106, 119, 132, 144], env = Z.map(() => [0, 0]); // largest moment at each height, top and foot of the same second
let best = [0]; console.log('t, wind, yaw error, pitch, rpm, thrust MN, tower top fore-aft and side MNm, foot fore-aft and side MNm, worst stress MPa at m');
for (let i = 0; i < 40 / sim.dt; i++) { const t = i * sim.dt; if (t < 13) sim.set({ yawErrorDeg: turn(t) }); sim.step(); const L = S.loads; Z.forEach((z, k) => { const f = (z - 15) / 129.4, a = L.towerBaseFA + f * (L.towerTopFA - L.towerBaseFA), b = L.towerBaseSS + f * (L.towerTopSS - L.towerBaseSS), M = Math.hypot(a, b) / 1e6; if (M > env[k][0]) env[k] = [M, t]; }); const st = S.tower.utilisation * m.limits.tower_yield_Pa / 1e6; const row = [t.toFixed(1), S.wind?.hub?.toFixed?.(1) ?? '', (S.yawErrorDeg ?? S.yawError ?? 0).toFixed?.(0) ?? '', S.pitch[0].toFixed(1), (S.omega * 30 / Math.PI).toFixed(2), (S.thrust / 1e6).toFixed(2), (L.towerTopFA / 1e6).toFixed(0), (L.towerTopSS / 1e6).toFixed(0), (L.towerBaseFA / 1e6).toFixed(0), (L.towerBaseSS / 1e6).toFixed(0), st.toFixed(0), S.tower.worstZ.toFixed(0)]; if (st > best[0]) best = [st, row]; if (i % Math.round(1 / sim.dt) === 0) console.log(row.join('  ')); }
console.log('worst', best[1].join('  '));
console.log('envelope MNm by height: ' + Z.map((z, k) => `${z} m ${env[k][0].toFixed(0)} (${env[k][1].toFixed(0)} s)`).join(', '));
