#!/usr/bin/env python
"""Hand sums for the bolted joints and the yaw system of the nacelle.  python analysis/nacelle/joints.py
Sizes come from cad/nacelle/layout.py, loads from analysis/nacelle/bearings/loads.json. Writes analysis/nacelle/joints.json."""
import sys, json, math, csv
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(ROOT / 'cad/nacelle'))
from layout import *
HERE = Path(__file__).resolve().parent
LD = json.loads((HERE / 'bearings/loads.json').read_text()); g = 9.81; Q = 1.35 * D['rating']['rated_torque_Nm']; ex = LD['extreme']; dn = max(ex, key=lambda x: -x['Mtilt_Nm']); T, Mz = max(x['T_N'] for x in ex), max(x['Myaw_Nm'] for x in ex)
parts = {p['id']: float(p['mass_kg']) * float(p['qty']) for p in csv.DictReader(open(ROOT / 'cad/nacelle/parts.csv'))}; pm = lambda *k: sum(x for i, x in parts.items() if i.startswith(k))
blades, hub = [m for m in LD['masses'] if 'blade' in m['name'] or 'hub' in m['name']][:2]; uh = -G['overhang_m']; Z = lambda u: u * 1e-3
gen_r, gen_s, dt = pm('rotor_', 'magnet', 'brake_disc'), pm('stator', 'slot_wedge', 'phase', 'caliper'), pm('main_shaft', 'mb', 'clamp', 'cone', 'front', 'rear_ret')
def cut(u, items):
    """bending moment [Nm] in the section at station u (m): nose down wind moment at the hub plus the weight outboard of it, load factors in"""
    return abs(dn['Mtilt_Nm']) + 1.1 * g * sum(m * (u - x) for m, x in items if x < u)
As = lambda d: math.pi / 4 * (d - .9382 * {24: 3, 30: 3.5, 36: 4, 42: 4.5, 48: 5, 56: 5.5, 64: 6, 72: 6, 80: 6}.get(d, 6)) ** 2
FU, FY, G2, MU, GS, PRY = 1000., 900., 1.25, .30, 1.25, 1.25
TOOL = {42: 125, 48: 142, 56: 165, 64: 189, 72: 214, 80: 237, 90: 267}; NUT = {42: 65, 48: 75, 56: 85, 64: 95, 72: 105, 80: 115, 90: 130}; room = lambda d: round(TOOL[d] / 2 + NUT[d] / math.sqrt(3) + 4, 1) if d in TOOL else None      # tensioner diameters and nut sizes as in faults/scripts/tool_room.py; the tool has to pass the neighbour's nut
def joint(name, d, rows, M, Tq, F, prying=PRY, note=''):
    """rows: [(count, circle radius mm)]. Tension by the thin ring formula, slip by friction under preload."""
    n = sum(c for c, _ in rows); I = sum(c * r ** 2 / 2 for c, r in rows); rmax = max(r for _, r in rows); Ft = M * 1e3 * rmax / I + max(F, 0) / n; Frd = .9 * FU * As(d) / G2; Fp = .7 * FY * As(d) * 1.0
    r_ = sum(c * r for c, r in rows) / n; slip = MU * n * Fp / GS * r_ * 1e-3; pitch = min(2 * math.pi * r / c for c, r in rows); tool = TOOL.get(d); return dict(joint=name, stud_pitch_mm=round(pitch, 1), tool_od_mm=tool, tool_room_needed_mm=room(d), tool_fits=pitch >= room(d) if room(d) else None, bolts=f'{n} x M{d} grade 10.9', circles_mm=[round(2 * r) for _, r in rows], moment_MNm=round(M / 1e6, 1), torque_MNm=round(Tq / 1e6, 1), tension_per_bolt_kN=round(Ft / 1e3), with_prying_kN=round(Ft * prying / 1e3), bolt_resistance_kN=round(Frd / 1e3), use_tension=round(Ft * prying / Frd, 2),
        preload_kN=round(Fp / 1e3), opens=bool(Ft > Fp), slip_torque_MNm=round(slip / 1e6, 1), use_slip=round(Tq / slip, 2), clear_between_bolts_mm=round(min(2 * math.pi * r / c for c, r in rows) - d, 0), note=note)
heavy = [(blades['kg'], blades['station_m']), (hub['kg'], hub['station_m'])]; ub, ubed = Z(L.u_hub), Z(L.u_bed); nh = int(v('hub_bolt_n')); J = []
J.append(joint('hub to shaft', mbolt(q(v('hub_bolt_d'))), [(nh, L.hub_pcd / 2)], cut(ub, heavy), Q, 0, note='the biggest bending joint outside the tower'))
J.append(joint('generator rotor to shaft', L.rot_bolt, [(90, E_.rot_pcd / 2)], 1.1 * g * gen_r * abs(Z(E_.uc) - Z(L.u_shfl2)), Q, 0, note='torque joint'))
J.append(joint('nose to bedplate', L.nose_bolt, [(L.nose_n, L.nose_pcd / 2), (L.nose_n2, L.nose_pcd2 / 2)], cut(ubed, heavy + [(gen_r, Z(E_.uc)), (dt + pm('nose'), Z((L.u_hub + L.u_bed) / 2))]), 0, 0, note='two rows, one each side of the casting wall. One row inside, as first drawn, tilted the flange and doubled the stress in the wall'))
J.append(joint('stator to bedplate', L.stator_bolt, [(72, E_.st_pcd / 2)], 1.1 * g * gen_s * abs(ubed - Z(E_.uc)), Q, 0, note='carries the whole torque reaction'))
tot = sum(parts.values()); ux = sum(m * abs(x) for m, x in heavy) + gen_r * abs(Z(E_.uc)) + gen_s * abs(Z(E_.uc)) + (dt + pm('nose')) * abs(Z((L.u_hub + L.u_bed) / 2)); arm = L.zs * 1e-3
Mt = abs(dn['Mtilt_Nm']) + 1.1 * g * ux - dn['T_N'] * arm; Mt2 = max(abs(x['Mtilt_Nm'] + x['T_N'] * arm - 1.1 * g * ux) for x in ex); Mk = math.hypot(max(abs(Mt), Mt2), 0); W = 1.1 * g * (tot + blades['kg'] + hub['kg'])
OF = json.loads((HERE.parent / 'loads/design_loads.json').read_text())['loads']; SL = json.loads((HERE / 'yaw/slip.json').read_text()) if (HERE / 'yaw/slip.json').exists() else {}
RU = HERE / 'masses.json'; OWN, REFW = (abs(json.loads(RU.read_text())['total']['lean_MNm']) if RU.exists() else 91.5) * 1e6 * S ** 4, 67.9e6 * S ** 4; Mgust = OF['yaw_bearing_bending_resultant']['ultimate_max']['value'] * 1e6 * S ** 3; Mk = 1.1 * OWN + 1.35 * (Mgust - REFW); Mslip = SL.get('most_the_tower_can_feel_MNm', 59.3) * 1e6 * S ** 3
J.append(joint('yaw ring to tower', Y.bolt_low, [(int(v('tower_bolt_n')), q(v('tower_bolt_pcd')) / 2)], Mk, Mslip, -W, note='count, circle and ring are the tower designer\'s. Moment: own weight from analysis/nacelle/masses.json x 1.1 plus 1.35 x what the turning gust adds in OpenFAST (130.6 less 67.9 of weight in that model). Torque: the most the brakes can pass before they slip, pads fresh and dry'))
J.append(joint('bedplate to yaw ring', Y.bolt, [(Y.nb, Y.r_up)], Mk, Mslip, -W, note='tapped into the inner ring, 100 mm sleeve under the nut. Same moment and torque as the lower joint'))
# ---- yaw bearing: static ball load, friction, drives, gear, brakes
nb = int(math.pi * Y.pcd / (Y.ball * 1.12)) * 2; Dm = Y.pcd * 1e-3; Qb = (4 * Mk / Dm + W) / (nb * math.sin(math.radians(45)) / 1.0); C0 = 60.8 * Y.ball ** 2
Fr = max(x['T_N'] for x in ex); Mrest = 1.1 * OWN; Mf = .006 / 2 * (4.4 * Mk + W * Dm + 3.81 * Fr * Dm); Mfr = .006 / 2 * (4.4 * OWN + W * Dm); ratio = Y.zg / Y.zp; nd = Y.n; per = lambda M: M / (nd * ratio); setk = v('yaw_motor_brake_slip_kNm') * 1e3 * S ** 3
drag = Y.nc * 2 * .4 * 339.3e-4 * S ** 2 * 30e5 * Y.r_pad * 1e-3; spd = math.radians(.25); Mrun = nd * ratio * setk; Mwind = Mrun - Mfr - drag; b = Y.h - q(72); mt = Y.mod; root = lambda Tp: Tp / (Y.d_pin / 2e3) / (b * mt) * 2.9
yaw = dict(overturning_MNm=round(Mk / 1e6, 1), weight_MN=round(W / 1e6, 2), balls=nb, ball_mm=Y.ball, ball_load_max_kN=round(Qb / 1e3, 1), ball_static_capacity_kN=round(C0 / 1e3), static_safety=round(C0 / Qb, 2), static_note='60.8 x diameter squared per ball: the ISO 76 factor for thrust balls, 4200 MPa in the contact, 45 degrees. 90 mm balls on the old circle would stand at %.2f with this moment' % (60.8 * 90 ** 2 * int(math.pi * 5970 / (90 * 1.12)) * 2 * math.sin(math.radians(45)) / (4 * Mk / 5.97 + W) if S == 1 else 0),
    friction_torque_MNm=round(Mf / 1e6, 2), friction_torque_at_rest_MNm=round(Mfr / 1e6, 2), friction_formula='M = mu/2 (4.4 Mk + F D + 3.81 Fr D), mu 0.006, the usual slewing ring formula of ring makers (assumed mu, a turning test settles it)',
    drives=nd, pinion_ratio=round(ratio, 2), yaw_speed_deg_s=.25, pads_dragging_MNm=round(drag / 1e6, 1), wind_moment_they_can_turn_against_MNm=round(Mwind / 1e6, 1), power_total_kW=round(Mrun * spd / .8 / 1e3), motor_brake_slips_at_kNm=round(setk / 1e3), root_stress_if_one_tooth_pair_takes_half_more_MPa=round(1.5 * root(setk)), root_stress_at_slip_MPa=round(root(setk)), root_stress_allowed_MPa=430,
    root_stress_note='tooth force / (width x module) x form factor 2.9; motor torque is capped at the same 140 kNm as the motor brake, so no tooth sees more than its own drive gives; the higher figure is for a badly set brake 1.5 times too tight; allowed 430 MPa assumed for induction hardened 42CrMo4 roots, the gear maker settles it',
    calipers=Y.nc, holds_MNm=SL.get('holds_MNm'), slips_in='the turning gust only; see analysis/nacelle/yaw/slip.json', slip_moment_used_for_the_bolts_MNm=round(Mslip / 1e6, 1))
if min(C0 / Qb, 1.05) < 1.05: raise SystemExit(f'joints: yaw balls of {Y.ball:.0f} mm reach a static safety of {C0 / Qb:.2f}, under 1.05')
GR = json.loads((HERE / 'generator/results.json').read_text()); pull = GR['pull_per_segment_kN']['value'] * S ** 2; tq = GR['tangential_force_per_segment_kN']['value'] * S ** 2; ns_ = 28; db = mbolt(q(16)); As16 = {10: 58, 12: 84.3, 16: 157, 20: 245}.get(db, .77 * db ** 2); Fp16 = .7 * 640 * As16 / 1e3
seg_ = dict(pull_kN=round(pull), torque_share_kN=round(tq), screws=f'{ns_} x M{db} 8.8', preload_kN_each=round(Fp16), clamp_kN=round(ns_ * Fp16), clamp_over_pull=round(ns_ * Fp16 / pull, 2), friction_left_for_torque_kN=round(.2 * (ns_ * Fp16 - pull)), use_slip=round(tq / (.2 * (ns_ * Fp16 - pull)), 2), dovetail_flank_MPa=round(ns_ / 2 * Fp16 * 1e3 / 2 / math.sin(math.radians(29.7)) / (E_.stack * q(16))), note='friction 0.2 between yoke and drum assumed. The slot in the yoke is not in the field model: it sits behind a tooth middle, where the flux splits; a field run with the slot would settle its cost')
if ns_ * Fp16 < 1.5 * pull: raise SystemExit(f'joints: the keys clamp a stator segment with {ns_ * Fp16:.0f} kN against a pull of {pull:.0f}')
# interference carries the torque of an inner ring creep: none, listed only
out = dict(source='analysis/nacelle/joints.py', kind='computed by hand formulas; friction 0.30, prying 1.25 and slip factor 1.25 are assumed', bolt='grade 10.9, preload 0.7 x 900 MPa on the stress area by hydraulic tensioner', joints=J, stator_segment_keys=seg_, yaw=yaw)
if S == 1: (HERE / 'joints.json').write_text(json.dumps(out, indent=1))
for j in J: print(f"{j['joint']:26s} {j['bolts']:24s} M {j['moment_MNm']:6.1f} MNm  bolt {j['with_prying_kN']:5d} of {j['bolt_resistance_kN']} kN ({j['use_tension']})  slip {j['use_slip']}  {'OPENS' if j['opens'] else 'stays closed'}")
print(json.dumps(yaw, indent=0))
