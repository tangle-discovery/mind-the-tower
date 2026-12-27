#!/usr/bin/env python3
"""rows: wet-nut-lemnhult, ping-a-bolt, loose-bolts-no-pattern, creak-in-the-hub, tightened-once, proof-pull-then-pop, bolt-in-the-grass
Bolted joints by hand, on this machine's own bolts: friction, pull, sound, settling, slip, glue, and one bolt falling out."""
from fr import *
import csv, importlib
sys.path.insert(0, str(ROOT / 'analysis/support')); import flange as FL, buckling as BK; from common import results as res, ring as area, G9
want = set(sys.argv[1:]); do = lambda i: not want or i in want
# ---------------------------------------------------------------- the tower base joint as the support engineer has it
if not want or want - {'tightened-once', 'proof-pull-then-pop', 'creak-in-the-hub', 'bolt-in-the-grass'}:   # the rest needs the tower joint
    L_ = FL.L; f1 = next(f for f in L_['flanges'] if f['id'] == 'F1_tower_base'); q = FL.seg(f1); z = f1['z']; W = area(f1['lo']['od'], q['t'] / 1e3)[1] / (f1['lo']['od'] / 2); Aw = area(f1['lo']['od'], q['t'] / 1e3)[0]
    mass = res('frequency')['rna_t'] * 1e3 + 1.07 * sum(c['mass'] for S_ in L_['sections'] for c in S_['cans'] if c['z0'] >= z); FL.W_AX[z] = mass * G9 / Aw / 1e6; ref = read('reference/iea15.json')['performance']['rows']; A_, k_ = D['site']['weibull_A_m_s'], D['site']['weibull_k']
    U = np.arange(3.5, 25.5, 1.); pw = np.exp(-((U - .5) / A_) ** k_) - np.exp(-((U + .5) / A_) ** k_); T_ = np.interp(U, [r[0] for r in ref], [r[7] for r in ref]) * 1e6 * s ** 2; dm = [(t * (FL.HUB - z), w) for t, w in zip(T_, pw)]
    dmg = lambda share, gap: FL.bolt_damage(q, dm, FL.gap_pull(q, gap, 30) if gap else 0., .9 * q['Fp'] * share, W, z, FL.DEL)
if do('wet-nut-lemnhult'):
    P, d2, Dk = 6., q['d'] - .6495 * 6, (q['wod'] + q['dh']) / 2; K = lambda mt, mn: .159 * P + .578 * d2 * mt + .5 * Dk * mn; pull = {m: K(.10, .10) / K(m, m) for m in (.10, .12, .15, .20, .25, .30)}; shares = (1, .8, .6, .5, .42, .35, .33); life = {g: {x: 25 / dmg(x, g) for x in shares} for g in (0, .5)}
    wet = pull[.25]; lo = {g: 25 / dmg(wet, g) for g in (0, .5)}; swed = 700 / 1680; meas = (959 / 1804, 659 / 1804, 595 / 1804)
    verdict(__file__, 'wet-nut-lemnhult', 'agrees' if lo[.5] < 25 and lo[.5] < life[.5][1] / 5 and min(pull.values()) < .5 else 'cannot say', f"On our M80 the same torque that gives full pull at a friction of 0.10 gives {100 * wet:.0f} percent at 0.25, as in the Swedish tests ({100 * meas[2]:.0f} to {100 * meas[0]:.0f}). With that pull and the half millimetre gap that is normal under such a ring, our tower base bolts last {lo[.5]:.2g} years in place of {life[.5][1]:.2g}. Our design is stretched with a hydraulic tensioner, which does not care about friction.",
      number=lo[.5], unit='years with wet nuts', inputs={'joint': '164 M80 at the tower base, analysis/support/flange.py', 'torque': 'thread pitch, thread friction and nut friction, same coefficient in both', 'gap': 'none, or 0.5 mm over 30 degrees'}, assumed=['friction 0.25 for washed wax, from the size of the Swedish loss'], numbers={'pull_share_by_friction': pull, 'measured_in_sweden': meas, 'life_years_by_pull_share': life, 'swedish_case': {'share': swed, 'report_years': 3.46, 'ours_with_gap': 25 / dmg(swed, .5)}})
if do('ping-a-bolt'):
    # bolt between its nuts: Timoshenko beam with turning springs at the ends that stiffen with the pull; the nuts' faces are the springs
    def tone(share, Lb, d, Fp, ro, ri, lam=3e-6, n=24):
        F = share * Fp; EI = 205e9 * PI * d ** 4 / 64; GA = 79e9 * PI * d * d / 4 * .9; mu = 7850 * PI * d * d / 4; h = Lb / n; N = 2 * (n + 1); Kk, M = np.zeros((N, N)), np.zeros((N, N)); ph = 12 * EI / (GA * h * h); rI = 7850 * PI * d ** 4 / 64
        for e in range(n):
            i = slice(2 * e, 2 * e + 4); Kk[i, i] += EI / h ** 3 / (1 + ph) * np.array([[12, 6 * h, -12, 6 * h], [6 * h, (4 + ph) * h * h, -6 * h, (2 - ph) * h * h], [-12, -6 * h, 12, -6 * h], [6 * h, (2 - ph) * h * h, -6 * h, (4 + ph) * h * h]]); M[i, i] += mu * h / 420 * np.array([[156, 22 * h, 54, -13 * h], [22 * h, 4 * h * h, 13 * h, -3 * h * h], [54, 13 * h, 156, -22 * h], [-13 * h, -3 * h * h, -22 * h, 4 * h * h]])
            g = np.array([[36, 3 * h, -36, 3 * h], [3 * h, 4 * h * h, -3 * h, -h * h], [-36, -3 * h, 36, -3 * h], [3 * h, -h * h, -3 * h, 4 * h * h]]) / (30 * h); Kk[i, i] += F * g; M[i, i] += rI * g
        rg2 = (ro * ro + ri * ri) / 4; kc = F / lam * rg2; kh = 8 * 79e9 * ro ** 3 / (3 * .7); kr = 1 / (1 / max(kc, 1e-3) + 1 / kh); ks = 1 / (1 / max(F / lam * .8, 1e-3) + 1 / (8 * 79e9 * ro / 1.7))
        for e in (0, N - 2): Kk[e, e] += ks; Kk[e + 1, e + 1] += kr
        from scipy.linalg import eigh
        w2 = eigh(Kk, M, eigvals_only=True); fr = np.sqrt(np.maximum(w2, 0)) / 2 / PI; fr = fr[fr > 50]; return float(fr[0]), float(fr[1])
    ours = (q['grip'] / 1e3 + .06, q['d'] / 1e3, q['Fp'], q['wod'] / 2e3, q['dh'] / 2e3); swe = (.27, .058, 1.68e6, .0575, .035); sh = (.001, .01, .05, .25, .5, 1.); tab = {nm: {str(l): {x: tone(x, *b, lam=l) for x in sh} for l in (1e-6, 3e-6, 1e-5)} for nm, b in (('M80_tower_base', ours), ('M64_lemnhult', swe))}
    cents = lambda a, b: 1200 * math.log2(a / b); t3 = tab['M64_lemnhult']['3e-06']; half = max(abs(cents(tab[n][l][1.][0], tab[n][l][.5][0])) for n in tab for l in tab[n]); quarter = [cents(tab[n][l][1.][0], tab[n][l][.25][0]) for n in tab for l in tab[n]]; slack = [cents(tab[n][l][1.][0], tab[n][l][.001][0]) for n in tab for l in tab[n]]; one_pc = [cents(tab[n][l][1.][0], tab[n][l][.01][0]) for n in tab for l in tab[n]]
    verdict(__file__, 'ping-a-bolt', 'agrees' if min(slack) > 200 else 'disagrees', f"The ring finds a loose bolt and misses a weak one. Going from full pull to half pull lowers the note of the Swedish M64 by {cents(t3[1.][0], t3[.5][0]):.0f} hundredths of a semitone and of our M80 by {cents(tab['M80_tower_base']['3e-06'][1.][0], tab['M80_tower_base']['3e-06'][.5][0]):.0f}; with next to no pull left it drops by {cents(t3[1.][0], t3[.001][0]) / 100:.0f} semitones. The bolts at Lemnhult held well under half and would still have sung.",
      number=float(cents(t3[1.][0], t3[.5][0])), unit='cents between full and half pull', inputs={'bolt': 'M64, 270 mm between the nuts, 58 mm across; ours M80', 'ends': 'nut face stiffness grows in step with the pull, limited by the steel under it'}, assumed=['microscopic give of the nut face 1, 3 and 10 micrometres: all three run', 'the ear hears about 10 cents side by side and far less from memory'], would_change_it='recording the tap at known pull on one real bolt', numbers={'first_and_second_note_Hz': tab, 'largest_change_full_to_half_cents': half, 'full_to_quarter_cents': quarter, 'full_to_one_percent_cents': one_pc, 'full_to_a_thousandth_cents': slack})
if do('loose-bolts-no-pattern'):
    # fifty rings, 84 bolts each: wavy flanges, bolts pulled in order four at a time in two passes, then each bolt beds down by its own few micrometres
    rng = np.random.default_rng(4); n, R, t, h, w = 84, 2.9, .06, .12, .25; Fp = .7 * 1040e6 * 3460e-6; kb = 205e9 * 3460e-6 / .33; kc = 8 * kb; m = np.arange(2, n // 2 + 1); th = 2 * PI * np.arange(n) / n; ka = m / R; I = w * h ** 3 / 12
    Sf = 1 / (1 / (205e9 * I * ka ** 4) + 1 / (79e9 * w * h / 1.2 * ka ** 2)); S = .5 * (205e9 * t * ka / 2 + Sf) * 2 * PI * R / n; K = sum(sk * 2 / n * (np.cos(mm * th)[:, None] * np.cos(mm * th) + np.sin(mm * th)[:, None] * np.sin(mm * th)) * (1 if mm < n / 2 else .5) for mm, sk in zip(m, S))
    order = [i + j * n // 4 for i in range(n // 4) for j in range(4)]
    def closed(g, push): # closure c of the gap g under bolt forces: unilateral contact
        on = np.ones(n, bool) if (push > 0).all() else push > 0
        for _ in range(60):
            A = K + np.diag(np.where(on, kc * 3, 0) + 1e3); c = np.linalg.solve(A, push + np.where(on, kc * 3 * g, 0)); new = c > g
            if (new == on).all(): break
            on = new
        return c
    def one(u360, bed, share_pre=.5):
        g = np.zeros(n)
        if u360:
            a = rng.normal(size=(23, 2)) / np.arange(2, 25)[:, None] ** 1.2; g = sum(a[i, 0] * np.cos((i + 2) * th) + a[i, 1] * np.sin((i + 2) * th) for i in range(23)); g = (g - g.min()) / np.ptp(g) * u360
        F = np.zeros(n); c = closed(g, F)
        for lvl in (share_pre, 1.):
            for s0 in range(0, n, 4):
                now = order[s0:s0 + 4]; F0, c0 = F.copy(), c.copy()
                for _ in range(3): F2 = np.maximum(F0 - kb * np.maximum(c - c0, -1) * (F0 > 0), 0); F2[now] = lvl * Fp; c = closed(g, F2)
                F = F2
        return np.maximum(F - bed / (1 / kb + 1 / kc), 0), g
    out = {}; scatter = .03
    for name, u, b, pre in (('bedding only', 0, 1, .5), ('waves only', 1, 0, .5), ('both', 1, 1, .5), ('both, pulled in one pass', 1, 1, 0.)):
        P_, G_ = zip(*[one(rng.uniform(1e-3, 2e-3) if u else 0, rng.uniform(10e-6, 60e-6, n) if b else np.zeros(n), pre) for _ in range(50)]); P_ = np.array(P_) * (1 + scatter * rng.normal(size=(50, n))) / Fp; cut = float(np.quantile(P_, .056)); lo = P_ < cut; cnt = lo.sum(1); link = [float(np.corrcoef(p_, g_)[0, 1]) for p_, g_ in zip(P_, G_)] if u else [0.]
        out[name] = dict(cut_as_share_of_full_pull=cut, mean_pull=float(P_.mean()), rings_with_none=int((cnt == 0).sum()), most_on_one_ring=int(cnt.max()), spread_over_chance=float(cnt.var() / (cnt.mean() * (1 - cnt.mean() / n))), link_of_pull_to_gap=float(np.mean(link)))
    b_, w_, c_ = out['bedding only'], out['waves only'], max((out['both'], out['both, pulled in one pass']), key=lambda r: r['spread_over_chance']); big = c_['spread_over_chance'] > 2
    verdict(__file__, 'loose-bolts-no-pattern', 'cannot say', f"If each bolt settles by its own luck, fifty rings come out alike: at most {b_['most_on_one_ring']} loose ones on a ring, {b_['spread_over_chance']:.1f} times the scatter of pure chance. " + (f"Add wavy flanges and they come out unlike, {c_['rings_with_none']} rings with none and one with {c_['most_on_one_ring']}, {c_['spread_over_chance']:.1f} times chance. But then the slack bolts sit by the gaps, and the survey found no link to the flange shape. Waves explain the spread and not the missing pattern." if big else f"Wavy flanges, pulled shut in one pass or two, give at most {c_['spread_over_chance']:.1f} times chance, so neither cause we can compute explains the large difference that was found."),
      number=c_['spread_over_chance'], unit='times the scatter of pure chance', inputs={'rings': '50 rings of 84 M72 on 5.8 m, two passes, four tensioners', 'waves': '1 to 2 mm round the ring', 'bedding': '10 to 60 micrometres a bolt, even odds', 'loose': 'the cut is set so that 5.6 percent of all bolts are loose, the share of the first campaign'}, assumed=['tensioner scatter 3 percent of the pull', 'shape of the waves as in tolerances/support/flange_gap.py', 'flange 120 mm, wall 60 mm'], would_change_it='pull of every bolt logged from the first minute beside a scan of the gap before closing', numbers=out)
# ---------------------------------------------------------------- hub to shaft
if do('creak-in-the-hub'):
    nac = {k: v for k, v in read('cad/nacelle/interface.json')['main_shaft_joint'].items()}; n, R = nac['bolts'], nac['bolt_circle'] / 2e3 * s; Fp = .7 * 1040e6 * 2676e-6 / 1.1 * s * s; mu = .15; hang = [w for w in read('analysis/nacelle/bearings/loads.json')['masses'] if w['name'] in ('three blades', 'hub with pitch system')]; assert len(hang) == 2; V = sum(w['kg'] for w in hang) * G; M0 = sum(w['kg'] * G * (nac['face_station_x'] / 1e3 - w['station_m']) for w in hang); Tq = D['rating']['rated_torque_Nm']; Th = 2.4e6 * s * s
    DL = read('analysis/loads/design_loads.json')['loads']; get = lambda key: next((v for k, v in DL.items() if key in k), None)
    a = np.linspace(0, 2 * PI, 721)
    def need(T, M, Vv, thrust): # clamp a bolt needs so that no place on the ring slips: twist and weight add on one side, bending lifts one side
        shear = np.abs(T / (n * R) + 2 * Vv / n * np.cos(a)); normal = thrust / n + 2 * M / (n * R) * np.sin(a); return float(np.max(shear / mu - normal))
    norm = need(Tq, M0, V, Th); swing = [need(Tq * 1.1, M0 + x, V, Th * .5) for x in (10e6 * s ** 3, 30e6 * s ** 3, 60e6 * s ** 3)]; share = norm / Fp; f_beat = D['rating']['rated_rpm'] / 60
    verdict(__file__, 'creak-in-the-hub', 'agrees' if share < 1 else 'disagrees', f"Our hub joint slips a hair once every turn, {1 / f_beat:.0f} seconds apart, when its bolts hold less than {100 * share:.0f} percent of their pull at rated power; at full pull it sits still. A gust that bends the shaft by another 30 MNm asks for {100 * swing[1] / Fp:.0f} percent, so on dry clean steel there is little to spare. A hub that creaks in every turn has lost pull.",
      number=100 * share, unit='% of the clamp where it first slips', inputs={'joint': f'{n} M64 on {2 * R:.1f} m, cad/nacelle/interface.json', 'loads': f'rated torque, {V / 1e6:.1f} MN of rotor weight as drawn, {M0 / 1e6:.0f} MNm from its overhang, 2.4 MN thrust'}, assumed=['friction 0.15 on the faces, dry and clean', 'weight and torque shared as in a thin ring, bending linear across it', 'no shear pins'], would_change_it='friction: at 0.30 with zinc silicate paint, as our joint sheet takes it, half the pull is enough', numbers={'clamp_needed_kN': norm / 1e3, 'clamp_there_kN': Fp / 1e3, 'with_extra_bending_10_30_60_MNm': [x / Fp for x in swing], 'share_at_friction_0.10_0.20_0.30': [share * .15 / m_ for m_ in (.1, .2, .3)]})
J = {k: v['value'] for k, v in read('analysis/rotor/root_joint.json').items() if isinstance(v, dict) and 'value' in v}
if do('tightened-once'):
    kb, kc = J['stud_stiffness'], J['clamped_stiffness']; per = 1 / (1 / kb + 1 / kc); pre, pull = J['preload'], J['stud_line_load_ultimate']; loss = lambda um: per * um / pre; opens = 1 - pull * (1 - J['load_factor']) / pre; reserve = lambda x: pre * (1 - x) / (pull * (1 - J['load_factor'])); short = 205e3 * 1473 / 100 / 1e6; ls = lambda um: um / (1 / short + 1 / (kc * 2)) / pre
    verdict(__file__, 'tightened-once', 'disagrees' if loss(60) < .05 else 'agrees', f"Settling alone does not slacken our joint: the stud is {J['free_length']:.0f} mm long, so 60 micrometres of bedding costs {100 * loss(60):.1f} percent of its pull. The same bedding on a stud with 100 mm to stretch costs {100 * ls(60):.0f}. Ours opens in the worst gust only after losing {100 * opens:.0f} percent, which would take {opens * pre / per / 1e3:.1f} mm. If our crew finds slack studs after a hundred hours, something else is wrong: the glass is creeping or the tensioner did not hand over its pull.",
      number=100 * loss(60), unit='% lost to 60 micrometres of bedding', inputs={'joint': f"analysis/rotor/root_joint.json, {J['studs']} {J['stud']}, {J['free_length']} mm long"}, assumed=['bedding of 10 to 60 micrometres over all faces', 'creep of the glass not included'], would_change_it='creep: lift off checks after 500 hours, as the rotor engineer asks', numbers={'loss_by_micrometres': {u: loss(u) for u in (15, 30, 60, 100, 200)}, 'short_stud_loss': {u: ls(u) for u in (15, 30, 60, 100)}, 'reserve_at_loss': {x: reserve(x) for x in (0, .12, .2, .3, .35)}, 'opens_at_loss': opens})
if do('proof-pull-then-pop'):
    Lb = 624. * s; av, pk = J['insert_shear_average'], J['insert_shear_peak_by_hand']; tgt = pk / av; wl = tgt
    for _ in range(50): wl = tgt * math.tanh(wl)
    om = wl / Lb; P = J['stud_line_load_ultimate']; cap = lambda left, tau: tau * math.pi * 78 * math.tanh(om * left) / om / 1e3  # kN a bond of this length can carry before its end passes tau
    tau = 26.7; full = cap(Lb, tau); left = math.atanh(min(.999, P / 7 / full)) / om if P / 7 < full else None; ideal = {x: cap(Lb * x, tau) / full for x in (1, .5, .25, .1, .05, .025)}
    verdict(__file__, 'proof-pull-then-pop', 'disagrees', f"Our glue sum cannot make this happen: load enters a bonded socket over its first {1e0 / om * 3:.0f} mm, so the bond keeps {100 * ideal[.1]:.0f} percent of its strength with nine tenths of its length gone. To pass a full pull and then let go at a seventh, {100 * (1 - left / Lb):.0f} percent of the glue would have to fail in the first pull and stop there. It did happen, so what held the second time was friction and not glue, and our sum has no word for that.",
      number=100 * (1 - left / Lb), unit='% of the bond gone before a seventh breaks it', inputs={'socket': '78 mm by 624 mm, analysis/rotor/root_joint.json', 'strength': '26.7 MPa shear, lowest of ten tests on root laminate'}, assumed=['elastic shear lag with a 6 mm soft layer, no taper', 'no friction behind the crack'], would_change_it='a pull test of a full size socket to failure, then again', numbers={'strength_left_by_share_of_length': ideal, 'load_length_mm': 1 / om, 'first_crack_at_kN': full, 'design_pull_kN': P})
if do('bolt-in-the-grass'):
    n = J['studs']; R = 2.55 * s; t = .1 * s; Et = 28e9; kc = (J['stud_stiffness'] + J['clamped_stiffness']) * 1e9; kb = J['stud_stiffness'] * 1e9; Fp = J['preload'] * .88e3; M = J['M_ultimate_design'] * 1e6 / 1.35; v = math.sqrt(2 * G * D['geometry']['hub_height_m']); m_ = J['stud_mass']
    import fr; e0 = fr.E; tab = {}
    for nm, E_ in (('laminate', Et),):
        fr.E = E_; b0 = ring(n, R, t, .28, .2, kc, kb, Fp, [], 0, M)[0].max()
        for k in range(1, 9): F = ring(n, R, t, .28, .2, kc, kb, Fp, gap(n, k), 0, M)[0]; tab[k] = F.max() / b0
    fr.E = e0; cd = 1.1; area_ = .048 * J['free_length'] / 1e3; vt = math.sqrt(2 * m_ * G / (1.225 * cd * area_)); vd = vt * math.sqrt(1 - math.exp(-2 * G * 150 / vt ** 2)); clamp = Fp / (1 - J['load_factor']); shut = max([k for k, x in tab.items() if x * b0 < clamp], default=0)
    verdict(__file__, 'bolt-in-the-grass', 'agrees' if shut else 'disagrees', f"The joint gives no sign of its own. With one root stud gone the next one along takes {100 * (tab[1] - 1):.0f} percent more pull, yet the joint stays shut in the worst gust until {shut + 1} neighbours are missing, so nothing moves and nothing knocks. The lost stud weighs {m_:.0f} kg and lands at {vd:.0f} m/s, and out here it lands in the sea.",
      number=100 * (tab[1] - 1), unit='% more pull on the next stud', inputs={'ring': f"{n} studs on 5.1 m, moment {M / 1e6:.0f} MNm, analysis/rotor/root_joint.json", 'fall': '150 m, drag 1.1 broadside'}, assumed=['blade wall as an elastic sheet of 28 GPa, 100 mm thick', 'plate and ring 280 mm high'], numbers={'pull_ratio_by_missing': tab, 'pull_all_in_kN': b0 / 1e3, 'joint_opens_at_kN': clamp / 1e3, 'landing_m_s': vd, 'without_air_m_s': v, 'energy_kJ': m_ * vd * vd / 2e3})
