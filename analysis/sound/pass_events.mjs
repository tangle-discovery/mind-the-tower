// What is left to hear when the ride slows time: how many single drops and creaks a second stand above the hiss, at the tip, above 300 Hz (what a phone can play).
// node analysis/sound/pass_events.mjs   writes pass_events.json
import { writeFileSync } from 'node:fs'; import { dirname, join } from 'node:path'; import { fileURLToPath } from 'node:url'; import { render } from './render.mjs';
const out = { what: 'tip, 11.2 m/s, rain 6 mm/h unless said; loudest sample of every 10 ms above 300 Hz, floor = its median; an event starts when it passes the floor by so many dB', runs: [] };
for (const [slow, rain, seed] of [[1, 6, 4], [.1, 6, 4], [.05, 6, 4], [.05, 6, 5], [.05, 1, 4], [.05, 0, 4]]) { const r = render('tip', { sec: 14, slow, rain, seed, V: 11.2, warm: 6 }), k = Math.exp(-2 * Math.PI * 300 / 48000), q = []; let l = 0, y = 0, l2 = 0, y2 = 0, m = 0;
  for (let i = 0; i < r.L.length; i++) { const x = (r.L[i] + r.R[i]) / 2; y = k * (y + x - l); l = x; y2 = k * (y2 + y - l2); l2 = y; m = Math.max(m, Math.abs(y2)); if (i % 480 === 479) { if (i > 48000) q.push(m); m = 0; } }
  const med = [...q].sort((a, b) => a - b)[q.length >> 1], count = d => { let n = 0, was = false; for (const v of q) { const on = v > med * 10 ** (d / 20); if (on && !was) n++; was = on; } return +(n / q.length * 100).toFixed(2); };
  out.runs.push({ slow, rain_mm_h: rain, seed, floor: +med.toFixed(4), events_per_second: { over_6_dB: count(6), over_10_dB: count(10), over_16_dB: count(16) }, drops_a_second_on_the_last_blade_metre: Math.round(r.brain.info.drops || 0) }); }
writeFileSync(join(dirname(fileURLToPath(import.meta.url)), 'pass_events.json'), JSON.stringify(out, null, 1)); for (const r of out.runs) console.log(JSON.stringify(r));
