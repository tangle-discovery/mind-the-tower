// Turns the published 15 MW turbine and a few dials into one consistent machine.
// Similarity rule: lengths scale with s, tip speed is held, areas s^2, masses s^3, bending stiffness s^4, moments s^3.
// At s = 1 every number below is the published one.
import { SHEAR_CENTRE as SC } from './shear_centre.js';
export function interp(x, xs, ys) {
  const n = xs.length; if (x <= xs[0]) return ys[0]; if (x >= xs[n - 1]) return ys[n - 1];
  let i = 1; while (xs[i] < x) i++;
  const f = (x - xs[i - 1]) / (xs[i] - xs[i - 1]); return ys[i - 1] + f * (ys[i] - ys[i - 1]);
}
export const REF_DIAMETER = 241.94; // 2 x 120.97 m, ElastoDyn TipRad: measured along the coned blade axis
// Failure strain of the parts that carry the bending, and yield of the tower steel.
function limitsFrom(M) {
  const e = (m, k) => M[m][k + '_1 [MPa]'] / M[m]['Young Modulus E_1 [MPa]'], X = 'Tensile failure Xt', C = 'Compressive failure Xc';
  return { flap_strain: Math.min(e('CarbonUD', X), e('CarbonUD', C)), edge_strain: Math.min(e('glass_uni', X), e('glass_uni', C)), root_strain: Math.min(e('glass_triax', X), e('glass_triax', C)), root_ends_at_span: 0.1,
    tower_yield_Pa: 345e6, overspeed_ratio: 1.6,
    notes: { flap_strain: 'computed: carbon spar cap, published strength over modulus', edge_strain: 'computed: glass trailing edge reinforcement, published strength over modulus', root_strain: 'computed: glass triax root laminate', tower_yield_Pa: 'published grade ASTM A572 Grade 50, 50 ksi minimum yield', overspeed_ratio: 'assumed: 1.6 times rated speed; the supplier\'s generator rotor and blade bond burst test would settle it' } };
}
// Controller gains keep their meaning under similarity: time scales with s at equal wind, torque with s^3.
function controlScaled(C, s, D, omega, loop = 1) {
  const w0 = C.rated_rotor_speed * Math.PI / 30, k = (o, p) => ({ pitch_deg: o.pitch_angle, values: (o.kp || o.ki).map(v => v * p) });
  return { tsr: C.optimal_tsr, min_pitch: { wind_m_s: C.min_pitch_table.wind_speed, pitch_deg: C.min_pitch_table.min_pitch },
    // the YAML lists the gains per rated generator speed step in degrees; DISCON.IN has the same table in radians: kp [s], ki [-]
    pitch_kp_s: k(C.pitch_kp, s / 6 * loop), pitch_ki: k(C.pitch_ki, loop * loop / 6), torque_kp: -3.61179e7 * s ** 4, torque_ki: -4.49937e6 * s ** 3,
    speed_filter_rad_s: 1.0081 / s, speed_filter_damping: 0.7, vs_ref_filter_rad_s: 0.20944 / s, setpoint_filter_rad_s: 0.6283 / s, ss_vs_gain: 1, ss_pc_gain: 0.001,
    max_torque_Nm: 1.1 * D.rated_power_MW * 1e6 / 0.95756 / omega, max_torque_rate: 4.5e6 * s ** 2, overspeed_ratio: 1.2, pitch_act_rad_s: 3.14 / s, pitch_act_damping: 0.707, max_pitch_deg: 89.95 };
}
// What hangs on the nose and where, metres downwind of the rotor centre along the shaft. 'reference' is the published pair 1.2 m apart, 'drawn' the pair in our CAD (own, read by derive.mjs).
function bearingRows(ref, own, s) {
  const N = ref.nacelle_masses, oh = 12.0976, c = Math.cos(Math.PI / 30), hub = ref.hub.diameter / 2, kg = (m, at) => ({ kg: m * s ** 3, at_m: at * s }), along = k => oh + N[k][1] / c;
  const rows = { reference: { front_m: (hub + 1.0) * s, rear_m: (hub + 2.2) * s, hung: [kg(N.generator_rotor[0], along('generator_rotor')), kg(N.lss[0], along('lss'))], from: 'NREL/TP-5000-75698 drivetrain layout and the mass list of the reference run' } };
  if (own) rows.drawn = { front_m: (oh + own.row1_m) * s, rear_m: (oh + own.row2_m) * s, hung: own.hung.map(h => kg(h.kg, oh + h.station_m)), from: own.from };
  const o = own && own.rollers; // the rolling parts of our own front row, for sound, picture and drawing; lengths go with the machine, count and angle stay
  if (o) rows.rollers = { count: o.count, pitch_diameter_m: o.pitch_diameter_m * s, roller_diameter_m: o.roller_diameter_m * s, roller_length_m: o.roller_length_m * s, contact_angle_deg: o.contact_angle_deg, from: o.from };
  return { use: own ? 'drawn' : 'reference', ...rows };
}
// Height and water depth are dials of their own, so a small machine stands on a tower that is too tall for a scaled copy: at 20 m the copy is 0.83 m wide in 30 m of water and folds.
// Stiff: widen the foot (walls in proportion, nothing at the top) until the tower swings as fast, measured in rotor turns, as the reference does. That is what towers at sea do.
// If this takes a foot more than 2.5 times the copy, no maker would build it: then a soft tower, slower than the rotor, wider than the copy by the cube root of the extra height at every level, which gives the bending stress of the reference,
// and the pitch loop is slowed in the same measure so that it does not meet the tower. Small rotors in slow gusts can afford a slow loop.
// Swing: weight on top plus a quarter of the tower on the bending flexibility of a cantilever, the same sum for both towers, so only the ratio counts.
const widening = (part, F, soft) => 1 + (F - 1) * Math.min(1, soft ? 4 * part : part); // part: 0 at the tower top, 1 at the foot
function towerChoice(rows, z, zRef, s, topMass, omegaRatio) {
  const sum = (zz, k, F, M, soft) => { let flex = 0, mass = 0; const H = zz.at(-1), z0 = zz[0]; for (let i = 1; i < zz.length; i++) { const L = zz[i] - zz[i - 1]; if (L <= 0) continue; const zm = (zz[i] + zz[i - 1]) / 2, w = widening((H - zm) / (H - z0), F, soft), od = (rows[i][1] + rows[i - 1][1]) / 2 * k * w, t = rows[i][2] / 1000 * k * w, I = Math.PI / 8 * od ** 3 * t; flex += (H - zm) ** 2 / I * L; mass += 7800 * Math.PI * od * t * L; } return 1 / Math.sqrt(flex * (M + 0.25 * mass)); };
  const want = sum(zRef, 1, 1, topMass) * omegaRatio, f = (F, soft = false) => sum(z, s, F, topMass * s ** 3, soft), tall = (z.at(-1) - z[0]) / (zRef.at(-1) - zRef[0]) / s;
  if (f(1) >= want * 0.999) return { wide: 1, loop: 1, soft: false }; if (f(2.5) < want) { const F = Math.max(1, Math.cbrt(tall)); return { wide: F, loop: Math.min(1, f(F, true) / want), soft: true }; }
  let a = 1, b = 2.5; for (let i = 0; i < 40; i++) { const c = (a + b) / 2; if (f(c) < want) a = c; else b = c; } return { wide: b, loop: 1, soft: false };
}
export function deriveMachine(ref, machine, own = null) {
  const D = machine.dial;
  for (const k of ['rotor_diameter_m', 'rated_power_MW', 'tip_speed_m_s', 'hub_height_m', 'water_depth_m']) if (!(typeof D[k] === 'number' && (D[k] > 0 || k === 'water_depth_m' && D[k] === 0) && isFinite(D[k]))) throw new Error(`machine.json: ${k} must be a positive number${k === 'water_depth_m' ? ' (or 0 on land)' : ''}, it is ${JSON.stringify(D[k])}`);
  if (D.hub_height_m - D.rotor_diameter_m / 2 < 10) throw new Error(`machine.json: the blade tip would pass ${(D.hub_height_m - D.rotor_diameter_m / 2).toFixed(1)} m above the water. Raise hub_height_m or shrink rotor_diameter_m (at least 10 m of air is asked for)`);
  if (D.tip_speed_m_s > 340 * 0.4) throw new Error(`machine.json: a tip speed of ${D.tip_speed_m_s} m/s is ${(D.tip_speed_m_s / 340).toFixed(2)} times the speed of sound; the section data hold for slow air only (we stop at 0.4)`);
  const s = D.rotor_diameter_m / REF_DIAMETER, warnings = [], ratedWind = Math.cbrt(D.rated_power_MW * 1e6 / 0.9576 / (0.5 * 1.225 * 0.4616 * Math.PI * (D.rotor_diameter_m / 2) ** 2));
  if (s < 0.4 || s > 1.5) warnings.push(`The rotor is ${s.toFixed(2)} times the reference. The blade is a scaled copy of the 15 MW blade, not a blade designed for this size`);
  if (ratedWind > 14 || ratedWind < 8.5) warnings.push(`${D.rated_power_MW} MW on ${D.rotor_diameter_m} m is reached at ${ratedWind.toFixed(1)} m/s; machines at sea are built for about 10 to 13`);
  const B = ref.blade, T = ref.tower;
  const L = B.length_m * s, hubR = ref.hub.diameter / 2 * s;
  const rows = B.beam.rows, span = rows.map(r => r[0]);
  const c = (o, k = 1) => span.map(x => interp(x, o.grid, o.values) * k);
  const g6 = B.beam6x6, k6 = (name, p) => span.map(x => interp(x, g6.grid, g6[name]) * s ** p);
  const mass = rows.map(r => r[3] * s ** 2);
  let bm = 0; for (let i = 1; i < span.length; i++) bm += (mass[i] + mass[i - 1]) / 2 * (span[i] - span[i - 1]) * L;
  const omega = D.tip_speed_m_s / (D.rotor_diameter_m / 2);
  const hubZ = D.hub_height_m, tt = hubZ - 5.614 * s, tb = 15 * Math.min(1, D.hub_height_m / 150);
  // tower and pile: joints of the published table at the new heights, then the widening. On land (no water) the tower stands on the ground and the pile is left out
  const place = z => z >= 15 ? tb + (z - 15) / (144.386 - 15) * (tt - tb) : z >= -30 ? (z + 30) / 45 * (tb + D.water_depth_m) - D.water_depth_m : -D.water_depth_m + (z + 30) * s;
  const above = T.sections.rows.filter(r => r[0] >= -30), topMass = 69131 + 644857 + 28249 + 3 * bm / s ** 3, tower = towerChoice(above, above.map(r => place(r[0])), above.map(r => r[0]), s, topMass, omega / (95 / 120.97)), wide = tower.wide, foot = -D.water_depth_m, widen = z => widening(Math.min(1, (tt - z) / (tt - foot)), wide, tower.soft);
  if (wide > 1.02) warnings.push(tower.soft ? `A soft tower: ${(tt - foot).toFixed(0)} m tall, it swings slower than the rotor turns, it is ${wide.toFixed(2)} times as wide as a scaled copy, and the pitch loop is ${(1 / tower.loop).toFixed(1)} times slower to stay clear of it` : `The tower is ${(tt - foot).toFixed(0)} m tall from the ${D.water_depth_m ? 'seabed' : 'ground'}, ${((tt - foot) / (174.386 * s)).toFixed(1)} times what a scaled copy would have, so its foot is made ${wide.toFixed(2)} times wider and thicker than the copy`);
  // slower, smaller sections drag more: skin friction of a turbulent boundary layer goes with the fifth root of chord times speed. Lift is left alone, so the loss is a lower bound
  const drag = (s * D.tip_speed_m_s / 95) ** -0.2 - 1;
  return {
    schema: 1, nacelle_own: own, section_drag: drag, scale: s, warnings, dial: D, site: machine.site, life_years: machine.life_years,
    geometry: { rotor_diameter_m: D.rotor_diameter_m, blade_length_m: L, hub_radius_m: hubR, cone_deg: 4, tilt_deg: 6, overhang_m: 12.0976 * s, hub_height_m: hubZ, tower_top_m: tt, tower_base_m: tb, water_depth_m: D.water_depth_m, embedment_m: 45 * s, root_diameter_m: B.chord_m.values[0] * s, twr2shaft_m: 4.34946 * s },
    rating: { power_W: D.rated_power_MW * 1e6, rated_omega_rad_s: omega, rated_rpm: omega * 30 / Math.PI, min_omega_rad_s: 0.5236 / s, gen_efficiency: 0.95756, rated_torque_Nm: D.rated_power_MW * 1e6 / 0.95756 / omega, max_pitch_rate_deg_s: 2 / s, cut_in_m_s: 3, cut_out_m_s: 25 },
    blade: {
      mass_kg: bm, span, chord_m: c(B.chord_m, s), twist_deg: c(B.twist_deg), prebend_m: c(B.prebend_m, s), pitch_axis_offset_m: c(B.pitch_axis_offset_m, s), rthick: c(B.rthick),
      airfoil_stations: B.airfoil_stations, mass_kg_m: mass, struct_twist_deg: rows.map(r => r[2]), EI_flap: rows.map(r => r[4] * s ** 4), EI_edge: rows.map(r => r[5] * s ** 4), GJ: span.map(x => interp(x, SC.span, SC.GJ) * s ** 4), sc_x: span.map(x => interp(x, SC.span, SC.x_m) * s), sc_y: span.map(x => interp(x, SC.span, SC.y_m) * s), EA: k6('EA', 2), i_plr: k6('i_plr', 4), cm_x: k6('cm_x', 1), cm_y: k6('cm_y', 1),
      layers: B.layers.map(l => ({ ...l, thickness_m: { grid: l.thickness_m.grid, values: l.thickness_m.values.map(v => v * s) } })), anchors: B.anchors },
    tower: { fraction: T.beam.rows.map(r => r[0]), mass_kg_m: T.beam.rows.map(r => r[1] * (s * widen(tb + r[0] * (tt - tb))) ** 2), EI: T.beam.rows.map(r => r[2] * (s * widen(tb + r[0] * (tt - tb))) ** 4), foot_widened: wide, soft: tower.soft, sections: T.sections.rows.map(([z, od, t]) => { const h = place(z), w = widen(h); return { z_m: h, od_m: od * s * w, wall_mm: t * s * w }; }) },
    masses: { hub_kg: 69131 * s ** 3, nacelle_kg: 644857 * s ** 3, yaw_bearing_kg: 28249 * s ** 3, hub_iner_kgm2: 969952 * s ** 5, gen_iner_kgm2: 1836784 * s ** 5, nacelle_cm_m: [-5.125 * s, 0, 4.315 * s], reference_items: Object.fromEntries(Object.entries(ref.nacelle_masses).filter(([k]) => k !== 'columns').map(([k, v]) => [k, v[0] * s ** 3])) },
    // polars by relative thickness, for the aerodynamics
    airfoils: Object.entries(ref.airfoils).map(([name, a]) => ({ name, rthick: a.rthick, re: a.re, ac: a.ac, alpha_deg: a.alpha_deg, cl: a.cl, cd: Math.abs(drag) < 1e-9 || a.rthick > 0.6 ? a.cd : a.cd.map(v => v + drag * Math.min(...a.cd)), cm: a.cm })),
    control: controlScaled(ref.control, s, D, omega, tower.loop),
    // strength limits, straight from the material table of the reference (no safety factors, no buckling, no fatigue)
    limits: limitsFrom(ref.materials),
    generator: { length_m: ref.drivetrain.generator.length * s, radius_m: ref.drivetrain.generator.radius * s, mass_kg: ref.drivetrain.generator.mass * s ** 3 },
    shaft: { od_m: 3.0 * s, wall_m: 0.1 * s, nose_od_m: 2.2 * s, nose_wall_m: 0.1 * s, hub_to_mb_m: 1.0 * s, mb_to_mb_m: 1.2 * s }, // the published pair, counted from the hub flange (not from the rotor centre)
    bearings: bearingRows(ref, own, s),
  };
}

// The weights of our own drawings in place of the published ones. d: a derived machine; M: build/masses.json (frame of the nacelle: origin on the yaw axis at the tower top, x downwind, z up, metres, kg, kg m2).
// The published masses stay the default, because every comparison with published numbers and with OpenFAST uses them.
export function asBuilt(d, M) {
  const need = (o, ...k) => { for (const q of k) if (o === undefined || o[q] === undefined) throw new Error('build/masses.json: ' + q + ' is missing'); return o; }, f = (d.scale / (M.scale ?? 1)), m3 = f ** 3, m5 = f ** 5, g = d.geometry, b = d.blade;
  need(M, 'blade', 'hub', 'generator_rotor', 'main_shaft', 'nacelle', 'yaw_bearing'); for (const k of ['hub', 'generator_rotor', 'main_shaft', 'nacelle']) need(M[k], 'mass_kg', 'centre_m', 'inertia_kgm2');
  // blade: the laminate keeps the published spread along the span, the steel at the root is counted with the hub
  const steel = (M.blade.root_steel_kg ?? 0) * m3, lam = M.blade.mass_kg * m3 - steel, r = lam / b.mass_kg, G = M.generator_rotor, S = M.main_shaft, N = M.nacelle, tilt = g.tilt_deg * Math.PI / 180;
  // turning parts sit on the shaft line; in the running model they swing with the nacelle, only their spin counts separately
  const parts = [G, S, N], kg = parts.reduce((t, p) => t + p.mass_kg, 0), cm = [0, 1, 2].map(i => parts.reduce((t, p) => t + p.mass_kg * p.centre_m[i], 0) / kg), J = i => parts.reduce((t, p, k) => { const c = p.centre_m, a = i ? 0 : 1; return t + (k < 2 ? p.inertia_kgm2[1] : p.inertia_kgm2[i]) + p.mass_kg * ((c[a] - cm[a]) ** 2 + (c[2] - cm[2]) ** 2); }, 0);
  const along = p => g.overhang_m + p.centre_m[0] * f * Math.cos(tilt) - (p.centre_m[2] * f - g.twr2shaft_m) * Math.sin(tilt); // from the rotor centre, downwind along the shaft
  const bear = Object.fromEntries(Object.entries(d.bearings).map(([k, v]) => [k, v.hung ? { ...v, hung: [G, S].map(p => ({ kg: p.mass_kg * m3, at_m: along(p) })) } : v]));
  return { mass_set: 'as_built', bearings: bear, blade: { mass_kg: lam, mass_kg_m: b.mass_kg_m.map(v => v * r), i_plr: b.i_plr.map(v => v * r) },
    masses: { ...d.masses, hub_kg: M.hub.mass_kg * m3 + 3 * steel, hub_iner_kgm2: M.hub.inertia_kgm2[0] * m5 + 3 * steel * g.hub_radius_m ** 2, gen_iner_kgm2: (G.inertia_kgm2[0] + S.inertia_kgm2[0]) * m5, nacelle_kg: kg * m3, nacelle_cm_m: cm.map(v => v * f), nacelle_iner_kgm2: [J(0) * m5, J(1) * m5], yaw_bearing_kg: M.yaw_bearing.mass_kg * m3 } }; // what hangs inside the tower belongs to the tower: withSupport
}
// one machine with the weights that were asked for: 'reference' or 'as_built' (the second is stored in build/derived.json by derive.mjs when build/masses.json is there)
export function withMasses(d, which = 'reference') {
  if (which === 'reference') return d; if (which !== 'as_built') throw new Error(`masses: "${which}" is not known, use reference or as_built`);
  const a = d.as_built; if (!a) throw new Error('masses: as_built was asked for, but the derived machine has none. Write build/masses.json (cad), then run node model/derive.mjs');
  return { ...d, ...a, blade: { ...d.blade, ...a.blade }, as_built: undefined, given: undefined, precomputed: d.precomputed && { shapes: a.shapes, cq: d.precomputed.cq } };
}

// The tower a visitor meets. 'published': the reference tower, clamped at the seabed, under the published tower top (948 t). 'as_drawn': the same walls standing in sand, with rings, bolts, lift and ladders, under the
// tower top of our own drawings. 'corrected': the walls our support engineer needs for that top, with the damper hung inside. The two last ones are stored by derive.mjs and hold for the machine they were sized for.
// S: cad/support/structure.json; soil: { reference, corrected }, each { KL_GN_m, KLR_GN, KR_GNm_rad } at the seabed (analysis/support); extras: build/masses.json tower_extras
export function supportsFrom(d, S, soil, extras) {
  const g = d.geometry, z0 = -g.water_depth_m; if (Math.abs((S.scale ?? 1) - d.scale) > 1e-6 || Math.abs(S.corrected.sections.at(-1).z_m - g.tower_top_m) > 0.05) throw new Error('cad/support/structure.json was sized for another machine; run cad/support/size.py');
  const cut = a => a.filter(r => r.z_m >= z0).map(r => ({ z_m: r.z_m, od_m: r.od_m, wall_mm: r.wall_mm })), k = q => ({ kx: q.KL_GN_m * 1e9, kxr: q.KLR_GN * 1e9, kr: q.KR_GNm_rad * 1e9 }), D = S.corrected.damper, fit = extras.map(e => ({ z_m: e.z_m, m: e.mass_kg }));
  const bare = fit.map(e => ({ ...e })); if (D) { const at = bare.reduce((a, e) => Math.abs(e.z_m - D.z_m) < Math.abs(a.z_m - D.z_m) ? e : a); at.m -= D.mass_kg; if (at.m < 0) throw new Error('build/masses.json: the damper is not among the tower_extras at its height'); }
  return { as_drawn: { sections: cut(S.reference.sections), extras: bare, soil: k(soil.reference), damper: null }, corrected: { sections: cut(S.corrected.sections), extras: bare, soil: k(soil.corrected), damper: D && { kg: D.mass_kg, z_m: D.z_m, f_Hz: D.f_Hz, damping_ratio: D.damping_ratio, free_m: D.free_swing_m, stop_m: D.stop_m, stop_N: D.stop_force_MN * 1e6 } } };
}
export function withSupport(d, which = 'published') {
  if (which === 'published') return d; const q = d.supports && d.supports[which]; if (!q) throw new Error(d.supports ? `support: "${which}" is not known, use published, as_drawn or corrected` : 'support: only the published tower is there. Our own ones were sized for the machine in machine.json; write cad/support/structure.json for this one and run node model/derive.mjs');
  const m = withMasses(d, 'as_built'), g = d.geometry, at = (z, k) => interp(z, q.sections.map(r => r.z_m), q.sections.map(r => r[k])), ring = f => { const z = g.tower_base_m + f * (g.tower_top_m - g.tower_base_m), D = at(z, 'od_m'), i = D - at(z, 'wall_mm') / 500; return { A: Math.PI / 4 * (D * D - i * i), I: Math.PI / 64 * (D ** 4 - i ** 4) }; };
  return { ...m, supports: undefined, support: which, tower: { ...m.tower, ...q, transition_piece_kg: 0, mass_kg_m: d.tower.fraction.map(f => ring(f).A * 7800), EI: d.tower.fraction.map(f => ring(f).I * 200e9) } };
}

