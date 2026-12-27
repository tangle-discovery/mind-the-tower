// Sets the dials in machine.json for ./another.sh, and prints how the new machine compares with the reference afterwards.
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
const F = new URL('../machine.json', import.meta.url), M = JSON.parse(readFileSync(F)), args = process.argv.slice(2);
const REF = { rotor_diameter_m: 241.94, rated_power_MW: 15, tip_speed_m_s: 95, hub_height_m: 150, water_depth_m: 30 }, REFSITE = { weibull_A_m_s: 9.767, weibull_k: 2.12 };
const RANGE = { rotor_diameter_m: [20, 340], rated_power_MW: [0.05, 40], tip_speed_m_s: [40, 120], hub_height_m: [15, 220], water_depth_m: [0, 60], weibull_A_m_s: [3, 16], weibull_k: [1.2, 4], turbulence_Iref: [0.05, 0.25], shear_exponent: [0, 0.4], air_density_kg_m3: [0.9, 1.4], Vref_m_s: [30, 80], Hs_at_mean_m: [0, 6], Tp_at_mean_s: [3, 16] };
const die = m => { console.error(m); process.exit(2); };
if (args.includes('--verdict')) {
  const H = JSON.parse(readFileSync(new URL('../build/headlines.json', import.meta.url))).numbers, E = new URL('../validation/headlines.reference.json', import.meta.url), R = existsSync(E) ? JSON.parse(readFileSync(E)).numbers : {};
  console.log('\n' + 'number'.padEnd(34) + 'this machine'.padStart(14) + 'reference'.padStart(12) + '  unit');
  for (const [k, v] of Object.entries(H)) console.log(k.padEnd(34) + String(v.value).padStart(14) + String(R[k]?.value ?? '').padStart(12) + '  ' + (v.unit ?? ''));
  const L = new URL('../build/limits.json', import.meta.url);
  if (existsSync(L)) { const l = JSON.parse(readFileSync(L)); console.log('\nHow close each part is to its limit (1 is the limit):'); for (const x of l.limits) console.log(`  ${x.over ? 'OVER' : 'ok  '} ${x.value.toFixed(2).padStart(6)}  ${x.what}${x.over ? '. ' + (x.fix ?? '') : ''}`); }
  process.exit(0);
}
if (args.includes('--reference')) { Object.assign(M.dial, REF); Object.assign(M.site, REFSITE); }
else {
  const set = {}; for (const a of args) { if (a === '--quick') continue; const m = /^([a-zA-Z_]+)=(-?[\d.]+)$/.exec(a); if (!m) die(`I cannot read "${a}". Write dial=number, for example rotor_diameter_m=120`); if (!RANGE[m[1]]) die(`No dial called ${m[1]}. There are: ${Object.keys(RANGE).join(', ')}`); const v = +m[2], [lo, hi] = RANGE[m[1]]; if (!(v >= lo && v <= hi)) die(`${m[1]} = ${v} is outside ${lo} to ${hi}. The model has nothing honest to say there.`); set[m[1]] = v; }
  if (!Object.keys(set).length) die('Nothing to change. Example: ./another.sh rotor_diameter_m=120');
  const D = set.rotor_diameter_m; if (D) { const s = D / REF.rotor_diameter_m; if (!set.rated_power_MW) M.dial.rated_power_MW = +(REF.rated_power_MW * s * s).toPrecision(3); if (!set.hub_height_m) M.dial.hub_height_m = +(D / 2 + REF.hub_height_m - REF.rotor_diameter_m / 2).toFixed(1); if (set.water_depth_m === undefined) { M.dial.water_depth_m = D < 100 ? 0 : REF.water_depth_m; if (D < 100) console.log('Below 100 m the machine stands on land: water_depth_m 0. Say water_depth_m=... to put it in the sea.'); } }
  for (const [k, v] of Object.entries(set)) (k in REF ? M.dial : M.site)[k] = v;
  const low = M.dial.hub_height_m - M.dial.rotor_diameter_m / 2; if (low < 10) die(`The blade tip would pass ${low.toFixed(1)} m above the sea. Raise hub_height_m above ${(M.dial.rotor_diameter_m / 2 + 10).toFixed(0)}.`);
}
writeFileSync(F, JSON.stringify(M, null, 2) + '\n'); console.log('machine.json: ' + Object.entries(M.dial).map(([k, v]) => `${k} ${v}`).join(', '));
