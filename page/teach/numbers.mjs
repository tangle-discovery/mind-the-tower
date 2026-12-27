// The numbers the machine says about itself, at the place where they act, now.
// Four kinds, and each says which it is: model = the running model gives it (model/sim.js, s.*). hand = one line of hand work on the running model, written out below with its inputs. file = calculated once, in analysis/. assumed = nobody has it on file; the reason stands beside it.
// createNumbers(sim, { count }) -> { get(key, { blade, span }) -> { v, text, unit, kind, how } }. SI inside, everyday units outside. values.json comes from machine/layout.py through paths.py, so another rotor diameter brings its own bolts and circles.
import losses from '../../analysis/nacelle/generator/losses.json' with { type: 'json' };
import cooling from '../../analysis/nacelle/cooling.json' with { type: 'json' };
import V from './values.json' with { type: 'json' };
const G = 9.81, hyp = Math.hypot, lerp = (x, X, Y) => { let i = 1; while (i < X.length - 1 && X[i] < x) i++; const f = Math.max(0, Math.min(1, (x - X[i - 1]) / (X[i] - X[i - 1]))); return Y[i - 1] + f * (Y[i] - Y[i - 1]); };
export const show = v => { const a = Math.abs(v), t = a >= 1e4 ? Math.round(v / 100) * 100 : Number.isInteger(v) ? v : a >= 100 ? Math.round(v) : a >= 10 ? v.toFixed(1) : a >= 1 ? v.toFixed(1) : a >= .095 ? v.toFixed(2) : a < 5e-4 ? '0' : v.toFixed(3); return String(t).replace(/^-/, '−').replace(/\B(?=(\d{3})+$)/g, a >= 1e4 ? ' ' : ''); };
export function createNumbers(sim, { count = () => 0 } = {}) {
  const s = sim.s, d = sim.machine, B = d.blade, Lb = d.geometry.blade_length_m, rated = d.rating.power_W, w0 = d.rating.rated_omega_rad_s, T0 = d.rating.rated_torque_Nm, eta = d.rating.gen_efficiency, L = s.loads;
  const shaft = () => Math.max(0, s.torqueGen * s.omega), part = k => { const p = losses.map(r => r.p_shaft_MW / losses.at(-1).p_shaft_MW), x = Math.max(p[0], shaft() / (T0 * w0)); return lerp(x, p, losses.map(r => r[k])); };
  const size = rated / 15e6, genLoss = () => part('loss_kW') * size * (shaft() > 1e4 ? 1 : 0), conv = () => .020 * s.power, trafo = () => .008 * s.power;
  // main bearing friction: the torque of each row on file (analysis/nacelle/bearings/results.json, factor 0.0022 after NSK), in step with the load the row carries now. Load of a row: radial and axial together. A row that leans 45 degrees pushes along the shaft when it is loaded across it (lean, mean on file), and the rear row takes the thrust on top; with the mean loads this gives the loads behind the filed torques to 0.3 %
  const MB = V.bearing, drag = () => { const a = MB.lean * L.mainBearingRadial1; return MB.torque_Nm[0] * hyp(L.mainBearingRadial1, a) / MB.load_N[0] + MB.torque_Nm[1] * hyp(L.mainBearingRadial2, a + L.mainBearingAxial) / MB.load_N[1]; }, rub = () => drag() * s.omega / 1e3, heat = () => genLoss() + (conv() + trafo()) / 1e3 + rub();
  const out = () => Math.max(0, s.power - conv() - trafo()), grid = () => out() / (Math.sqrt(3) * 66e3);
  const air = () => { const q = cooling.generator_air.flow_m3_s * Math.cbrt(part('fan') / losses.at(-1).fan); return { q, rise: genLoss() * .947 / (q * 1.0757 * 1.007 * size || 1) }; };
  const wind = () => Math.max(1, s.windHub), face = cooling.roof.face_m2, blow = () => face * .45 * wind() * 1.10 * 1007 * size, OUT = 25, m = cooling.water.flow_kg_s * size, Cw = m * 3550; // the roof cooler as in analysis/nacelle/cooling.py: cross flow, 900 m2 of fin a m3, 48 W/m2K; 25 degrees outside, the day for which the winding sum holds
  const roof = () => { const Q = heat() * 1e3, Ca = blow(), Cm = Math.min(Ca, Cw), Cr = Cm / Math.max(Ca, Cw), n = 48 * 900 * face * .40 / Cm, e = 1 - Math.exp(n ** .22 / Cr * (Math.exp(-Cr * n ** .78) - 1)); return { hot: OUT + Q / (e * Cm), cold: OUT + Q / (e * Cm) - Q / Cw, air: Q / Ca }; };
  const at = (b, u, a) => lerp(u, B.span, a[b] ? a : a), force = (b, u, k) => lerp(u, B.span, s.blade[b][k]);
  const flapAt = (b, u) => { let M = 0; for (let i = 1; i < B.span.length; i++) { const z = (B.span[i] + B.span[i - 1]) / 2; if (z > u) M += (s.blade[b].fn[i] + s.blade[b].fn[i - 1]) / 2 * (z - u) * Lb * (B.span[i] - B.span[i - 1]) * Lb; } return M; };
  const stud = (M, n, D, N = 0) => 4 * M / (n * D) + N / n, moment = z => { const zt = d.geometry.tower_top_m, z0 = d.geometry.tower_base_m, zm = -d.geometry.water_depth_m, P = [[zm, L.mudlineFA, L.mudlineSS], [z0, L.towerBaseFA, L.towerBaseSS], [zt, L.towerTopFA, L.towerTopSS]], c = k => lerp(z, P.map(p => p[0]), P.map(p => p[k])); return hyp(c(1), c(2)); };
  const RUN = 'running model', HAND = 'sum by hand', K = (v, unit, kind, how, digits) => ({ v, unit, kind, how, digits }), M = 1e6, k = 1e3, topWeight = () => (d.masses.hub_kg + d.masses.nacelle_kg + 3 * B.mass_kg) * G;
  const F = {
    // the push
    skin: ({ blade, span }) => K(Math.abs(force(blade, span, 'fn')) / k, 'kN', 'model', `s.blade.fn at ${Math.round(span * 100)} % of the blade: the air's push on one metre, square to the rotor`),
    skin_turns: ({ blade, span }) => K(Math.abs(force(blade, span, 'ft')) / k, 'kN', 'model', 's.blade.ft: the part that pulls round'),
    cap: ({ blade }) => { const u = .22, h = lerp(u, B.span, B.chord_m) * lerp(u, B.span, B.rthick) * .95; return K(flapAt(blade, u) / h / M, 'MN', 'hand', `bending at 22 % of the blade, summed from s.blade.fn, over the ${h.toFixed(2)} m between the two caps. Swinging mass left out`); },
    root: ({ blade }) => { const o = s.blade[blade], n = count('blade_stud_m48') / 3 || V.root.n; return K(stud(hyp(o.rootFlap, o.rootEdge), n, V.root.bcd) / k, 'kN', 'hand', `4 M / (n D): M from s.blade.rootFlap and rootEdge, ${n} studs on a circle of ${V.root.bcd} m. Shared between stud and joint, so the stud itself feels much less`); },
    pitch: ({ blade }) => { const o = s.blade[blade]; return K(hyp(o.rootFlap, o.rootEdge) / M, 'MN m', 'model', 's.blade.rootFlap and rootEdge together'); },
    hub: () => K(s.thrust / M, 'MN', 'model', 's.thrust, the push of the wind on all three blades'),
    wind: () => K(s.windHub, 'm/s', 'model', 's.windHub'),
    bearing: () => K(L.mainBearingRadial1 / M, 'MN', 'model', 's.loads.mainBearingRadial1: balance of the shaft with hub, blades and generator rotor hanging on it, bearing places as drawn'),
    nose: () => K(L.mainBearingAxial / M, 'MN', 'model', 's.loads.mainBearingAxial'),
    bedplate: () => K(Math.abs(L.towerTopFA) / M, 'MN m', 'model', 's.loads.towerTopFA: weight in front of the tower minus the push of the wind on its lever'),
    yaw: () => K((4 * hyp(L.towerTopFA, L.towerTopSS) / (V.yaw.balls * V.yaw.circle * Math.SQRT1_2) + topWeight() / (V.yaw.balls * Math.SQRT1_2)) / k, 'kN', 'hand', `4 M / (n D sin 45) + weight / (n sin 45), the sum of analysis/nacelle/joints.py, ${V.yaw.balls} balls on ${V.yaw.circle} m`),
    lean: () => K(hyp(s.tower.topFA, s.tower.topSS), 'm', 'model', 's.tower.topFA and topSS'),
    sway: () => K(1 / .172, 's', 'file', 'first swing of the tower in the running model, let go by hand: 0.172 Hz, validation/ledger.md. The reference report says 0.170'),
    flange: () => K(hyp(L.towerBaseFA, L.towerBaseSS) / M, 'MN m', 'model', 's.loads.towerBaseFA and SS'),
    joint: () => { const f = V.flange.F0_pile_tp; return K(Math.max(0, stud(moment(f.z), f.n, f.bcd) - (topWeight() + B.mass_kg * 0 + 1.6e7) / f.n) / k, 'kN', 'hand', `4 M / (n D) minus the weight above, ${f.n} studs on ${f.bcd} m; M drawn straight between the foot of the tower and the sea bed; 1600 t of tower and collar, build.json`); },
    pile: () => K(hyp(L.mudlineFA, L.mudlineSS) / M, 'MN m', 'model', 's.loads.mudlineFA and SS, where the pile enters the sand'),
    wave: () => K(Math.abs(L.waveForce) / M, 'MN', 'model', 's.loads.waveForce'),
    sand: () => K(Math.abs(L.mudlineFA - L.towerBaseFA) / (d.geometry.tower_base_m + d.geometry.water_depth_m) / M, 'MN', 'hand', 'the bending grows from the foot of the tower to the sea bed; growth over height is the side push that the sand must return'),
    // the current
    magnet: () => K(s.omega / (2 * Math.PI) * V.gen.poles / 2, 'times a second', 'hand', `turns a second times ${V.gen.poles / 2} pairs of poles`),
    coil: () => K(462.4 * s.torqueGen / T0, 'A', 'hand', 'rated 462 A in one path (analysis/nacelle/generator/results.json), in step with the torque'),
    cable: () => K(924.8 * s.torqueGen / T0, 'A', 'hand', 'rated 925 A a phase in each of four windings (analysis/nacelle/generator/results.json), in step with the torque'),
    volts: () => K(2897 * s.omega / w0, 'V', 'hand', 'rated 2897 V between two phases, in step with the speed; the drop inside the coils taken as constant'),
    converter: () => K(conv() / k, 'kW', 'assumed', '2.0 % of the power, assumed in analysis/nacelle/cooling.py; the heat run of a maker would settle it'),
    amps_low: () => K(s.power * .98 / (Math.sqrt(3) * 3300), 'A', 'hand', 'power over root three times 3300 V'),
    transformer: () => K(grid(), 'A', 'hand', 'power over root three times 66 000 V'), switch: () => K(grid(), 'A', 'hand', 'power over root three times 66 000 V'),
    tower_cable: () => K(3 * grid() ** 2 * .0225e-6 * V.tower_cable_m / 300e-6 / k, 'kW', 'hand', `3 I² R: ${V.tower_cable_m} m of 300 mm² copper at 90 degrees, 0.0225 Ω mm²/m`),
    power: () => K(s.power / M, 'MW', 'model', 's.power, at the terminals of the generator'),
    sea: () => K(out() / M, 'MW', 'hand', 's.power minus 2.0 % in the converter and 0.8 % in the transformer, both assumed'),
    share: () => K(s.powerAero > 1e5 ? 100 * out() / Math.max(shaft(), 1) : 0, '%', 'hand', 'power into the sea cable over power in the shaft'),
    // the heat
    copper: () => K(part('T_cu') - (shaft() > 1e4 ? 0 : 12), '°C', 'file', 'analysis/nacelle/generator/losses.json, mean of the copper with air of 40 degrees going in'),
    gap: () => K(40 + air().rise * .955, '°C', 'hand', 'air goes in at 40 degrees; heat of analysis/nacelle/generator/losses.json over the air of the fans'),
    cooler: () => K(genLoss() / 20, 'kW', 'file', 'analysis/nacelle/generator/losses.json, over 20 coolers'),
    warm: () => K(roof().hot, '°C', 'hand', 'roof cooler as in analysis/nacelle/cooling.py, on a day of 25 degrees'), cold: () => K(roof().cold, '°C', 'hand', 'the same sum, after the cooler'),
    roof: () => K(heat(), 'kW', 'hand', 'generator from analysis/nacelle/generator/losses.json, converter 2.0 % and transformer 0.8 % assumed, main bearing friction from analysis/nacelle/bearings, handed to the water in an oil cooler'),
    windwarm: () => K(roof().air, '°C', 'hand', `all of the heat into the air that blows through ${face} m² of cooler, at 0.45 of the wind speed (assumed)`),
    drag: () => K(drag() / k, 'kN m', 'file', 'main bearing friction, both rows: analysis/nacelle/bearings/results.json, in step with the load now'),
    friction: () => K(rub(), 'kW', 'file', `main bearing friction, both rows: torque of analysis/nacelle/bearings/results.json in step with the load now, times the turning speed; on file ${(MB.heat_W / 1e3).toFixed(1)} kW with the mean load at full speed`),
    beroil: () => K(MB.oil_l_min, 'litres a minute', 'file', 'analysis/nacelle/bearings/results.json: carries the friction heat of both rows with 10 degrees of warming'),
    kettles: () => K(heat() / 2.2, '', 'hand', 'kettles of 2.2 kW'),
    // water and oil
    pump: () => K(cooling.water.flow_l_min * size, 'litres a minute', 'file', 'analysis/nacelle/cooling.json, so that the water warms by 10 degrees at full power'),
    pumpkw: () => K(cooling.water.pump_kW * size, 'kW', 'file', 'analysis/nacelle/cooling.json, 1.6 bar through the loop, assumed'),
    yawtwist: () => K(Math.abs(L.yawMoment) / M, 'MN m', 'model', 's.loads.yawMoment: the wind tries to turn the house'),
    bar: () => K(250, 'bar', 'assumed', 'the usual pressure of such a unit; machine/parts/services.py'), tank: () => K(400, 'litres', 'assumed', 'machine/parts/services.py'),
    gapnow: () => K(s.clearance.lastPass < 98 ? s.clearance.lastPass : s.clearance.now, 'm', 'model', 's.clearance: blade tip to tower wall at the last pass'), rpm: () => K(s.rpm, 'turns a minute', 'model', 's.rpm'), pitchdeg: () => K(s.pitch[0], '°', 'model', 's.pitch'), tipspeed: () => K(s.omega * (Lb + d.geometry.hub_radius_m) * 3.6, 'km/h', 'hand', 'turns times radius'),
  };
  const weight = (key, o) => { const r = get(key, o), N = r && r.v * ({ kN: 1e3, MN: 1e6 }[r.unit] || 0) / G; if (!N) return '0'; const p = 10 ** Math.max(0, Math.floor(Math.log10(N)) - 1), n = Math.round(N / p) * p; return n < 1000 ? `${n} kilos` : `${show(n / 1000)} tonnes`; }; // a force as the weight that would hang there, two figures
  const words = { model: RUN, hand: HAND, file: 'calculated', assumed: 'assumed' }, get = (key, o = {}) => { const f = F[key]; if (!f) return null; const r = f({ blade: 0, span: .7, ...o }); r.said = words[r.kind]; r.text = show(r.v); return r; };
  return { get, weight, has: k => k in F, keys: Object.keys(F) };
}
