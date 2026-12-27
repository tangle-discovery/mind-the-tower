#!/usr/bin/env node
// Does the tower frequency move smoothly with size, and does the element length matter? One line per diameter; a jump means a bad mesh.
import { makeMachine } from './machine.mjs'; import { buildTower } from '../../model/tower.js';
let last = null, worst = 0; for (let D = 120; D <= 345; D += 5) { const m = makeMachine(D, {}), f = [5, 2.5].map(el => { try { return buildTower(m, { el }).freqGuess[0]; } catch (e) { return NaN; } }), trend = f[0] * D ** 0.65; const bad = !(Math.abs(f[0] / f[1] - 1) < 0.005) || last && Math.abs(trend / last - 1) > 0.02; last = trend; if (bad) worst++; if (bad || D % 30 === 0) console.log(D, f.map(x => x.toFixed(4)).join(' '), bad ? 'BAD' : ''); }
console.log(worst, 'bad of 46');
