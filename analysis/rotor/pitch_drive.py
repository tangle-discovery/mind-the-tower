"""Pitch drive by hand: what moment holds the blade back, what motor and gear turn it at the rated pitch rate, and how hard the teeth press. Writes pitch_drive.json."""
import sys, json, math
from pathlib import Path
R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R / 'cad/rotor'))
import numpy as np
from params import *
import blade as bl
O = {}; chk = {}
def put(k, v, unit, how, kind='computed'): O[k] = dict(value=round(v, 4) if isinstance(v, float) else v, unit=unit, kind=kind, how=how); return v
bj = json.loads(Path(__file__).with_name('pitch_bearing.json').read_text()); X = np.linspace(0, 1, 400); m = np.array([at('mass_kg_m', x) for x in X]); tz = lambda f: float(np.trapezoid(f, X) * bl.Lb / 1000)
pre = np.array([at('prebend_m', x) for x in X]); tw = np.radians([at('twist_deg', x) for x in X]); c = np.array([at('chord_m', x) for x in X]); cx = np.array([at('cm_x', x) for x in X]) if 'cm_x' in B else 0 * X; cy = np.array([at('cm_y', x) for x in X])
J = put('inertia_about_pitch_axis', tz(np.array([at('i_plr', x) for x in X]) + m * (pre ** 2)) / 1e3, 't m2', 'published section inertia plus prebend, blade stiff') * 1e3
rate = put('pitch_rate', D['rating']['max_pitch_rate_deg_s'], 'deg/s', 'reference/iea15.json', 'published'); w = math.radians(rate); acc = put('time_to_full_rate', .5, 's', 'ordinary servo ramp', 'assumed')
Mf_u = put('friction_worst', bj['friction_torque_ultimate']['value'] / 1.35, 'MNm', 'bearing, characteristic ultimate moment, coefficient 0.004') * 1e6; Mf_r = put('friction_running', bj['friction_torque_running']['value'], 'MNm', 'bearing, running load') * 1e6
# blade weight acts beside the pitch axis when the tip bends downwind: deflection shape (x/L)^2.2, tip bend less prebend
tip = put('tip_deflection', 16.0 * s, 'm', 'near rated wind; ordinary for this blade, analysis/loads settles it', 'assumed'); off = tip * X ** 2.2 + pre * 0; Mg = put('gravity_moment_bent_blade', tz(m * off) * g_acc / 1e6, 'MNm', 'blade level, the bent mass hangs beside the pitch axis') * 1e6 * .7
rho_a = 1.225; W = lambda x: math.hypot(D['rating']['rated_omega_rad_s'] * (root_R / 1000 + x * bl.Lb / 1000), 10.6); cm = put('section_pitching_moment', -.10, '-', 'about the quarter chord, FFA airfoils near design lift', 'assumed'); ofs = np.array([at('pitch_axis_offset_m', x) for x in X]); arm = ofs / np.maximum(c, .1) - .25; cl = 1.0
Ma = put('air_moment', abs(tz(np.array([.5 * rho_a * W(x) ** 2 * c_ ** 2 * (cm + cl * a_) if x > .08 else 0 for x, c_, a_ in zip(X, c, arm)]))) / 1e6, 'MNm', 'lift beside the pitch axis and section moment at rated speed') * 1e6
Mac = put('acceleration_moment', J * w / acc / 1e6, 'MNm', 'inertia over the ramp') * 1e6
Mrun = put('moment_running', (Mf_r + Mg * .7 + Ma) / 1e6, 'MNm', 'friction, weight and air together at running load') * 1e6
Mhand = put('moment_without_friction_by_hand', (Mg + Ma + Mac) / 1e6, 'MNm', 'weight, air and inertia') * 1e6; Msim = put('moment_without_friction_simulated', (L['pitching_char_Nm'] or 0) / 1e6, 'MNm', 'largest blade root pitching moment, ' + L['source'] + '; its blades do not twist, so a rough value') * 1e6
Mw = put('moment_worst', 1.35 * (Mf_u + max(Mhand, Msim)) / 1e6, 'MNm', 'friction and the larger of the two at once, times 1.35; the blade must still feather') * 1e6
n = drive_n; ig = gear_z / pinion_z; put('drives_per_blade', n, '-', 'three must do it if one is dead'); Tp = put('pinion_torque_one_dead', Mw / (n - 1) / ig / .97 / 1e3, 'kNm', 'worst moment over three pinions') * 1e3
ip = put('gearbox_ratio', 372, '-', 'three planetary stages, 7.2 each'); mot = put('motor_speed', rate / 6 * ig * ip, 'rpm', 'at the rated pitch rate'); Pm = put('motor_power_peak', Mw * w / (n - 1) / .85 / 1e3, 'kW', 'worst moment, three motors, 85% through the gears'); put('motor_power_running', Mrun * w / n / .85 / 1e3, 'kW', 'each of four'); put('motor_torque_peak', Pm * 1e3 / (mot * math.pi / 30), 'Nm', '')
put('energy_to_feather_once', Mw * math.pi / 2 / .85 / 3 / 1e3, 'kJ', 'per capacitor cabinet if the grid is gone, 90 degrees, three working'); 
# teeth: ISO 6336 form, load factors lumped
Ft = Tp / (pinion_pd / 2000); K = put('tooth_load_factor', 1.6, '-', 'face load 1.3 and share between pinions 1.2', 'assumed'); a_ = math.radians(20); Yfs = 4.2
sF = put('tooth_root_stress_pinion', K * Ft / (pinion_w * mod) * Yfs, 'MPa', 'Y_F Y_S 4.2 for 17 teeth'); chk['tooth root, case hardened 18CrNiMo7-6'] = sF < 920 / 1.4 * 1.6
u = -gear_z / pinion_z; ZH, ZE = 2.49, 189.8; sH = put('flank_pressure', ZH * ZE * math.sqrt(K * Ft / (pinion_pd * pinion_w) * (u + 1) / u), 'MPa', 'pinion inside the ring, contact ratio taken as one'); put('flank_allowable_static', 1100 * 1.6, 'MPa', 'ring teeth induction hardened, sigma_Hlim 1100 static factor 1.6', 'assumed'); chk['flank at the worst moment'] = sH < 1760
back = put('backlash', .04 * mod * s ** 0, 'mm', '0.04 of the module, set by the eccentric spigot of each gearbox'); put('backlash_at_blade', math.degrees(back / (gear_pd / 2)), 'deg', 'what the blade can rattle')
# bracket under the pad ring: ten bolts hold what the pinion pushes. Frame of the drive: x outwards, y along the ring, z along the blade, moments about the bolt centroid in the bolted face
As = math.pi / 4 * (brk_d - .9382 * {24: 3, 30: 3.5, 33: 3.5, 36: 4, 42: 4.5, 48: 5}.get(brk_d, 4)) ** 2; Fp = put('bracket_bolt_preload', .7 * 1040 * As / 1.1 / 1e3, 'kN', f'M{brk_d} 10.9, 0.7 of tensile strength over 1.1, tensioned by hand pump tool') * 1e3
Fr_ = Ft * math.tan(a_); put('pinion_push_along_ring', Ft / 1e3, 'kN', 'worst moment, one drive dead'); put('pinion_push_inwards', Fr_ / 1e3, 'kN', '20 degree flank')
bx_ = [r_ - pinion_cr for r_, _ in brk_bolts]; by_ = [y_ for _, y_ in brk_bolts]; x0 = sum(bx_) / len(bx_); lever = z_in_bot + 10 * s + pinion_w / 2 - (z_hubface - pad_h); put('pinion_above_bolted_face', lever, 'mm', 'drawing')
Tz = Tp + Ft * abs(x0); Mx_, My_ = Ft * lever, Fr_ * lever; Ixx = sum(y ** 2 for y in by_); Iyy = sum((x - x0) ** 2 for x in bx_); Ip = Ixx + Iyy; n_ = len(bx_)
pull = max(abs(Mx_) * abs(y) / Ixx + abs(My_) * abs(x - x0) / Iyy for x, y in zip(bx_, by_)); shear = max(math.hypot(Ft / n_ + Tz * abs(x - x0) / Ip, Fr_ / n_ + Tz * abs(y) / Ip) for x, y in zip(bx_, by_))
put('bracket_bolt_pull', pull / 1e3, 'kN', 'worst of the ten, from the tilting moment'); put('bracket_bolt_shear', shear / 1e3, 'kN', 'worst of the ten, push and twist together')
put('bracket_bolt_pull_reserve', .88 * Fp / pull, '-', 'preload after 12 percent loss over pull'); chk['bracket face stays shut'] = .88 * Fp > 1.1 * pull
sl = put('bracket_slip_reserve', .3 * (.88 * Fp * n_) / (n_ * shear), '-', 'friction 0.3 on blasted faces (assumed, a slip test settles it) over the worst bolt share; the tilting moment takes clamp from one side and gives it to the other'); chk['bracket does not slip on the iron'] = sl > 1.1
put('bracket_thread_in_iron', brk_d * 1.5, 'mm', '1.5 diameters into EN-GJS-400-18-LT', 'assumed')
if __name__ == '__main__':
    O['checks'] = {k: bool(v) for k, v in chk.items()}; Path(__file__).with_name('pitch_drive.json').write_text(json.dumps(O, indent=1))
    for k, v in O.items():
        if k != 'checks': print(f"{k:32s}{v['value']!s:>12} {v['unit']:6s} {v['kind']:9s} {v['how']}")
    print(*(('ok   ' if v else 'FAIL ') + k for k, v in chk.items()), sep='\n')
