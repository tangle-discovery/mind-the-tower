// Smallest gap between blade and tower against mean wind, turbulence class B (Iref 0.14, IEC 61400-1 normal turbulence: sigma = 0.14 (0.75 V + 5.6)).
// Ten minute runs after a 60 s lead in, six per wind with the controller on, three per wind with a frozen pitch. Ways of running:
//   on      the controller works; above 25 m/s it feathers and idles
//   fine    the pitch is frozen at 0 deg at 10 m/s and the wind then rises 0.1 m/s each second to its mean; generator torque still controlled
//   stuck   the pitch is frozen at the angle that the mean wind calls for (a drive that stopped where it was)
//   fine_rot, stuck_rot   the same two with Snel's correction for turning blades in the section data (model/aero.js), as the other end of a band for the stalled blade
//   more, as_built   controller on at one mean wind only (name it as the last argument): eighteen more seeds, to see how the smallest gap goes down with the number of runs; six seeds with the weights of build/masses.json
//   on_instant       as on, with a pitch drive that follows its order at once, which is what the published controller file and OpenFAST do
// del_*: fore-aft bending moment at the tower base, the mudline and the tower top, turned into one swing repeated once a second for the ten minutes that does the same harm (rainflow count, slope 4). IEC 61400-1 annex H calls it the damage equivalent load
// Usage: node gap_sweep.mjs <way> <part> <parts> [wind]   writes gap_sweep/<way>_<part>.csv ; node gap_sweep.mjs join  writes gap_sweep.csv and gap_seeds.csv
import { readFileSync, writeFileSync, mkdirSync, readdirSync } from 'node:fs'; import { dirname, join } from 'node:path'; import { fileURLToPath } from 'node:url'; import { createSim } from '../model/sim.js';
const here = dirname(fileURLToPath(import.meta.url)), dir = join(here, 'gap_sweep'), main = process.argv[1] === fileURLToPath(import.meta.url), [, , name, part = 0, parts = 1, only] = main ? process.argv : [], one = /^(more|as_built|on_instant)$/.test(name), way = one ? 'on' : (name || '').replace('_rot', ''), rot = /_rot/.test(name); 
// the weather of one run, also used by model/headlines.mjs to repeat one
export const TIMING = { lead: 60, length: 600 };
export function weatherOf(way, V, seed, V0 = V) { const nx = 1024, Hs = V > 25 ? Math.min(11.3, 4.5 + (V - 24) * 0.26) : interpHs(V), Tp = V > 25 ? Math.min(18.5, 9.5 + (V - 24) * 0.35) : 8.2; return { site: { V: V0, TI: 0.14 * (0.75 * V + 5.6) / V, seed, Hs, Tp }, box: { nx, dx: Math.max(4, V * 720 / nx) } }; }
if (main) {
mkdirSync(dir, { recursive: true });
const head = 'way,wind_m_s,seed,min_gap_tip_m,min_gap_anywhere_m,t_min_s,mean_rpm,max_rpm,max_strain_use,max_tower_use,end_mode,broke_at_s,broke_what,wind_at_break_m_s,del_base_MNm,del_mudline_MNm,del_top_MNm';
if (way === 'join') {
  const rows = readdirSync(dir).filter(f => f.endsWith('.csv')).flatMap(f => readFileSync(join(dir, f), 'utf8').trim().split('\n').slice(1).map(l => l.split(','))), key = {}; for (const r of rows) (key[r[0] + ',' + r[1]] ||= []).push(r);
  const out = ['way,wind_m_s,runs,min_gap_tip_m,median_of_run_minima_tip_m,min_gap_anywhere_m,runs_broken,first_break'];
  for (const [k, a] of Object.entries(key).sort((p, q) => p[0].split(',')[0].localeCompare(q[0].split(',')[0]) || p[0].split(',')[1] - q[0].split(',')[1])) { const t = a.map(r => +r[3]).sort((x, y) => x - y), br = a.filter(r => r[12]); out.push([k, a.length, t[0].toFixed(2), ((t[(t.length - 1) >> 1] + t[t.length >> 1]) / 2).toFixed(2), Math.min(...a.map(r => +r[4])).toFixed(2), br.length, br.length ? br.map(r => r[12]).sort()[0] : ''].join(',')); }
  writeFileSync(join(here, 'gap_sweep.csv'), out.join('\n') + '\n'); console.log(out.join('\n'));
  // how far does the smallest gap still fall with more runs? All runs on file at the one wind, every group of n drawn 20000 times
  const more = rows.filter(r => r[0] === 'more'); if (more.length) { const V = more[0][1], g = rows.filter(r => (r[0] === 'more' || r[0] === 'on') && r[1] === V).map(r => +r[3]), so = ['wind_m_s,runs_in_group,hours_of_wind,smallest_gap_mean_m,smallest_gap_low_5_pct_m,smallest_gap_high_5_pct_m']; let z = 12345; const rnd = () => (z = (z * 1103515245 + 12345) % 2147483648) / 2147483648;
    for (const n of [1, 2, 3, 6, 12, g.length]) { const m = []; for (let i = 0; i < 20000; i++) { const a = g.slice(); let lo = 99; for (let k = 0; k < n; k++) { const j = k + Math.floor(rnd() * (a.length - k)); [a[k], a[j]] = [a[j], a[k]]; lo = Math.min(lo, a[k]); } m.push(lo); } m.sort((a, b) => a - b); so.push([V, n, (n / 6).toFixed(2), (m.reduce((a, b) => a + b) / m.length).toFixed(2), m[1000].toFixed(2), m[19000].toFixed(2)].join(',')); } writeFileSync(join(here, 'gap_seeds.csv'), so.join('\n') + '\n'); console.log(so.join('\n')); }
  process.exit();
}
const d = JSON.parse(readFileSync(join(here, '../build/derived.json'))), winds = one ? only.split('+').map(Number) : rot ? [10.7, 11.5, 12, 13, 14, 16, 18, 20, 24] : way === 'on' ? [10, 10.7, 11.5, 12, 9, 13, 14, 50, 8, 40, 24, 33, 20, 28, 16, 7, 5, 3, 18, 22] : [7, 9, 10, 10.7, 11.5, 12, 13, 14, 16, 18, 20, 24], seeds = name === 'more' ? Array.from({ length: 18 }, (_, i) => i + 7) : way === 'on' ? [1, 2, 3, 4, 5, 6] : [1, 2, 3], jobs = winds.flatMap(V => seeds.map(seed => [V, seed])).filter((_, i) => i % parts === +part), out = [head];
for (const [V, seed] of jobs) {
  const V0 = way === 'fine' ? Math.min(V, 10) : V, sim = createSim(d, { ...weatherOf(way, V, seed, V0), aero: rot ? { rotation: 'snel' } : undefined, masses: name === 'as_built' ? 'as_built' : undefined, pitch_drive: name === 'on_instant' ? 'instant' : 'lag' }), s = sim.s; if (way !== 'on') sim.hand({ pitchRate: 0 });
  let g = 99, ga = 99, tm = 0, n = 0, w = 0, wm = 0, su = 0, tu = 0, bt = '', bw = '', vb = '', H = [[], [], []], every = Math.round(0.1 / sim.dt); const lead = way === 'fine' ? TIMING.lead + Math.max(0, V - V0) * 10 : TIMING.lead;
  for (let i = 0; i < Math.round((lead + TIMING.length) / sim.dt); i++) {
    if (way === 'fine' && V > V0 && i % 50 === 0) sim.set({ V: Math.min(V, V0 + s.t * 0.1) }); sim.step();
    if (s.broken) { bt = s.t.toFixed(1); bw = s.broken.what; vb = sim.weather.V.toFixed(1); break; }
    if (s.t < lead && way !== 'fine') continue; if (s.clearance.now < g) { g = s.clearance.now; tm = s.t; } if (s.clearance.anywhere < ga) ga = s.clearance.anywhere; n++; if (i % every === 0) { const L = s.loads; H[0].push(L.towerBaseFA); H[1].push(L.mudlineFA); H[2].push(L.towerTopFA); } w += s.rpm; wm = Math.max(wm, s.rpm); for (const b of s.blade) su = Math.max(su, b.utilisation); tu = Math.max(tu, s.tower.utilisation);
  }
  out.push([name, V, seed, g.toFixed(2), ga.toFixed(2), tm.toFixed(1), (w / Math.max(1, n)).toFixed(2), wm.toFixed(2), su.toFixed(3), tu.toFixed(3), s.mode, bt, bw, vb, ...H.map(h => bt ? '' : (del(h, 4, TIMING.length) / 1e6).toFixed(2))].join(',')); writeFileSync(join(dir, `${name}_${part}.csv`), out.join('\n') + '\n');
}
}
function interpHs(V) { const t = [[4, 1.102], [6, 1.179], [8, 1.316], [10, 1.537], [12, 1.836], [14, 2.188], [16, 2.598], [18, 3.061], [20, 3.617], [22, 4.027], [24, 4.516]]; /* report table 6-2 */ if (V <= 4) return 1.1; for (let i = 1; i < t.length; i++) if (V <= t[i][0]) return t[i - 1][1] + (V - t[i - 1][0]) / 2 * (t[i][1] - t[i - 1][1]); return 4.5; }
// rainflow count by the four point rule, half cycles for what is left over; the swing that does the same harm once a second for T seconds
export function del(h, m, T) { const p = []; for (let i = 0; i < h.length; i++) { while (p.length > 1 && (p[p.length - 1] - p[p.length - 2]) * (h[i] - p[p.length - 1]) >= 0) p.pop(); p.push(h[i]); } let sum = 0; const st = [];
  for (const v of p) { st.push(v); while (st.length > 3) { const [a, b, c, d] = st.slice(-4), r = Math.abs(c - b); if (r <= Math.abs(b - a) && r <= Math.abs(d - c)) { sum += r ** m; st.splice(-3, 2); } else break; } } for (let i = 1; i < st.length; i++) sum += 0.5 * Math.abs(st[i] - st[i - 1]) ** m; return (sum / T) ** (1 / m); }
