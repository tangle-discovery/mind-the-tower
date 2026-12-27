#!/usr/bin/env node
// One saved machine to its utilisations, as they are and with every uncertain input at both ends. One process a machine, so several can run side by side; what is judged is kept and only done again when the runs or the rules change.
// usage: node judge.mjs <folder with raw pieces> [how many at once, 3]      writes <folder>/judged/<name>.json, which results.mjs reads
import { readFileSync, writeFileSync, readdirSync, mkdirSync, statSync, existsSync } from 'node:fs'; import { createHash } from 'node:crypto'; import { spawn } from 'node:child_process'; import { fileURLToPath } from 'node:url';
import { assess } from './evaluate.mjs'; import { RANGE } from './ranges.mjs';
const ROWS = 'main_bearing_two_tapered_rows', LIGHT = ROWS + '_light_hub', me = fileURLToPath(import.meta.url), at = p => new URL(p, import.meta.url), [, , dir, n = '3', one] = process.argv;
const rules = createHash('sha256').update(['evaluate.mjs', 'ranges.mjs', 'machine.mjs', 'pile.mjs', 'capacity.json', 'judge.mjs', '../../build/derived.json'].map(f => readFileSync(at(f))).join()).digest('hex').slice(0, 12);
if (one) {
  const p = JSON.parse(readFileSync(`${dir}/${one}`)), U = assess(p.D, p.design, p.pieces, { only: null }).U, R = {};
  if (/^(same|drawn)_/.test(one)) for (const k of [...Object.keys(RANGE), LIGHT]) R[k] = Object.fromEntries((RANGE[k] || RANGE[ROWS]).map(([name, f]) => { const undo = f(), u = assess(p.D, p.design, p.pieces, { only: k }).U[k]; undo(); return [name, u]; }));
  writeFileSync(`${dir}/judged/${one}`, JSON.stringify({ rules, runs: statSync(`${dir}/${one}`).mtimeMs, D: p.D, design: p.design, U, R }));
} else {
  mkdirSync(`${dir}/judged`, { recursive: true }); const fresh = f => { const o = `${dir}/judged/${f}`; if (!existsSync(o)) return false; const j = JSON.parse(readFileSync(o)); return j.rules === rules && j.runs === statSync(`${dir}/${f}`).mtimeMs; };
  const todo = readdirSync(dir).filter(f => /^(same|drawn|redesigned|drawnredesigned|corrected|seeds)_.*json$/.test(f) && !fresh(f)), run = async () => { for (let f; (f = todo.shift());) await new Promise((ok, no) => spawn(process.execPath, [me, dir, n, f], { stdio: 'inherit' }).on('exit', c => c ? no(new Error(f + ' could not be judged')) : (console.log('judged', f), ok()))); };
  await Promise.all(Array.from({ length: +n }, run));
}
