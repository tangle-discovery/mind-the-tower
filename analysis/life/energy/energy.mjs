// Annual energy for this machine at any coast. Plain JavaScript, no imports: same file in the browser and in node.
// machine = build/derived.json (or anything with the same rating and geometry fields).
//
// Method: power = min(rated, 1/2 rho A V^3 Cp(lambda) eta), rotor speed held between its minimum and rated,
// tip speed ratio 9 between. Cp(lambda) is the published envelope over pitch >= 0
// (reference/iea15/Cp_Ct_Cq.IEA15MW.txt), scaled by one factor so that its best value is the published 0.4616
// of the steady table. Then the Weibull integral over the year.
export const TSR = [2, 2.5, 3, 3.5, 4, 4.5, 5, 5.5, 6, 6.5, 7, 7.5, 8, 8.5, 9, 9.5, 10, 10.5, 11, 11.5, 12, 12.5, 13, 13.5, 14, 14.5];
export const CP_ENVELOPE = [0.0585, 0.0843, 0.1155, 0.1516, 0.1916, 0.235, 0.2806, 0.3257, 0.3689, 0.4041, 0.4316, 0.4514, 0.464, 0.4697, 0.4693, 0.464, 0.4587, 0.45, 0.4434, 0.4342, 0.423, 0.4144, 0.4039, 0.3915, 0.3773, 0.3615];
export const CP_BEST = 0.4616, TSR_DESIGN = 9.0;
const HOURS = 8766;

export function cpOf(lambda) {
  const n = TSR.length; if (lambda <= TSR[0]) return CP_ENVELOPE[0] * lambda / TSR[0]; if (lambda >= TSR[n - 1]) return CP_ENVELOPE[n - 1] * Math.max(0, 1 - (lambda - TSR[n - 1]) / 4);
  const x = (lambda - TSR[0]) / 0.5, i = Math.min(n - 2, Math.floor(x)), f = x - i;
  return (CP_ENVELOPE[i] + f * (CP_ENVELOPE[i + 1] - CP_ENVELOPE[i])) * CP_BEST / CP_ENVELOPE[TSR.indexOf(TSR_DESIGN)];
}
export function weibullPdf(v, A, k) { return v <= 0 ? 0 : k / A * (v / A) ** (k - 1) * Math.exp(-((v / A) ** k)); }

/** Rotor speed (rad/s) and tip speed (m/s) the controller asks for at hub wind V. tipLimit lowers the ceiling, as in heavy rain. */
export function rotorSpeed(machine, V, tipLimit = Infinity) {
  const R = machine.geometry.rotor_diameter_m / 2, r = machine.rating;
  let w = Math.max(r.min_omega_rad_s, Math.min(r.rated_omega_rad_s, TSR_DESIGN * V / R));
  w = Math.min(w, tipLimit / R);
  return { omega: w, tip: w * R, lambda: w * R / Math.max(V, 0.1) };
}
/** Electric power in W. With a lowered tip speed the machine cannot make up for speed with torque: a direct drive is held to its rated torque. */
export function power(machine, V, tipLimit = Infinity) {
  const r = machine.rating; if (V < r.cut_in_m_s || V > r.cut_out_m_s) return 0;
  const R = machine.geometry.rotor_diameter_m / 2, s = rotorSpeed(machine, V, tipLimit), rho = machine.site.air_density_kg_m3;
  const aero = 0.5 * rho * Math.PI * R * R * V ** 3 * cpOf(s.lambda) * r.gen_efficiency;
  const torqueCap = r.rated_torque_Nm * s.omega * r.gen_efficiency;
  return Math.min(r.power_W, aero, torqueCap);
}
/** Annual energy. A and k are the Weibull numbers at hub height for your coast. */
export function annualEnergy(machine, { A = machine.site.weibull_A_m_s, k = machine.site.weibull_k, wakeLoss = 0, availability = 1, electricalLoss = 0, dv = 0.05 } = {}) {
  let e = 0, atRated = 0, running = 0, mean = 0;
  for (let v = dv / 2; v < 60; v += dv) {
    const f = weibullPdf(v, A, k) * dv, p = power(machine, v);
    e += p * f; mean += v * f; if (p > 0) running += f; if (p >= 0.999 * machine.rating.power_W) atRated += f;
  }
  const net = (1 - wakeLoss) * availability * (1 - electricalLoss);
  return { gross_GWh: e * HOURS / 1e9, net_GWh: e * HOURS / 1e9 * net, capacityFactor: e / machine.rating.power_W, netCapacityFactor: e / machine.rating.power_W * net, meanWind: mean, hoursAtRated: atRated * HOURS, hoursRunning: running * HOURS };
}
