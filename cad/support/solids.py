#!/usr/bin/env python
"""Solid parts in millimetres from the same layout: STEP for each part, one assembly STEP, STL for things worth printing.
python solids.py [part ...]   parts run in three processes."""
import copy, math, sys, pathlib, time, json
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build123d as bd
from layout import damper_shape, layout, stud_len, HERE
L = layout(); K = 1000.0; F = L['flanges']; s = L['s']; od, wall = L['od'], L['wall']; d = L['door']; tb, tt = L['tb'], L['tt']
OUT = HERE / 'step'; STL = HERE / 'stl'
rad = lambda e: e.radius if e.geom_type == bd.GeomType.CIRCLE else -1.0
def revolve(pts):  # (r, z) in mm
    with bd.BuildPart() as p:
        with bd.BuildSketch(bd.Plane.XZ): bd.Polygon(*pts, align=None)
        bd.revolve(axis=bd.Axis.Z)
    return p.part
def shell(cans, z0=0.0):
    ro, ri = [], []
    for c in cans:
        for r, z in ((c['od0'] / 2, c['z0']), (c['od1'] / 2, c['z1'])): ro.append((r * K, (z - z0) * K)); ri.append(((r - c['t']) * K, (z - z0) * K))
    dd = lambda q: [p for i, p in enumerate(q) if i == 0 or math.hypot(p[0] - q[i - 1][0], p[1] - q[i - 1][1]) > .02]
    return revolve(dd(ro) + dd(ri)[::-1])
def pile():  # with the driving shoe on the inside of the foot
    b = shell(L['pile_cans']); q = L.get('shoe')
    if not q: return b
    r, t0 = od(L['ztoe']) / 2, wall(L['ztoe']); z = L['ztoe']; return b + revolve([(a * K, c * K) for a, c in ((r - t0, z), (r - t0 + .001, z), (r - t0 + .001, z + q['length'] + q['taper']), (r - t0, z + q['length'] + q['taper']), (r - q['t'], z + q['length']), (r - q['t'], z))])
def oval_prism(w, h, x0, x1): return bd.Rot(0, 0, 0) * (bd.Plane.YZ.offset(x0) * bd.extrude(bd.SlotOverall(h, w, 90), x1 - x0)) if False else bd.extrude(bd.Plane.YZ.offset(x0) * bd.SlotOverall(h, w, 90), x1 - x0)
def door_place(shape): return bd.Rot(0, 0, math.degrees(d['az'])) * (bd.Pos(0, 0, (d['z0'] + d['h'] / 2) * K) * shape)
rm_door = (od(d['z0'] + d['h'] / 2) / 2 - wall(d['z0'] + d['h'] / 2) / 2) * K
def section(i):
    q = L['sections'][i]; b = shell(q['cans'])
    if i == 0: b -= door_place(oval_prism((d['w'] + 2 * d['frame_t']) * K, (d['h'] + 2 * d['frame_t']) * K, rm_door - 800, rm_door + 800))
    return b
def ring(f, up):
    q = f['hi'] if up else f['lo']; ri, ro, rs, tf, h = [v * K for v in (q['r_in'], q['od'] / 2, q['ri_shell'], q['tf'], q['h'])]; r = min(16, .4 * (q['t'] * K)); b = revolve([(ri, 0), (ro, 0), (ro, h), (rs, h), (rs, tf), (ri, tf)])
    e = [x for x in b.edges() if abs(x.center().Z - tf) < .1 and abs(rad(x) - rs) < .5]; b = bd.fillet(e, r); e = [x for x in b.edges() if abs(rad(x) - ri) < .5]; b = bd.chamfer(e, 3); hole = bd.Cylinder(q['bolt']['dh'] / 2, tf + 20, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)); b -= [bd.Pos(q['r_bc'] * K * math.cos(a), q['r_bc'] * K * math.sin(a), -10) * hole for a in (2 * math.pi * (k + .5) / f['n'] for k in range(f['n']))]
    return b if up else bd.Rot(180, 0, 0) * b
def stud(f, thread=False):
    b = f['lo']['bolt']; q = stud_len(f); D, P, T = b['d'], b['P'], q['total']; core = D - 1.0825 * P if thread else D; c = bd.Cylinder(core / 2, T, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)); c = bd.chamfer(c.edges(), .6 * P if not thread else 1.0)
    lt = b['m'] + 2.2 * D; mid = T - 2 * lt; z = -(f['lo']['tf'] * K + b['wt'] + b['m'] + 1.5 * P)  # joint plane at zero
    if mid > 5: c += bd.Pos(0, 0, lt) * bd.Cylinder((.97 * D if not thread else .93 * D) / 2, mid, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    if thread:
        from bd_warehouse.thread import IsoThread
        for z0 in (0, T - 1.6 * D): t_ = IsoThread(major_diameter=D, pitch=P, length=1.6 * D, external=True, end_finishes=('fade', 'fade')); c = bd.Compound([c, bd.Pos(0, 0, z0) * t_]) if z0 == 0 else bd.Compound([*c.children, bd.Pos(0, 0, z0) * t_]) if c.children else bd.Compound([c, bd.Pos(0, 0, z0) * t_])
    return bd.Pos(0, 0, z) * c
def nut(b): n = bd.extrude(bd.RegularPolygon(b['af'] / 2, 6, major_radius=False), b['m']); n -= bd.Cylinder(b['d'] / 2, 3 * b['m']); return n & bd.Pos(0, 0, b['m'] / 2) * bd.chamfer(bd.Cylinder(b['af'] * .565, b['m']).edges(), 3)
def washer(b): w = bd.Cylinder(b['wod'] / 2, b['wt'], align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)) - bd.Cylinder((b['d'] + 2) / 2, 60); return bd.chamfer([e for e in w.edges() if abs(rad(e) - b['wod'] / 2) < .1 and e.center().Z > 1], 1.5)
def bolt_set(f):
    b = f['lo']['bolt']; tu, tl = (f['hi'] or f['lo'])['tf'] * K, f['lo']['tf'] * K; low = [bd.Pos(0, 0, -tl) * (bd.Rot(180, 0, 0) * washer(b)), bd.Pos(0, 0, -tl - b['wt']) * (bd.Rot(180, 0, 0) * nut(b))]
    if not f['hi']: return bd.Compound(children=[stud(f), *low])  # tower top: the upper end is screwed into the yaw ring
    return bd.Compound(children=[stud(f), bd.Pos(0, 0, tu) * washer(b), bd.Pos(0, 0, tu + b['wt']) * nut(b), *low])
def door_frame():
    w, h, t, dp = [v * K for v in (d['w'], d['h'], d['frame_t'], d['frame_d'])]; b = oval_prism(w + 2 * t, h + 2 * t, rm_door - dp / 2, rm_door + dp / 2) - oval_prism(w, h, rm_door - dp, rm_door + dp); return bd.fillet([e for e in b.edges() if e.geom_type == bd.GeomType.CIRCLE and abs(e.radius - w / 2) < 1], 8) if False else door_place(b)
def door_leaf():
    w, h = (d['w'] + .1) * K, (d['h'] + .1) * K; b = oval_prism(w, h, 0, 12) + (oval_prism(w, h, -45, 0) - oval_prism(w - 20, h - 20, -46, 1)); return b + bd.Pos(40, -.32 * K, 0) * bd.Cylinder(16, 350)
def platform(p):
    r = p['r'] * K; w, dp = min(2.7, p['r']) * K, 1450.0; b = bd.Cylinder(r, 8, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX)); c = bd.Pos(r - dp / 2 + 500, 0, 0) * bd.Box(dp + 1000, w, 1000); b -= c
    for y in (-.36 * r, 0, .36 * r): x = math.sqrt(r * r - (abs(y) + 60) ** 2) - 60; x1 = r - dp - 60 if abs(y) < w / 2 + 60 else x; b += bd.Pos((x1 - x) / 2, y, -108) * (bd.Box(x1 + x, 120, 200) - bd.Pos(0, 34, 0) * bd.Box(x1 + x + 2, 54, 176) - bd.Pos(0, -34, 0) * bd.Box(x1 + x + 2, 54, 176))
    return bd.Rot(0, 0, L['G']['ladder_azimuth_deg']) * b
def ladder():
    b = bd.Compound(children=[bd.Pos(0, y, 1400) * (bd.Box(60, 25, 2800) - bd.Box(52, 17, 2801)) for y in (-210, 210)] + [bd.Pos(0, 0, (i + .5) * 280) * (bd.Box(30, 398, 30) - bd.Box(25, 399, 25)) for i in range(10)]); return b
ro = od(tb) / 2; zk0 = -3.0 * min(1, s * 1.2); zk1 = L['zmp'] + F[0]['hi']['h'] + .45; zd = L['z_ext_deck']
def skirt(): g, t = .13, .025; a = lambda r, z: (r * K, z * K); return revolve([a(ro + g, zk0), a(ro + g + t, zk0), a(ro + g + t, zk1), a(ro, zk1 + .25), a(ro, zk1 + .25 - t), a(ro + g, zk1 - t)])
def pipe(pts, D, t):
    ln = bd.FilletPolyline(*[bd.Vector(*[v * K for v in p]) for p in pts], radius=D * K * 1.5) if len(pts) > 2 else bd.Line(*[bd.Vector(*[v * K for v in p]) for p in pts]); pl = bd.Plane(ln @ 0, z_dir=ln % 0); return bd.sweep(pl * (bd.Circle(D / 2 * K) - bd.Circle((D / 2 - t) * K)), path=ln)
def boat_landing():
    rf = ro + 1.45; z0, z1 = zk0 + 1.1, min(L['zmp'] + 3.4, zd - 2.4); c = []
    for y in (-1.0, 1.0):
        c.append(pipe([(ro + .35, y, z0 - .9), (rf, y, z0 + .2), (rf, y, z1 - .2), (ro + .2, y, z1 + .9)], .457, .020))
        for i in range(4): z = z0 + .9 + (z1 - z0 - 1.8) * i / 3; c.append(pipe([(math.sqrt((ro + .155) ** 2 - y * y), y, z), (rf - .21, y, z)], .324, .016))
    return bd.Rot(0, 0, L['G']['boat_landing_azimuth_deg']) * bd.Compound(children=c)
def anode(): return bd.Box(170, 170, 1900) + bd.Pos(0, 0, 0) * bd.Cylinder(30, 2700)
def tensioner(f, cut=False):
    """Hydraulic tensioner standing on the flange over a stud. Joint plane at zero, tool axis on the stud."""
    b = f['lo']['bolt']; tu = (f['hi'] or f['lo'])['tf'] * K; D, R = b['d'], b['tool_od'] / 2; w = .17 * D; z0 = tu + b['wt']; hb = b['m'] + .75 * D; hc = .95 * D; C = lambda r, z, h: bd.Pos(0, 0, z) * bd.Cylinder(r, h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    bridge = C(R - 2, z0, hb) - C(b['af'] * .64, z0 - 1, hb - .28 * D + 1) - C(D * .53, z0, 3 * hb); bridge -= bd.Pos(R, 0, z0 + b['m'] / 2) * bd.Box(1.3 * R, b['af'] * .9, b['m'] * 1.25)  # window to turn the nut
    cyl = C(R, z0 + hb, hc) - C(R - w, z0 + hb + .3 * D, hc) - C(.725 * D, z0 + hb - 1, 3 * hc); piston = C(R - w - .3, z0 + hb + .3 * D + 6, .4 * D) - C(.725 * D + .3, z0, 9 * D); puller = C(.72 * D, z0 + hb + 4, 1.0 * D) + C(R - w - 6, z0 + hb + .7 * D + 7, .5 * D) - C(D / 2, z0, hb + .9 * D); sock = C(b['af'] * .63, z0 + 2, b['m'] * .8) - C(D * .53, z0, 200); sock -= bd.Pos(0, 0, z0) * bd.extrude(bd.RegularPolygon(b['af'] / 2 + .4, 6, major_radius=False), 200)
    nip = bd.Pos(-R - 12, 0, z0 + hb + .2 * D) * (bd.Rot(0, 90, 0) * bd.Cylinder(16, 34)); parts = dict(bridge=bridge, cylinder=cyl + nip, piston=piston, puller=puller, socket=sock)
    return bd.Compound(children=[v for v in parts.values()])
def yoke():
    """Blade yoke: spreader beam, two cradles that carry the blade level near its centre of mass, clamps with pads. Blade axis along x, centre of mass at the origin."""
    B = L['D']['blade']; x = [v * L['D']['geometry']['blade_length_m'] for v in B['span']]; m = B['mass_kg_m']; cg = sum(a * b for a, b in zip(x, m)) / sum(m); import numpy as np
    c1, c2 = cg - 5.0 * s, cg + 5.0 * s; ch = lambda q: float(np.interp(q, x, B['chord_m'])); th = lambda q: ch(q) * float(np.interp(q, x, B['rthick'])); top = max(th(c1), th(c2)) / 2 * K + 700 * s + 900; c = []; bx = lambda dx, dy, dz, at: bd.Pos(*at) * bd.Box(dx, dy, dz)
    hol = lambda dx, dy, dz, t, at: bd.Pos(*at) * (bd.Box(dx, dy, dz) - bd.Box(dx + 2 if dx >= max(dy, dz) else dx - 2 * t, dy + 2 if dy > max(dx, dz) else dy - 2 * t, dz + 2 if dz > max(dx, dy) else dz - 2 * t)); half = 5000 * s
    c.append(hol(2 * half + 1200, 700 * s, 1000 * s, 30, (0, 0, top)))
    for q, sg in ((c1, -1), (c2, 1)):
        W, H = ch(q) * K, th(q) * K; X = sg * half; c += [hol(600 * s, W * .75 + 900, 600 * s, 25, (X, 0, top - 800 * s))] + [hol(500 * s, 400 * s, top - 800 * s + H / 2 + 300, 25, (X, y * (W * .375 + 250), (top - 800 * s - H / 2 - 300) / 2)) for y in (-1, 1)] + [bx(700 * s, W * .75 + 900, 350 * s, (X, 0, -H / 2 - 300 - 175 * s)), bx(650 * s, W * .6, 120, (X, 0, -H / 2 - 100)), bx(650 * s, W * .5, 120, (X, 0, H / 2 + 100))]
    c += [bd.Pos(0, y, top + 900 * s) * (bd.Box(200, 60, 800 * s) - bd.Rot(90, 0, 0) * bd.Cylinder(70, 100)) for y in (-160, 160)]
    return bd.Compound(children=c)
def damper():  # block at the origin, rods up to the beams under the top platform
    q = damper_shape(L); C = lambda r, z, h, x=0, y=0: bd.Pos(x * K, y * K, z * K) * bd.Cylinder(r * K, h * K, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)); c = q['rod_at'] * .7071; rods = [(x * c, y * c) for x in (-1, 1) for y in (-1, 1)]; t = q['h'] / q['plates']
    plate = C(q['r'], 0, t - .002) - [C(q['rod_d'] / 2 + .003, -.1, 9, x, y) for x, y in rods]; return bd.Compound(children=[bd.Pos(0, 0, (i * t - q['h'] / 2) * K) * plate for i in range(q['plates'])] + [C(q['rod_d'] / 2, -q['h'] / 2 - .12, q['length'] + q['h'] / 2 + .12, x, y) for x, y in rods] + [C(.06, -q['h'] / 2 - .1, .06, x, y) - C(q['rod_d'] / 2, -q['h'], 9, x, y) for x, y in rods])
def damper_stops():
    q = damper_shape(L); R = q['ring_in'] + q['ring_tube'] / 2; ring_ = bd.Torus(R * K, q['ring_tube'] / 2 * K); n = q['buffers']; pad = bd.Pos((q['ring_in'] - q['buffer'] / 2 + .01) * K, 0, 0) * (bd.Rot(0, 90, 0) * bd.Cylinder(.125 * K, q['buffer'] * K)); arm = max(.05, q['wall_in'] - q['ring_in'] - q['ring_tube']); br = bd.Pos((q['wall_in'] - arm / 2) * K, 0, 0) * bd.Box((arm + .04) * K, .14 * K, .14 * K)
    return bd.Compound(children=[ring_] + [bd.Rot(0, 0, 360 * k / n) * pad for k in range(n)] + [bd.Rot(0, 0, 360 * (k + .5) / q['brackets']) * br for k in range(q['brackets'])])
def tools_glb():
    """Blade yoke for the page, from the solid itself: metres, z up, blade axis along x, blade centre of mass at the origin."""
    import numpy as np; from glb import Scene, Mesh; S = Scene(dict(units='m', up='z', note='Blade yoke. Origin: centre of mass of the blade, blade axis along x, hook above.')); b = yoke(); n = len(b.children) if b.children else 0
    for tag, col, sel in (('yoke_frame', 'paint_marine', lambda k: k not in PADS), ('yoke_pads', 'rubber', lambda k: k in PADS)):
        m = Mesh()
        for k, c in enumerate(b.children):
            if not sel(k): continue
            V, T = c.tessellate(5, .5); V = np.array([tuple(v) for v in V]) / 1000; [m.poly(V[list(q)]) for q in T]
        S.add(tag, m, col, 'S355 box sections' if col != 'rubber' else 'polyurethane pads on steel shoes', 'welded, painted' if col != 'rubber' else 'cast', None, None, None, mass_kg=round(b.volume * 7.85e-6), hook_point_z_m=round(b.bounding_box().max.Z / 1000, 3))
    return S.write(HERE / 'tools.glb')
PADS = (5, 6, 11, 12)
B = {'tower_section_%d' % (i + 1): (lambda i=i: section(i)) for i in range(4)}
for i, f in enumerate(F):
    B[f['id'] + '_ring_below'] = lambda f=f: ring(f, False)
    if f['hi']: B[f['id'] + '_ring_above'] = lambda f=f: ring(f, True)
    B[f['id'] + '_bolt_set'] = lambda f=f: bolt_set(f)
B |= {'stud_threaded': lambda: stud(F[1], True), 'door_frame': door_frame, 'door_leaf': door_leaf, 'platform_airtight': lambda: platform(L['platforms'][0]), 'platform_door': lambda: platform(L['platforms'][1]), 'platform_top': lambda: platform(L['platforms'][-1]), 'ladder_module': ladder, 'tp_shell': lambda: shell(L['tp_cans']), 'tp_skirt': skirt, 'pile_shell': pile, 'pile_can': lambda: shell([L['pile_cans'][8]], L['pile_cans'][8]['z0']), 'boat_landing': boat_landing, 'anode': anode, 'tensioner': lambda: tensioner(F[1]), 'blade_yoke': yoke}
if L['damper']: B['sway_damper_stops'] = damper_stops; B['sway_damper'] = damper
def one(n):
    t = time.time()
    try: b = B[n]()
    except Exception as e: return n, 0.0, time.time() - t, f'{type(e).__name__}: {e}'
    b.label = n; bd.export_step(b, str(OUT / f'{n}.step')); v = b.volume
    if n in ('tensioner', 'blade_yoke', 'stud_threaded', 'door_frame', 'pile_can', 'F1_tower_base_bolt_set'): bd.export_stl(b, str(STL / f'{n}.stl'), tolerance=.5 if n not in ('blade_yoke', 'pile_can') else 3, angular_tolerance=.35)
    return n, v * 7.85e-6, time.time() - t, bool(b.is_valid)
def assembly():
    c = []; imp = lambda n: bd.import_step(str(OUT / f'{n}.step')); at = lambda b, x=0, y=0, z=0, r=0: bd.Pos(x, y, z) * (bd.Rot(0, 0, r) * b)
    for n in ('tower_section_1', 'tower_section_2', 'tower_section_3', 'tower_section_4', 'door_frame', 'tp_shell', 'tp_skirt', 'pile_shell', 'boat_landing'): b = imp(n); b.label = n; c.append(b)
    for f in F:
        for u in ('below', 'above') if f['hi'] else ('below',): b = at(imp(f"{f['id']}_ring_{u}"), z=f['z'] * K); b.label = f"{f['id']}_ring_{u}"; c.append(b)
        if not f['hi']: continue  # the tower top studs are the nacelle's parts (yaw_studs_lower)
        proto = stud(f)
        for k in range(f['n']): a = 2 * math.pi * (k + .5) / f['n']; b = copy.copy(proto); b.location = bd.Location((f['lo']['r_bc'] * K * math.cos(a), f['lo']['r_bc'] * K * math.sin(a), f['z'] * K)); b.label = f"{f['id']}_stud"; c.append(b)
    for n, p in (('platform_airtight', L['platforms'][0]), ('platform_door', L['platforms'][1]), ('platform_top', L['platforms'][-1])): b = at(imp(n), z=p['z'] * K); b.label = n; c.append(b)
    if L['damper']: q = damper_shape(L); [c.append(at(imp(n), z=q['z_block'] * K)) for n in ('sway_damper', 'sway_damper_stops')]; c[-2].label, c[-1].label = 'sway_damper', 'sway_damper_stops'
    bd.export_step(bd.Compound(children=c, label='support'), str(HERE / 'support.step')); return len(c)
if __name__ == '__main__':
    OUT.mkdir(exist_ok=True); STL.mkdir(exist_ok=True); t = time.time(); names = [n for n in sys.argv[1:] if n not in ('assembly', 'tools')] or (list(B) if len(sys.argv) == 1 else []); bad = []
    with ProcessPoolExecutor(3) as ex:
        for n, m, dt, ok in ex.map(one, names): print(f'{n:28s} {m / 1e3:9.3f} t  {dt:5.1f} s  {"ok" if ok is True else ok or "INVALID"}', flush=True); bad += [] if ok is True else [n]
    if len(sys.argv) == 1 or 'assembly' in sys.argv: print('assembly', assembly(), 'bodies', round((HERE / 'support.step').stat().st_size / 1e6, 1), 'MB')
    if len(sys.argv) == 1 or 'tools' in sys.argv: print('tools.glb', tools_glb())
    print(f'{time.time() - t:.0f} s'); sys.exit(f'not valid solids: {bad}' if bad else 0)
