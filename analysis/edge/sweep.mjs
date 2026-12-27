#!/usr/bin/env node
// Many machines, one after the other, each spread over a pool of workers and written as soon as it is done.
// usage: node sweep.mjs <name> '<[[D, {design}, seed, "fatigue" to leave the gusts out, or another kind of piece alone], ...]>' [seconds per wind speed] [folder for the raw pieces, outside the repository] [workers] [wind seeds in one set]
import { writeFileSync } from 'node:fs'; import { taskList, pool, assess } from './evaluate.mjs';
const [, , name, list, T = 150, raw, workers = 4, winds = 1] = process.argv, cases = JSON.parse(list), short = (k, v) => typeof v === 'number' ? +v.toPrecision(5) : v, out = [];
for (const [D, des = {}, seed = 1, kind = null] of cases) {
  const t = performance.now(); try { const p = await pool(taskList(D, des, { T: +T, seed, winds: +winds }).filter(t => !kind || t.kind === kind), +workers), n = out.length + 1; if (raw) writeFileSync(`${raw}/${name}_${D}_${n}.json`, JSON.stringify({ D, design: des, pieces: p }, short)); const r = p.some(x => x.kind === 'fatigue') ? assess(D, des, p) : { D, design: des, only: kind }; out.push(r); writeFileSync(new URL(`./runs/${name}.json`, import.meta.url), '[' + out.map(r => JSON.stringify(r, short)).join(',\n') + ']\n'); console.log(D, JSON.stringify(des), 'seed', seed, Math.round((performance.now() - t) / 1000), 's', (r.broken || []).join('; ')); } catch (e) { console.log(D, JSON.stringify(des), 'FAILED', e.message); }
}
console.log('done');
