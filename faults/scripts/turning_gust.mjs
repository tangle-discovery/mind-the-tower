// The gust that turns (IEC extreme coherent gust: 15 m/s more in 10 s while the wind turns 720/V degrees) at winds and moments the page did not try. Smallest gap between any blade and the tower.
// REPO=<checkout> node turning_gust.mjs [winds, comma separated]
import { readFileSync } from 'node:fs'; import { fileURLToPath } from 'node:url'; import { dirname, join } from 'node:path';
const root = process.env.REPO || join(dirname(fileURLToPath(import.meta.url)), '../..'); const { createSim } = await import(join(root, 'model/sim.js')); const d = JSON.parse(readFileSync(join(root, 'build/derived.json')));
let all = []; for (const V of (process.argv[2] || '9.66,10.66,11.66,12.66,13.66').split(',').map(Number)) for (const sign of [1, -1]) { const g = []; for (const ph of [0, 2, 4, 6]) {
  const sim = createSim(d, { site: { V, TI: 0, shear: 0.2, Hs: 0.01 }, turbulence: false, settle: 40 }), s = sim.s; let lo = 99, at = 0; const t0 = s.t; const go = T => { for (let i = 0; i < T / sim.dt; i++) { sim.step(); if (s.clearance.anywhere < lo) { lo = s.clearance.anywhere; at = s.t - t0; } } };
  sim.gust({ type: 'ECG', amplitude: 15, duration: 10, lead: 14 + ph }); go(12 + ph); sim.set({ yawErrorDeg: sign * Math.min(180, 720 / V) }); go(40); g.push(lo.toFixed(2) + (s.broken ? '*' : '')); all.push([lo, V, sign, ph, at, s.broken?.what || '']); }
  console.log(`${V} m/s, turn ${sign > 0 ? '+' : '-'}: gap ${g.join('  ')} m (four moments)`); }
all.sort((a, b) => a[0] - b[0]); console.log('smallest', all[0].slice(0, 5).map(x => +x.toFixed(2)).join(' '), all[0][5]);
