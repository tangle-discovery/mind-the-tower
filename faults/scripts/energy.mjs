// Energy and balance checks of the running model, from outside.
// 1 near vacuum, no generator, no damping: a spinning, swinging machine must keep its energy (speed must not drift except by gravity's own swing)
// 2 power taken from the air against the thrust's momentum: P <= T U (1-a), CP <= 16/27, over the whole wind range, with the wind turned
import { readFileSync } from 'node:fs'; import { fileURLToPath } from 'node:url'; import { dirname, join } from 'node:path';
const root = process.env.REPO || join(dirname(fileURLToPath(import.meta.url)), '../..'); const { createSim } = await import(join(root, 'model/sim.js'));
const d0 = JSON.parse(readFileSync(join(root, 'build/derived.json')));
for (const [lab, o] of [['dt 0.02', {}], ['dt 0.01', { dt: 0.01 }], ['dt 0.005', { dt: 0.005 }], ['12 shapes', { modes: 12 }]]) {
  const d = structuredClone(d0); d.site.air_density_kg_m3 = 1e-9; delete d.precomputed; d.geometry.cone_deg = 4;
  const sim = createSim(d, { turbulence: false, settle: 0, bladeDamping: 1e-9, towerDamping: 1e-9, ...o, site: { V: 10, shear: 0, Hs: 0.0001 } }), s = sim.s; sim.gridLoss(); sim.hand({ pitchRate: 0 });
  const TAU = 2 * Math.PI, rows = []; let last = 0, n = 0, sum = 0, tmin = 1e9, tmax = -1e9; for (let i = 0; i < 400 / sim.dt; i++) { sim.step(); sim.publish(); sum += s.omega; n++; const b = s.blade[0]; tmin = Math.min(tmin, b.tipIP); tmax = Math.max(tmax, b.tipIP); if (s.t - last >= 80) { rows.push(`${(sum / n * 30 / Math.PI).toFixed(5)} rpm, tip in plane ${tmin.toFixed(2)}..${tmax.toFixed(2)}`); last = s.t; sum = n = 0; tmin = 1e9; tmax = -1e9; } }
  console.log('vacuum', lab.padEnd(10), rows.join(' | '), 'mode', s.mode, 'Tgen', s.torqueGen);
}
const A = Math.PI * 120.97 ** 2;
for (const [V, yaw] of [[3, 0], [4, 0], [6, 0], [9, 0], [12, 0], [20, 0], [9, 20], [9, 40], [9, 60], [12, 90]]) { const sim = createSim(d0, { turbulence: false, settle: 8, site: { V, yawErrorDeg: yaw, shear: 0, Hs: 0.01 } }), s = sim.s; for (let i = 0; i < 60 / sim.dt; i++) sim.step(); let P = 0, T = 0, n = 0; for (let i = 0; i < 24 / sim.dt; i++) { sim.step(); P += s.powerAero; T += s.thrust; n++; } P /= n; T /= n; const Un = V * Math.cos(yaw * Math.PI / 180), ct = T / (0.6125 * A * V * V), cp = P / (0.6125 * A * V ** 3), a = (1 - Math.sqrt(Math.max(0, 1 - T / (0.6125 * A * Un * Un)))) / 2; console.log(`V ${V} yaw ${yaw}: rpm ${s.rpm.toFixed(2)} P ${(P / 1e6).toFixed(2)} MW T ${(T / 1e6).toFixed(3)} MN CT ${ct.toFixed(3)} CP ${cp.toFixed(3)} P/(T U(1-a)) ${(P / (T * Un * (1 - a))).toFixed(3)} cos3 CP ${(0.478 * Math.cos(yaw * Math.PI / 180) ** 3).toFixed(3)} electric ${(s.power / 1e6).toFixed(2)}`); }
