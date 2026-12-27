// One machine of any diameter for the edge question: similarity first, then one honest design response per limit.
import { readFileSync } from 'node:fs'; import { dirname, join } from 'node:path'; import { fileURLToPath } from 'node:url';
import { deriveMachine, asBuilt, withSupport, interp, REF_DIAMETER } from '../../model/machine.js'; import { buildTower } from '../../model/tower.js';
const here = dirname(fileURLToPath(import.meta.url)), root = join(here, '../..');
export const ref = JSON.parse(readFileSync(join(root, 'reference/iea15.json'))), dials = JSON.parse(readFileSync(join(root, 'machine.json'))), section = JSON.parse(readFileSync(join(here, 'section.json'))), cap = JSON.parse(readFileSync(join(here, 'capacity.json')));
let kept; const drawn = () => { if (!kept) { const d = JSON.parse(readFileSync(join(root, 'build/derived.json'))); kept = { scale: d.scale, rows: d.bearings && d.bearings.drawn, supports: d.supports, base: d.geometry.tower_base_m, top: d.geometry.tower_top_m }; } return kept; };
const read = (f, why) => { try { return JSON.parse(readFileSync(join(root, f))); } catch { throw new Error(`${f} is missing: ${why}`); } }; const whole = () => JSON.parse(readFileSync(join(root, 'build/derived.json')));
let weighed, tuned; // weights as drawn, and the support designer's own tower
const at = (k, x) => interp(x, section.map(s => s.eta), section.map(s => s[k]));
/** D: rotor diameter in m. design: factors on top of similarity.
 *  cap: spar cap thickness factor, te: trailing edge reinforcement factor, prebend: factor, rootD: root diameter factor (blends out by 20% span), support: pile and tower diameter factor, pileWall: least pile wall as a share of its diameter, damper: 1 for the pendulum in the tower top, copyTower: 1 for a plain scaled copy of tower and pile, masses: 'as_built' for the weights of our own drawings (build/masses.json from tools/weigh.py) in place of the published ones, tower: 'as_drawn' for the tower as it stands in the model: in sand, with rings, bolts, lift and ladders inside; 'corrected' for the thicker walls and the damper the support designer drew for the drawn weight (model/machine.js withSupport, brought to this size), cone: deg, tipSpeed, specificPower as in the reference. */
export function makeMachine(D, design = {}) {
  const s = D / REF_DIAMETER, x = { cap: 1, te: 1, prebend: 1, rootD: 1, support: 1, pileWall: 0, damper: 0, tipSpeed: dials.dial.tip_speed_m_s, ...design };
  const dial = { rotor_diameter_m: D, rated_power_MW: dials.dial.rated_power_MW * s * s, tip_speed_m_s: x.tipSpeed, hub_height_m: D / 2 + (dials.dial.hub_height_m - REF_DIAMETER / 2), water_depth_m: dials.dial.water_depth_m, ...(x.dial || {}) }; // x.dial: dials taken as they are, for a machine that is not a scaled copy
  const m = deriveMachine(ref, { dial, site: { ...dials.site, ...(x.site || {}) }, life_years: dials.life_years });
  // the bearing rows and what hangs on them, as model/derive.mjs read them from the drawings, brought to this size
  { const b0 = drawn(), f = s / b0.scale; if (b0.rows) m.bearings = { ...m.bearings, use: 'drawn', drawn: { ...b0.rows, front_m: b0.rows.front_m * f, rear_m: b0.rows.rear_m * f, hung: b0.rows.hung.map(h => ({ kg: h.kg * f ** 3, at_m: h.at_m * f })) } }; }
  // the weights as drawn: hub, generator, nacelle, yaw bearing, and the blade laminate, each with the cube of size
  if (x.masses === 'as_built') { weighed ||= read('build/masses.json', 'run python3 tools/weigh.py'); const a = asBuilt(m, weighed); Object.assign(m, { mass_set: a.mass_set, bearings: a.bearings, masses: a.masses, blade: { ...m.blade, ...a.blade } }); } else if (x.masses) throw new Error('masses: only as_built is known');
  const b = m.blade;
  // thicker carbon and thicker trailing edge: stiffness and mass follow the section model (section.py)
  b.EI_flap = b.EI_flap.map((v, i) => v * (1 + (x.cap - 1) * at('cap_EI_flap_share', b.span[i])));
  b.EI_edge = b.EI_edge.map((v, i) => v * (1 + (x.te - 1) * at('te_EI_edge_share', b.span[i])));
  b.mass_kg_m = b.mass_kg_m.map((v, i) => v * (1 + ((x.cap - 1) * at('cap_mass_kg_m', b.span[i]) + (x.te - 1) * at('te_mass_kg_m', b.span[i])) / at('pub_mass', b.span[i])));
  b.prebend_m = b.prebend_m.map(v => v * x.prebend);
  if (x.rootD !== 1) { const f = b.span.map(e => 1 + (x.rootD - 1) * Math.max(0, 1 - e / 0.2)); b.EI_flap = b.EI_flap.map((v, i) => v * f[i] ** 3); b.EI_edge = b.EI_edge.map((v, i) => v * f[i] ** 3); b.mass_kg_m = b.mass_kg_m.map((v, i) => v * f[i]); m.geometry.root_diameter_m *= x.rootD; }
  let bm = 0; for (let i = 1; i < b.span.length; i++) bm += (b.mass_kg_m[i] + b.mass_kg_m[i - 1]) / 2 * (b.span[i] - b.span[i - 1]) * m.geometry.blade_length_m; b.mass_kg = bm;
  // copyTower: a plain scaled copy. Without it model/machine.js widens the foot of small machines, which stand in the same 30 m of water, until the tower swings as fast in rotor turns as ours does
  if (x.copyTower) m.tower.sections.forEach((q, i) => { const r = ref.tower.sections.rows[i]; q.od_m = r[1] * s; q.wall_mm = r[2] * s; });
  let hang = null; // the pendulum
  // the two towers of the model that stand in sand. Sideways stiffness of the ground with size, sway against turning with its square, turning with its cube: the same sand beside a pile that is a scaled copy (assumed; sand gets stiffer with depth, so a large pile stands a little firmer). Fittings and damper with the cube of size.
  if (x.tower) { const S = drawn().supports, q = S && S[x.tower]; if (!q) throw new Error(`tower: ${x.tower} is not in build/derived.json. Known: as_drawn, corrected; run node model/derive.mjs`); const f = s / kept.scale, g = m.geometry, lift = z => z < kept.base ? z : g.tower_base_m + (z - kept.base) * (g.tower_top_m - g.tower_base_m) / (kept.top - kept.base), dm = q.damper;
    if (x.tower === 'corrected') { const c = [q.sections[0], ...q.sections]; // the model's own copy of cad/support/structure.json, cut off at the seabed; the reference table has one row more, for the pile in the ground
      if (c.length !== m.tower.sections.length || c.some((r, i) => i && Math.abs(r.z_m / kept.scale - ref.tower.sections.rows[i][0]) > 0.1)) throw new Error('the corrected tower has its cans in other places than the reference'); m.tower.sections.forEach((r, i) => { const p = ref.tower.sections.rows[i]; r.od_m *= c[i].od_m / kept.scale / p[1]; r.wall_mm *= c[i].wall_mm / kept.scale / p[2]; }); }
    Object.assign(m.tower, { transition_piece_kg: 0, extras: q.extras.map(e => ({ z_m: lift(e.z_m), m: e.m * f ** 3 })), soil: { kx: q.soil.kx * f, kxr: q.soil.kxr * f * f, kr: q.soil.kr * f ** 3 } }); if (dm) hang = { ...dm, kg: dm.kg * f ** 3, z_m: lift(dm.z_m), free_m: dm.free_m * f, stop_m: dm.stop_m * f, stop_N: dm.stop_N * f * f }; }
  // wider pile and tower at the same wall: stiffness with the cube, steel in proportion. pileWall: least wall over diameter below the pile's top flange.
  if (x.support !== 1) for (const q of m.tower.sections) for (const k of Object.keys(q)) if (/^od/.test(k)) q[k] *= x.support;
  if (x.pileWall) for (const q of m.tower.sections) if (q.z_m < m.geometry.tower_base_m / 3 + 0.05) q.wall_mm = Math.max(q.wall_mm, 1000 * x.pileWall * q.od_m);
  if (x.cone) m.geometry.cone_deg = x.cone;
  if (hang) { const own = buildTower({ ...m, tower: { ...m.tower, damper: hang } }).freqGuess[0]; tuned ||= hang.f_Hz / buildTower(withSupport(whole(), 'corrected')).freqGuess[0]; hang.f_Hz = tuned * own; m.tower.damper = hang; } // tuned to this tower as the drawn one is to its own
  return Object.assign(m, { design: x, D });
}
export const sectionAt = (k, eta, s) => at(k, eta) * s;
