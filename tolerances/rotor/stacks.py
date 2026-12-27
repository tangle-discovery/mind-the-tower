#!/usr/bin/env python
"""Four tolerance stacks of the rotor, each written as a table a shop or an inspector can read.  python tolerances/rotor/stacks.py   (about 20 s)
  stud_position.csv   does a blade go on? 156 studs through 156 holes, drawn 2000 times, best fit
  flatness.csv        what waves in the faces take from the clamp of the worst stud and leave in the roller track
  pitch_angle.csv     how far one blade can be off the others in angle, line by line
  imbalance.csv       what that does: thrust, push once a turn, sway of the tower top, in terms a person feels
  bond_line.csv       glue thickness: mass, balance, once a turn push
Sizes come from cad/rotor/params.py, tolerances from the drawings R-302 to R-305, forces from analysis/rotor and the independent rotor code in faults/scripts/own_bem.py, the tower from analysis/support/frequency.py.
A tolerance is read as: 95 parts in 100 lie inside it, spread evenly to all sides (assumed; the first ten measured roots settle it)."""
import csv, json, math, sys, pathlib
import numpy as np
H = pathlib.Path(__file__).resolve().parent; R = H.parents[1]; sys.path[:0] = [str(R / 'cad/rotor'), str(R / 'faults/scripts')]
from params import *
j = json.loads((R / 'analysis/rotor/root_joint.json').read_text()); v = lambda k: j[k]['value']; rng = np.random.default_rng(15); OUT = {}
def table(name, rows):
    with open(H / f'{name}.csv', 'w', newline='') as f: w = csv.DictWriter(f, rows[0], lineterminator='\n'); w.writeheader(); w.writerows(rows)
    return rows
# ---------------------------------------------------------------- 1. does the blade go on
n, Rb = stud_n, in_bcd / 2; a = 2 * np.pi * (np.arange(n) + .5) / n; er = np.stack([np.cos(a), np.sin(a)], 1); et = np.stack([-np.sin(a), np.cos(a)], 1)
clear = (hole[stud_d] - stud_d) / 2; reach = in_h + plate_t + sleeve_l + stud_out      # radial room of the stud in its hole; how far its tip stands out of the root face
def fit(ins, ring_, tilt, oval, N=2000):
    """largest sideways miss after the best fit of the blade (moved sideways and turned), at the far face of the inner ring; and the turn that is left as play"""
    sd = lambda D: D / 2 / 2.4477; e = rng.normal(size=(N, n, 2)) * sd(ins) + rng.normal(size=(N, n, 2)) * sd(ring_) + rng.normal(size=(N, n, 2)) * sd(tilt) * (in_h + plate_t) / 300
    ph = rng.uniform(0, 2 * np.pi, (N, 1)); e += (oval * np.cos(2 * a - ph))[..., None] * er - (oval / 2 * np.sin(2 * a - ph))[..., None] * et      # out of round by `oval` in radius, without stretch
    e -= e.mean(1, keepdims=True); turn = (e * et).sum(2).mean(1); e -= turn[:, None, None] * et; return np.sqrt((e ** 2).sum(2)).max(1), np.degrees(turn / Rb)
rows = []
for ins, oval, note in ((1., 0., 'as drawn, R-302'), (1., .5, 'as drawn, root 0.5 mm out of round in radius'), (1., 1., 'root 1 mm out of round'), (1., 2., 'root 2 mm out of round'), (2., .5, 'insert position twice as loose'), (3., .5, 'three times as loose')):
    m, t = fit(ins, .5, .2, oval); rows.append(dict(insert_position_mm=ins, ring_hole_position_mm=.5, stud_square_to_face_mm_in_300=.2, root_out_of_round_mm=oval, room_in_hole_mm=clear, worst_stud_median_mm=round(float(np.median(m)), 2), worst_stud_95_of_100_mm=round(float(np.quantile(m, .95)), 2), blades_that_do_not_go_on_pct=round(float(100 * np.mean(m > clear)), 2), note=note))
table('stud_position', rows); OUT['stud_position'] = rows
g_w = 9.81 * 1900 * root_lam / 1e3; EIr = 20e9 * (root_lam / 1e3) ** 3 / 12; th = np.linspace(0, np.pi, 4001)      # a metre of bare root ring lying on one line: own weight, E 20 GPa round the ring (assumed, triax)
Rm = Rb / 1e3
def lying():
    """drop of the top of a ring on one line support, by the bending work: half ring clamped at the foot, unknown thrust and moment at the crown"""
    s_ = Rm * th; dth = th[1] - th[0]; x, y = Rm * np.sin(th), Rm * (1 - np.cos(th))      # from the crown
    Mw = -np.array([np.trapezoid(g_w * Rm * (x[i] - x[:i + 1]), th[:i + 1]) for i in range(len(th))]); m1, m2 = np.ones_like(th), y      # moment of the weight, of a unit moment, of a unit thrust
    I = lambda p, q: np.trapezoid(p * q, th) * Rm / EIr; A = np.array([[I(m1, m1), I(m1, m2)], [I(m1, m2), I(m2, m2)]]); c = np.linalg.solve(A, -np.array([I(Mw, m1), I(Mw, m2)])); M = Mw + c[0] * m1 + c[1] * m2; return I(M, -x) , float(abs(M).max())
drop = abs(lying()[0]); OUT['root_lying_on_one_line'] = dict(height_lost_mm=round(drop * 1e3, 1), room_in_hole_mm=clear, reading='a bare root on one support goes far more out of round than the holes allow: the root travels and is lifted with a round frame bolted to its studs', kind='computed', assumed='laminate 20 GPa round the ring, 1900 kg/m3; a tape on the first root settles it')
ds = stud_waist if isinstance(stud_waist, (int, float)) and stud_waist > 5 else 39.4; Lf = v('free_length'); lim = .9 * 940; peak = v('stud_peak_stress'); per_mm = 6 * 206e3 * ds / 2 / Lf ** 2; per_tilt = 4 * 206e3 * ds / 2 * (.2 / 300) / Lf
OUT['bent_stud'] = dict(slim_shank_mm=ds, stress_per_mm_sideways_MPa=round(per_mm, 1), stress_from_seat_0_2_in_300_out_of_square_MPa=round(per_tilt, 1), peak_at_the_design_load_MPa=round(peak, 1), limit_MPa=lim, sideways_that_uses_the_rest_mm=round((lim - peak - per_tilt) / per_mm, 2), kind='computed', reading='the nut must be free to slide while it is pulled: oil under the washer, and never drag a blade over with the studs')
# ---------------------------------------------------------------- 2. waves in the faces
t_l, E_l = root_lam / 1e3, 25e9; hr, br = in_h / 1e3, (nose_ri - gear_root / 2) / 1e3; Ir = br * hr ** 3 / 12; k_ = np.arange(2, 25); Rm = Rb / 1e3
Kw = E_l * t_l * k_ / Rm / 2                                                               # pressure per metre of ring and metre of wave that presses a wavy wall end flat: half plane, E k / 2
Kr = 206e9 * Ir * (k_ ** 2 - 1.) ** 2 / Rm ** 4                                              # the same for bending the steel ring, twist held (stiff side)
Ks = 1 / (1 / Kw + 1 / Kr); per = 2 * np.pi * Rm / n; clamp = v('preload') * (1 - v('preload_loss')); reserve = v('separation_reserve')
def waves(N, pp, M=720):
    """heights of a face, waves of 2 to 24 round the ring, short ones smaller, nine faces in ten inside `pp` from valley to crest (the tower base stack uses the same shape: tolerances/support/flange_gap.py)"""
    A = rng.normal(size=(N, len(k_), 2)) / k_[None, :, None] ** 1.2; ang = np.arange(M) * 2 * np.pi / M; w = A[..., 0] @ np.cos(np.outer(k_, ang)) + A[..., 1] @ np.sin(np.outer(k_, ang)); return A * (pp / 1e3 / np.quantile(np.ptp(w, axis=1), .9))[None, None, None], ang
PBJ = json.loads((R / 'analysis/rotor/pitch_bearing.json').read_text()); q_roll = PBJ['roller_load']['value']; sf = PBJ['static_factor']['value']; p_roll = math.pi * 2 * race_mid / axial_n
rows = []
for face, seat, plate_, note in ((.3, .15, .1, 'as drawn'), (.5, .15, .1, 'root face as many mills leave it, assumed'), (1., .15, .1, 'root face not milled again after the cure'), (.3, .3, .1, 'ring face twice as wavy')):
    N = 3000; A, ang = waves(N, face); B_, _ = waves(N, seat); C_, _ = waves(N, plate_); D_ = A + B_ + C_; C, S_ = np.cos(np.outer(k_, ang)), np.sin(np.outer(k_, ang))
    q = (D_[..., 0] * Ks) @ C + (D_[..., 1] * Ks) @ S_; low = q.max(1) * per / 1e3; tr = (D_[..., 0] * Ks / Kr) @ C + (D_[..., 1] * Ks / Kr) @ S_; tr = np.ptp(tr, axis=1) * 1e3      # kN a stud that go into closing the wave; mm of wave left in the ring
    L95 = float(np.quantile(low, .95)); rows.append(dict(root_face_flat_mm=face, ring_face_flat_mm=seat, plate_waviness_mm=plate_, clamp_kN=round(clamp), lost_at_worst_stud_median_kN=round(float(np.median(low)), 1), lost_at_worst_stud_95_of_100_kN=round(L95, 1), reserve_against_opening_flat=round(reserve, 2), reserve_against_opening_95_of_100=round(reserve * (1 - L95 / clamp), 2), wave_left_in_ring_95_of_100_mm=round(float(np.quantile(tr, .95)), 3), extra_on_a_roller_that_flattens_it_kN=round(L95 * p_roll / per / 1e3, 1), worst_roller_kN=round(q_roll), static_factor_flat=round(sf, 2), static_factor_with_wave=round(sf * q_roll / (q_roll + L95 * p_roll / per / 1e3), 2), note=note))
table('flatness', rows); OUT['flatness'] = rows
# ---------------------------------------------------------------- 3. blade angle
_, turn = fit(1., .5, .2, .5); back = float(json.loads((R / 'analysis/rotor/pitch_drive.json').read_text())['backlash_at_blade']['value'])
lines = [('zero line of the blade marked on its root, against the chord of the mould', .10, 'assumed', 'a laser scan of the first three blades settles it'), ('twist of the finished blade against the drawing, outer third', .20, 'assumed', 'the same scan'), ('twist under load, blades 5% apart in stiffness', .05, 'assumed', 'a static pull test of the three blades'), ('stud pattern turned in its holes', round(2 * float(np.std(turn)), 4), 'computed', 'stud_position.csv, two standard deviations'), ('blade turned as far as the holes allow while it is hung', round(math.degrees(clear / Rb), 3), 'computed', f'{clear:g} mm of room on a radius of {Rb:.0f} mm; two dowels take it out'), ('play between pinion and ring', round(back, 4), 'computed', 'analysis/rotor/pitch_drive.json'), ('zero of the encoder set by a pin in the ring', .05, 'assumed', 'a mechanic setting it ten times over'), ('zero set by eye on the degree strip instead', .30, 'assumed', 'the same trial; not used in the sum')]
use = [q for q in lines if 'by eye' not in q[0]]; one = math.sqrt(sum(q[1] ** 2 for q in use)); rows = [dict(line=q[0], plus_minus_deg=q[1], in_the_sum=q in use, kind=q[2], source=q[3]) for q in lines]; rows += [dict(line='one blade, root of the sum of squares', plus_minus_deg=round(one, 3), in_the_sum='', kind='computed', source='lines above'), dict(line='one blade against another', plus_minus_deg=round(one * math.sqrt(2), 3), in_the_sum='', kind='computed', source='times root two'), dict(line='what design rules allow one blade', plus_minus_deg=.3, in_the_sum='', kind='published', source='older GL, DIBt and DS rules as quoted by Saathoff and others, Wind Energ. Sci. 6, 1079, 2021')]
table('pitch_angle', rows); OUT['pitch_angle'] = dict(one_blade_deg=round(one, 3), against_another_deg=round(one * math.sqrt(2), 3), measured_in_the_field='38% of turbines outside the accepted range, and 34.8% with 0.6 to 2.0 degrees between blades (Wind Energ. Sci. 6, 1079, 2021)')
# ---------------------------------------------------------------- 4. what an angle error does
import own_bem as bem
sys.path.insert(0, str(R / 'analysis/support')); keep = {p: p.read_bytes() for p in (R / 'cad/support/structure.json', R / 'analysis/support/results.json') if p.exists()}; import frequency as FQ
[p.write_bytes(b) for p, b in keep.items()]      # the tower designer's files stay as they were
f1, bm, V = FQ.model('pisa'); f1 = f1[0]; om1 = 2 * math.pi * f1; top = len(bm.K) - 2; zeta = .0127; Cd = 2 * zeta / om1 * bm.K      # damping measured side to side with the turbine parked (analysis/support/results.json); stiffness proportional
hub_above = FQ.L['s'] * 4.35 + FQ.L['s'] * 12.1 * math.sin(math.radians(6))
def sway(F, M, w):
    """tower top under a force F and a moment M that swing once a turn: metres of swing, m/s2, at the height of the hub"""
    f = np.zeros(len(bm.K), complex); f[top] = F; f[top + 1] = M + F * hub_above; x = np.linalg.solve(bm.K + 1j * w * Cd - w * w * bm.M, f); u = abs(x[top] + x[top + 1] * hub_above); return u, u * w * w
def per_degree(U, rpm, p):
    """one blade, one degree: thrust, torque, moment at the hub centre out of the rotor plane, pull in the rotor plane"""
    a_, b_ = (bem.rotor(U, rpm, p + d) for d in (-.25, .25)); S_ = a_['S']; dn, dt = (b_['fn'] - a_['fn']) * 2, (b_['ft'] - a_['ft']) * 2; cn = np.cos(S_['cone']); return dict(T=float(np.sum(dn * cn * S_['ds'])), Q=float(np.sum(dt * S_['r'] * S_['ds'])), M=float(np.sum(dn * (cn * S_['r'] + np.sin(S_['cone']) * (S_['x'] * 1.)) * S_['ds'])), F=float(np.sum(dt * S_['ds'])), P=(b_['P'] - a_['P']) * 2 / 3)
P_ = np.array(bem.ref['performance']['rows']); g_ = lambda U, c: float(np.interp(U, P_[:, 0], P_[:, c])); MILLIG = 9.81e-3; rows = []
def pattern(e): return abs(sum(e[i] * np.exp(2j * np.pi * i / 3) for i in range(3)))
cases = ((one, (one, 0, 0), 'one blade off by our own stack'), (.3, (.3, 0, -.3), 'the limit of the old rules: one blade up, one down'), (1., (1., 0, 0), 'one blade 1 degree off, seen on running turbines'), (2., (2., 0, 0), 'one blade 2 degrees off, the worst the field study counts as normal'))
for U in (8., 11., 14., 18., 24.):
    rpm, p = g_(U, 5), g_(U, 1); d = per_degree(U, rpm, p); w = rpm * math.pi / 30
    for size, e, name in cases:
        m = pattern(e); Mx, Fy = abs(d['M']) * m, abs(d['F']) * m; ufa, afa = sway(0, Mx, w); uss, ass = sway(Fy, 0, w)
        rows.append(dict(wind_m_s=U, rotor_rpm=round(rpm, 2), blade_error_deg=round(size, 3), case=name, thrust_off_one_blade_kN=round(abs(d['T']) * size / 1e3, 1), turning_moment_at_hub_MNm=round(Mx / 1e6, 2), pull_in_rotor_plane_kN=round(Fy / 1e3, 1), nods_fore_and_aft_mm=round(1e3 * ufa, 1), sways_side_to_side_mm=round(1e3 * uss, 1), peak_milli_g=round(max(afa, ass) / MILLIG, 2), swing_from_end_to_end_mm=round(2e3 * max(ufa, uss)), seconds_a_swing=round(60 / rpm, 1), power_lost_kW=round(1e3 * abs(d['P']) * size) if U < 10.6 else 0))
table('imbalance', rows); r1 = 7.5 * math.pi / 30 / om1
OUT['imbalance'] = dict(first_sway_Hz=round(f1, 4), once_a_turn_Hz=.125, a_push_once_a_turn_is_multiplied_by=round(1 / abs(1 - r1 ** 2), 2), worst_by_case={name: max((q for q in rows if q['case'] == name), key=lambda q: q['peak_milli_g']) for _, _, name in cases}, damping=zeta, people='People in an airport control tower that swings at 0.95 Hz begin to notice at a peak of about 2.5 milli-g; slower motion needs more (Denoon and Strobel 2012, on ISO 6897 and their own surveys). Ours swings at 0.125 Hz.', drawn_with='tower top as drawn' if FQ.TOP == 'drawn' else 'published tower top')
# ---------------------------------------------------------------- 5. glue
bc = json.loads((R / 'analysis/rotor/blade_check.json').read_text()); mb = bc['split_kg']['bond']; rho_b = 1200; Lb = json.loads((R / 'build/derived.json').read_text())['geometry']['blade_length_m']
span = np.linspace(.015, .985, 200); wid = np.interp(span, [.015, .2, .8, .985], [1., 1., .8, .4]); arm = root_R / 1e3 + np.sum(span * wid) / np.sum(wid) * Lb; w = 7.5 * math.pi / 30; rows = []
bm_kg = bc['blade_mass_kg']; bw = np.array(json.loads((R / 'build/derived.json').read_text())['blade']['mass_kg_m']); bx = np.array(json.loads((R / 'build/derived.json').read_text())['blade']['span']) * Lb; Sm = float(np.trapezoid(bw * bx, bx) / np.trapezoid(bw, bx) + root_R / 1e3) * bm_kg
G_ad, tau_shear = 1.2e9, None
for t_mm, note in ((3, 'thin: the two halves touch in places and squeeze the glue out'), (6, ''), (10, 'as drawn'), (15, ''), (20, 'a shell 10 mm out of shape')):
    dm = mb * (t_mm / 10 - 1); dS = dm * arm; F = abs(dS) * w * w; u, ac = sway(F, 0, w); rows.append(dict(bond_line_mm=t_mm, glue_a_blade_kg=round(mb * t_mm / 10), against_the_drawing_kg=round(dm), out_of_balance_t_m=round(dS / 1e3, 1), share_of_blade_moment_pct=round(100 * dS / Sm, 2), push_once_a_turn_kN=round(F / 1e3, 1), sways_mm=round(1e3 * u, 1), peak_milli_g=round(ac / MILLIG, 2), shear_slip_at_5_MPa_mm=round(5e6 / G_ad * t_mm, 3), note=note))
table('bond_line', rows); tol = .001 * Sm; F = tol * w * w; u, ac = sway(F, 0, w); OUT['bond_line'] = dict(rows=rows, after_weighing=dict(blades_matched_within_pct=.1, out_of_balance_t_m=round(tol / 1e3, 2), push_once_a_turn_kN=round(F / 1e3, 1), sways_mm=round(1e3 * u, 1), peak_milli_g=round(ac / MILLIG, 2), kind='assumed: three blades weighed at root and tip and topped up in their balance boxes until their moments agree within 0.1%; the maker of the weighing frame settles it'), glue_is_centred_m_from_shaft=round(arm, 1))
(H / 'stacks.json').write_text(json.dumps(OUT, indent=1)); print(json.dumps(OUT, indent=1)[:9000])
