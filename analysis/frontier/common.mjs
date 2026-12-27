// Shared by the tests in this folder: the machine, the running model, counting, and one way to write a verdict.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'; import { createHash } from 'node:crypto'; import { fileURLToPath, pathToFileURL } from 'node:url'; import { join, dirname, basename } from 'node:path'; import { tmpdir } from 'node:os';
export { rainflow, del } from '../life/fatigue/count.mjs';
export const HERE = dirname(fileURLToPath(import.meta.url)), ROOT = join(HERE, '../..'), PI = Math.PI, D2R = PI / 180, R2D = 180 / PI, G = 9.80665;
/** QUICK=1 in the environment: the short version of a test, fewer seeds and shorter runs. The result says so. */
export const QUICK = process.env.QUICK === '1';
export const read = f => JSON.parse(readFileSync(join(ROOT, f))), D = read('build/derived.json'), dial = read('machine.json').dial, S = D.scale;
export const f3 = (v, n = 3) => +Number(v).toPrecision(n), mean = a => a.reduce((x, y) => x + y, 0) / a.length, std = a => { const m = mean(a); return Math.sqrt(mean(a.map(v => (v - m) ** 2))); }, amax = a => a.reduce((x, y) => Math.max(x, y), -Infinity), amin = a => a.reduce((x, y) => Math.min(x, y), Infinity);
export const interp = (x, xs, ys) => { if (x <= xs[0]) return ys[0]; for (let i = 1; i < xs.length; i++) if (x <= xs[i]) return ys[i - 1] + (x - xs[i - 1]) / (xs[i] - xs[i - 1]) * (ys[i] - ys[i - 1]); return ys.at(-1); };
/** Normal turbulence of the site, IEC 61400-1: standard deviation = Iref (0.75 V + 5.6). Returned as a share of V. */
export const NTM = V => D.site.turbulence_Iref * (0.75 * V + 5.6) / V;
export const seaAt = V => { const T = [[4, 1.102, 8.515], [8, 1.316, 8.006], [12, 1.836, 7.441], [16, 2.598, 7.643], [20, 3.617, 8.521], [24, 4.516, 9.452], [50, 11.3, 18.5]], x = T.map(r => r[0]); return { Hs: interp(V, x, T.map(r => r[1])), Tp: interp(V, x, T.map(r => r[2])) }; };   // report Table 6-2; last row its 50 year sea
/** Share of the year between two wind speeds at the hub. */
export const share = (a, b) => { const W = v => Math.exp(-((v / D.site.weibull_A_m_s) ** D.site.weibull_k)); return W(a) - W(b); };
/** The team's running model. Three extra handles the page does not need are put in as text: opts.pitchOffset (degrees per blade), opts.windFactor(x, y, z) and opts.noDam (no slowing of the air in front of the tower). It stops if model/sim.js no longer has the lines they hang on.
 * sim.step() refreshes loads, pitch and speed but not s.tower or the blade deflections: call sim.publish() before reading those, or a test sees the first instant for ever. */
export async function model() {
  const dir = pathToFileURL(join(ROOT, 'model') + '/').href; let s = readFileSync(join(ROOT, 'model/sim.js'), 'utf8').replace(/from '\.\//g, `from '${dir}`);
  const put = (a, b) => { if (s.split(a).length !== 2) throw new Error('model/sim.js has changed: cannot find once: ' + a); s = s.replace(a, b); };
  put('wn * wn * (demand * D2R - pit[b])', 'wn * wn * ((demand + (opts.pitchOffset ? opts.pitchOffset[b] : 0)) * D2R - pit[b])');
  put('const yr = W.yaw * D2R;', 'if (opts.windFactor) U *= opts.windFactor(px, py, pz); const yr = W.yaw * D2R;');
  put('if (dam && pz', 'if (dam && !opts.noDam && pz');
  const f = join(tmpdir(), `sim-frontier-${createHash('sha256').update(s).digest('hex').slice(0, 10)}.mjs`); writeFileSync(f, s); return await import(pathToFileURL(f).href);
}
/** Write one verdict. url: import.meta.url of the test. */
export function verdict(url, r) {
  const file = fileURLToPath(url), sha = createHash('sha256').update(readFileSync(file)).digest('hex').slice(0, 12); mkdirSync(join(HERE, 'results'), { recursive: true });
  const o = { id: r.id, verdict: r.verdict, leans: r.leans, number: r.number, unit: r.unit, says: r.says.trim(), why_this_test: r.why_this_test, run: QUICK ? 'short version' : undefined, inputs: r.inputs, assumed: r.assumed || [], missing: r.missing, would_change_it: r.would_change_it, numbers: r.numbers, file: 'analysis/frontier/' + basename(file), dial, script_sha: sha };
  for (const k of ['id', 'verdict', 'says']) if (!o[k]) throw new Error(k + ' is missing'); if (o.verdict === 'cannot say' && !(o.missing && o.would_change_it)) console.log(`  ${o.id}: "cannot say" needs its reason: missing (what the model lacks) and would_change_it (what measurement would settle it)`); writeFileSync(join(HERE, 'results', r.id + '.json'), JSON.stringify(o, (k, v) => typeof v === 'number' && !Number.isInteger(v) ? +v.toPrecision(5) : v, 1) + '\n'); console.log(r.id + ': ' + r.verdict + '. ' + r.says);
}
