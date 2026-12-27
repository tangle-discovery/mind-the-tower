// Where the rotor really is: the model is asked after every step where each blade lies, bent and pitched, and a picture is the blend of the last two steps, so slowed time stays smooth.
import { Vector3 } from 'three';
import { NF } from './world.js';
const PI = Math.PI, V3 = (x = 0, y = 0, z = 0) => new Vector3(x, y, z), mix = (a, b, t) => a + (b - a) * t, clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const wrap = a => ((a + PI) % (2 * PI) + 2 * PI) % (2 * PI) - PI;
export function makeFrames(sim, machine) {
  const S = sim.s, G = machine.geometry, bl = machine.blade, F = {}, A = new Float32Array(NF * 48), B = new Float32Array(NF * 48), fd = new Float32Array(NF * 64), tA = { t: S.t, az: S.azimuth, gap: 99, pitch: [0, 0, 0] }, tB = { t: S.t, az: S.azimuth, gap: 99, pitch: [0, 0, 0] }, tp = [0, 0, 0];
  const sec = machine.tower.sections, od = z => { for (let i = 1; i < sec.length; i++) if (z < sec[i].z_m) { const f = (z - sec[i - 1].z_m) / Math.max(1e-6, sec[i].z_m - sec[i - 1].z_m); return sec[i - 1].od_m + f * (sec[i].od_m - sec[i - 1].od_m); } return sec[sec.length - 1].od_m; };
  const fw = new Float32Array(NF * 64); let cy = 1, sy = 0; // the model lives in the frame of the nacelle; the world sees it turned by the yaw
  const f = { fd, fw, A, B, od, yaw: 0, turn(v) { if (!f.yaw) return v; const x = v.x, y = v.y; return v.set(cy * x - sy * y, sy * x + cy * y, v.z); }, wind(x, y, z, o) { if (!f.yaw) return sim.wind(x, y, z, o); sim.wind(cy * x + sy * y, cy * y - sy * x, z, o); const a = o[0], b = o[1]; o[0] = cy * a - sy * b; o[1] = sy * a + cy * b; return o; }, now: { t: S.t, az: S.azimuth, last: S.t, dt: 0, gap: 99, pitch: [0, 0, 0] }, axis: V3(1), up: V3(0, 0, 1), hub: V3(0, 0, G.hub_height_m), tips: [0, 1, 2].map(() => ({ p: [0, 0, 0] })), L: G.blade_length_m,
    at: (a, s) => { let i = 1; while (i < bl.span.length - 1 && bl.span[i] < s) i++; const t = clamp((s - bl.span[i - 1]) / (bl.span[i] - bl.span[i - 1])); return mix(a[i - 1], a[i], t); }, chord: bl.chord_m, offset: bl.pitch_axis_offset_m,
    tower(z) { return sim.towerPoint(z, tp) || tp; },
    sample() { A.set(B); Object.assign(tA, tB); tB.t = S.t; tB.az = S.azimuth; tB.gap = S.clearance.now; tB.pitch = [...S.pitch]; for (let b = 0; b < 3; b++) for (let i = 0; i < NF; i++) { const q = sim.bladeFrame(b, i / (NF - 1), F) || F, R = [q.position, q.tangent, q.chordwise, q.normal]; for (let r = 0; r < 4; r++) { const o = ((b * 4 + r) * NF + i) * 4, v = R[r]; B[o] = v[0]; B[o + 1] = v[1]; B[o + 2] = v[2]; } } },
    blend(k) { const n = f.now; for (let i = 0; i < B.length; i++) fd[i] = A[i] + (B[i] - A[i]) * k; n.t = mix(tA.t, tB.t, k); n.az = tA.az + wrap(tB.az - tA.az) * k; n.gap = mix(tA.gap, tB.gap, k); for (let b = 0; b < 3; b++) n.pitch[b] = mix(tA.pitch[b], tB.pitch[b], k); n.dt = clamp(n.t - n.last, 0, .5); n.last = n.t;
      f.hub.set(0, 0, 0); for (let b = 0; b < 3; b++) { const o = b * 4 * NF * 4; f.hub.x += fd[o] / 3; f.hub.y += fd[o + 1] / 3; f.hub.z += fd[o + 2] / 3; }
      const til = G.tilt_deg * PI / 180 + (S.tower.topPitch || 0); f.axis.set(Math.cos(til), 0, -Math.sin(til)); f.up.set(Math.sin(til), 0, Math.cos(til)); f.hub.addScaledVector(f.axis, Math.sin(G.cone_deg * PI / 180) * G.hub_radius_m); },
    // the same in the world, for everything that is drawn
    world(yaw = 0) { f.yaw = yaw; cy = Math.cos(yaw); sy = Math.sin(yaw); if (!yaw) fw.set(fd); else for (let i = 0; i < fd.length; i += 4) { const x = fd[i], y = fd[i + 1]; fw[i] = cy * x - sy * y; fw[i + 1] = sy * x + cy * y; fw[i + 2] = fd[i + 2]; } for (let b = 0; b < 3; b++) { const e = (b * 4 * NF + NF - 1) * 4; for (let j = 0; j < 3; j++) f.tips[b].p[j] = fw[e + j]; } },
    // a point of a blade: b, span 0..1, r: 0 position, 1 outward, 2 chordwise, 3 normal
    get(b, i, r, out) { const o = ((b * 4 + r) * NF + i) * 4; return out.set(fd[o], fd[o + 1], fd[o + 2]); } };
  f.sample(); f.sample(); f.blend(1); f.world(0); return f;
}
