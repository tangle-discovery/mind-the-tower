#!/usr/bin/env python
"""The ways the push, the current, the heat, the water and the oil take, laid through the real solids.
    python page/teach/paths.py        reads build/machine/*.npz and machine/layout.py, writes page/teach/paths.json
Every point: p (metres, world, machine at rest), part, sub, frame (what it moves with: WORLD, NAC, HUB, PITCH0..2). A point with more.stop is a place where the light waits and the page says one number (words: journeys.json).
Pipes and cables are followed along their own vertices, so a line that is moved by its builder moves here too. The push is led through the middle of the walls that layout.py gives. Which wall carries most is a choice: the side that is pressed when the wind pushes."""
import sys, json, math, pathlib
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent.parent; sys.path.insert(0, str(ROOT / 'machine'))
import layout as L
Z = {}
def sub(s):
    if s not in Z: Z[s] = np.load(ROOT / 'build/machine' / f'{s}.npz')
    return {k: Z[s][k] for k in ()} or Z[s]
_c = {}
def data(s):
    if s not in _c: z = sub(s); _c[s] = {k: z[k] for k in ('names', 'V', 'AT', 'voff', 'aoff')}
    return _c[s]
def solids(s, name):
    """world vertices (m) of every piece of that name"""
    d = data(s); o = []
    for i in np.where(d['names'] == name)[0]:
        v = d['V'][d['voff'][i]:d['voff'][i + 1]]
        for a in d['AT'][d['aoff'][i]:d['aoff'][i + 1]].reshape(-1, 4, 4): o.append((v @ a[:3, :3].T + a[:3, 3]) / 1000)
    if not o: raise SystemExit(f'{s}: no part {name}')
    return o
def mid(v): return (v.min(0) + v.max(0)) / 2
def near(s, name, p): """middle of the piece of that name nearest to p"""; return min((mid(v) for v in solids(s, name)), key=lambda c: np.linalg.norm(c - np.array(p)))
def trace(v, start, r, step=None):
    """walk along a pipe or cable: from the end near start, always to the middle of the next vertices not seen yet"""
    v = v.copy(); p = np.array(start, float); out = []; seen = np.zeros(len(v), bool); i = np.argmin(np.linalg.norm(v - p, axis=1)); p = v[np.linalg.norm(v - v[i], axis=1) < r * 1.3].mean(0)
    while True:
        k = np.linalg.norm(v - p, axis=1) < r * 1.3; q = v[k & ~seen]; seen |= k; out.append(v[k].mean(0) if k.any() else p); rest = np.where(~seen)[0]
        if not len(rest): break
        dist = np.linalg.norm(v[rest] - out[-1], axis=1); j = rest[np.argmin(dist)]
        if dist.min() > (step or 1e9): break
        p = v[np.linalg.norm(v - v[j], axis=1) < r * 1.1].mean(0)
    return np.array(out)
def thin(P, tol):
    """leave out points that lie on the line anyway"""
    P = np.asarray(P, float)
    if len(P) < 3: return P
    d = P[-1] - P[0]; n = np.linalg.norm(d); t = np.clip((P - P[0]) @ d / max(n * n, 1e-9), 0, 1); e = np.linalg.norm(P - P[0] - t[:, None] * d, axis=1); i = int(e.argmax())
    return np.array([P[0], P[-1]]) if e[i] < tol else np.r_[thin(P[:i + 1], tol)[:-1], thin(P[i:], tol)]
def W(frame, p): q = np.asarray(frame) @ np.r_[np.array(p, float), 1]; return q[:3] / 1000
class Way(list):
    def to(s, pts, part, sub_, frame, stop=None, at=-1):
        """add points; stop goes on the point number at"""
        pts = np.atleast_2d(pts); i0 = len(s)
        for p in pts: s.append(dict(p=[round(float(x), 3) for x in p], part=part, sub=sub_, frame=frame))
        if stop: s[(i0 + at) if at >= 0 else at]['more'] = dict(stop=stop)
        return s

def force():
    H, PB, BR, MB, B, Y = L.H, L.PB, L.BR, L.MB, L.B, L.Y; strands = []
    for b in range(3):
        w = Way(); M = np.linalg.inv(L.F.HUB @ L.BLADE(b)); cap = [v for v in solids('blade', 'spar_cap_plank_suction')]; cap = [v for v in cap if True]
        P = np.concatenate([(np.c_[v * 1000, np.ones(len(v))] @ M.T)[:, :3] for v in cap]); lim = BR.blade_len; own = (P[:, 2] > 0) & (P[:, 2] < lim * 1.01) & (np.hypot(P[:, 0], P[:, 1]) < .12 * lim); P = P[own]
        zs = np.linspace(P[:, 2].max() * .97, P[:, 2].min() * 1.02 + .002 * lim, 34); cl = np.array([P[np.abs(P[:, 2] - z) < .02 * lim].mean(0) * [1, 1, 0] + [0, 0, z] for z in zs]); F = L.F.HUB @ L.BLADE(b)
        k = int(np.argmin(np.abs(zs / lim - .70))); k2 = int(np.argmin(np.abs(zs / lim - .22)))
        w.to([W(F, c) for c in cl], 'spar_cap_plank_suction', 'blade', f'PITCH{b}', 'skin', k); w[k2]['more'] = dict(stop='cap')
        r = BR.stud_bcd / 2; w.to(W(F, (r, 0, BR.insert_len * .6)), 'root_insert', 'blade', f'PITCH{b}'); w.to(W(F, (r, 0, 0)), 'blade_stud_m48', 'blade', f'PITCH{b}', 'root')
        FH = L.F.HUB @ L.PITCH(b); w.to(W(FH, (PB.race_d / 2, 0, sum(PB.outer_z) / 2)), 'pitch_roller_axial', 'hub', 'HUB', 'pitch'); w.to(W(FH, (PB.outer_bcd / 2, 0, H.bearing_face_z)), 'pitch_bearing_stud', 'hub', 'HUB')
        # round the ball of the casting from the rim of the opening to the shaft flange
        a = np.array([H.opening_r + L.q(120), 0, H.bearing_face_z - L.q(150)]); a = (L.PITCH(b)[:3, :3] @ a); c = L.RX(120 * b)[:3, :3] @ np.array([H.shaft_face_x - L.q(120), 0, H.shaft_bcd / 2]); R = H.centre_ball_r - H.wall / 2
        for t in np.linspace(.12, .88, 7): q = a * (1 - t) + c * t; q = q / np.linalg.norm(q) * R; w.to(W(L.F.HUB, q), 'hub_casting', 'hub', 'HUB', 'hub' if abs(t - .5) < .07 else None)
        w.to(W(L.F.HUB, c), 'hub_shaft_stud', 'hub', 'HUB'); strands.append(w)
    # from here one way for all three blades: along the top of shaft and nose, round the bend, down the lee side of the tower
    t = Way(); S = L.F.SHAFTZ; pt = lambda r, x: W(S, (r, 0, x)); rs = (MB.shaft_od + MB.shaft_id) / 4; rm = MB.pitch_d / 2; rn = (MB.nose_od + MB.nose_id) / 4
    t.to([pt(H.shaft_bcd / 2, MB.shaft_flange_x[0]), pt(rs, MB.shaft_flange_x[1])], 'main_shaft', 'main_bearing', 'HUB'); t.to(pt(rs, sum(MB.cup1_x) / 2), 'outer_ring_row1', 'main_bearing', 'HUB')
    t.to(pt(rm, MB.x1), 'tapered_roller_row1', 'main_bearing', 'HUB', 'bearing'); t.to(pt((MB.bore + MB.pitch_d) / 4, MB.x1 + L.q(60)), 'inner_ring_row1', 'main_bearing', 'NAC'); t.to([pt(rn, x) for x in (MB.x1 + L.q(300), MB.x2, MB.nose_face_x - L.q(120))], 'nose', 'main_bearing', 'NAC', 'nose', 1)
    t.to(pt(MB.nose_pcd_in / 2 + L.q(150), MB.nose_face_x), 'nose_stud_outer', 'main_bearing', 'NAC')
    for i, u in enumerate(np.linspace(.96, .04, 15)):
        p, g = L.elbow(u); n = np.array([g[2], 0, -g[0]]); r = L.elbow_r(u) - L.B.wall[1] / 2; t.to(W(L.F.NAC, p + n * r), 'bedplate_casting', 'bedplate', 'NAC', 'bedplate' if i == 7 else None)
    t.to(W(L.F.NAC, (Y.up_bcd / 2, 0, B.p0[2])), 'yaw_ring_stud', 'bedplate', 'NAC'); t.to(W(L.F.NAC, (Y.ball_circle / 2, 0, sum(Y.ball_rows_z) / 2)), 'yaw_ball', 'bedplate', 'NAC', 'yaw'); t.to(W(L.F.WORLD, (Y.low_bcd / 2, 0, L.TOWER_TOP)), 'tower_stud', 'bedplate', 'WORLD')
    sec = sorted([(z / 1000, od / 2000 - w / 2000) for z, od, w in L.W.sections]); rad = lambda z: float(np.interp(z, [a for a, _ in sec], [b for _, b in sec])); top = L.TOWER_TOP / 1000; fl = sorted((f['z'] / 1000, k) for k, f in L.W.flanges.items()); base = L.W.tp_top / 1000
    zs = sorted({round(z, 3) for z in np.arange(base + 4, top - 1, 5)} | {z for z, k in fl if base - .1 < z < top - .1}, reverse=True); middle = min(zs, key=lambda z: abs(z - (base + top) * .52))
    for z in zs: f = next((k for a, k in fl if abs(a - z) < .01), None); t.to((rad(z), 0, z), 'joint_stud' if f else 'tower_can', 'tower', 'WORLD', 'flange' if f and abs(z - base) < .1 else 'tower' if z == middle else None)
    f0 = L.W.flanges['F0_pile_tp']; z0 = f0['z'] / 1000; bed, toe = L.W.seabed / 1000, L.W.pile_toe / 1000; r = L.W.pile_od / 2000 - .035
    t.to([(r, 0, z) for z in (base - 3, z0 + 2)], 'tp_can', 'foundation', 'WORLD'); t.to((f0['bcd'] / 2000, 0, z0), 'f0_stud_m80', 'foundation', 'WORLD', 'joint'); t.to([(r, 0, z) for z in np.linspace(z0 - 2, bed, 9)], 'pile_can', 'foundation', 'WORLD', 'pile', -1)
    t.to([(r, 0, z) for z in (bed - 5, bed - 10)], 'pile_can', 'foundation', 'WORLD'); t.to([(r + 3, 0, bed - 12), (r + 8, 0, bed - 13)], 'sea_bed', 'foundation', 'WORLD', 'sand', -1); return strands + [t]

def tube(s, name, a, r, tol=.03, pick=None, b=None):
    """one pipe or cable of that name: the piece nearest to a (or number pick), walked from a, ending near b"""
    v = solids(s, name); v = v[pick] if pick is not None else min(v, key=lambda q: np.linalg.norm(q - np.array(a), axis=1).min()); P = trace(v, a, r)
    if b is not None: P = P[:int(np.argmin(np.linalg.norm(P - np.array(b), axis=1))) + 1]
    return thin(P, tol)
def current():
    G = L.G; S = L.F.SHAFTZ; ang = math.radians(-60); at = lambda r, x: W(S, (r * math.cos(ang), r * math.sin(ang), x)); n = Way(); top = L.F.NAC
    m = near('gen_rotor', 'magnet_block', at((G.magnet_ri + G.magnet_ro) / 2, G.centre_x)); n.to(m, 'magnet_block', 'gen_rotor', 'HUB', 'magnet')
    c = near('stator', 'tooth_coil_copper', m); d = (c - W(S, (0, 0, G.centre_x))); n.to(m - d / np.linalg.norm(d) * .045, 'air gap', 'stator', 'NAC'); n.to(c, 'tooth_coil_copper', 'stator', 'NAC', 'coil'); ax = L.F.SHAFT[:3, 0]; n.to(c + ax * 1.1 * L.S, 'tooth_coil_copper', 'stator', 'NAC')
    ri = near('stator', 'phase_riser', c + ax * 1.2); n.to(near('stator', 'connection_ring_phase_1', (c + ri) / 2) * 0 + (c + ax * 1.2 * L.S) * .5 + ri * .5, 'connection_ring_phase_1', 'stator', 'NAC'); n.to(ri, 'phase_riser', 'stator', 'NAC')
    term = near('stator', 'terminal_bar', W(top, (-4650, -2500, 6700))); pc = tube('stator', 'phase_cable', term, .035, .04)[::-1]; n.to(pc[1:], 'phase_cable', 'stator', 'NAC'); n.to(term, 'terminal_bar', 'stator', 'NAC', 'cable')
    g = tube('electrical', 'generator_power_cable', term, .036, .03); n.to(g, 'generator_power_cable', 'electrical', 'NAC')
    ig = near('electrical', 'igbt_module', g[-1] + [.9, 0, 0]); n.to([g[-1] + [0, 0, -.4], ig], 'igbt_module', 'electrical', 'NAC', 'converter'); duct = W(top, (7700, -3810, 3000)); n.to(near('electrical', 'filter_choke_core', duct), 'filter_choke_core', 'electrical', 'NAC')
    b = tube('electrical', 'bus_duct_bar', duct, .06, .04); n.to(b, 'bus_duct_bar', 'electrical', 'NAC'); n.to(near('electrical', 'lv_bushing', b[-1]), 'lv_bushing', 'electrical', 'NAC'); lv = near('electrical', 'low_voltage_winding_turn', b[-1] + [0, .5, 0]); n.to(near('electrical', 'core_middle_limb_packet', lv), 'high_voltage_winding_disc', 'electrical', 'NAC', 'transformer')
    pl = near('electrical', 'hv_plug_connector', lv); n.to(near('electrical', 'hv_bushing_cone', pl), 'hv_bushing_cone', 'electrical', 'NAC'); n.to(pl, 'hv_plug_connector', 'electrical', 'NAC')
    h = tube('electrical', 'hv_cable_66kv', pl, .05, .04); n.to(h[1:], 'hv_cable_66kv', 'electrical', 'NAC'); br = near('electrical', 'circuit_breaker_vessel', h[-1]); n.to(br, 'circuit_breaker_vessel', 'electrical', 'NAC', 'switch'); bus = near('electrical', 'busbar_vessel', br); n.to(bus, 'busbar_vessel', 'electrical', 'NAC')
    c2 = [v for v in solids('electrical', 'hv_cable_66kv') if v[:, 2].min() < L.TOWER_TOP / 1000 + 1.5]; e = min(c2, key=lambda v: np.linalg.norm(v - bus, axis=1).min()); k = trace(e, bus, .05); n.to(thin(k, .04), 'hv_cable_66kv', 'electrical', 'NAC')
    tw = min(solids('tower', 'hv_cable'), key=lambda v: np.linalg.norm(v - k[-1], axis=1).min()); o = trace(tw, k[-1], .05); o = thin(o, .05); i = int(np.argmin(np.abs(o[:, 2] - 82))); n.to(o, 'hv_cable', 'tower', 'WORLD', 'tower_cable', i)
    bay = near('tower', 'hv_switchgear_bay', o[-1]); n.to(bay, 'hv_switchgear_bay', 'tower', 'WORLD', 'bay'); hh = min((mid(v) for v in solids('foundation', 'hang_off_housing')), key=lambda q: np.linalg.norm(q - bay)); n.to([bay * [1, 1, 0] + [0, 0, 15.6], hh], 'hang_off_housing', 'foundation', 'WORLD')
    s = tube('foundation', 'array_cable_66kv', hh, .09, .12); n.to(s[1:], 'array_cable_66kv', 'foundation', 'WORLD', 'sea'); return [n]
def water():
    top = L.F.NAC; w = Way(); f = 'NAC'; C = 'cooling'; pv = W(top, (7360, 3430, 1180)); w.to(tube(C, 'suction_header', W(top, (8900, 4280, 1300)), .09), 'suction_header', C, f); w.to(near(C, 'pump_volute', pv), 'pump_volute', C, f, 'pump')
    w.to(near(C, 'check_valve_body', w[-1]['p']), 'check_valve_body', C, f); dh = np.concatenate(solids(C, 'discharge_header')); dh = dh[np.argsort(dh[:, 2])]; w.to(thin(trace(dh, w[-1]['p'], .10, 1.2), .05), 'discharge_header', C, f)
    mc = solids(C, 'main_cold'); low = [v for v in mc if v[:, 2].max() < L.HUB_HEIGHT / 1000 + 2.2]; allc = np.concatenate(low); a = W(top, (5900, 3080, 7400)); b = W(top, PORT_ST(1)); w.to([a, (a + b) / 2, b], 'main_cold', C, f, 'main', 1)
    S = 'stator'; mp = tube(S, 'main_pipe_cold', b, .09); w.to(mp, 'main_pipe_cold', S, f); hub = L.F.SHAFT[:3, 3] / 1000; ring_ = np.concatenate(solids(S, 'ring_main_cold')); R = arc(ring_, mp[-1], near(S, 'cooler_hose_cold', mp[-1] + [0, 3.0, -4.0]), .085); w.to(R, 'ring_main_cold', S, f)
    fc = near(S, 'cooler_fin_pack', R[-1]); w.to(near(S, 'cooler_hose_cold', fc), 'cooler_hose_cold', S, f); w.to(fc, 'cooler_fin_pack', S, f, 'cooler'); hw = near(S, 'cooler_hose_warm', fc); w.to(hw, 'cooler_hose_warm', S, f); warm(w, hw); back(w); return [w]
def PORT_ST(k): return L.PORT.coolant_stator[k][0]
def arc(v, a, b, r):
    """the shorter way round a ring main from near a to near b"""
    c = W(L.F.SHAFT, (np.mean([(np.linalg.inv(L.F.SHAFT) @ np.r_[v.mean(0) * 1000, 1])[0]]), 0, 0)); ax = L.F.SHAFT[:3, 0]; u = np.array([0, 1., 0]); w = np.cross(ax, u); M = np.array([u, w]).T; ang = lambda p: math.atan2(*((np.array(p) - c) @ M)[::-1]); q = (v - c) @ M; th = np.arctan2(q[:, 1], q[:, 0]); a0, a1 = ang(a), ang(b); d = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
    return np.array([v[np.abs((th - (a0 + d * t) + math.pi) % (2 * math.pi) - math.pi) < .06].mean(0) for t in np.linspace(.04, 1, 9)])
def warm(w, hw):
    S, C, f, top = 'stator', 'cooling', 'NAC', L.F.NAC; b = W(top, PORT_ST(0)); mp = tube(S, 'main_pipe_warm', b, .09)[::-1]; w.to(arc(np.concatenate(solids(S, 'ring_main_warm')), hw, mp[0], .085), 'ring_main_warm', S, f); w.to(mp, 'main_pipe_warm', S, f)
    e = W(top, (9150, 2700, 7400)); w.to([b, (b + e) / 2, e], 'main_warm', C, f, 'warm_main', 1); mf = near(C, 'cooler_manifold_warm', e + [0, 0, 3]); w.to([(e[0], e[1], mf[2] - .15), mf], 'main_warm', C, f); fin = near(C, 'cooler_fin_pack', mf + [0, 0, 1.6]); w.to(near(C, 'cooler_tank', fin), 'cooler_tank', C, f); w.to(fin, 'cooler_fin_pack', C, f, 'roof')
def back(w):
    C, f, top = 'cooling', 'NAC', L.F.NAC; m = near(C, 'cooler_manifold_cold', w[-1]['p'] + np.array([0, 0, -1.6])); g = W(top, (9150, 3080, 7400)); w.to([m, (g[0], g[1], m[2] - .3), (g[0], g[1], g[2] + .4)], 'main_cold', C, f); w.to([mid(v) for v in sorted(solids(C, 'cold_drop'), key=lambda v: -mid(v)[2])], 'cold_drop', C, f); w.to(near(C, 'three_way_valve_body', w[-1]['p']), 'three_way_valve_body', C, f, 'valve')
def heat():
    G = L.G; w = Way(); f = 'NAC'; S = L.F.SHAFTZ; ang = math.radians(50); at = lambda r, x: W(S, (r * math.cos(ang), r * math.sin(ang), x)); n = 'stator'; c = near(n, 'tooth_coil_copper', at((G.stator_r + G.slot_bottom_r) / 2, G.centre_x)); w.to(c, 'tooth_coil_copper', n, f, 'copper'); o = W(S, (0, 0, G.centre_x)); d = (c - o) / np.linalg.norm(c - o); ax = L.F.SHAFT[:3, 0]
    gap = c + d * (G.stator_r - G.slot_bottom_r) / 2000 * 1.05; w.to(gap, 'lamination_packet', n, f, 'gap'); w.to(gap + ax * G.stack / 2000 * .98, 'air gap', n, f); fc = near(n, 'cooler_fin_pack', c); w.to([c + ax * 1.25 * L.S, c + ax * 1.25 * L.S - d * .35], 'air baffle', n, f); w.to(fc, 'cooler_fin_pack', n, f, 'cooler'); hw = near(n, 'cooler_hose_warm', fc); w.to(hw, 'cooler_hose_warm', n, f)
    warm(w, hw); e = np.array(w[-1]['p']); w.to([e + [x, 0, z] for x, z in ((1.5, .1), (4, .5), (9, 1.6), (16, 3.5))], 'wind', 'cooling', f, 'wind', -2); return [w]
def oil():
    s, f, b = 'services', 'NAC', 'bedplate'; w = Way(); w.to(mid(solids(s, 'hydraulic_oil')[0]), 'hydraulic_tank', s, f, 'tank'); p = near(s, 'gear_pump_in_tank', w[-1]['p']); w.to(p, 'gear_pump_in_tank', s, f); w.to(near(s, 'pump_motor_housing', p), 'pump_motor_housing', s, f, 'oil_pump'); fl = near(s, 'pressure_filter_head', w[-1]['p']); w.to(fl, 'pressure_filter_head', s, f)
    ac = near(s, 'accumulator_shell', fl); w.to([near(s, 'accumulator_riser', ac), ac], 'accumulator_shell', s, f, 'accumulator'); y = tube(s, 'hydraulic_yaw_pressure', ac, .02, .03); w.to(y, 'hydraulic_yaw_pressure', s, f); q = min(solids(b, 'brake_supply_pipe'), key=lambda v: np.linalg.norm(v - y[-1], axis=1).min()); w.to(thin(trace(q, y[-1], .02), .03), 'brake_supply_pipe', b, f)
    rm = solids(b, 'brake_ring_main_pressure')[0]; a0 = math.atan2(w[-1]['p'][1], w[-1]['p'][0]); th = np.arctan2(rm[:, 1], rm[:, 0]); w.to([rm[np.abs(np.angle(np.exp(1j * (th - a0 - t)))) < .05].mean(0) for t in np.linspace(0, -1.3, 7)], 'brake_ring_main_pressure', b, f); ho = near(b, 'brake_pressure_hose', w[-1]['p']); w.to(ho, 'brake_pressure_hose', b, f); pi_ = near(b, 'caliper_piston', ho); w.to(pi_, 'caliper_piston', b, f); w.to(near(b, 'brake_pad', pi_), 'brake_pad', b, f, 'yaw_brake'); return [w]
def bearing():
    """main bearing on file: friction torque and mean load of each row at rated speed, how hard a leaning row pushes along the shaft for every newton across it, heat and oil. analysis/nacelle/bearings"""
    d = ROOT / 'analysis/nacelle/bearings'; t = json.loads((d / 'tables.json').read_text())['check_hand_against_code']; r = json.loads((d / 'results.json').read_text()); g = lambda k: r[k]['value']; R, A = t['mean_radial_hand_MN'], t['axial_mean_MN']
    return dict(rollers=L.MB.rollers, torque_Nm=[g('mb1_friction_torque_Nm'), g('mb2_friction_torque_Nm')], load_N=[round(math.hypot(x, y) * 1e6) for x, y in zip(R, A)], lean=round(A[0] / R[0], 4), heat_W=round(g('friction_heat_W')), oil_l_min=round(g('oil_flow_l_min')))
def values():
    """the few sizes that numbers.mjs needs, straight from layout.py"""
    m = lambda x: round(x / 1000, 4); return dict(about='written by paths.py from machine/layout.py, metres; do not edit', scale=L.S, root=dict(n=L.BR.stud_n, bcd=m(L.BR.stud_bcd)), yaw=dict(balls=276, circle=m(L.Y.ball_circle), drives=L.Y.drives, calipers=L.Y.calipers), gen=dict(poles=L.G.poles, slots=L.G.slots, gap_mm=round(L.G.air_gap, 2)),
        flange={k: dict(z=m(f['z']), n=f['n'], d=f['d'], bcd=m(f['bcd'])) for k, f in L.W.flanges.items()}, tower_cable_m=round((L.TOWER_TOP - L.W.tp_top) / 1000 + 6), hub=dict(shaft_n=L.H.shaft_n), bearing=bearing(), blade_t=round(json.loads((ROOT / 'build/masses.json').read_text())['blade']['mass_kg'] / 1000), embed_m=m(-L.W.pile_toe + L.W.seabed), water_m=m(-L.W.seabed))
if __name__ == '__main__':
    (HERE / 'values.json').write_text(json.dumps(values(), indent=1) + '\n')
    out = {}
    for n in (sys.argv[1:] or ('force', 'current', 'heat', 'water', 'oil')): out[n] = globals()[n](); print(n, [(len(s), round(sum(math.dist(a['p'], b['p']) for a, b in zip(s, s[1:])), 1), [q['more']['stop'] for q in s if 'more' in q]) for s in out[n]])
    f = HERE / 'paths.json'; old = json.loads(f.read_text()) if f.exists() and sys.argv[1:] else {}; old.update(out); f.write_text('{\n' + ',\n'.join(f'"{k}": [\n' + ',\n'.join(' [' + ',\n  '.join(json.dumps(p) for p in s) + ']' for s in v) + ']' for k, v in old.items()) + '\n}\n'); print(f.stat().st_size // 1024, 'KB')
