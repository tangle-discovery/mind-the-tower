#!/usr/bin/env node
// Writes erosion_span.csv, erosion_sensitivity.csv, slow_in_rain.csv and summary.json. Run from anywhere: node analysis/life/erosion/run.mjs
import { readFileSync, writeFileSync } from 'node:fs'; import { dirname, join } from 'node:path'; import { fileURLToPath } from 'node:url';
import { COATINGS, RAIN, erosionLife, slowDownCost } from './erosion.mjs'; import { power, annualEnergy } from '../energy/energy.mjs';
const here = dirname(fileURLToPath(import.meta.url)), m = JSON.parse(readFileSync(join(here, '../../../build/derived.json')));
const base = { tipSpeed: m.dial.tip_speed_m_s, rotorRadius: m.geometry.rotor_diameter_m / 2, minTipSpeed: m.rating.min_omega_rad_s * m.geometry.rotor_diameter_m / 2, weibullA: m.site.weibull_A_m_s, weibullK: m.site.weibull_k };
const stations = Array.from({ length: 29 }, (_, i) => 0.3 + i * 0.025), f = (x, d = 2) => d && x > 999 ? '>999' : x.toFixed(d), out = {};
const years = {}; for (const c of Object.keys(COATINGS)) years[c] = erosionLife({ ...base, coating: c, stations }).years;
writeFileSync(join(here, 'erosion_span.csv'), '# years to first damage of the leading edge, Nantucket rain, no slowing down. r_over_R measured from the rotor axis\nr_over_R,radius_m,rated_speed_m_s,' + Object.keys(COATINGS).map(c => c + '_years').join(',') + '\n' +
  stations.map((s, i) => [s.toFixed(3), (s * base.rotorRadius).toFixed(1), (s * base.tipSpeed).toFixed(1), ...Object.keys(COATINGS).map(c => f(years[c][i]))].join(',')).join('\n') + '\n');

// sensitivity: exponent, strength, tip speed, site
const rows = []; const tip = o => erosionLife({ ...base, ...o }).tipYears, T = COATINGS.topcoat;
for (const [k, c] of Object.entries(COATINGS)) { const r = [tip({ coating: c })]; for (const H100 of c.range.H100) for (const mm of c.range.m) { const v = tip({ coating: { H100, m: mm } }); r.push(v); rows.push(['strength', k, `H100=${H100} m=${mm}`, f(v)]); } out[k] = { tip_years: +r[0].toFixed(2), low: +Math.min(...r).toFixed(2), high: +Math.max(...r).toFixed(2), kind: COATINGS[k].kind }; }
// The tests ran at 90 to 150 m/s and the curves cross near 125 m/s. Turn the curve about that point, not about 100.
for (const mm of [7, 8, 9, 9.58, 10, 11, 12]) { const H125 = T.H100 * (100 / 125) ** T.m; rows.push(['exponent, held at 125 m/s', 'topcoat', `m=${mm}`, f(tip({ coating: { H100: H125 * 1.25 ** mm, m: mm } }))]); }
for (const v of [70, 75, 80, 85, 90, 95, 100, 105, 110, 120]) rows.push(['tip speed', 'topcoat', v, f(tip({ tipSpeed: v }))]);
for (const mm of [400, 600, 800, 1011, 1500, 2500]) rows.push(['rain a year, mm', 'topcoat', mm, f(tip({ rain: { ...RAIN.nantucket, mm } }))]);
rows.push(['site', 'topcoat', 'dekooy', f(tip({ rain: 'dekooy' }))]);
writeFileSync(join(here, 'erosion_sensitivity.csv'), 'what,coating,value,tip_years\n' + rows.map(r => r.join(',')).join('\n') + '\n');
const eff = Math.log(tip({ tipSpeed: 90 }) / tip({ tipSpeed: 100 })) / Math.log(100 / 90); out.effective_speed_exponent_of_life = +eff.toFixed(1);

// slow down in heavy rain
const P = (v, t) => power(m, v, t), aep = annualEnergy(m).gross_GWh * 1000, y0 = tip({}), g = []; let best = null;
for (const above of [0.5, 1, 1.5, 2, 3, 4, 5, 7.5, 10]) for (const t of [60, 65, 70, 75, 80, 85]) { const o = { ...base, slow: { above, tipSpeed: t } }, r = erosionLife(o), c = slowDownCost(P, o); g.push([above, t, f(r.tipYears), f(r.tipYears / y0), f(r.hoursSlow, 0), f(c, 0), (100 * c / aep).toFixed(3), f(c / (r.tipYears - y0), 0)]); }
writeFileSync(join(here, 'slow_in_rain.csv'), `# polyurethane topcoat, Nantucket. Without slowing down the tip lasts ${f(y0)} years and the machine makes ${f(aep / 1000, 1)} GWh a year before losses\nslow_when_rain_above_mm_h,slow_tip_speed_m_s,tip_years,times_longer,hours_a_year_slowed,MWh_lost_a_year,percent_of_AEP,MWh_a_year_per_extra_year_of_life\n` + g.map(r => r.join(',')).join('\n') + '\n');
for (let a = 0.3; a < 6; a += 0.05) for (let t = 63.3; t < 90; t += 2.5) { const o = { ...base, slow: { above: a, tipSpeed: t }, stations: [1] }, c = slowDownCost(P, o) / aep; if (c > 0.0085 && c <= 0.01) { const x = erosionLife(o).tipYears / y0; if (!best || x > best.times_longer) best = { above: +a.toFixed(2), tipSpeed: +t.toFixed(1), times_longer: +x.toFixed(2), percent: +(100 * c).toFixed(2) }; } }
out.best_at_1_percent_AEP = best;
const pick = { above: 2, tipSpeed: 70 }, po = { ...base, slow: pick }; out.chosen = { ...pick, tip_years: +tip(po).toFixed(1), MWh_a_year: +slowDownCost(P, po).toFixed(0), percent_AEP: +(100 * slowDownCost(P, po) / aep).toFixed(2), hours: +erosionLife(po).hoursSlow.toFixed(0) };

// field check, never tuned to: Anholt and London Array, SWT-3.6-120, opened 2013, blades taken down for new leading edges from April 2018
const an = { rotorRadius: 60, tipSpeed: 81.7, minTipSpeed: 31.4, tsr: 8, weibullA: 10.6, weibullK: 2.3, rain: { ...RAIN.dekooy, mm: 556 } }; out.anholt = { observed_years_to_repair_campaign: 4.6 }; for (const c of Object.keys(COATINGS)) out.anholt[c] = +erosionLife({ ...an, coating: c }).tipYears.toFixed(1);
const dk = { ...base, coating: { H100: 16.4, m: 7.78 }, rain: { ...RAIN.dekooy, mm: 600 } }; out.bech_2022_sites = { published_years: { Skagen: 2.8, Aalborg: 5.0 }, ours_windy_A_9_8: +erosionLife(dk).tipYears.toFixed(2), ours_calm_A_8_2: +erosionLife({ ...dk, weibullA: 8.2 }).tipYears.toFixed(2), ratio_drop_size_law_over_2_38mm: +(tip({}) / tip({ coating: { H100: 16.4, m: 7.78 } })).toFixed(2), published_ratio: 2.35 };
const chk = JSON.parse(readFileSync(join(here, 'check.json'))); out.second_method = { live_function: +y0.toFixed(2), joint_table_python: chk.tip_years_softsign, gap_percent: +(100 * (y0 / chk.tip_years_softsign - 1)).toFixed(0) };
writeFileSync(join(here, 'summary.json'), JSON.stringify(out, null, 1)); console.log(JSON.stringify(out, null, 1));
