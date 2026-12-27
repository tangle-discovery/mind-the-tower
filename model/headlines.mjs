#!/usr/bin/env node
// The headline numbers, recomputed from source: build/headlines.json. check.sh compares them with validation/headlines.expected.json, the page prints them.
// numbers[key] = { value, unit, kind, how, source?, against?, tol }   kind: published, measured, computed or assumed   tol: relative drift that check.sh lets pass
// tables: rows for the page to draw. skipped: comparisons that make no sense for a changed machine.
import { readFileSync, writeFileSync, existsSync, readdirSync } from 'node:fs'; import { dirname, join } from 'node:path'; import { fileURLToPath } from 'node:url';
import { createSim } from './sim.js'; import { annualEnergy } from '../analysis/life/energy/energy.mjs'; import { weatherOf, TIMING } from '../validation/gap_sweep.mjs';
const root = join(dirname(fileURLToPath(import.meta.url)), '..'), read = f => readFileSync(join(root, f), 'utf8'), d = JSON.parse(read('build/derived.json')), N = {}, T = {}, skipped = [], t0 = performance.now();
const REPORT = 'NREL/TP-5000-75698', isRef = d.dial.rotor_diameter_m === 241.94 && d.dial.rated_power_MW === 15 && d.dial.tip_speed_m_s === 95 && d.dial.hub_height_m === 150 && d.dial.water_depth_m === 30;
const put = (key, value, unit, kind, how, o = {}) => { N[key] = { value: typeof value === 'number' ? +value.toPrecision(5) : value, unit, kind, how, tol: 0.01, ...o }; if (o.against && !isRef) { delete N[key].against; if (!skipped.includes('published comparisons')) skipped.push('published comparisons'); } };
const csv = f => { const L = read(f).trim().split('\n').map(l => l.split(',')), H = L[0]; return L.slice(1).map(r => Object.fromEntries(H.map((h, i) => [h, r[i] === '' || isNaN(+r[i]) ? r[i] : +r[i]]))); };

// the machine
put('rated_power_MW', d.dial.rated_power_MW, 'MW', 'published', 'dial in machine.json', { source: REPORT });
put('tip_speed_m_s', d.dial.tip_speed_m_s, 'm/s', 'published', 'dial in machine.json', { source: REPORT });
put('rated_rpm', d.rating.rated_rpm, 'rpm', 'computed', 'tip speed over rotor radius', { against: { value: 7.56, source: REPORT } });
put('blade_mass_t', d.blade.mass_kg / 1000, 't', 'computed', "summed from the published mass per metre of the turbine's current files", { against: { value: 65.25, source: REPORT + ', an earlier blade; the turbine files record the later growth' } });
put('annual_energy_GWh', annualEnergy(d).gross_GWh, 'GWh a year', 'computed', 'before losses, at the site in machine.json: analysis/life/energy', { source: 'power coefficient and Weibull wind published' });

// frequencies
const quiet = createSim(d, { turbulence: false, settle: 0 }), f = quiet.beam.w2.map(w => Math.sqrt(w) / 2 / Math.PI);
put('blade_flap_Hz', f[0], 'Hz', 'computed', 'our beam, blade stopped', { against: { value: 0.555, source: REPORT }, openfast: 0.5456 }); put('blade_edge_Hz', f[1], 'Hz', 'computed', 'our beam, blade stopped', { against: { value: 0.642, source: REPORT + ', an earlier blade' }, openfast: 0.7152 });
put('tower_Hz', quiet.towerModel.freqGuess[0], 'Hz', 'computed', 'tower and pile clamped at the seabed, rotor mass on top', { against: { value: 0.17, source: REPORT }, openfast: 0.1794 });

// steady running at rated wind, no shear, no turbulence, blades free to twist
{ const sim = createSim(d, { site: { V: 10.66, TI: 0, shear: 0, Hs: 0.01, Tp: 8 }, turbulence: false, pitch_drive: 'instant' }), s = sim.s; let n = 0, tip = 0, thr = 0, flap = 0, gap = 99, tw = 0; while (s.t < 200) { sim.step(); if (s.t < 150) continue; sim.publish(); n++; tip += s.blade[0].tipOOP; tw += s.blade[0].tipTwist; thr += s.thrust; flap += s.blade[0].rootFlap; gap = Math.min(gap, s.clearance.now); }
  const how = 'our model, 10.66 m/s steady wind, controller on, mean over 50 s', src = 'OpenFAST 3.5.3, validation/openfast/steady.csv, its blade cannot twist';
  put('tip_deflection_rated_m', tip / n, 'm', 'computed', how, { against: { value: 14.209, source: src } }); put('tip_gap_rated_m', gap, 'm', 'computed', how + '; smallest value; blade thickness counted', { against: { value: 17.673, source: src + ', blade thickness not counted' } });
  put('thrust_rated_MN', thr / n / 1e6, 'MN', 'computed', how, { against: { value: 2.2065, source: src } }); put('root_flap_moment_rated_MNm', flap / n / 1e6, 'MN m', 'computed', how, { against: { value: 58.849, source: src } }); put('tip_twist_rated_deg', tw / n, 'deg', 'computed', how + '; negative: the leading edge turns into the wind, which sheds lift', { tol: 0.03 }); }

// against the published table and against the wind tunnel
if (isRef) {
  const { compare } = await import('../validation/performance.mjs'), { errors } = await import('../validation/phase6/run.mjs'), c = compare(), in3 = k => c.filter(e => Math.abs(e[k]) <= 3).length, at = v => c.reduce((a, b) => Math.abs(b.V - v) < Math.abs(a.V - v) ? b : a), R = { source: 'reference/iea15.json, 50 point steady table of the reference turbine' };
  put('power_points_within_3pct', in3('P'), 'of 50', 'computed', "rigid blades at the table's own pitch and speed", { ...R, tol: 0 }); put('thrust_points_within_3pct', in3('T'), 'of 50', 'computed', "rigid blades at the table's own pitch and speed", { ...R, tol: 0 });
  put('power_error_at_25_pct', at(25).P, '%', 'computed', 'ours over the table, minus one', { ...R, tol: 0.02 }); put('thrust_error_at_25_pct', at(25).T, '%', 'computed', 'ours over the table, minus one', { ...R, tol: 0.02 });
  const S = { source: 'measured: NREL Phase VI in the NASA Ames tunnel, read from ECN-C--03-025 figures 6.2 and 6.3; rotor and section data NREL/TP-500-29955', tol: 0.03 }, e = errors(), s = errors({ snel: true }), g = (q, U, x = e) => x.find(r => r.q === q && r.U === U).err;
  for (const [U, k] of [[7, '7'], [10, '10'], [13.1, '13'], [17.1, '17'], [20.1, '20'], [25.1, '25']]) put(`phase6_torque_error_${k}_pct`, g('shaft_torque', U), '%', 'computed', `our aero code on a measured 10 m rotor, ${U} m/s, shaft torque over measured, minus one`, S.tol && k === '7' ? { ...S, tol: 0.5 } : S);
  for (const [U, k] of [[7, '7'], [10, '10'], [15.1, '15'], [25.1, '25']]) put(`phase6_flap_error_${k}_pct`, g('root_flap', U), '%', 'computed', `the same, root bending moment, ${U} m/s`, S);
  T.phase6 = { columns: ['quantity', 'wind_m_s', 'measured_kNm', 'ours_kNm', 'ours_with_rotation_correction_kNm'], rows: e.map((r, i) => [r.q, r.U, r.measured, +r.ours.toFixed(3), +s[i].ours.toFixed(3)]) };
} else skipped.push('50 point table', 'Phase VI (does not depend on this machine)');

// smallest gap between tip and tower: hours of simulated storm, too long for a check. Read from the stored sweep, with one of its runs done again here
const G = 'validation/gap_sweep.csv'; if (isRef && existsSync(join(root, G))) {
  const r = csv(G), on = r.filter(x => x.way === 'on'), lo = on.reduce((a, b) => b.min_gap_tip_m < a.min_gap_tip_m ? b : a), any = Math.min(...on.map(x => x.min_gap_anywhere_m)), runsOf = way => { const D = 'validation/gap_sweep'; return readdirSync(join(root, D)).filter(f => new RegExp(`^${way}_\\d+\\.csv$`).test(f)).flatMap(f => csv(`${D}/${f}`)); }, all = runsOf('on'), perWind = Math.min(...on.map(x => x.runs)), min = a => a.reduce((x, y) => y.min_gap_tip_m < x.min_gap_tip_m ? y : x),
    how = `smallest of ${all.length} runs of ten minutes, ${perWind} at each of ${on.length} wind speeds from 3 to 50 m/s, so ${perWind * 10} minutes of wind a speed and not a gap for fifty years; class B turbulence with waves, controller on, pitch drive with an assumed lag: validation/gap_sweep.mjs`;
  if (all.length !== on.reduce((a, x) => a + x.runs, 0)) { console.error('gap_sweep.csv does not hold the runs in gap_sweep/. Run node validation/gap_sweep.mjs join'); process.exitCode = 1; }
  put('gap_runs', all.length, 'runs of ten minutes', 'computed', 'counted in validation/gap_sweep/on_*.csv', { tol: 0 }); put('gap_runs_per_wind', perWind, 'runs of ten minutes', 'computed', 'counted in validation/gap_sweep.csv', { tol: 0 });
  put('smallest_gap_m', lo.min_gap_tip_m, 'm', 'computed', how, { tol: 0.02 }); put('smallest_gap_at_wind_m_s', lo.wind_m_s, 'm/s', 'computed', how, { tol: 0 }); put('smallest_gap_any_part_m', any, 'm', 'computed', how + '; any part of the outer 40 % of the blade', { tol: 0.02 });
  // the same weather with a drive that follows its order at once, as the published controller file has it, and with the pitch frozen at 0 deg
  const quick = runsOf('on_instant'), fine = r.filter(x => x.way === 'fine'); if (quick.length) { const q = min(quick), more = quick.map(x => x.min_gap_tip_m - all.find(y => y.wind_m_s === x.wind_m_s && y.seed === x.seed).min_gap_tip_m), V = quick.map(x => x.wind_m_s), h = `${quick.length} of the same runs, ${Math.min(...V)} to ${Math.max(...V)} m/s, with a pitch drive that follows its order at once, as the published controller file sets it`;
    put('smallest_gap_instant_drive_m', q.min_gap_tip_m, 'm', 'computed', h, { tol: 0.02 }); put('gap_gain_instant_drive_most_m', Math.max(...more), 'm', 'computed', h + '; the run that gains most', { tol: 0.05 }); put('gap_gain_instant_drive_least_m', Math.min(...more), 'm', 'computed', h + '; the run that gains least, below zero it loses', { tol: 0.2 }); }
  if (fine.length) { const f = min(fine), br = fine.filter(x => x.runs_broken).map(x => x.wind_m_s), h = `pitch frozen at 0 deg, generator on, ${fine[0].runs} runs of ten minutes at each of ${fine.length} wind speeds from ${fine[0].wind_m_s} to ${fine.at(-1).wind_m_s} m/s, up to the moment the machine breaks; our section data give too little torque in stall`;
    put('smallest_gap_frozen_pitch_m', f.min_gap_tip_m, 'm', 'computed', h, { tol: 0.02 }); if (br.length) put('frozen_pitch_breaks_from_m_s', Math.min(...br), 'm/s', 'computed', h + `; first break: ${fine.find(x => x.runs_broken).first_break}`, { tol: 0 }); }
  T.gap_sweep = { columns: Object.keys(r[0]), rows: r.map(x => Object.values(x)), note: 'fine: pitch frozen at 0 deg from 10 m/s, wind rising. stuck: pitch frozen at the angle for that mean wind. The _rot rows carry a correction for turning blades in stall; the pair is a band for what a stalled blade does. On NREL Phase VI the uncorrected data missed the torque in stall by up to 77 %.' };
  const one = min(all.filter(x => x.wind_m_s === lo.wind_m_s)), sim = createSim(d, weatherOf('on', one.wind_m_s, one.seed)), s = sim.s; let g = 99; const end = Math.min(TIMING.lead + TIMING.length, one.t_min_s + 5); while (s.t < end) { sim.step(); if (s.t >= TIMING.lead) g = Math.min(g, s.clearance.now); }
  put('smallest_gap_rerun_m', g, 'm', 'computed', `the run with the smallest gap, seed ${one.seed}, done again now up to its closest pass`, { tol: 0.02 });
  if (Math.abs(g - one.min_gap_tip_m) > 0.05) { console.error(`The stored sweep is out of date: run again gives ${g.toFixed(2)} m, stored ${one.min_gap_tip_m} m. Run validation/gap_sweep.mjs`); process.exitCode = 1; }
} else skipped.push('gap sweep (run validation/gap_sweep.mjs for a changed machine)');

writeFileSync(join(root, 'build/headlines.json'), JSON.stringify({ about: 'made by model/headlines.mjs; do not edit', machine: d.dial, reference_machine: isRef, numbers: N, tables: T, skipped }, null, 1) + '\n');
console.log(Object.entries(N).map(([k, v]) => `${k.padEnd(30)} ${String(v.value).padStart(9)} ${v.unit}${v.against ? `   (${v.against.value})` : ''}`).join('\n')); console.log(`${((performance.now() - t0) / 1000).toFixed(0)} s${skipped.length ? '; skipped: ' + skipped.join(', ') : ''}`);
