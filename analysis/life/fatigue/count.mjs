// Rainflow counting (ASTM E1049, three point) and Miner sums. Plain JavaScript.
/** Returns [range, mean, count] rows. */
export function rainflow(x) {
  const tp = []; for (let i = 0; i < x.length; i++) { const n = tp.length; if (n >= 2 && (tp[n - 1] - tp[n - 2]) * (x[i] - tp[n - 1]) >= 0) tp[n - 1] = x[i]; else if (!n || x[i] !== tp[n - 1]) tp.push(x[i]); }
  const s = [], out = [];
  for (const v of tp) { s.push(v); while (s.length >= 3) { const n = s.length, X = Math.abs(s[n - 1] - s[n - 2]), Y = Math.abs(s[n - 2] - s[n - 3]); if (X < Y) break; const m = (s[n - 2] + s[n - 3]) / 2; if (n === 3) { out.push([Y, m, 0.5]); s.shift(); } else { out.push([Y, m, 1]); s.splice(n - 3, 2); } } }
  for (let i = 1; i < s.length; i++) out.push([Math.abs(s[i] - s[i - 1]), (s[i] + s[i - 1]) / 2, 0.5]);
  return out;
}
/** Damage equivalent range at 1 Hz-style reference count nRef. */
export const del = (cycles, m, nRef) => (cycles.reduce((a, [r, , n]) => a + n * r ** m, 0) / nRef) ** (1 / m);
/** Miner damage of steel, two slope S-N curve in MPa: log10 N = a1 - m1 log10 S, second branch below the knee. */
export function steelDamage(cycles, { a1, m1, a2, m2, knee }, k = 1) { let d = 0; const S1 = 10 ** ((a1 - Math.log10(knee)) / m1); for (const [r, , n] of cycles) { const S = r * k; if (S <= 0) continue; d += n / 10 ** (S > S1 ? a1 - m1 * Math.log10(S) : a2 - m2 * Math.log10(S)); } return d; }
/** Miner damage of a laminate in strain, shifted linear Goodman diagram (GL 2010, 5.5.4). Rt, Rc: characteristic strains. */
export function laminateDamage(cycles, { Rt, Rc, m, gMa, gMb }, k = 1) { let d = 0; for (const [r, mean, n] of cycles) { const Sa = r * k / 2; if (Sa <= 0) continue; const num = Rt + Rc - Math.abs(2 * gMa * mean * k - Rt + Rc), N = (Math.max(num, 1e-6) / (2 * gMb * Sa)) ** m; d += n / N; } return d; }
/** The load factor at which the damage would be exactly 1: the utilisation is its inverse. Bisection on the whole spectrum, so knee and mean stress are respected. */
export function utilisation(damageAt) { let lo = 0.01, hi = 100; for (let i = 0; i < 24; i++) { const f = Math.sqrt(lo * hi); if (damageAt(f) > 1) hi = f; else lo = f; } return 1 / Math.sqrt(lo * hi); }
