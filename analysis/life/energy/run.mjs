#!/usr/bin/env node
// Energy at this site and at others, and where the published 77.4 GWh comes from. Writes energy.csv and summary.json
import { readFileSync, writeFileSync } from 'node:fs'; import { dirname, join } from 'node:path'; import { fileURLToPath } from 'node:url';
import { annualEnergy, weibullPdf, power } from './energy.mjs';
const here = dirname(fileURLToPath(import.meta.url)), root = join(here, '../../..');
const m = JSON.parse(readFileSync(join(root, 'build/derived.json'))), ref = JSON.parse(readFileSync(join(root, 'reference/iea15.json'))), rows = ref.performance.rows, PUB = 77.4;
const pub = v => { if (v < 3 || v > 25) return 0; let i = 1; while (i < rows.length - 1 && rows[i][0] < v) i++; const f = (v - rows[i - 1][0]) / (rows[i][0] - rows[i - 1][0]); return (rows[i - 1][2] + f * (rows[i][2] - rows[i - 1][2])) * 1e6; };
const curve = (A, k, cp = 1) => { let e = 0; for (let v = 0.005; v < 60; v += 0.01) e += Math.min(15e6, pub(v) * cp) * weibullPdf(v, A, k) * 0.01; return e * 8766 / 1e9; };
const A10 = 10 / 0.886227; // Rayleigh with a 10 m/s mean: IEC 61400-1 class I
const cases = [['this site, our curve', 9.767, 2.12, annualEnergy(m).gross_GWh], ['this site, published curve', 9.767, 2.12, curve(9.767, 2.12)], ['this site, published curve lifted to the report\'s rotor Cp 0.489', 9.767, 2.12, curve(9.767, 2.12, 0.489 / 0.4616)],
  ['IEC class I wind (10 m/s mean, k = 2), published curve', A10, 2, curve(A10, 2)], ['IEC class I wind, our curve', A10, 2, annualEnergy(m, { A: A10, k: 2 }).gross_GWh]];
// other coasts: round Weibull numbers to show the spread. ASSUMED, replace with your own coast.
for (const [n, A, k] of [['calm coast, A 8', 8, 2.1], ['breezy, A 9', 9, 2.2], ['windy, A 10.5 (Dutch North Sea at 150 m, DOWA in Barfknecht 2025: k 2.24)', 10.5, 2.24], ['very windy, A 12', 12, 2.2]]) cases.push([n, A, k, annualEnergy(m, { A, k }).gross_GWh]);
writeFileSync(join(here, 'energy.csv'), 'case,weibull_A_m_s,weibull_k,GWh_a_year_before_losses,capacity_factor,over_published_77_4\n' + cases.map(c => [`"${c[0]}"`, c[1].toFixed(3), c[2], c[3].toFixed(1), (c[3] * 1e9 / 8766 / 15e6).toFixed(3), (c[3] / PUB).toFixed(3)].join(',')).join('\n') + '\n');
const fine = annualEnergy(m, { dv: 0.01 }).gross_GWh, sum = { site_GWh: +cases[0][3].toFixed(1), site_published_curve_GWh: +cases[1][3].toFixed(1), published_GWh: PUB, gap_percent: +(100 * (cases[1][3] / PUB - 1)).toFixed(1), class_I_GWh: +cases[3][3].toFixed(1), class_I_gap_percent: +(100 * (cases[3][3] / PUB - 1)).toFixed(1), step_check: { dv_0_05: +cases[0][3].toFixed(3), dv_0_01: +fine.toFixed(3) }, after_losses_GWh: +annualEnergy(m, { wakeLoss: 0.08, availability: 0.95, electricalLoss: 0.03 }).net_GWh.toFixed(1), losses: 'assumed: wake 8%, availability 95%, cables 3%. Settled by the farm layout and a service record.',
  reading: 'The published 77.4 GWh is the energy in an IEC class I wind (10 m/s mean, Rayleigh), not at the site of the same report (8.65 m/s). The report does not say which wind it used; the match within 1% is our inference.' };
writeFileSync(join(here, 'summary.json'), JSON.stringify(sum, null, 1)); console.log(sum); console.log(cases.map(c => c[0] + ': ' + c[3].toFixed(1)).join('\n'));
