"""Blade root joint by hand: bonded inserts and preloaded studs. Writes root_joint.json. Every line says where its number comes from.
Method: VDI 2230 style joint diagram on one stud pitch, Eurocode 3-1-9 detail class for the thread, Miner with an equivalent moment.
"""
import sys, json, math
from pathlib import Path
R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R / 'cad/rotor'))
from params import *
O = {}; chk = {}
def put(k, v, unit, how, kind='computed'): O[k] = dict(value=round(v, 4) if isinstance(v, float) else v, unit=unit, kind=kind, how=how); return v
E_st, d, n, As = 210e3, stud_d, stud_n, stud_As
Rm, bcd = root_bcd / 2, root_bcd
Md = put('M_ultimate_design', L['res_design_Nm'] / 1e6, 'MNm', f"resultant {L['res_char_Nm'] / 1e6:.1f} MNm times 1.35; {L['source']}") * 1e6
put('stud', f'M{d} 10.9', '-', 'see params.size_root'); put('studs', n, '-', 'inserts 1.28 diameters apart, as close as a tested 84.5 m blade')
pitch = put('stud_pitch', math.pi * bcd / n, 'mm', 'on the 5.1 m circle')
Fu = put('stud_line_load_ultimate', 4 * Md * 1e3 / (n * bcd) / 1e3, 'kN', '4 M / (n D), blade pull on the worst pitch') * 1e3
Fv = put('preload', stud_preload / 1e3, 'kN', '0.7 x 1040 x As / 1.1, stretched with a hydraulic tensioner') * 1e3
loss = put('preload_loss', .12, '-', 'embedding of five faces, creep of the glass and tensioner scatter; settled by lift-off checks after 500 h', 'assumed'); Fvm = Fv * (1 - loss)
# stiffness of one pitch between nut and first engaged thread of the insert
lk = in_h + plate_t + 5; free = put('free_length', lk + sleeve_l + thread_start, 'mm', 'inner ring + plate + washer + sleeve under the nut + the free bore of the insert')
ks = 1 / ((free - 1.2 * d) / (E_st * math.pi / 4 * (stud_waist * d) ** 2) + 1.6 * d / (E_st * As)); put('stud_stiffness', ks / 1e6, 'kN/um', 'waisted shank + thread ends')
Dcl = min(pitch, THREADS[d][4] + 2 * .2 * lk); Acl = math.pi / 4 * (min(pitch, Dcl) ** 2 - hole[d] ** 2); Aring = pitch * (nose_ri - gear_root / 2) - math.pi / 4 * hole[d] ** 2
kc = E_st * (Acl * .5 + Aring * .5) / lk; put('clamped_stiffness', kc / 1e6, 'kN/um', 'mean of the pressure cone and the full ring section of one pitch')
phi = put('load_factor', .8 * ks / (ks + kc), '-', 'share of blade pull the stud feels while the joint stays shut; the 0.8 is for load entering below the face. The sector model checks it')
Fax = put('axial_pull_per_stud', 1.35 * L['axial_char_N'] / n / 1e3, 'kN', 'centrifugal force and weight, shared evenly') * 1e3; Fu += Fax
sep = put('separation_reserve', Fvm / ((1 - phi) * Fu), '-', 'clamp left over blade pull; below 1 the joint opens'); chk['joint stays shut at the ultimate moment'] = sep > 1
smax = (Fv + phi * Fu) / min(As, math.pi / 4 * (stud_waist * d) ** 2); put('stud_peak_stress', smax, 'MPa', 'preload plus its share, on the slim shank'); chk['stud below 0.9 of proof 940 MPa'] = smax < .9 * 940; tl = tool(d); chord = bcd * math.sin(math.pi / n); put('stud_spacing', chord, 'mm', 'straight line between two studs'); put('tool_spacing_needed', tl['spacing'], 'mm', f"{tl['name']}: {tl['od']} mm wide, {tl['height']} mm high, pulls {tl['pull_kN']} kN. Data sheet Tentec TDR189R1", tl['kind']); chk['tensioner fits between the studs'] = chord >= tl['spacing']; chk['tensioner is strong enough with 10% over-pull'] = tl['pull_kN'] * 1e3 >= 1.1 * Fv
eb = 0.0
# fatigue
rgE = L['edge_gravity_range_Nm']; dF = lambda M: 4 * M * 1e3 / (n * bcd)
Neq = 1e8; revs = put('revolutions_25_years', D['rating']['rated_rpm'] * 60 * 8766 * 25 * .85, '-', 'at rated speed 85% of the time; the lower speeds in light wind make it fewer')
DL = json.loads((R / 'analysis/loads/design_loads.json').read_text())['loads'] if s == 1 and (R / 'analysis/loads/design_loads.json').exists() else {}
def eqv(name):                                                             # the bolt curve has slopes 3 and 5; ranges are on file for slopes 3, 4 and 10. A higher slope gives a higher range here, so the largest of the three stands above slope 5
    q = DL[name]['damage_equivalent_range']; return max(q[f'm{m}']['value_at_1Hz_equivalent'] * (7.889e8 / revs) ** (1 / m) for m in (3, 4, 10)) * 1e6
hand_e, hand_f = 1.10 * rgE, .50 * L['flap_char_Nm']
if 'blade_root_flap_moment' in DL and 'damage_equivalent_range' in DL['blade_root_flap_moment']:
    src = 'turbulent runs of analysis/loads, one to three series a wind speed, one-per-turn equivalent, largest over slopes 3, 4 and 10'
    Me = put('edge_equivalent_range', eqv('blade_root_edge_moment') / 1e6, 'MNm', f'{src}. By hand from the blade weight plus 10%: {hand_e / 1e6:.1f}') * 1e6; Mf = put('flap_equivalent_range', eqv('blade_root_flap_moment') / 1e6, 'MNm', f'{src}. Before these runs we assumed {hand_f / 1e6:.1f}') * 1e6
else:
    Me = put('edge_equivalent_range', hand_e / 1e6, 'MNm', '2 m g r of the blade from the published mass, plus 10% for turbulence, once per turn', 'assumed') * 1e6; Mf = put('flap_equivalent_range', hand_f / 1e6, 'MNm', 'half the ultimate flap moment as a one-per-turn equivalent; no turbulent run at this size', 'assumed') * 1e6
Mr = put('worst_stud_equivalent_range', max(Me, Mf) / 1e6, 'MNm', 'flap and gravity peaks come a quarter turn apart or unrelated, so no single stud feels both in full: the range at angle t is sqrt(E2 cos2 t + F2 sin2 t), at most the larger one') * 1e6
dFr = put('stud_line_load_range', dF(Mr) / 1e3, 'kN', '4 M / (n D)') * 1e3
import glob; fe = {}
for f_ in sorted(glob.glob(str(Path(__file__).with_name('root_sector_*.json')))): j_ = json.loads(Path(f_).read_text()); fe[j_['tag']] = j_
sel = [v for v in fe.values() if v.get('plate_mm') == plate_t and v.get('sleeve_mm') == sleeve_l and v.get('thread_start_mm') == thread_start and v.get('insert_mm') == insert_len and v.get('studs') == stud_n and v.get('waist') == stud_waist and v.get('ring_mm') == in_h and v.get('raceway') == 'free to roll' and abs(v.get('collar_mm', 0) - (collar_ro - collar_ri if collar_w else 0)) < 1] if s == 1 else []
fe_ = min(sel, key=lambda v: v['size_mm']) if sel else None
rate = put('thread_stress_per_kN', fe_['thread_stress_MPa_per_kN'] if fe_ else phi * 1.6 / As * 1e3, 'MPa/kN', f"axial plus bending at the first thread, sector model {fe_['tag']}" if fe_ else 'hand load factor times 1.6 for bending: the sector model has only been run at scale 1', 'computed' if fe_ else 'assumed')
if fe_: put('load_factor_sector_model', fe_['load_factor'], '-', f"CalculiX sector {fe_['tag']}")
ds = put('stud_stress_range', rate * dFr / 1e3, 'MPa', 'at the first thread, on the stress area')
kst = (30 / d) ** .25 if d > 30 else 1
def Nlife(dsv, c, gm=1.15):
    c = c / gm; sD = c * (2 / 5) ** (1 / 3)
    return 2e6 * (c / dsv) ** 3 if dsv > sD else 5e6 * (sD / dsv) ** 5
def allow(c, N, gm=1.15): c = c / gm; sD = c * (2 / 5) ** (1 / 3); return sD * (5e6 / N) ** .2 if N > 5e6 else c * (2e6 / N) ** (1 / 3)
for lab, ex, gm_, how in (('iec_50', .1, 1.1, 'class 50 with the size factor (30/d)^0.1 and factor 1.1 of the IEC 61400-6 amendment, see analysis/support/rules.json'),):
    al = put(f'stud_allowable_range_{lab}', allow(50 * (30 / d) ** ex if d > 30 else 50, revs, gm_), 'MPa', f'{how}, at {revs:.2g} cycles, slope 5'); put(f'stud_reserve_{lab}', al / ds, '-', 'allowable over range'); chk['stud fatigue, IEC 61400-6 amendment'] = al / ds >= 1
for lab, cat, how in (('ec3_50', 50, 'EN 1993-1-9 class 50, bolts in tension, size factor (30/d)^0.25'), ('gl_71', 71, 'class 71 for uncoated bolts after the GL offshore guideline of 2012, as reported by Schaumann and Eichstaedt, ISOPE 2015; their M36 tests support it')):
    al = put(f'stud_allowable_range_{lab}', allow(cat * kst, revs), 'MPa', f'{how}, gamma 1.15, at {revs:.2g} cycles, slope 5, no threshold'); put(f'stud_reserve_{lab}', al / ds, '-', 'allowable over range'); put(f'stud_damage_{lab}', revs / Nlife(ds, cat * kst), '-', 'over 25 years')
put('stud_allowable_range_vdi', 2 * .85 * (150 / d + 45) * .9, 'MPa', 'VDI 2230 endurance range 2 x 0.85 (150/d + 45), less 10% for nut and washer sets. The wind guideline does not let a designer use this threshold; here for comparison')
chk['stud fatigue, EN 1993-1-9 class 50'] = O['stud_reserve_ec3_50']['value'] >= 1; chk['stud fatigue, class 71 uncoated (GL 2012)'] = O['stud_reserve_gl_71']['value'] >= 1
# insert pull-out: shear on the bonded cylinder. Average with a peak factor from a shear-lag sum
Ds, Le = insert_od, insert_len; tau_av = Fu / (math.pi * Ds * Le); E_lam, G_lam = 28e3, 4.0e3
As_ins = math.pi / 4 * (Ds ** 2 - d ** 2); A_lam = pitch * root_lam - math.pi / 4 * Ds ** 2
put('life_model_use', 1.32 * rate / .1127 * 144 / n, '-', 'the life engineer\'s 1.32 for 144 studs at 0.1127 MPa per kN (analysis/edge, 03:20), scaled by our stress per kN and our count; to be run there again') if s == 1 else None
tb = 6.0; w = math.sqrt(G_lam / tb * math.pi * Ds * (1 / (E_st * As_ins) + 1 / (E_lam * A_lam))); pk = w * Le / 2 / math.tanh(w * Le / 2) * (1 + abs(E_st * As_ins - E_lam * A_lam) / (E_st * As_ins + E_lam * A_lam) * math.tanh(w * Le / 2) ** 2) if w * Le < 30 else w * Le / 2
put('insert_shear_average', tau_av, 'MPa', 'ultimate pull over the bonded cylinder'); tp = put('insert_shear_peak_by_hand', tau_av * pk, 'MPa', 'Volkersen shear lag with a 6 mm soft layer of resin rich glass; the taper on the insert end lowers it')
tR = put('interlaminar_shear_strength', 26.7 / 1.35, 'MPa', 'lowest of ten lap shear tests on infused root laminate, 26.7 MPa (mean 28.9), Coatings 2024 14(1) 129, over a material factor 1.35', 'published')
if fe_: tp = put('insert_shear_peak_sector_model', max(v[0] for v in fe_['insert_shear_peak_MPa'].values()), 'MPa', f"3 mm into the glass, sector {fe_['tag']}. The hand sum above ignores the taper and the stiff ring behind and is far too severe")
put('pull_out_reserve', tR / tp, '-', 'strength over peak'); chk['insert bond holds at the ultimate'] = tR > tp
dtau = put('insert_shear_range', tp * dFr / Fu, 'MPa', 'the peak scaled from the ultimate pull to the equivalent range'); 
NB = (2 * 26.7 / 1.5 / dtau) ** 10; put('insert_bond_damage_25_years', revs / NB, '-', 'slope 10, strength 26.7 MPa static shear as the one-cycle amplitude, factor 1.5; settled by coupon tests', 'assumed'); chk['insert bond fatigue below 1'] = revs / NB < 1
# is the wall wide enough
cov = put('glass_cover_over_insert', (root_lam - Ds) / 2, 'mm', 'laminate each side of the insert'); gap = put('glass_between_inserts', pitch - Ds, 'mm', 'on the bolt circle')
Anet = pitch * root_lam - math.pi / 4 * Ds ** 2; sl = put('laminate_stress_at_insert', Fu / Anet, 'MPa', 'all of the pull in the glass left between inserts, at the inner end where it has all arrived'); put('laminate_allowable', 480 / 2.2, 'MPa', 'triax tension along the fibre mix 480 MPa over factors 2.2', 'assumed'); chk['laminate net section'] = sl < 480 / 2.2
# the T-bolt alternative
db = 2.1 * d; put('tbolt_cross_hole', db, 'mm', f'the same thread as T-bolt: its cross bolt is as wide as the stud pitch of {pitch:.0f} mm, so the holes would run into each other')
nT = math.floor(math.pi * bcd / (2.4 * db)); put('tbolts_that_fit', nT, '-', 'cross holes need about 2.4 diameters of pitch'); put('tbolt_separation_reserve', Fvm / ((1 - phi) * 4 * Md * 1e3 / (nT * bcd)), '-', 'with that many')
put('real_blade_beside_it', 306 / 817, 'kN/mm2', 'the 84.5 m blade of Coatings 2024 14(1) 129: 112 M36 on 2.8 m, 62 x 410 mm bushings, 306 kN each at the static test load, preload 375 kN', 'published'); put('ours_beside_it', Fu / 1e3 / As, 'kN/mm2', 'pull per stress area at our design moment')
# masses the reference leaves out
rho = 7.85e-6; ms = rho * (As * stud_engage + math.pi / 4 * (stud_waist * d) ** 2 * (stud_out + free)) ; mi = rho * As_ins * Le * .88; mn = {48: 1.0}.get(d, 1.0) * (d / 48) ** 3 + .45 * (d / 48) ** 2
put('stud_mass', ms, 'kg', 'turned stud'); put('insert_mass', mi, 'kg', 'tapered insert'); put('steel_per_blade', n * (ms + mi + mn), 'kg', 'studs, inserts, nuts, washers. The reference blade carries plain laminate to its root plane and none of this')
put('glass_displaced', n * math.pi / 4 * Ds ** 2 * Le * .88 * 1.94e-6, 'kg', 'glass the inserts replace')
if __name__ == '__main__':
    O['checks'] = {k: bool(v) for k, v in chk.items()}; f = Path(__file__).with_name('root_joint.json'); f.write_text(json.dumps(O, indent=1))
    for k, v in O.items():
        if k != 'checks': print(f"{k:32s}{v['value']!s:>12} {v['unit']:8s} {v['kind']:9s} {v['how']}")
    print(*(('ok   ' if v else 'FAIL ') + k for k, v in chk.items()), sep='\n')
