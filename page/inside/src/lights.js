// The lamps the crew hung up, place by place: work lamps are tubes with two ends in the frame they hang in. [frame, end, end, colour, brightness, tube radius]
import { Vector3, Matrix4 } from 'three'; import { KEYS } from './path.js'; import { SP } from './spec.js';
const W = [1, .93, .80], C = [.80, .92, 1], N = [1, .80, .55], D = [.55, .72, .95];
export const RIG = {
  blade: { l: [['blade', [.9, -.35, 29.4], [.9, -.35, 30.4], W, .55, .02]], head: 1.4, amb: [.006, .0062, .007], amb2: [.004, .0038, .0035], ex: 1.25 },
  root: { l: [['blade', [-1.2, .6, 1.4], [-1.2, 1.5, 1.4], W, 2.2, .02], ['blade', [1.6, -1.2, .8], [.6, -1.9, .8], C, .8, .02]], head: .5, amb: [.016, .017, .02], amb2: [.010, .009, .008], ex: 1.2 },
  pitch: { l: [['blade', [1.9, 3.3, -1.5], [.9, 3.7, -1.5], W, 1.8, .02], ['blade', [-.6, 3.5, .1], [.2, 3.6, .1], C, .7, .02]], head: .4, amb: [.016, .017, .02], amb2: [.010, .009, .008], ex: 1.2 },
  hub: { l: [['rotor', [.9, -1.3, -.4], [.9, -.3, -1.2], W, 3.2, .025], ['rotor', [-1.6, 1.5, 1.2], [-1.6, .6, 1.9], N, 1.3, .025], ['drive', [-8.3, -.4, 1.0], [-8.3, .4, 1.0], C, 1.2, .02]], head: .7, amb: [.022, .023, .026], amb2: [.014, .013, .012], ex: 1.15 },
  mainbearing: { l: [['drive', [-8.66, -1.02, 1.00], [-8.66, -.80, 1.18], W, .045, .010], ['drive', [-7.30, -.35, 1.58], [-7.30, .25, 1.60], N, .30, .012], ['drive', [-7.46, .10, 2.06], [-7.46, .42, 2.03], C, .012, .008], ['drive', [-7.30, -1.42, .75], [-7.30, -1.05, 1.2], N, .22, .012]], head: .02, amb: [.0030, .0034, .0040], amb2: [.0016, .0015, .0014], ex: 1.2 },
  '.over': { l: [['drive', [-8.7, .75, 4.3], [-8.7, .55, 4.7], N, .26, .012], ['drive', [-7.62, .46, 5.40], [-7.62, -.46, 5.40], C, .12, .006]], head: .03, amb: [.004, .0045, .005], amb2: [.002, .002, .002], ex: 1.25 },
  airgap: { l: [['drive', [-7.60, .46, 4.70], [-7.60, -.46, 4.70], W, .16, .006], ['drive', [-7.62, .46, 5.44], [-7.62, -.46, 5.44], C, .10, .006], ['drive', [-5.25, -.12, 5.0738], [-5.25, .12, 5.0738], W, .02, .003]], head: .012, amb: [.006, .0065, .0075], amb2: [.004, .004, .004], ex: 1.3 },
  '.slit': { l: [['drive', [-5.25, -.12, 5.0738], [-5.25, .12, 5.0738], N, .06, .003], ['drive', [-7.40, .1, 5.0738], [-7.40, -.1, 5.0738], C, .006, .003]], head: .0, amb: [.010, .011, .013], amb2: [.006, .006, .006], ex: 1.3 },
  bedplate: { l: [['top', [-1.6, -2.9, 8.2], [-.2, -2.9, 8.2], C, 9, .03], ['top', [3.0, 2.6, 8.4], [4.6, 2.6, 8.4], C, 7, .03], ['top', [-2.2, .2, 4.4], [-1.6, .2, 4.0], N, 1.8, .02]], head: .4, amb: [.035, .038, .042], amb2: [.02, .019, .018], ex: 1.05 },
  yaw: { l: [['top', [.6, -2.2, 1.7], [1.5, -2.4, 1.7], W, 1.5, .02], ['top', [2.2, -.5, .5], [2.3, .2, .5], N, .5, .02]], head: .5, amb: [.018, .019, .022], amb2: [.010, .010, .009], ex: 1.15 },
  tower: { l: [['tower', [-2.4, 1.6, 78], [-2.4, 1.6, 79.2], C, 3, .02], ['tower', [2.6, 1.0, 52], [2.6, 1.0, 53.2], C, 3, .02], ['tower', [-2.4, 1.6, 28], [-2.4, 1.6, 29.2], C, 4, .02]], head: 1.4, amb: [.010, .011, .013], amb2: [.006, .006, .006], ex: 1.3 },
  flange: { l: [['tower', [3.6, -.4, 16.6], [4.3, -.1, 16.6], W, 1.4, .02], ['tower', [2.4, 2.2, 17.2], [3.0, 2.4, 17.2], C, 1.2, .02]], head: .35, amb: [.018, .019, .022], amb2: [.010, .010, .010], ex: 1.15 },
  waterline: { l: [['world', [-60, -160, 60], [60, -160, 60], D, 9000, 8]], head: 0, amb: [.16, .20, .24], amb2: [.05, .07, .075], ex: 1.0, fog: [.10, .125, .14, .004] },
  seabed: { l: [['world', [-14, -7, -25.5], [-12, -9, -25.5], [.75, .95, .95], 26, .06]], head: 9, amb: [.010, .030, .034], amb2: [.003, .007, .008], ex: 1.25, fog: [.004, .017, .020, .075] },
};
export function lights(E) {
  if (RIG.mainbearing.R !== SP.R) { RIG.mainbearing.R = SP.R; const k = SP.R / 1.6; for (const l of RIG.mainbearing.l) for (const e of [l[1], l[2]]) { e[0] += SP.X + 7.8; e[1] *= k; e[2] *= k; } } // the lamps hang from the row, wherever it stands
  const seq = KEYS.map(k => RIG[k[0]] || null); let last = null; const near = KEYS.map((k, i) => { if (seq[i]) return i; let a = i, b = i; while (a >= 0 && !seq[a]) a--; while (b < KEYS.length && !seq[b]) b++; return b - i <= i - a || a < 0 ? b : a; }); void last;
  const v = new Vector3(), m = new Matrix4(), L = { exposure: 1.2 }, U = E.shared, mix = (a, b, t) => a + (b - a) * t, NUL = [0, 0, 0, 0];
  L.set = (u, cam, view) => { const i = Math.min(KEYS.length - 2, Math.max(0, Math.floor(u))), t = u - i, A = RIG[KEYS[near[i]][0]], B = RIG[KEYS[near[i + 1]][0]], f = t * t * (3 - 2 * t), use = []; for (const l of A.l) use.push([l, A === B ? 1 : 1 - f]); if (A !== B) for (const l of B.l) use.push([l, f]); use.sort((a, b) => b[1] - a[1]);
    for (let k = 0; k < 4; k++) { const q = use[k], c = U.uLC.value[k]; if (!q || q[1] < .003) { c.set(0, 0, 0, 0); continue; } const [fr, a, b, col, I, r] = q[0]; if (fr === 'tower') m.identity(); else m.copy(E.frames[fr].matrixWorld); m.premultiply(cam.matrixWorldInverse); U.uLA.value[k].fromArray(a).applyMatrix4(m); U.uLB.value[k].fromArray(b).applyMatrix4(m); const w = I * q[1] * 3.1; c.set(col[0] * w, col[1] * w, col[2] * w, r); }
    const s = view.size, g = mix(A.head, B.head, f); U.uHead.value.set(g * s * s * 1.6, Math.cos(.30), Math.cos(.62), s * s * .04); U.uHeadP.value.set(.07 * s, .12 * s, 0); for (const [n, k] of [['uAmb', 'amb'], ['uAmb2', 'amb2']]) U[n].value.set(...[0, 1, 2].map(j => mix(A[k][j], B[k][j], f)), 1); const fa = A.fog || NUL, fb = B.fog || NUL; U.uFog.value.set(...[0, 1, 2, 3].map(j => mix(fa[j], fb[j], f))); L.exposure = mix(A.ex, B.ex, f); };
  return L;
}
