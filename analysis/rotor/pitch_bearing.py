"""Pitch bearing by hand: which kind, how many rollers, how hard they press, how long the race lives, what it weighs, what it costs to turn.
Formulas: NREL/TP-500-42362 (DG03) equations 29 (largest element load), 39 and 40 (static factor), 47 (friction), table 9 (4200 MPa ball, 4000 MPa roller), table 17.
"""
import sys, json, math
from pathlib import Path
R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R / 'cad/rotor'))
from params import *
import bearing as Bg
O = {}; chk = {}
def put(k, v, unit, how, kind='computed'): O[k] = dict(value=round(v, 4) if isinstance(v, float) else v, unit=unit, kind=kind, how=how); return v
Es = 2.07e5 / (1 - .3 ** 2); Md = L['res_design_Nm'] * 1e3; Fa = 1.35 * L['axial_char_N']; Fr = 1.35 * math.hypot(L['thrust_N'] / 3, L['weight_N'])
def line(q, d, flat=True): return math.sqrt(q * Es / 2 / (math.pi * d / 2))                       # Hertz, cylinder on a flat race, q in N/mm
def ball(Q, D, f):
    """Largest Hertz stress of a ball in a groove of radius f D, by solving the elliptic contact."""
    r1 = 2 / D; r2 = 1 / (f * D); S = 2 * r1 - r2; Fd = r2 / S
    from scipy.special import ellipk, ellipe
    from scipy.optimize import brentq
    F = lambda k: ((k * k + 1) * ellipe(1 - 1 / k ** 2) - 2 * ellipk(1 - 1 / k ** 2)) / ((k * k - 1) * ellipe(1 - 1 / k ** 2)) - Fd
    k = brentq(F, 1.01, 200); e = ellipe(1 - 1 / k ** 2); a = (6 * k * k * e * Q / (math.pi * S * Es)) ** (1 / 3); b = (6 * e * Q / (math.pi * k * S * Es)) ** (1 / 3); return 1.5 * Q / math.pi / a / b, a, b
lam = put('load_spread_factor', 1.4, '-', 'rings and hub are not rigid: worst roller over the cosine value. The hub model gives the pad movement, a full ring model would settle it', 'assumed')
# this bearing: axial rows carry moment and pull, one row at a time
dm = race_d; Z = axial_n; Q = put('roller_load', lam * (4 * Md / (dm * Z) + Fa / Z) / 1e3, 'kN', 'DG03 eq 29 with alpha 90 degrees, times the spread') * 1e3
le = put('roller_effective_length', roller_l - 2 * 2.5 * max(s, .5), 'mm', 'less the crowned ends'); pm = put('roller_contact_stress', line(Q / le, roller_d), 'MPa', 'Hertz line contact')
put('static_factor', (4000 / pm) ** 2, '-', 'DG03 eq 40'); chk['static factor at least 1.5'] = (4000 / pm) ** 2 >= 1.5
QR = 4 * Fr / radial_n * 1.2; put('radial_roller_stress', line(QR / (radial_d * 1.1), radial_d), 'MPa', 'radial row, 4 F / Z times 1.2')
# subsurface: how deep must the hard case go
b = math.sqrt(8 * Q / le * roller_d / 2 / (math.pi * Es * 2)) if False else 2 * Q / le / (math.pi * pm); tau = .3 * pm; zt_ = .786 * b; put('half_contact_width', b, 'mm', ''); 
need = next(z for z in [i * .1 for i in range(1, 400)] if z > zt_ and pm * .5 * ((z / b) * (2 - 0) * (1 - (z / b) / math.sqrt(1 + (z / b) ** 2))) < .55 * 900 / math.sqrt(3) * 1.0)
put('case_depth_needed', need, 'mm', 'where shear drops below 0.55 of the core strength 900 MPa over root 3'); put('case_depth_specified', max(6.0, round(1.15 * need + .4)), 'mm', '550 HV depth, induction hardened')
# life: ISO 281 line contact capacity for thrust rows, oscillation by DG03 eq 17
bm, fc = 1.0, 0; gam = 0; Ca = 0
Cq = 551.13 * 1.0 * (roller_d ** (29 / 27)) * (le ** (7 / 9)) * Z ** (-1 / 4) * (1 / dm * roller_d) ** (2 / 9)   # N, load on one roller that gives a million turns
Ca = put('dynamic_capacity_axial', Cq * Z / 1e3, 'kN', 'Lundberg-Palmgren line contact: Q_c = 552 D^(29/27) l^(7/9) (D/dm)^(2/9) Z^(-1/4) per roller, times Z') * 1e3
Meq = .5 * L['res_char_Nm'] * 1e3; Pea = 2 * Meq / dm * lam + L['centrifugal_N']; put('equivalent_axial_load', Pea / 1e3, 'kN', 'DG03 form 0.75 Fr + Fa + 2 M / dm at half the characteristic moment', 'assumed')
trav = put('pitch_travel_25_years', 25 * 8766 * .55 * 3600 * .10 / 360, 'turns', 'pitching about 55% of the time at a mean 0.1 deg/s; the physicist\'s pitch counter replaces this', 'assumed')
L10 = put('L10_turns', (Ca / Pea) ** (10 / 3) * 1e6 * .4, 'turns', '(C / P)^(10/3), times 0.4 for boundary lubrication and hard-case race'); put('fatigue_margin', L10 / trav, '-', 'L10 over travel'); chk['rolling fatigue life over 25 years'] = L10 > trav
# small moves: the angle under which the grease is not renewed
tc = put('angle_between_rollers', 360 / Z, 'deg', 'pitch moves below this never bring a roller into its neighbour\'s track'); put('dither_angle', math.degrees(2 * b / (dm / 2)), 'deg', 'moves smaller than one contact width: false brinelling, no grease comes in')
# what the alternatives would do
def balls(D_, rows=2, f=.53, al=45): Zb = math.floor(math.pi * dm / (1.07 * D_)); Qb = lam * (4 * Md / (dm * Zb * rows * math.sin(math.radians(al))) + Fa / (Zb * rows * math.sin(math.radians(al)))); p, a_, b_ = ball(Qb, D_, f); return Zb, Qb, p, (4200 / p) ** 3
for D_ in (r5(80 * s), r5(100 * s), r5(120 * s), r5(140 * s)):
    Zb, Qb, p, SF = balls(D_); put(f'double_row_ball_{D_:g}mm_static_factor', SF, '-', f'two rows of {Zb} balls, {Qb / 1e3:.0f} kN each, {p:.0f} MPa, 45 degrees, groove 0.53')
Mfr = put('friction_torque_ultimate', .004 / 2 * (4.4 * Md + Fa * dm + 2.2 * Fr * dm) / 1e9, 'MNm', 'DG03 eq 47 with 0.004, the cross roller value; no value for three row roller is on file'); put('friction_torque_running', .004 / 2 * (4.4 * .5 * L['res_char_Nm'] * 1e3 + L['centrifugal_N'] * dm + 2.2 * L['weight_N'] * dm) / 1e9, 'MNm', 'at half the characteristic moment')
# mass
def ringmass(pr): A = 0; Mx = 0; n = len(pr); [None for _ in ()]; A = sum(pr[i][0] * pr[(i + 1) % n][1] - pr[(i + 1) % n][0] * pr[i][1] for i in range(n)) / 2; C = sum((pr[i][0] + pr[(i + 1) % n][0]) * (pr[i][0] * pr[(i + 1) % n][1] - pr[(i + 1) % n][0] * pr[i][1]) for i in range(n)) / (6 * A); return abs(A) * 2 * math.pi * C * 7.85e-9
r0, r1, r2 = gear_root / 2, nose_ri, nose_ro; mi = ringmass([(r0 - .4 * mod, -plate_t - in_h), (r1, -plate_t - in_h), (r1, Bg.z3), (r2, Bg.z3), (r2, Bg.z2), (r1, Bg.z2), (r1, -plate_t), (r0, -plate_t)]) - stud_n * math.pi / 4 * hole[stud_d] ** 2 * in_h * 7.85e-9
mo = ringmass([(out_ri, Bg.zb), (out_od / 2, Bg.zb), (out_od / 2, Bg.zt), (out_ri, Bg.zt), (out_ri, Bg.z1), (out_body_ri, Bg.z1), (out_body_ri, Bg.z4), (out_ri, Bg.z4)]) - hub_n * math.pi / 4 * hole[hub_d] ** 2 * ring_h * 7.85e-9
mr = (2 * Z * roller_d ** 2 * roller_l + radial_n * radial_d ** 2 * radial_d * 1.2) * math.pi / 4 * 7.85e-9; mp = math.pi * ((root_od / 2 - 5 * s) ** 2 - plate_hole_r ** 2) * plate_t * 7.85e-9
put('mass_inner_ring', mi, 't', 'from the section, holes taken out'); put('mass_outer_ring', mo, 't', ''); put('mass_rollers', mr, 't', ''); put('mass_plate', mp, 't', 'stiffener plate'); put('mass_bearing', mi + mo + mr, 't', 'one bearing without plate'); 
if __name__ == '__main__':
    O['checks'] = {k: bool(v) for k, v in chk.items()}; Path(__file__).with_name('pitch_bearing.json').write_text(json.dumps(O, indent=1))
    for k, v in O.items():
        if k != 'checks': print(f"{k:38s}{v['value']!s:>12} {v['unit']:6s} {v['kind']:9s} {v['how']}")
    print(*(('ok   ' if v else 'FAIL ') + k for k, v in chk.items()), sep='\n')
