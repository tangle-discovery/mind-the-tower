// Rain erosion of the leading edge: years until the coating shows its first damage (end of incubation), along the blade.
// Plain JavaScript, no imports. Same file in the browser and in node.
//
//   erosionLife({ tipSpeed: 95, rotorRadius: 120.97 })                    -> years at the tip and along the span
//   erosionLife({ tipSpeed: 95, slow: { above: 5, tipSpeed: 70 } })       -> the same with "slow down in heavy rain"
//
// Physics, in order:
//   1. Rain of intensity I [mm/h] holds I / (mean fall speed) of water per cubic metre of air. Drop sizes: Best (1950).
//   2. The blade sweeps through it and collects a column of water H [m] on its nose. Impact speed = blade speed,
//      wind through the rotor, and the drop's own fall, added as vectors, averaged over the turn.
//   3. The coating stands H_allowed(v) = H100 (100/v)^m metres at impact speed v. Miner sum. Life = 1 / damage per year.
// What is left out: hail, sand, salt, sunlight, insects, bubbles under the coating, and the drop slowing down in the air
// that piles up in front of the nose (published effect: life x 2.0 to 2.3, Barfknecht and von Terzi 2025, table 1).

/** Coatings. H100: metres of collected water to first damage at 100 m/s. m: speed exponent. Sources in erosion/README.md. */
export const COATINGS = {
  gelcoat: { name: 'Bare polyester gelcoat', H100: 3.0, m: 7.7, range: { H100: [2.0, 4.3], m: [5.7, 9.5] }, kind: 'computed', from: 'upper bound from one published rig sample worn through to the glass in 60 min at 123 to 157 m/s, 30 to 35 mm/h (Haag, in Keegan et al. 2013, fig. 4)' },
  topcoat: { name: 'Polyurethane topcoat', H100: 24.4, m: 9.58, dropSize: true, range: { H100: [16.4, 24.4], m: [7.8, 11.2] }, kind: 'published', from: 'Bech et al. 2022, four drop sizes, law as printed in Barfknecht and von Terzi 2025, eqs 5 to 8' },
  oldtopcoat: { name: 'Conventional coating', H100: 5.8, m: 7.69, range: { H100: [2.9, 15.2], m: [5.7, 9.5] }, kind: 'published', from: 'Hawkins and Nyboe 2019, in Caboni et al. 2025, table 2' },
  tape: { name: 'New polyurethane tape', H100: 100, m: 7.7, range: { H100: [29, 210], m: [5.7, 9.5] }, kind: 'computed', from: 'lower bound: one published sample alive after 6 h at 150 m/s, 30 to 35 mm/h (Haag, in Keegan et al. 2013, fig. 5). The same tape failed after 1000 h of UV. Tape in service mostly peels before it erodes.' },
};

/** Rain climates. p: share of the year with rain. mu, sigma: lognormal of the intensity in mm/h. windier: hub wind in rain over hub wind overall,
 * windierPerLn: how much more for each unit of ln(I), because the heavy rain comes with the strong wind. mm: rain in a year, used to fix the total. */
export const RAIN = {
  nantucket: { name: 'Nantucket, US East Coast', p: 0.0728, mu: -0.1863, sigma: 1.0914, windier: 1.29, windierPerLn: 0.13, windierMax: 1.5, mm: 1011, kind: 'measured', from: 'rain_nantucket.json: 8.9 years of hourly reports' },
  dekooy: { name: 'De Kooy, Dutch North Sea', p: 0.067, mu: -0.1987, sigma: 0.9693, windier: 1.28, mm: 770, kind: 'published', from: 'Barfknecht and von Terzi 2025, eq. 12 and page 318: 6.80 m/s in rain against 5.32 dry' },
};

const HOURS = 8766;
const fall = d => Math.max(0.1, 9.65 - 10.3 * Math.exp(-0.6 * d));            // m/s, d in mm. Atlas, Srivastava and Sekhon 1973
const D = [], DD = 0.35; for (let d = DD / 2; d < 6.3; d += DD) D.push(d);     // drop classes, mm
const FALL = D.map(fall);
const softsign = (x, a, b) => a * x / (1 + Math.abs(x)) + b;
const LAW = D.map(d => ({ H100: softsign(d - 2.3, -17.1, 21.7), m: softsign(d - 2.1, -3.1, 8.9) })); // Bech 2022, d in mm

/** Metres of collected water the coating stands at impact speed v (m/s) for drop class i. */
function allowed(c, v, i) {
  if (c.dropSize && !c.fixedLaw) { const l = LAW[i]; return l.H100 * (c.scale ?? 1) * Math.pow(100 / v, l.m + (c.dm ?? 0)); }
  return c.H100 * Math.pow(100 / v, c.m);
}
/** Share of the water in the air carried by each drop class, and metres of water column per metre swept, for rain I in mm/h. */
function drops(I) {
  const a = 1.3 * Math.pow(I, 0.232), w = []; let s = 0, vbar = 0;
  for (let i = 0; i < D.length; i++) { const x = Math.pow(D[i] / a, 2.25), f = 2.25 * x / D[i] * Math.exp(-x); w.push(f); s += f; vbar += f * FALL[i]; }
  vbar /= s; for (let i = 0; i < w.length; i++) w[i] /= s;
  return { w, water: I / 3.6e6 / vbar };   // m3 of water per m3 of air
}

/** Damage per hour of rain I [mm/h] at blade section speed u [m/s] and wind through the rotor w [m/s]. */
export function damagePerHour(coating, I, u, wind = 7) {
  const r = drops(I); let d = 0; const NT = 8;
  for (let t = 0; t < NT; t++) {
    const c = Math.cos(2 * Math.PI * (t + 0.5) / NT);
    for (let i = 0; i < D.length; i++) { const v = Math.hypot(u + c * FALL[i], wind); d += r.w[i] * v / allowed(coating, v, i); }
  }
  return d / NT * r.water * 3600;
}

const DEFAULTS = { tipSpeed: 95, rotorRadius: 120.97, minTipSpeed: null, tsr: 9, cutIn: 3, cutOut: 25, weibullA: 9.767, weibullK: 2.12, rain: RAIN.nantucket, coating: COATINGS.topcoat, slow: null, stations: [0.3, 0.4, 0.5, 0.6, 0.7, 0.75, 0.8, 0.85, 0.9, 0.925, 0.95, 0.975, 1] };

const windier = (rain, lnI) => rain.windierPerLn ? Math.max(1, Math.min(rain.windierMax, rain.windier + rain.windierPerLn * lnI)) : (rain.windier ?? 1);
const wetShare = rain => rain.mm ? rain.mm / (HOURS * Math.exp(rain.mu + rain.sigma ** 2 / 2)) : rain.p;

/** Years to first damage. slow: { above: mm/h, tipSpeed: m/s } lowers the rotor speed whenever it rains harder than that. */
export function erosionLife(options = {}) {
  const o = { ...DEFAULTS, ...options }, R = o.rotorRadius, vmin = o.minTipSpeed ?? Math.min(o.tipSpeed, 0.5236 * 120.97);
  const c = typeof o.coating === 'string' ? COATINGS[o.coating] : o.coating, rain = typeof o.rain === 'string' ? RAIN[o.rain] : o.rain;
  const k = o.weibullK, n = o.stations.length, dmg = new Float64Array(n), dv = 1, NI = 16;
  const lo = rain.mu - 2.6 * rain.sigma, hi = rain.mu + 3.6 * rain.sigma, dl = (hi - lo) / NI, wet = wetShare(rain);
  let hoursSlow = 0, hoursRain = 0;
  for (let j = 0; j < NI; j++) {
    const l = lo + (j + 0.5) * dl, I = Math.exp(l), pI = dl / rain.sigma / 2.5066282746 * Math.exp(-0.5 * ((l - rain.mu) / rain.sigma) ** 2), A = o.weibullA * windier(rain, l);
    const tips = new Map();   // wind bins that share a tip speed are done once
    for (let v = o.cutIn + dv / 2; v < o.cutOut; v += dv) {
      const pv = Math.exp(-(((v - dv / 2) / A) ** k)) - Math.exp(-(((v + dv / 2) / A) ** k)), h = HOURS * wet * pI * pv; hoursRain += h;
      let tip = Math.max(vmin, Math.min(o.tipSpeed, o.tsr * v)); if (o.slow && I >= o.slow.above && tip > o.slow.tipSpeed) { tip = o.slow.tipSpeed; hoursSlow += h; }
      const axial = v < o.tipSpeed / o.tsr ? v * 2 / 3 : v * (1 - 0.33 * (o.tipSpeed / o.tsr / v) ** 2);
      const key = Math.round(tip * 10); let t = tips.get(key); if (!t) tips.set(key, t = { tip, h: 0, axial: 0 }); t.h += h; t.axial += h * axial;
    }
    for (const t of tips.values()) for (let s = 0; s < n; s++) dmg[s] += t.h * damagePerHour(c, I, t.tip * o.stations[s], t.axial / t.h);
  }
  const years = Array.from(dmg, d => 1 / d);
  return { span: o.stations, years, tipYears: years[n - 1], hoursOfRain: hoursRain, hoursSlow };
}

/** Energy given up by slowing down, MWh a year. powerAt(V, tipLimit) in W: pass (V, t) => power(machine, V, t) from ../energy/energy.mjs. */
export function slowDownCost(powerAt, options) {
  const o = { ...DEFAULTS, ...options }, rain = typeof o.rain === 'string' ? RAIN[o.rain] : o.rain; if (!o.slow) return 0;
  const k = o.weibullK, z0 = (Math.log(o.slow.above) - rain.mu) / rain.sigma, dz = 0.2; let e = 0;
  for (let z = z0 + dz / 2; z < 5; z += dz) {
    const pz = dz / 2.5066282746 * Math.exp(-z * z / 2), A = o.weibullA * windier(rain, rain.mu + z * rain.sigma);
    for (let v = 3.25; v < 25; v += 0.5) { const pv = Math.exp(-(((v - 0.25) / A) ** k)) - Math.exp(-(((v + 0.25) / A) ** k)); e += pz * pv * (powerAt(v, Infinity) - powerAt(v, o.slow.tipSpeed)); }
  }
  return e * HOURS * wetShare(rain) / 1e6;
}
