// Flat calm: does the machine still have numbers with Hs 0? REPO=<checkout> node calm_sea.mjs
import { readFileSync } from 'node:fs'; import { fileURLToPath } from 'node:url'; import { dirname, join } from 'node:path';
const root = process.env.REPO || join(dirname(fileURLToPath(import.meta.url)), '../..'); const { createSim } = await import(join(root, 'model/sim.js')); const d = JSON.parse(readFileSync(join(root, 'build/derived.json')));
const sim = createSim(d, { site: { V: 9, Hs: 0 }, turbulence: false, settle: 5 }); for (let i = 0; i < 1000; i++) sim.step(); sim.publish?.(); const s = sim.s; console.log('rpm', s.rpm, 'MW', s.power / 1e6, 'tip', s.blade[0].tipOOP, [s.rpm, s.power, s.blade[0].tipOOP].every(Number.isFinite) ? 'numbers' : 'NOT A NUMBER');
