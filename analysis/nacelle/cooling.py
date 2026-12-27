#!/usr/bin/env python
"""Where the heat goes: generator air to water, converter, transformer and bearing oil to one water loop, water to the wind on the roof.
  python analysis/nacelle/cooling.py   Hand sums, effectiveness method. Writes analysis/nacelle/cooling.json."""
import sys, json, math
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(ROOT / 'cad/nacelle'))
from layout import *
HERE = Path(__file__).resolve().parent
P = D['rating']['rated_power_W'] / 1e3 if 'rated_power_W' in D['rating'] else 15000.
gen = rg('heat_to_cooler_kW'); air = rg('air_flow_m3_s'); rise = rg('air_rise_K'); oil = (RB['mb1_friction_torque_Nm']['value'] + RB['mb2_friction_torque_Nm']['value']) * D['rating']['rated_omega_rad_s'] / 1e3        # both rows at rated speed, from analysis/nacelle/bearings/results.json; no fallback: a missing number must stop the sum
conv, trafo = .020 * P / .957, .008 * P                                   # assumed: converter 2.0 %, transformer 0.8 % of power
amb, glycol_cp, rho_g = 40., 3.55e3, 1045.                                 # 40 C outside: the hottest design hour, assumed; water with 40 % glycol, handbook values
def ntu_cross(e_target, Cr):                                               # cross flow, both unmixed, common approximation
    lo, hi = .01, 12.
    eff = lambda N: 1 - math.exp(N ** .22 / Cr * (math.exp(-Cr * N ** .78) - 1))
    for _ in range(60): m = (lo + hi) / 2; lo, hi = (m, hi) if eff(m) < e_target else (lo, m)
    return lo if eff(hi) > e_target * .999 else float('nan')
Qt = gen + conv + trafo + oil; dTw = 10.; mw = Qt * 1e3 / glycol_cp / dTw; out = dict(source='analysis/nacelle/cooling.py', kind='computed by hand; losses of converter and transformer, coefficients and 40 C air are assumed')
# generator air cooler: hot air (from the winding) to water, inside the nacelle, closed air circuit so no salt gets in
t_air_in = rg('air_inlet_C'); hot = t_air_in + rise; Ca = air * 1.10 * 1007
# the roof exchanger: wind through the cores. Face speed is a part of the wind speed at rated
n, w_, h_, depth = 5, .92 * 1.5 * S, 2.3 * S, .40 * S; A = n * w_ * h_; V = 11.; face = .45 * V * 1.0; Cwind = A * face * 1.10 * 1007; Cw = mw * glycol_cp; Cm, CM = min(Cwind, Cw), max(Cwind, Cw)
fin = 900.; U = 48.                                                       # m2 of fin per m3 of core; W/m2K on the air side at this face speed: assumed for louvred aluminium cores
UA = U * fin * A * depth; N = UA / Cm; Cr = Cm / CM; eff = 1 - math.exp(N ** .22 / Cr * (math.exp(-Cr * N ** .78) - 1)); t_hot_w = amb + Qt * 1e3 / (eff * Cm); t_cold_w = t_hot_w - dTw
t_gen_water = t_cold_w; need = (hot - t_air_in) / (hot - t_gen_water) if hot > t_gen_water else float('nan'); possible = need == need and need < .95
gen_dT_in = t_cold_w + (hot - t_cold_w) * 0; amb_ok = amb - (t_cold_w - (t_air_in - 8))
v_pipe = mw / rho_g / 2 / (math.pi / 4 * (.150 * S) ** 2); dp_loop = 1.6e5; pump = mw / rho_g * dp_loop / .6 / 1e3
out.update(heat_kW=dict(generator=round(gen), converter=round(conv), transformer=round(trafo), bearing_oil=round(oil), total=round(Qt)), water=dict(flow_kg_s=round(mw, 1), flow_l_min=round(mw / rho_g * 6e4), rise_K=dTw, pipe='two DN150', speed_m_s=round(v_pipe, 2), pump_kW=round(pump, 1)),
    generator_air=dict(flow_m3_s=air, in_C=t_air_in, out_C=round(hot, 1), closed=True), roof=dict(modules=n, face_m2=round(A, 1), wind_m_s=V, face_speed_m_s=round(face, 2), air_flow_m3_s=round(A * face, 1), effectiveness=round(eff, 2), air_rise_K=round(Qt * 1e3 / Cwind, 1), water_in_C=round(t_hot_w, 1), water_out_C=round(t_cold_w, 1)),
    generator_air_possible_C=round(t_cold_w + 8, 1), hottest_outside_for_40C_generator_air=round(amb_ok, 1), verdict='')
over = out['generator_air_possible_C'] - t_air_in
out['verdict'] = f"At {amb:.0f} C outside and {V:.0f} m/s the water comes back at {t_cold_w:.0f} C, so the generator gets air at {t_cold_w + 8:.0f} C, {over:.0f} K more than the {t_air_in:.0f} C the winding sum uses. The {t_air_in:.0f} C holds up to {amb_ok:.0f} C outside. Above that the turbine must give up power or accept a hotter winding."
if S == 1: (HERE / 'cooling.json').write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
