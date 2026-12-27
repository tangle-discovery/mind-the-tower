#!/usr/bin/env node
// machine.json + reference/iea15.json -> build/derived.json. The physics, the CAD and the page all read the result.
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { deriveMachine, asBuilt, supportsFrom } from './machine.js';
import { buildBeam, shapesForStorage } from './blade.js';
import { createSim, aeroStamp, machineStamp } from './sim.js';
const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const ref = JSON.parse(readFileSync(join(root, 'reference/iea15.json')));
const machine = JSON.parse(readFileSync(join(root, 'machine.json')));
// our own nacelle: where the two bearing rows sit (chosen by the bearing designer) and what turns on them (weighed in the CAD part list). Both at scale 1.
const nacelle = () => { const j = JSON.parse(readFileSync(join(root, 'analysis/nacelle/bearings/design.json'))), rows = readFileSync(join(root, 'cad/nacelle/parts.csv'), 'utf8').trim().split('\n').map(l => l.match(/("[^"]*"|[^,]*)(,|$)/g).map(x => x.replace(/,$/, ''))), H = rows[0], id = H.indexOf('id'), q = H.indexOf('qty'), kg = H.indexOf('mass_kg');
  const sum = re => { const a = rows.slice(1).filter(r => re.test(r[id])); if (!a.length) throw new Error('cad/nacelle/parts.csv has no part like ' + re); return a.reduce((t, r) => t + r[q] * r[kg], 0); };
  return { row1_m: j.station_mb1.value / 1000, row2_m: j.station_mb2.value / 1000, hung: [{ kg: Math.round(sum(/^(rotor_(plate|bolts|rim)|magnet_\w+|brake_disc)$/)), station_m: -6.55 }, { kg: Math.round(sum(/^(main_shaft|hub_studs)$/)), station_m: -6.75 }], rollers: { count: j.roller_count.value, pitch_diameter_m: j.pitch_diameter.value / 1000, roller_diameter_m: j.roller_diameter.value / 1000, roller_length_m: j.roller_length.value / 1000, contact_angle_deg: j.contact_angle.value, from: 'analysis/nacelle/bearings/design.json' }, from: 'rows: analysis/nacelle/bearings/design.json; generator rotor with brake disc, and shaft: cad/nacelle/parts.csv; shaft centre of mass 6.75 m from the tower axis assumed as in the bearing analysis' }; };
const d = deriveMachine(ref, machine, nacelle());
// slow parts of starting the running model, stored with a stamp; the model recomputes them if the blade is changed
const t0 = createSim(d, { turbulence: false, settle: 0 }), cq = t0.internals.cq;
d.precomputed = { shapes: shapesForStorage(buildBeam(d.blade, d.geometry.blade_length_m, { n: 24, nModes: 10 })), cq: { stamp: aeroStamp(d), lams: cq.lams, pits: cq.pits, v: Array.from(cq.v) } };
// how the torque table moves with the drag of the sections, for other sizes: the table once more with 10 % more drag
{ const e = structuredClone({ ...d, precomputed: undefined }); for (const a of e.airfoils) if (a.rthick <= 0.6) { const lo = Math.min(...a.cd); a.cd = a.cd.map(x => x + 0.1 * lo); } const v = createSim(e, { turbulence: false, settle: 0 }).internals.cq.v; d.precomputed.cq.per_drag = Array.from(v, (x, i) => +((x - cq.v[i]) / 0.1).toPrecision(4)); }
// the settled running state at a row of wind speeds, always with blade 1 at the same angle, so that a start can be looked up
{ const V = [3, 5, 7, 8, 9, 10, 10.4, 10.7, 11, 11.5, 12, 13, 14, 16, 18, 21, d.rating.cut_out_m_s].map(v => +(v).toFixed(2)); const T = t0.towerModel; d.precomputed.tower = { freq: T.freqGuess, phi: T.phi.map(a => Array.from(a)), slope: T.slope.map(a => Array.from(a)), m: Array.from(T.m), k: Array.from(T.k) };
  d.precomputed.trim = { V, rows: V.map(v => createSim(d, { site: { V: v }, turbulence: false, trim: false, settle: 30, align: true }).internals.trimRow()) }; d.precomputed.stamp = machineStamp(JSON.parse(JSON.stringify(d))); }
// the weights of our own drawings beside the published ones, for createSim(d, { masses: 'as_built' })
const own = join(root, 'build/masses.json'); if (existsSync(own)) { const given = JSON.parse(readFileSync(own)); d.as_built = asBuilt(d, given); d.as_built.shapes = shapesForStorage(buildBeam({ ...d.blade, ...d.as_built.blade }, d.geometry.blade_length_m, { n: 24, nModes: 10 })); d.as_built.given = given; } else console.log('NOTE: no build/masses.json, so only the published weights are in the derived machine');
// our own towers beside the published one, for createSim(d, { support: 'as_drawn' | 'corrected' }): walls and damper from the support engineer's sizing, soil from his pile in sand, fittings from the weighing
{ const f = ['cad/support/structure.json', 'analysis/support/results.json', 'analysis/support/results_reference_drawn.json', 'build/masses.json'].map(q => join(root, q)), gone = f.filter(q => !existsSync(q)); if (gone.length) console.log('NOTE: only the published tower is in the derived machine, missing: ' + gone.join(', ')); else { const [S, a, b, M] = f.map(q => JSON.parse(readFileSync(q)));
  try { d.supports = supportsFrom(d, S, { corrected: a.frequency.mudline_K, reference: b.frequency.mudline_K }, M.tower_extras || []); } catch (e) { console.log('NOTE: only the published tower is in the derived machine. ' + e.message); } } }
mkdirSync(join(root, 'build'), { recursive: true });
writeFileSync(join(root, 'build/derived.json'), JSON.stringify(d, (k, v) => Array.isArray(v) && typeof v[0] === 'number' ? '@' + JSON.stringify(v) : v, 1).replace(/"@(\[[^"]*\])"/g, '$1'));
const g = d.geometry;
console.log(`scale ${d.scale.toFixed(4)}  rotor ${g.rotor_diameter_m.toFixed(2)} m  blade ${g.blade_length_m.toFixed(2)} m  ${d.rating.rated_rpm.toFixed(3)} rpm  blade mass ${(d.blade.mass_kg / 1000).toFixed(1)} t`);
for (const w of createSim(d, { turbulence: false, settle: 0 }).warnings) console.log('NOTE: ' + w);
