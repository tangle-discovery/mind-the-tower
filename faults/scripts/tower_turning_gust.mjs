#!/usr/bin/env node
// The published tower in the gust that turns (IEC 61400-1 case 1.4), taken apart: stress without any factor, then each factor in turn.
// Uses the project's simulator through analysis/edge/evaluate.mjs loads() for the runs, and its own section sums for the stress.
// usage: node tower_turning_gust.mjs [set]   set: published (default) | drawn
import { loads, taskList } from '../../analysis/edge/evaluate.mjs'; import { makeMachine } from '../../analysis/edge/machine.mjs';
const D = 241.94, set = process.argv[2] || 'published', design = set === 'drawn' ? { masses: 'as_built' } : {}, m = makeMachine(D, design);
console.log('tower top mass t', ((m.masses.hub_kg + m.masses.nacelle_kg + (m.masses.yaw_bearing_kg || 0) + 3 * m.blade.mass_kg) / 1000).toFixed(0), 'yield in the model MPa', m.limits.tower_yield_Pa / 1e6);
for (const t of taskList(D, design).filter(t => t.kind === 'ecg' || t.kind === 'eog' && t.ph === 0)) {
  const r = loads(t); const s = r.tower * m.limits.tower_yield_Pa / 1e6;   // MPa, no factor
  console.log(`${t.kind} ${t.V.toFixed(1)} sign ${t.sign ?? ''}: largest stress ${s.toFixed(0)} MPa at ${r.towerZ.toFixed(1)} m = ${(r.tower).toFixed(2)} of yield, root ${r.root.toFixed(0)} MNm, gap ${r.gap.toFixed(1)} m, ${r.broken || 'whole'}`);
}
