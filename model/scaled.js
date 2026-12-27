// Any size of this machine, for the page and for analysis: one call, one rule (deriveMachine). Browser safe.
//   const d = scaled(published, base, { rotor_diameter_m: 80, wind_mean: 7, wind_k: 2 }); const sim = createSim(d, { turbulence: 'later' });
// published: reference/iea15.json. base: build/derived.json. Everything but rotor_diameter_m may be left out:
//   card(d) gives its numbers for a label: mass, speeds, frequencies, gap and the first limit it comes near (about 30 ms)
//   rated_power_MW (area rule), tip_speed_m_s (that of base), hub_height_m (tip passes 29 m up, as at 242 m), water_depth_m (30 m from 100 m rotor up, on land below), wind_mean, wind_k, site: { ... }
// The slow parts of a start (blade shapes, torque table, running state) are not computed again: a scaled copy has the same ones, times a power of the size.
import { deriveMachine, asBuilt, REF_DIAMETER } from './machine.js';
import { aeroStamp, machineStamp } from './stamps.js';
import { buildTower } from './tower.js';
import { RUNS } from './sizes.js';
export const SIZES = [20, 340], AT_SEA_FROM = 100, AIR_UNDER_TIP = 150 - REF_DIAMETER / 2;
export const gamma = x => { const g = [676.5203681218851, -1259.1392167224028, 771.3234287776531, -176.6150291621406, 12.507343278686905, -0.13857109526572012, 9.984369578019572e-6, 1.5056327351493116e-7]; x -= 1; let a = 0.9999999999998099; g.forEach((c, i) => { a += c / (x + i + 1); }); const t = x + 7.5; return Math.sqrt(2 * Math.PI) * t ** (x + 0.5) * Math.exp(-t) * a; };
export function scaled(published, base, o = {}) {
  const D = o.rotor_diameter_m ?? base.dial.rotor_diameter_m; if (!(D >= SIZES[0] && D <= SIZES[1])) throw new Error(`scaled: rotor_diameter_m is ${D}; this model stands behind ${SIZES[0]} to ${SIZES[1]} m`);
  const s = D / REF_DIAMETER, s0 = base.scale, r = s / s0, spec = base.dial.rated_power_MW / s0 ** 2, dial = { rotor_diameter_m: D, rated_power_MW: o.rated_power_MW ?? spec * s * s, tip_speed_m_s: o.tip_speed_m_s ?? base.dial.tip_speed_m_s, hub_height_m: o.hub_height_m ?? D / 2 + AIR_UNDER_TIP, water_depth_m: o.water_depth_m ?? (D < AT_SEA_FROM ? 0 : 30) };
  const site = { ...base.site, ...(o.site || {}) }; if (o.wind_k !== undefined) site.weibull_k = o.wind_k; if (o.wind_mean !== undefined || o.wind_k !== undefined) site.weibull_A_m_s = (o.wind_mean ?? base.site.weibull_A_m_s * gamma(1 + 1 / base.site.weibull_k)) / gamma(1 + 1 / site.weibull_k);
  const d = deriveMachine(published, { dial, site, life_years: base.life_years }, base.nacelle_own), p = base.precomputed; if (!p) return d;
  // blade shapes: mass goes with s^3 and length with s, so a shape of unit mass bends s^-3.5 times as much per unit, and its frequency falls with 1/s
  const sh = p.shapes, smaller = a => ({ stamp: 'similar', n: a.n, nModes: a.nModes, w2: a.w2.map(v => v / r ** 2), psi: a.psi.map(v => v * r ** -3.5), modes: a.modes.map(m => ({ ...m, f: m.f / r })) }); d.precomputed = { shapes: smaller(sh) };
  if (base.as_built?.given) d.as_built = { ...asBuilt(d, base.as_built.given), shapes: smaller(base.as_built.shapes) }; // the weights of our drawings, grown or shrunk with the cube
  // torque table: the same but for the extra drag of small sections, whose effect was stored as a slope
  const drag = d.section_drag - base.section_drag; d.precomputed.cq = { stamp: aeroStamp(d), lams: p.cq.lams, pits: p.cq.pits, v: p.cq.v.map((v, i) => v + drag * p.cq.per_drag[i]) };
  // running states: same wind, same tip speed and same power per area make the same flow; deflections go with s, speeds of rotation with 1/s, the push on the tower with s^2 (its bend follows from its own stiffness, k)
  const same = Math.abs(dial.rated_power_MW / (spec * s * s) - 1) < 1e-3 && Math.abs(dial.tip_speed_m_s / base.dial.tip_speed_m_s - 1) < 1e-6;
  if (p.trim && same) { const N = sh.nModes; d.precomputed.trim = { V: p.trim.V, k: [p.tower.k[0], p.tower.k[3]],  rows: p.trim.rows.map(q => q.map((v, i) => i === 0 ? v / r : i === 2 ? v * r ** 3 : i < 3 ? v : i < 7 ? v * r * r : i < 7 + 6 * N ? v * r ** ((i - 7) % 2 ? 1.5 : 2.5) : v)) }; d.precomputed.stamp = machineStamp(d); }
  return d;
}
// distance from the tip to the tower wall when nothing pushes: tilt and cone lean the blade away, the prebend adds, the tower's radius comes off (analysis/hand/clearance-and-passing.md)
export function restGap(d) { const g = d.geometry, a = g.tilt_deg * Math.PI / 180, b = a + g.cone_deg * Math.PI / 180, R = g.rotor_diameter_m / 2, pre = Math.abs(d.blade.prebend_m.at(-1)), z = g.hub_height_m + g.overhang_m * Math.sin(a) - R * Math.cos(b); let od = 0; for (const q of d.tower.sections) if (q.z_m <= z) od = q.od_m; return g.overhang_m * Math.cos(a) + R * Math.sin(b) + pre * Math.cos(b) - od / 2; }
// The numbers of one machine for a label. What rough weather does to it was run beforehand at the sizes in model/sizes.js (validation/scaling.mjs --card) and is read between them,
// so it is there only for true copies: same power per area, tip speed and hub rule. For any other machine `rough` and `first_limit` are null: run it.
export function card(d) {
  const g = d.geometry, r = d.rating, D = g.rotor_diameter_m, tw = buildTower(d, { nModes: 2 }), m = d.masses, skins = d.blade.layers.filter(l => /skin/i.test(l.name)).flatMap(l => l.thickness_m.values.filter(v => v > 0)), rest = restGap(d), land = g.water_depth_m === 0;
  const c = { rotor_diameter_m: D, hub_height_m: g.hub_height_m, stands: land ? 'on land' : `in ${g.water_depth_m} m of water`, rated_power_MW: d.dial.rated_power_MW, rated_rpm: r.rated_rpm, blade_mass_t: d.blade.mass_kg / 1000, tower_top_mass_t: (m.hub_kg + m.nacelle_kg + m.yaw_bearing_kg + 3 * d.blade.mass_kg) / 1000,
    blade_flap_Hz: d.precomputed?.shapes ? Math.sqrt(d.precomputed.shapes.w2[0]) / 2 / Math.PI : null, tower_Hz: tw.freqGuess[0], tower_swings_per_turn: tw.freqGuess[0] * 60 / r.rated_rpm, thinnest_skin_mm: Math.min(...skins) * 1000, gap_at_rest_m: rest, rough: null, first_limit: null };
  const copy = Math.abs(d.dial.rated_power_MW / RUNS.power_per_area / D ** 2 - 1) < 2e-3 && Math.abs(d.dial.tip_speed_m_s - RUNS.tip_speed_m_s) < 1e-6 && Math.abs(g.hub_height_m - D / 2 - AIR_UNDER_TIP) < 0.01 && g.water_depth_m === (D < AT_SEA_FROM ? 0 : 30); if (!copy) return c;
  const same = RUNS.rows.filter(q => (q[0] < AT_SEA_FROM) === land && q[1] === (d.tower.soft ? 1 : 0)); if (!same.length) return c; // only between sizes with the same kind of tower
  let j = 1; while (j < same.length - 1 && same[j][0] < D) j++; const A = same[Math.max(0, j - 1)], B = same[Math.min(j, same.length - 1)], f = A === B ? 0 : Math.max(0, Math.min(1, (D - A[0]) / (B[0] - A[0]))), at = i => A[i] + f * (B[i] - A[i]);
  c.rough = { weather: RUNS.weather, smallest_gap_m: at(2) * D, gap_use: 1 - at(2) * D / rest, blade_use: Math.max(at(3), at(5)), tower_use: Math.max(at(4), at(6)), between_sizes_m: [A[0], B[0]] };
  c.first_limit = [['tip meets tower', c.rough.gap_use], ['blade strain', c.rough.blade_use], ['tower steel', c.rough.tower_use]].map(([what, share]) => ({ what, share })).sort((a, b) => b.share - a.share)[0]; return c;
}
