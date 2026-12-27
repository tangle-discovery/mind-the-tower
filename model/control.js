// The controller, in the manner of ROSCO (NREL's open reference controller): wind speed estimator, tip speed ratio tracking by torque,
// gain scheduled pitch, minimum pitch table with peak shaving, set point smoothing. Gains are the published ones, scaled by similarity.
import { interp } from './machine.js';
const R2D = 180 / Math.PI;
export function createController(d, cq, J, R) {
  const C = d.control, r = d.rating, rho = d.site.air_density_kg_m3, wr = r.rated_omega_rad_s, tr = r.rated_torque_Nm, A = Math.PI * R * R;
  const c = { wf: wr, wfd: 0, Iv: 0, Ip: 0, v: 10, vRef: 10, ss: 0, torque: 0, pitch: 0, minPitch: 0, wRefVS: wr, wRefPC: wr, vSlow: 10, stormTimer: 0 };
  c.reset = (v, omega, pitchDeg) => { c.wf = omega; c.wfd = 0; c.v = c.vRef = c.vSlow = v; c.ss = 0; c.pitch = pitchDeg; c.torque = Math.min(tr, v > 10.5 ? tr : cq.k * omega * omega); c.Iv = c.torque; c.Ip = pitchDeg / R2D; };
  // Start from standstill. The rotor speed says nothing about the wind yet, so the vane on the nacelle stands in for the estimator, and the pitch opens with the speed:
  // the blade at 70 % of the radius meets the air at atan(V / 0.7 w R); keeping it 8 deg below that angle gives strong lift without stall all the way up (assumed; any angle from 5 to 11 works).
  // In strong wind that is more than enough, so the speed follows a ramp and the pitch takes off what is too much: rated speed after 20 s plus 55 s at the reference size (assumed). The ramp runs on after the angle has let go.
  // Over when that asks for less than the minimum pitch, or the blade is close to its best tip speed ratio.
  c.start = false; c.ramp = null; c.begin = () => { c.start = true; c.ramp = 0; c.v = c.vRef = 0; c.torque = c.Iv = 0; };
  // dt, measured generator speed, measured blade pitch (deg). Sets c.torque (N m) and c.pitch (deg)
  c.step = (dt, w, pitchMeas, vane = 0) => {
    const wn = C.speed_filter_rad_s, z = C.speed_filter_damping; c.wfd += dt * (wn * wn * (w - c.wf) - 2 * z * wn * c.wfd); c.wf += dt * c.wfd;
    // wind speed that would explain how the rotor speeds up (immersion and invariance observer)
    const lam = Math.max(0.5, w * R / Math.max(1, c.v)), Qa = 0.5 * rho * A * R * c.v * c.v * cq.at(lam, pitchMeas), dw = (w - (c.wl ?? w)) / dt; c.wl = w; c.dw = (c.dw || 0) + dt * 2 * (dw - (c.dw || 0));
    c.v += dt * 0.8 / d.scale * Math.max(-3, Math.min(3, (J * c.dw + c.torque - Qa) / (tr) * 4)); c.v = Math.max(2, Math.min(60, c.v));
    if (c.start) { c.v = c.vRef = Math.max(2, vane); if (w * R / c.v > 0.8 * C.tsr || w > 0.97 * wr) c.start = false; }
    c.vRef += dt * C.vs_ref_filter_rad_s * (c.v - c.vRef);
    // set point smoother: keeps torque and pitch from fighting near rated wind
    const open = !c.start ? -90 : Math.atan2(c.v, 0.7 * Math.max(w, 0) * R) * R2D - 8, minP = c.minPitch = Math.max(open, interp(c.vRef, C.min_pitch.wind_m_s, C.min_pitch.pitch_deg)), tq = c.torque / tr;
    const del = ((c.pitch - minP) / R2D / 0.524 * C.ss_vs_gain - (1 - tq) * C.ss_pc_gain) * wr; c.ss += dt * C.setpoint_filter_rad_s * (del - c.ss);
    c.wRefPC = wr - Math.min(0, c.ss); if (c.ramp !== null) { c.ramp += dt * wr / (20 + 55 * d.scale); if (c.ramp >= wr) c.ramp = null; else c.wRefPC = Math.max(c.ramp, 0.02 * wr); } c.wRefVS = Math.max(r.min_omega_rad_s, Math.min(wr, C.tsr * c.vRef / R) - Math.max(0, c.ss));
    // torque
    const ev = c.wRefVS - c.wf, kp = C.torque_kp, ki = C.torque_ki, lim = Math.min(tr, C.max_torque_Nm); c.Iv = Math.max(0, Math.min(lim, c.Iv + dt * ki * ev));
    const tNew = Math.max(0, Math.min(lim, c.Iv + kp * ev)), dT = C.max_torque_rate * dt; c.torque += Math.max(-dT, Math.min(dT, tNew - c.torque));
    // pitch
    const e = c.wRefPC - c.wf, kpp = interp(c.pitch, C.pitch_kp_s.pitch_deg, C.pitch_kp_s.values), kip = interp(c.pitch, C.pitch_ki.pitch_deg, C.pitch_ki.values), lo = minP / R2D, hi = C.max_pitch_deg / R2D;
    if (c.start && e > 0) c.Ip = lo; // on the way up the angle above is the whole order
    c.Ip = Math.max(lo, Math.min(hi, c.Ip + dt * kip * e)); c.pitch = Math.max(minP, Math.min(C.max_pitch_deg, (c.Ip + kpp * e) * R2D));
  };
  return c;
}
