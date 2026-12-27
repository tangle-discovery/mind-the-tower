// The way of the load, from the blade to the seabed. Every key stands in the frame of the iron it belongs to, so the visitor rides with the part. Units: metres in that frame.
// [name (places have the names of page/SCENES.md, the rest start with a dot), frame, eye, look at, up, field of view (vertical, degrees, on a tall phone), size of a step there, how much thumb it takes to reach the next key]
// round the main bearing: angle from the top (towards -y), metres off the sawn face, metres out from the roller middle, and the same for the point looked at
import { SP } from './spec.js'; import { CUT } from './gap.js';
const at = (p, d, t) => { p *= Math.PI / 180; const x = SP.X - d * SP.cb + t * SP.sb, r = SP.R + d * SP.sb + t * SP.cb; return [x, -Math.sin(p) * r, Math.cos(p) * r]; };
// on a tall screen the row of rollers climbs the screen, on a wide one it runs across
const RING = { '.edge': [[84, .62, -.09, 66, -.055, 62], [80, .60, -.09, 62, -.01, 48]], '.climb': [[56, .60, -.11, 38, -.08, 63], [45, .60, -.09, 28, -.01, 47]], 'mainbearing': [[31, .61, -.130, 12, -.100, 65], [17, .62, -.10, 3, -.055, 50]] };
export function shape(tall) { for (const k of KEYS) { const q = RING[k[0]]; if (!q) continue; const [p, d, t, p2, t2, fov] = q[tall ? 0 : 1], a = (tall ? p2 : p2 + 6) * Math.PI / 180; k[2] = at(p, d, t); k[3] = at(p2, 0, t2); k[4] = tall ? [0, Math.cos(a), Math.sin(a)] : [0, -Math.sin(a), Math.cos(a)]; k[5] = fov; } const q = KEYS[IX.airgap]; q[2] = [CUT.x - (tall ? .58 : .50), tall ? .02 : .012, tall ? 5.066 : 5.055]; q[3] = [CUT.x, tall ? .002 : 0, tall ? 5.066 : 5.055]; q[4] = [0, 1, 0]; q[5] = tall ? 66 : 66; }
export const KEYS = [
  ['blade', 'blade', [-.30, .15, 27.9], [-.25, .10, 34], [1, 0, 0], 66, 1, 1.2],
  ['.back', 'blade', [-.30, .15, 24.0], [-.1, .1, 15], [1, 0, 0], 66, 1, 1.4],
  ['.near', 'blade', [-.2, .1, 9.0], [0, .3, 0], [1, 0, 0], 62, 1, 1.1],
  ['root', 'blade', [.35, .55, 1.25], [1.05, 2.45, -.02], [0, 0, 1], 58, .6, 1.2],
  ['pitch', 'blade', [1.05, 3.55, -.95], [.35, 2.55, -.28], [0, 0, 1], 52, .5, 1.2],
  ['hub', 'rotor', [-2.0, 0, -2.2], [.6, .5, 1.6], [0, 0, 1], 74, 1, 1.2],
  ['.mouth', 'drive', [-10.3, .2, .25], [-7.8, -.25, .25], [0, 0, 1], 64, 1, 1.0],
  ['.edge', 'drive', [0, 0, 0], [0, 0, 0], [0, 0, 1], 60, .4, .9],
  ['.climb', 'drive', [0, 0, 0], [0, 0, 0], [0, 0, 1], 60, .4, .9],
  ['mainbearing', 'drive', [0, 0, 0], [0, 0, 0], [0, 0, 1], 60, .4, 1.2],
  ['.over', 'drive', [-9.3, -.75, 3.95], [-7.5, -.02, 4.62], [0, 0, 1], 60, .6, 1.0],
  ['airgap', 'drive', [0, 0, 0], [0, 0, 0], [0, 0, 1], 60, .3, 1.5],
  ['.slit', 'drive', [-7.05, 0, 5.0736], [-6.05, .04, 5.0730], [0, 0, 1], 64, .010, 1.4],
  ['.out', 'drive', [-5.75, 0, 5.0735], [-5.0, 0, 5.074], [0, 0, 1], 70, .010, .8],
  ['bedplate', 'top', [2.6, -2.6, 3.4], [-2.6, .4, 4.0], [0, 0, 1], 66, 1, 1.1],
  ['yaw', 'top', [1.35, -1.75, 1.05], [2.9, -2.6, .22], [0, 0, 1], 56, .6, 1.1],
  ['.hatch', 'tower', [-.6, -.6, 138], [0, .6, 100], [0, 1, 0], 70, 1, 1.0],
  ['tower', 'tower', [-.9, -1.1, 70], [.9, 1.4, 40], [0, 1, 0], 72, 1, 1.4],
  ['flange', 'tower', [3.1, .1, 16.35], [4.8, 1.15, 15.1], [0, 0, 1], 56, .5, 1.3],
  ['.side', 'world', [-13, -10, 11], [0, 0, 6], [0, 0, 1], 60, 2, 1.0],
  ['waterline', 'world', [-11.5, -8.5, 2.6], [0, 0, 3.2], [0, 0, 1], 62, 2, 1.3],
  ['.down', 'world', [-12, -9, -8], [0, 0, -12], [0, 0, 1], 64, 2, 1.2],
  ['seabed', 'world', [-13, -10, -26.6], [0, 0, -28.6], [0, 0, 1], 60, 2, 1],
];
export const PLACES = KEYS.map((k, i) => [k[0], i]).filter(k => k[0][0] !== '.');
const IX = Object.fromEntries(KEYS.map((k, i) => [k[0], i])); export const K = (n, d = 0) => IX[n] + d;
