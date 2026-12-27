#!/usr/bin/env python
"""Does one blade held level really ask the turning gear for rated torque? Own sum over the published spread of blade mass, brought to the weight of the blade in use, tilt and cone included."""
from common import *
L = layout(); D = L['D']; B = D['blade']; g_ = D['geometry']
x = np.array(B['span']) * g_['blade_length_m']; m = np.array(B['mass_kg_m']); m = m * top_mass(D)['blade_kg'] / np.trapezoid(m, x); M = np.trapezoid(m, x); cg = np.trapezoid(m * x, x) / M; r = g_['hub_radius_m'] + cg; cone, tilt = math.radians(g_['cone_deg']), math.radians(g_['tilt_deg'])
T = M * G9 * r * math.cos(cone) * math.cos(tilt)  # torque about the tilted shaft
psi = np.radians(np.arange(0, 360, 1)); one = T * np.sin(psi); two = T * (np.sin(psi) + np.sin(psi + 2 * math.pi / 3)); rated = D['rating']['rated_torque_Nm']
out = dict(blade_mass_t=M / 1e3, cg_from_root_m=cg, one_blade_level_MNm=T / 1e6, worst_with_one_blade_MNm=np.abs(one).max() / 1e6, worst_with_two_blades_MNm=np.abs(two).max() / 1e6, rated_torque_MNm=rated / 1e6, share_of_rated=T / rated, flat_no_tilt_no_cone_MNm=M * G9 * r / 1e6)
U = 12.0; wind = .5 * 1.225 * U ** 2 * .8 * np.trapezoid(np.array(B['chord_m']) * np.array(B['rthick']) * (g_['hub_radius_m'] + x), x); out['wind_on_level_blade_12_m_s_MNm'] = wind / 1e6
for k, v in out.items(): print(f'{k:34s} {v:.3f}')
save('turning_gear', out)
