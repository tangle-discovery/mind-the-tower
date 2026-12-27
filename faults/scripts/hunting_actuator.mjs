// Does the running model still hunt at a steady 12 m/s when the pitch drive follows at once? The published controller file has its drive model switched off (PA_Mode 0); ours has a 3.14 rad/s lag always on.
// REPO=<checkout> node hunting_actuator.mjs   Works on a copy of sim.js text in memory: only the number 3.14 of the drive changes.
import { readFileSync, writeFileSync, rmSync } from 'node:fs'; import { fileURLToPath } from 'node:url'; import { dirname, join } from 'node:path';
const root = process.env.REPO || join(dirname(fileURLToPath(import.meta.url)), '../..'), d0 = JSON.parse(readFileSync(join(root, 'build/derived.json')));
const src = readFileSync(join(root, 'model/sim.js'), 'utf8'), key = 'Math.max(d.control.pitch_act_rad_s, 3.14)'; if (!src.includes(key)) throw new Error('sim.js has moved: the drive line is not where it was');
const tmp = join(root, 'model/_skeptic_sim.js'); if (!process.env.REPO) throw new Error('give REPO=<a copy of the repo>, this writes a file beside sim.js'); writeFileSync(tmp, src.replace(key, '(d.control.actTest || 3.14)'));
const { createSim } = await import(tmp); rmSync(tmp);
for (const [act, g, V] of [[3.14, 1, 12], [6.28, 1, 12], [20, 1, 12], [20, 1.15, 12], [20, 1.3, 12]]) { const d = structuredClone(d0); d.control.actTest = act; for (const q of ['pitch_kp_s', 'pitch_ki']) d.control[q].values = d.control[q].values.map(v => v * g);
  const sim = createSim(d, { site: { V, TI: 0, shear: 0, Hs: 0.01, Tp: 8 }, turbulence: false, trim: false, dt: 0.01 }), s = sim.s; let a = [99, -99], b = [99, -99]; while (s.t < 300) { sim.step(); if (s.t > 220) { a = [Math.min(a[0], s.pitch[0]), Math.max(a[1], s.pitch[0])]; b = [Math.min(b[0], s.rpm), Math.max(b[1], s.rpm)]; } }
  console.log(`drive ${act} rad/s, gains x ${g}, ${V} m/s: pitch ${a[0].toFixed(2)} to ${a[1].toFixed(2)} deg, speed ${b[0].toFixed(3)} to ${b[1].toFixed(3)} rpm`); }
