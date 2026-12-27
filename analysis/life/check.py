#!/usr/bin/env python3
"""Recomputes the headline lives from files in this repository and fails when one has moved.
  python3 analysis/life/check.py            one line each, exit 1 on drift
  python3 analysis/life/check.py --accept   store today's numbers (after you meant to change something)
Energy and erosion are computed from scratch. The fatigue lives are Miner sums done again here, in Python, over the load cycles stored in fatigue/spectra_*.json: a second
implementation of the sums in fatigue/count.mjs. Two states of the machine: as drawn (drawn weights, corrected tower) and with the published weights on the published tower.
One short live run of the model tells whether those stored cycles still belong to the model as it is now."""
import json, math, os, pathlib, subprocess, sys, time
H = pathlib.Path(__file__).resolve().parent; R = H.parents[1]; os.chdir(R); T0 = time.time()
S = json.load(open(H / 'fatigue/spectra_corrected.json')); C = json.load(open(R / 'analysis/edge/capacity.json')); M = json.load(open(R / 'machine.json')); F = H / 'headlines.json'; OLD = json.load(open(F)) if F.exists() else {'numbers': {}}
v = lambda *k: __import__('functools').reduce(lambda d, x: d[x], k, C)['value']; life = M['life_years']; Y = 8766 * 3600.; L = C['laminate']; g = C['safety']; N = {}
same = all(abs(S['machine'][k] - M['dial'][k]) < 1e-9 for k in M['dial'] if k in S['machine']) and all(S['machine']['site'].get(k) == M['site'][k] for k in M['site'])
if not (R / 'build/derived.json').exists(): subprocess.run(['node', 'model/derive.mjs'], check=True, capture_output=True)
JS = '''import {readFileSync as r} from "node:fs"; import {annualEnergy} from "./analysis/life/energy/energy.mjs"; import {erosionLife} from "./analysis/life/erosion/erosion.mjs"; import {createSim} from "./model/sim.js";
const d=JSON.parse(r("build/derived.json")),e=annualEnergy(d),R=d.geometry.rotor_diameter_m/2,w=erosionLife({tipSpeed:d.dial.tip_speed_m_s,rotorRadius:R,minTipSpeed:d.rating.min_omega_rad_s*R,weibullA:d.site.weibull_A_m_s,weibullK:d.site.weibull_k,stations:[1]});
const s=createSim(d,{dt:0.02,turbulence:false,long:true,site:{V:12,TI:0.001,shear:0,yawErrorDeg:0,Hs:0.05,Tp:8,seed:1}});for(let i=0;i<800;i++)s.step();let a=1e9,b=-1e9;for(let i=0;i<900;i++){s.step();const x=s.s.blade[0].rootEdge/1e6;a=Math.min(a,x);b=Math.max(b,x);}
console.log(JSON.stringify({e:e.gross_GWh,n:e.net_GWh,w:w.tipYears,s:b-a}));'''
j = subprocess.run(['node', '--input-type=module', '-e', JS], capture_output=True, text=True, timeout=55)
if j.returncode: print('model or life functions do not run:', j.stderr.strip().splitlines()[-1][:300]); sys.exit(1)
J = json.loads(j.stdout.strip().splitlines()[-1]); put = lambda k, x, unit, what, tol=.02: N.__setitem__(k, dict(value=float(f'{x:.4g}'), unit=unit, what=what, tol=tol))
put('energy_gross_GWh', J['e'], 'GWh a year', 'energy a year before losses'); put('erosion_tip_years', J['w'], 'years', 'rain to first damage of the topcoat at the tip'); put('edge_swing_live_MNm', J['s'], 'MNm', 'blade root edge swing per turn, 12 m/s, run just now', .03)
def steel(cyc, c, k):
    d = 0; s1 = 10 ** ((c['a1'] - math.log10(c['knee'])) / c['m1'])
    for r, _, n in cyc: s = r * k; d += n / 10 ** ((c['a1'] - c['m1'] * math.log10(s)) if s > s1 else (c['a2'] - c['m2'] * math.log10(s)))
    return d
def glass(cyc, l, k=1.):
    a, b, d = v('safety', 'gm_laminate_static'), v('safety', 'gm_laminate_fatigue'), 0
    for r, m, n in cyc: d += n / (max(l['Rt'] + l['Rc'] - abs(2 * a * m * k - l['Rt'] + l['Rc']), 1e-6) / (b * r * k)) ** l['m']
    return d
# studs: IEC 61400-6 amendment 1 (final draft 2025), page 25
gs = v('safety', 'gm_steel_fatigue'); st = lambda k: v('stud', k); d0 = st('thread'); Wd = C['weld']; dl = v('weld', 'damage_limit_pile'); yr = lambda d, lim=1.: life * lim / d if d > 0 else float('inf')
def stud(cat): a1 = math.log10(2e6) + 3 * math.log10(cat * (30 / d0) ** st('size_exponent') / st('gm')); q = math.log10(st('knee_cycles')); return dict(a1=a1, m1=3, knee=st('knee_cycles'), m2=5, a2=q + 5 * (a1 - q) / 3)
per_kN = st('pull_MPa_per_kN') + (.5 + .5 * math.log(d0 / 36) / math.log(150 / 36)) * st('bending_counted') * st('bending_MPa_per_kN')
def pipe(p, cv, extra): D, t = p['od_m'], p['wall_mm'] / 1e3; W = math.pi / 32 * (D ** 4 - (D - 2 * t) ** 4) / D; return extra * max(1, (p['wall_mm'] / cv['tref_mm']) ** cv['k']) / W
def l10(P, Cr, turns): y = [(Cr / p) ** (10 / 3) * 1e6 / turns * life for p in P]; return sum(q ** -1.125 for q in y) ** (-1 / 1.125)
bad = []; ALL = json.load(open(H / 'fatigue/summary.json'))
def lives(S, X, tag, words):  # the Miner sums for one state of the machine; X: what fatigue/run.mjs got from all wind seeds
    c = S['cycles']; Dr = S['root_diameter_m']; studs = st('count_at_ref') * Dr / 5.2; stress = 4e3 / (studs * Dr * st('bolt_circle_over_root')) * per_kN; lam = 1e6 * Dr / 2 / S['root_EI_edge_Nm2']; p = lambda k, x, u, w, tol=.02: put(k + tag, x, u, w + words, tol)  # stress: MPa per MNm
    p('main_bearing_years', l10(S['bearing_P_MN'], v('main_bearing', 'team_C_MN_at_ref'), S['turns']), 'years', 'main bearings, the two rows we drew')
    if tag: p('main_bearing_published_years', l10(S['bearing_P_MN_as_published'], v('main_bearing', 'C_MN_at_ref'), S['turns']), 'years', 'main bearings as published')
    p('root_stud_years', yr(steel(c['root_worst_direction_moment'], stud(st('detail_category_MPa')), stress)), 'years', f"blade root studs, {st('count_at_ref')} M48", .05); p('root_laminate_damage', glass(c['root_edge_moment'], L['glass_triax_root'], lam), 'lives in 25 years', 'blade root laminate', .1)
    p('trailing_edge_years', yr(glass(c['trailing_edge_strain'], L['glass_uni_te'])), 'years', f"trailing edge at {S['trailing_edge_station']:.2f} of the span", .1); p('spar_cap_damage', glass(c['spar_cap_strain'], L['carbon_cap']), 'lives in 25 years', 'spar cap', .15)
    p('tower_base_weld_years', yr(steel(c['tower_base_moment'], Wd['tower_D_air'], pipe(S['tower_base'], Wd['tower_D_air'], gs))), 'years', 'tower base weld', .05); p('pile_weld_years', yr(steel(c['pile_moment'], Wd['pile_D_seawater_cp'], pipe(S['pile'], Wd['pile_D_seawater_cp'], 1)), dl), 'years', 'pile weld, a third of the damage allowed', .05)
    for k, js in (('trailing_edge_years', 'edge_fatigue_trailing_edge'), ('root_stud_years', 'root_studs_same_bolt'), ('pile_weld_years', 'pile_weld_mudline'), ('tower_base_weld_years', 'tower_base_weld'), ('main_bearing_years', 'main_bearing_two_tapered_rows')):
        q = X['by_seed'][js][0] / N[k + tag]['value'] - 1  # the stored cycles are those of the first wind seed
        if abs(q) > .12: bad.append(f"{k + tag}: this sum gives {N[k + tag]['value']}, fatigue/run.mjs gave {X['by_seed'][js][0]}")
for state, tag, words in (('corrected', '', ', as drawn'), ('published', '_published_weights', ', published weights')): lives(json.load(open(H / f'fatigue/spectra_{state}.json')), dict(by_seed={k: q['by_seed'] for k, q in ALL[state]['lives'].items()}), tag, words)
if '--accept' in sys.argv: json.dump(dict(note='Written by check.py --accept.', dial=M['dial'], site=M['site'], numbers=N), open(F, 'w'), indent=1); print(len(N), 'numbers stored'); sys.exit(0)
other = OLD.get('dial') != M['dial'] or OLD.get('site') != M['site']
for k, x in N.items():
    o = OLD['numbers'].get(k); keep = other and not same and k not in ('energy_gross_GWh', 'erosion_tip_years', 'edge_swing_live_MNm'); move = o and not other and abs(x['value'] - o['value']) > x['tol'] * max(abs(o['value']), 1e-12)
    if move or (not o and not other): bad.append(f"{k}: {x['value']} was {o and o['value']} {x['unit']}")
    print(f"{x['what']:62s} {x['value']:>10.4g} {x['unit']:18s} {'NOT JUDGED: stored cycles belong to the 15 MW machine' if keep else 'MOVED, was %s' % o['value'] if move else 'another machine, nothing to compare' if other else 'same as stored'}")
print(f"{len(N)} life numbers in {time.time() - T0:.0f} s" + ('. DRIFT: ' + '; '.join(bad) if bad else ', none moved' if not other else ', machine.json is not the 15 MW machine: compared with nothing')); sys.exit(1 if bad else 0)
