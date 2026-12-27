#!/usr/bin/env python
"""Sizes the support structure we would build: walls, width, ring joints and sway damper, until every check passes, or stops and says what cannot work and what would.
Called by layout.py whenever something it rests on has moved (dials, tower top mass, loads, rules); writes structure.json, which holds both designs side by side.
Order: walls against buckling and weld life, width against the rotor's beat, pile against side waves, then the bolts. Hand calculations only, about 20 seconds; the scripts in analysis/support check the result again."""
import json, math, os, pathlib, sys
os.environ['SUPPORT_DESIGN'] = 'reference'; H = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent.parent / 'analysis/support')]
from common import *
import layout as Y, frequency as FQ, waves as WV, buckling as BK, flange as FL, fatigue as FT
from demand import Demand
D, G = Y.load(); g = D['geometry']; s = D['scale']; T = dict(G['sizing'], **json.loads(os.environ.get('SIZING_WHAT_IF', '{}'))); STEP = G['plate_thickness_step_mm'] / 1000; up = lambda t: math.ceil(t / STEP - 1e-6) * STEP; W = top_mass(D); say = lambda *a: print('size:', *a, flush=True)
def stop(why, try_): raise SystemExit(f'\nsupport: NO TOWER STANDS HERE. {why}\n  Try: {try_}\n')
f1P = D['rating']['rated_omega_rad_s'] / 2 / math.pi; f3P = 3 * D['rating']['min_omega_rad_s'] / 2 / math.pi; lowest_ok, highest_ok = T['over_once_per_turn'] * f1P, T['under_three_per_turn'] * f3P
if lowest_ok > highest_ok: stop(f'Once a turn at full speed is {f1P:.3f} Hz and three times a turn at the slowest is {f3P:.3f}: there is no room between them.', 'a narrower speed range or a lower tip_speed_m_s')
base = Y.published(D, G); cut = round(-g['water_depth_m'] - base[0]['od0'], 2)
if cut > base[0]['z0'] + 4: base[:1] = [dict(base[0], z1=cut), dict(base[0], z0=cut)]  # one width below the sea floor the soil has taken a quarter of the bending: the wall may change there
if g['water_depth_m'] < 5: stop(f"This yard builds piles in the sea and the water is {g['water_depth_m']:.0f} m deep.", 'water_depth_m of 5 or more; a foot on land has not been drawn')
def widened(k, straight):  # k widens the pile and the foot of the tower, nothing at the top. straight: one plain cone from half height to the top instead of the published bend
    st = [dict(q) for q in base]; tb, tt = g['tower_base_m'], g['tower_top_m']; w = lambda z: 1 + (k - 1) * min(1, max(0, (tt - z) / (tt - tb)))
    for q in st: q['od0'] *= w(q['z0']); q['od1'] *= w(q['z1']); q['t'] = up(q['t'] * w(q['z0'])) if k > 1 else q['t']; q['t_ref'] = q['t']
    if straight:
        i = next(i for i, q in enumerate(st) if q['z0'] > tb + .4 * (tt - tb) - 1); z0, d0, d1 = st[i]['z0'], st[i]['od0'], st[-1]['od1']; line = lambda z: d0 + (d1 - d0) * (z - z0) / (tt - z0)
        for q in st[i:]: q['od0'], q['od1'] = max(q['od0'], line(q['z0'])), max(q['od1'], line(q['z1']))
    return st
JT = [dict(d=min(Y.BOLTS, key=lambda d: abs(d - v * s)), edge=1.25, tf_factor=2.0) for v in (80, 80, 80, 72, 72, 72)]
Hm, Hb, M50, F50 = WV.wave50()
def build(st, joints=None, damper=None): L = Y.layout(design='reference', st=st, joints=joints or JT, damper=damper); return L, Demand(L, W, M50)
def group(L, z): return next(i for i, q in enumerate(L['stations']) if q['z0'] - .03 <= z < q['z1'] - .03)
def walls(st):
    """Thicken every group of cans until its worst can passes. Weight moves with the walls, so three rounds."""
    zm = -g['water_depth_m']; De = st[0]['od0']
    for q in st:
        if q['z0'] < zm + .5 * De: q['t'] = max(q['t'], up(q['od0'] / T['pile_D_over_t']))  # hammered part and the foot of the free length
    why = {}
    for _ in range(3):
        L, Dm = build(st); ks = [c for c, _, _ in BK.cans(L)]
        for c, kind, sec in BK.cans(L):
            i = group(L, c['z0'] + .01); q = st[i]; l = BK.free_length(L, kind, sec); M, N = Dm.M(c['z0']), 1.1 * Dm.N(max(c['z0'], zm), ks)
            while (u := BK.use(c['od0'], c['od1'], q['t'], l, c['z0'], M, N, Dm.T, Dm.V)['u']) > T['use_max']:
                q['t'] += STEP; why[i] = 'buckling'
                if q['t'] > .15: stop(f"The wall at {c['z0']:.0f} m would have to be more than 150 mm thick.", 'a lower hub_height_m or a smaller rotor')
            if kind == 'tower' and q['t'] <= st[max(0, i - 1)]['t'] + .02:
                while FT.tower_weld(c['od0'], q['t'], max(q['t'], st[i - 1]['t'] if abs(c['z0'] - q['z0']) < .5 else q['t']), Dm, c['z0']) > T['weld_life_max']: q['t'] += STEP; why[i] = 'weld life'
        for _ in range(60):  # ring welds in the sea: first grind them flush, then thicken the thinner wall beside them
            L, Dm = build(st); bad = [w for w in FT.ring_welds(L) if FT.with_factors(w, Dm) > T['weld_life_max']]
            if not bad: break
            todo = {}
            for w in bad: i = min((group(L, w['z'] + e) for e in (-.05, .05)), key=lambda i: st[i]['t']); todo[i] = todo.get(i) or w['ground'] or not T['grind_ring_welds']
            for i, ground in todo.items():
                if not ground: st[i]['ground'] = True
                else: st[i]['t'] += STEP
                why[i] = 'weld life'
        for pairs in (zip(range(len(st) - 1), range(1, len(st))), zip(range(len(st) - 1, 0, -1), range(len(st) - 2, -1, -1))):  # neighbours no more than a quarter apart in thickness: a bigger step bends the ring weld between them
            for a, b in pairs:
                if st[b]['t'] < st[a]['t'] / 1.25 - 1e-6: st[b]['t'] = up(st[a]['t'] / 1.25); why[b] = 'step of a quarter to the next can'
    for q in st: q['t'] = round(q['t'], 4); q['t_ref'] = q['t']
    return st, why
def beat(L, scour=0.0, extra=None): FQ.L = L; return float(FQ.model('pisa', scour=scour, extra=extra)[0][0])
BUFFER, LADDER = .25, .50  # m: cellular polyurethane stop 250 x 250 (rules.json 15.1), and the strip along the wall that belongs to ladder and cables
def room(L, m, f):  # free swing before the weight meets its stops: a round steel block half as tall again as it is wide, hung in the middle of the tower
    r = (m / RHO / (3 * math.pi)) ** (1 / 3); z = L['platforms'][-1]['z'] - .25 - G9 / (2 * math.pi * f) ** 2; return L['od'](z) / 2 - L['wall'](z) - LADDER - BUFFER - r, r
def damper_for(L):
    """Lightest weight, and least friction, that stays off its stops in the roughest sea the turbine still runs in (1 swing in 1000)."""
    P = WV.Pile(L); z = L['platforms'][-1]['z'] - .25; best = None
    for mu in (T['damper_mass_fraction'] * x for x in (1, 1.5, 2)):
        m = mu * P.modal_mass; f = beat(L, extra=[(z, m)]) * math.sqrt(1 + mu) / (1 + mu); s_, r = room(L, m, f)
        for ze in (.12, .15, .18, .22, .27, .33):
            dp = dict(mass_kg=float(round(m, -2)), z_m=round(z, 2), f_Hz=round(f, 4), length_m=round(G9 / (2 * math.pi * f) ** 2, 2), damping_ratio=ze, free_swing_m=round(s_, 2), block_radius_m=round(r, 2)); S = WV.jonswap(P.w / 2 / math.pi, *WV.SEA[-1][1:]); R = P.response(WV.ZS, dp)[2]; swing = 3.7 * math.sqrt(np.trapezoid(S * R * R, P.w / 2 / math.pi)); dp['swing_running_m'] = round(swing, 2)
            if swing <= s_: return dp, P
            if best is None or swing - s_ < best[0]: best = (swing - s_, dp)
    say(f"the damper meets its stops {best[0]:.2f} m early in the roughest sea the turbine runs in"); return best[1], P
def steel(L): return sum(c['mass'] for k in ('pile_cans', 'tp_cans') for c in L[k]) + sum(q['shell'] for q in L['sections']), sum(q['shell'] for q in L['sections'])
def foot(k, straight):
    st, why = walls(widened(k, straight)); L, Dm = build(st); De = L['od'](L['ztoe']); f0, fs = beat(L), beat(L, 1.3 * De); return st, why, L, Dm, f0, fs, steel(L)[0]
def stand():
    """Cheapest of: published bend or straight cone, foot as narrow as the rotor's beat allows."""
    best = None
    for straight in (False, True):
        k = 1.0
        while True:
            r = foot(k, straight); De = r[2]['od'](r[2]['ztoe']); say(f"foot {De:.2f} m, {'straight cone' if straight else 'published bend'}: {r[6] / 1e3:.0f} t of plate, {r[4]:.4f} Hz, {r[5]:.4f} with a scour hole, wanted over {lowest_ok:.4f}")
            if r[5] >= lowest_ok: break
            k += T['widest_step'] * max(1, round((lowest_ok / r[5] - 1) / T['widest_step'] / 1.6))
            if De * (k / (De / base[0]['od0'])) > max(T['widest_pile_m'], base[0]['od0']): r = None; break
        if r and r[4] <= highest_ok and (best is None or r[6] < best[0][6]): best = (r, straight, k)
        if r and r[4] > highest_ok: say(f'too stiff: {r[4]:.3f} Hz, three times a turn at the slowest speed starts at {f3P:.3f}')
    if best: return best
    r = foot(1.0, False); need = (lowest_ok / r[5]) ** (1 / 1.6); H0 = g['hub_height_m']; stop(f"The tower would swing at {r[5]:.3f} Hz with a scour hole and the rotor turns {f1P:.3f} times a second. Even a pile {T['widest_pile_m']:.0f} m across does not lift it to {lowest_ok:.3f} Hz.", f"hub_height_m of about {max(H0 / need, D['geometry']['rotor_diameter_m'] / 2 + 10):.0f}, a tip_speed_m_s of about {D['dial']['tip_speed_m_s'] * r[5] / lowest_ok:.0f}, or shallower water")
def joints(L, Dm):
    """For each ring joint the lightest bolt size and ring that passes strength, and 25 years with the gaps that the flatness on the drawing lets through (30, 60, 90 and 120 degrees)."""
    out = []; u1 = G['flange_flatness_mm_per_m']; tops = agreed()
    for i, f in enumerate(L['flanges']):
        best = None; near = None
        for d in sorted(Y.BOLTS):
            if d < .55 * 48 * s: continue
            for tff, edge in ((2.0, 1.25), (2.25, 1.25), (2.5, 1.25), (2.0, 1.6), (2.25, 1.6)):  # thicker rings, or a wider inner edge to pry on
                js = [dict(q) for q in JT]; js[i] = dict(d=d, edge=edge, tf_factor=tff)
                try: Lt = Y.layout(design='reference', st=L['st_in'], joints=js)
                except (ValueError, ZeroDivisionError): continue
                fl = Lt['flanges'][i]
                if fl['n'] < 40: continue
                try: j = FL.Joint(Lt, fl, Dm)
                except AssertionError: continue
                if near is None or j.util < near[0]: near = (j.util, d)
                if j.util > T['bolt_use_max']: continue
                w, arc = j.worst(u1)
                if w > T['joint_life_max']: continue
                b = fl['lo']['bolt']; kg = fl['lo']['mass'] + (fl['hi'] or dict(mass=0))['mass'] + fl['n'] * (math.pi / 4 * (d / 1e3) ** 2 * stud_len(fl)['total'] / 1e3 * RHO * 1.35)
                cost = kg * T['no_catalogue_tool_costs'] ** sum(d > x for x in (72, 80))
                if best is None or cost < best[0]: best = (cost, js[i], dict(id=fl['id'], n=fl['n'], use=round(j.util, 3), life_flat=round(j.now(), 4), life_at_flatness=round(w, 3), worst_arc=arc, pair_t=round(kg / 1e3, 1)))
        if best is None: stop(f"Ring joint {f['id']} cannot be bolted: the strongest try, M{near[1]}, still reaches {100 * near[0]:.0f}% of strength or fails in fatigue.", 'a smaller rotor or a lower hub')
        say(best[2], best[1]); out.append(dict(best[1], result=best[2]))
    own = dict(out[5]); 
    if tops:  # what the nacelle's side has on file is built if it carries the load; if not, ours, and cad/assemble.py stops until the two sides agree
        js = [dict(q) for q in JT]; js[5] = dict(d=tops['d'], edge=None, tf_factor=2.0, fixed=tops); fl = Y.layout(design='reference', st=L['st_in'], joints=js)['flanges'][5]; j = FL.Joint(L, fl, Dm); w = j.worst(u1)[0]; b = fl['lo']['bolt']; tool = fl['lo']['a'] * 1e3 - b['tool_od'] / 2; ok = j.util <= 1 and w <= 1 and tool >= 0
        say(f"tower top joint on the nacelle's file, {tops['n']} M{tops['d']} on {1e3 * tops['bolt_circle']:.0f} mm: {100 * j.util:.0f}% of strength, {w:.2f} lives, tensioner {'has ' + format(tool, '.0f') + ' mm to spare' if tool >= 0 else 'does not fit by ' + format(-tool, '.0f') + ' mm'}: {'built as agreed' if ok else 'not built, ours is'}")
        if ok: out[5] = dict(js[5], result=dict(id=fl['id'], n=fl['n'], use=round(j.util, 3), life_flat=round(j.now(), 4), life_at_flatness=round(w, 3)))
    return out, own
def agreed():  # the tower top joint belongs to two people: what the nacelle's side has on file is what gets built, passed or not
    p = ROOT / 'cad/nacelle/interface.json'
    if not p.exists(): return None
    q = json.loads(p.read_text())['tower_top_joint']; k = s if s != 1 else 1; d0 = int(q['thread'][1:]); return dict(d=Y.pick_bolt(d0, s) if s != 1 else d0, bolt_circle=q['bolt_circle'] / 1e3 * k, n=q['bolts'], inside_diameter=q.get('flange_inside_diameter_max', 6080) / 1e3 * k, thickness=round(max(q.get('flange_thickness', 140), 1e3 * G['top_ring']['thickness']) / 1e3 * k, 3))
def size(stamp):
    (st, why, L, Dm, f0, fs, kg), straight, k = stand(); say(f"chosen: {'straight cone' if straight else 'published bend'}, foot {L['od'](L['ztoe']):.2f} m, {kg / 1e3:.0f} t of plate")
    for _ in range(12):  # side waves: every ring weld in the pile, damper up to 10% out of tune, life factor 3
        dp, P = damper_for(L); dam = [WV.side(P, damper=dp, soft=x)[0] for x in (1.0, .9, 1.1)]; w = {q['id']: q['driven'] + FT.FACTOR * max(d[q['id']] for d in dam) for q in P.W}; bad = [q for q in P.W if w[q['id']] > 1]
        if not bad: break
        for q in bad:
            i = min((group(L, q['z'] + e) for e in (-.05, .05)), key=lambda i: st[i]['t'])
            if q['ground'] or not T['grind_ring_welds']: st[i]['t'] = st[i]['t_ref'] = round(st[i]['t'] + 2 * STEP, 4)
            st[i]['ground'] = T['grind_ring_welds']; why[i] = 'side waves'
        L, Dm = build(st)
    else: stop('Side waves use up the pile welds whatever the wall.', 'a stiffer foot, a heavier damper or shallower water')
    say(f"damper {dp}; worst pile weld with driving, factor 3 and the damper 10% out of tune: {max(w.values()):.2f}"); L['st_in'] = st; js, own = joints(L, Dm); L, Dm = build(st, js, dp); dp, P = damper_for(L); f0 = beat(L, extra=[(dp['z_m'], dp['mass_kg'])]); De = L['od'](L['ztoe'])
    for i, q in enumerate(st): q['why'] = why.get(i, 'pile driving' if q['t'] > base[i]['t'] and q['z0'] < -g['water_depth_m'] + .5 * De else 'as published' if abs(q['t'] - base[i]['t']) < 1e-6 else 'width')
    tab = lambda S: [dict(z_m=z, od_m=round(o, 4), wall_mm=round(q['t'] * 1e3, 2)) for q in S for z, o in ((q['z0'], q['od0']), (q['z1'], q['od1']))]; L0 = Y.layout(design='reference')
    out = dict(note='Both support structures at the scale of the build, station list as tower.sections in build/derived.json (metres above still water, outside diameter, wall). Written by cad/support/size.py. A stored corrected design is used only while its stamp fits the dials, the tower top mass, the loads and the rules.', scale=s,
        reference=dict(sections=tab(L0['stations']), damper=None, plate_t=round(steel(L0)[0] / 1e3, 1)),
        corrected=dict(stamp=stamp, sections=tab(st), stations=st, joints=js, damper=dp, plate_t=round(steel(L)[0] / 1e3, 1), tower_top_t=round(W['mass_kg'] / 1e3, 1), first_mode_Hz=dict(damper_locked=round(f0, 4), with_scour_hole=round(beat(L, 1.3 * De, [(dp['z_m'], dp['mass_kg'])]), 4), once_a_turn=round(f1P, 4), three_times_at_slowest=round(f3P, 4)), foot_diameter_m=round(De, 3), straight_cone=straight, top_joint_we_would_choose=own))
    p = pathlib.Path(os.environ.get('STRUCTURE_OUT') or H / 'structure.json'); t = p.with_suffix(f'.{os.getpid()}.tmp'); t.write_text(json.dumps(out, indent=1, default=float)); t.replace(p); say(f"structure.json: plate {out['reference']['plate_t']} t as published, {out['corrected']['plate_t']} t corrected; first mode {out['corrected']['first_mode_Hz']}")
if __name__ == '__main__':
    k = sys.argv[1] if len(sys.argv) > 1 else Y.stamp(D, G, W); size(k)
