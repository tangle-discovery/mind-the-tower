"""The page model: cad/support/support.glb. Same layout as the STEP parts, fewer triangles."""
import math
import numpy as np
from glb import *
from layout import damper_shape, stud_len
PI = math.pi
pol = lambda r, a, z=0.0: np.array([r * math.cos(a), r * math.sin(a), z])

def bolt_mesh(f, lod=1):
    """One stud, two washers, two nuts; z = 0 is the joint plane. At the tower top only the lower washer and nut: the studs there are the nacelle's, screwed into the yaw ring."""
    b = f['lo']['bolt']; d, m, wt = b['d'] / 2000, b['m'] / 1000, b['wt'] / 1000; tu = (f['hi'] or f['lo'])['tf']; tl = f['lo']['tf']; ex = (b['P'] * 1.5 + b['d'] * 1.0) / 1000; q = Mesh(); k = 10 if lod else 6
    circ = lambda r, n, z, ph=0: [(r * math.cos(2 * PI * i / n + ph), r * math.sin(2 * PI * i / n + ph), z) for i in range(n)]
    for sg, z0, e in ((1, tu, ex), (-1, -tl, b['P'] * 1.5 / 1000))[0 if f['hi'] else 1:]:
        z1, z2, z3 = z0 + sg * wt, z0 + sg * (wt + m), z0 + sg * (wt + m + e)
        ring = lambda r, n, a, c, ph=0: [q.poly([p[0], p[1], p[2], p[3]][::sg]) for p in zip(circ(r, n, a, ph), circ(r, n, a, ph)[1:] + circ(r, n, a, ph)[:1], circ(r, n, c, ph)[1:] + circ(r, n, c, ph)[:1], circ(r, n, c, ph))]
        if lod: ring(b['wod'] / 2000, 12, z0, z1); q.poly(circ(b['wod'] / 2000, 12, z1)[::sg])
        R = b['af'] / 2000 / math.cos(PI / 6); ring(R, 6, z1, z2); q.poly(circ(R, 6, z2)[::sg]); ring(d, k, z2, z3); q.poly(circ(d, k, z3)[::sg])
    return q

def flange_outline(f, up):  # r-z, joint plane at 0
    ri, ro, rs, tf, h, c = f['r_in'], f['od'] / 2, f['ri_shell'], f['tf'], f['h'], 0.012
    o = [(ri, 0), (ro, 0), (ro, h), (rs, h), (rs, tf + 2 * c), (rs - 2 * c, tf), (ri + c, tf), (ri, tf - c)]
    return o if up else [(r, -z) for r, z in o][::-1]

def oval(w, h, n):  # racetrack outline (u, z) centred, counter clockwise, n even
    P = []; r = w / 2; s = h / 2 - r
    for i in range(n):
        a = 2 * PI * i / n; P.append((r * math.cos(a), r * math.sin(a) + (s if math.sin(a) > 1e-9 else -s if math.sin(a) < -1e-9 else 0)))
    return np.array(P)

def shell_with_door(L, m, z0, z1, seg):
    """Shell from z0 to z1 with an oval hole for the frame, made as an O grid bent onto the cylinder."""
    d = L['door']; zc = d['z0'] + d['h'] / 2; hw, hh = d['w'] / 2 + d['frame_t'], d['h'] / 2 + d['frame_t']; bw, bh = hw + 0.55, min(hh + 0.45, zc - z0 - 0.01); n = 32
    ro = L['od'](zc) / 2; ri = ro - L['wall'](zc); be = bw / ro; za, zb = zc - bh, zc + bh
    for a, b in ((z0, za), (zb, z1)):
        if b - a > 1e-3: lathe([(L['od'](a) / 2 - L['wall'](a + .01), a), (L['od'](a) / 2, a), (L['od'](b) / 2, b), (L['od'](b) / 2 - L['wall'](b - .01), b)], seg, m=m)
    lathe([(ri, za), (ro, za), (ro, zb), (ri, zb)], seg, d['az'] + be, d['az'] + 2 * PI - be, caps=False, m=m)
    H = oval(2 * hw, 2 * hh, n); B = []
    for u, z in H: k = min(bw / abs(u) if abs(u) > 1e-9 else 9e9, bh / abs(z) if abs(z) > 1e-9 else 9e9); B.append((u * k, z * k))
    B = np.array(B)
    for i in range(n):  # pull the nearest boundary point into each corner
        pass
    for r, sg in ((ro, 1), (ri, -1)):
        P, N = [], []
        for t in (0, .35, 1):
            for u, z in H + (B - H) * t: a = d['az'] + u / r * (ro / ro); P.append(pol(r, a, zc + z)); N.append(sg * pol(1, a))
        I = [];
        for k in range(2):
            for i in range(n): j = (i + 1) % n; a, b, c, e = k * n + i, k * n + j, (k + 1) * n + i, (k + 1) * n + j; I += [(a, c, e)[::sg], (a, e, b)[::sg]]
        m.add(P, N, I)
    for sx in (1, -1):  # corner triangles the O grid leaves out
        for sz in (1, -1):
            i = [k for k in range(n) if H[k][0] * sx > 0 and H[k][1] * sz > 0]; onx = [k for k in i if abs(abs(B[k][0]) - bw) < 1e-6]; onz = [k for k in i if abs(abs(B[k][1]) - bh) < 1e-6]
            if not onx or not onz: continue
            p = B[max(onx, key=lambda k: abs(B[k][1]))]; q = B[max(onz, key=lambda k: abs(B[k][0]))]
            for r, sg in ((ro, 1), (ri, -1)):
                T = [pol(r, d['az'] + u / r, zc + z) for u, z in (p, (sx * bw, sz * bh), q)]; m.poly(T if sg * sx * sz > 0 else T[::-1])

def platform_outline(r, notch_az, notch_w, notch_d, n=56):
    b = math.asin(notch_w / 2 / r); A = np.linspace(notch_az + b, notch_az + 2 * PI - b, n); P = [(r * math.cos(a), r * math.sin(a)) for a in A]; R = rotz(notch_az)
    return P + [tuple((R @ (r - notch_d, y, 0))[:2]) for y in (-notch_w / 2, notch_w / 2)]

def rail(path, h=1.1, r=0.021, posts=True, m=None, n=5):
    m = m or Mesh(); P = np.asarray(path, float)
    for z in (h, h * .55, 0.12): tube(P + (0, 0, z), r if z > .2 else .012, n, m, caps=False)
    for p in (P if posts else ()): tube([p, p + (0, 0, h)], r, n, m, caps=False)
    return m

def ladder_module(n=10, pitch=0.28, w=0.42):
    m = Mesh()
    for y in (-w / 2, w / 2): box(.06, .025, n * pitch, (0, y, n * pitch / 2), m=m)
    for i in range(n): box(.03, w, .03, (0, 0, (i + .5) * pitch), m=m)
    return box(.05, .035, n * pitch, (.05, 0, n * pitch / 2), m=m)  # fall arrest rail

def rock(seed):
    g = np.random.default_rng(seed); t = (1 + 5 ** .5) / 2; V = np.array([(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]); V /= np.linalg.norm(V[0])
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    V = V * g.uniform(.72, 1.2, (12, 1)) * g.uniform(.7, 1.25, 3) / 2; m = Mesh()
    for f in F: m.poly(V[list(f)])
    return m

def tensioner(S, L, f, parent, k=None):
    """The hydraulic tensioner standing on one stud of the base joint, window facing the crew. Same sizes as solids.tensioner."""
    b = f['lo']['bolt']; tu = f['hi']['tf'] * 1000; D, R = b['d'], b['tool_od'] / 2; z0 = tu + b['wt']; hb, hc = b['m'] + .75 * D, .95 * D; u = lambda P: [(r / 1000, z / 1000) for r, z in P]; k = int(f['n'] * .04) if k is None else k; az = 2 * PI * (k + .5) / f['n']; g = S.group('tensioner', parent, on_stud=f'{f["id"]}_bolts.{k:03d}', clearance_to_shell_mm=L['G']['tool_clearance_mm'], rides_tower=True); at, Rt = pol(f['lo']['r_bc'], az, f['z']), rotz(az + PI)
    ri, wn = b['af'] * .64, math.radians(38); m = lathe(u([(ri, z0), (R - 2, z0), (R - 2, z0 + b['m'] * 1.2), (ri, z0 + b['m'] * 1.2)]), 18, wn, 2 * PI - wn); lathe(u([(D * .53, z0 + b['m'] * 1.2), (R - 2, z0 + b['m'] * 1.2), (R - 2, z0 + hb), (D * .53, z0 + hb)]), 24, m=m); S.add('tensioner_bridge', m, 'machined', '34CrNiMo6 +QT', 'turned, window milled so a bar can turn the nut', at, Rt, g)
    m = lathe(u([(D * .73, z0 + hb), (R - 5, z0 + hb), (R, z0 + hb + 5), (R, z0 + hb + hc - 5), (R - 5, z0 + hb + hc), (R - .17 * D, z0 + hb + hc), (R - .17 * D, z0 + hb + hc - 12), (D * .73, z0 + hb + hc - 12)]), 24); tube([(0, (R - 5) / 1000, (z0 + hb + .3 * D) / 1000), (0, (R + 45) / 1000, (z0 + hb + .3 * D) / 1000)], .015, 8, m); S.add('tensioner_cylinder', m, 'cast_paint', '34CrNiMo6 +QT', 'turned, bore honed', at, Rt, g, colour='signal blue')
    S.add('tensioner_puller', lathe(u([(D * .5, z0 + hb + hc - 12), (D * .95, z0 + hb + hc - 12), (D * .95, z0 + hb + hc + .28 * D), (D * .5, z0 + hb + hc + .28 * D)]), 20), 'ground', '34CrNiMo6 +QT', 'turned, thread cut, screws onto the free end of the stud', at, Rt, g)
    e = (R + 45) / 1000; h = (z0 + hb + .3 * D) / 1000; S.add('tensioner_hose', tube([(0, e, h), (.03, e + .12, h + .02), (.12, e + .28, h - .10), (.26, e + .40, h - .30), (.45, e + .42, .02 - 1.0), (.8, e + .30, -1.33), (1.7, e + .1, -1.33)], .011, 6), 'rubber', '1500 bar hose', 'bought', at, Rt, g)
def bump_shell(r0, z0, z1, thick, na, nz, seed, m=None):  # lumpy skin on a cylinder, for growth
    g = np.random.default_rng(seed); A = np.linspace(0, 2 * PI, na + 1); Z = np.linspace(z0, z1, nz + 1); T_ = g.uniform(.15, 1, (nz + 1, na)) * thick; T_[0] = T_[-1] = .022; T_ = np.hstack([T_, T_[:, :1]]); P = np.stack([(r0 + T_) * np.cos(A), (r0 + T_) * np.sin(A), np.repeat(Z[:, None] + 0, na + 1, 1)], 2); m = m or Mesh()
    for i in range(nz):
        for j in range(na): m.poly([P[i, j], P[i, j + 1], P[i + 1, j + 1]]); m.poly([P[i, j], P[i + 1, j + 1], P[i + 1, j]])
    return m
def build(L, path):
    S = Scene(dict(units='m', up='z', x='downwind', y='left looking downwind', origin='tower axis at mean sea level', note='tower_shell bends on the page: hide it and draw your own. Nodes with extras.rides_tower move with the tower at height extras.z_ref.'))
    G, tb, tt, s = L['G'], L['tb'], L['tt'], L['s']; F = L['flanges']; d = L['door']; od, wall = L['od'], L['wall']; seg = 64
    # ---- shells
    m = Mesh(); z0 = tb + F[1]['hi']['h']; ztop = min(d['z0'] + d['h'] + 1.2, L['tower'][0]['z1'] - .1); shell_with_door(L, m, z0, ztop, seg)
    zs = [ztop] + [q['z1'] for q in L['tower'][:-1]] + [tt - F[-1]['lo']['h']]
    for a, b in zip(zs[:-1], zs[1:]): t = wall((a + b) / 2); lathe([(od(a + .001) / 2 - t, a), (od(a + .001) / 2, a), (od(b - .001) / 2, b), (od(b - .001) / 2 - t, b)], seg, m=m)
    S.add('tower_shell', m, 'paint_marine', 'S355 ML plate', 'rolled cans, submerged arc welds, painted', page_hides=True)
    g_tw, g_tp, g_mp, g_top = S.group('tower_base', rides_tower=True), S.group('transition_piece'), S.group('monopile'), S.group('tower_upper', rides_tower=True)
    m = Mesh(); a, b = L['zmp'] + F[0]['hi']['h'], tb - F[1]['lo']['h']; t = wall((a + b) / 2); lathe([(od(a) / 2 - t, a), (od(a) / 2, a), (od(b) / 2, b), (od(b) / 2 - t, b)], seg, m=m)
    S.add('tp_shell', m, 'paint_marine', 'S355 ML plate', 'rolled cans, submerged arc welds, painted yellow', parent=g_tp, colour='traffic yellow RAL 1023')
    m = Mesh(); t0 = max(wall(L['ztoe'] + 1), 0); sh = L.get('shoe') or dict(t=1.5 * t0, length=1.5 * max(s, .4), taper=.15); zt = L['ztoe'] + sh['length'] + sh['taper']
    for a, b in [(zt, L['pile'][0]['z1'])] + [(q['z0'], min(q['z1'], L['zmp'] - F[0]['lo']['h'])) for q in L['pile'][1:] if q['z0'] < L['zmp'] - F[0]['lo']['h'] - .02]: t = wall((a + b) / 2); lathe([(od(a) / 2 - t, a), (od(a) / 2, a), (od(b) / 2, b), (od(b) / 2 - t, b)], 48, m=m)
    S.add('pile_shell', m, 'rolled_steel', 'S355 ML plate', 'rolled cans, submerged arc welds, bare below the mud', parent=g_mp)
    ts = sh['t']; r = od(L['ztoe']) / 2; S.add('driving_shoe', lathe([(r - ts, L['ztoe']), (r, L['ztoe']), (r, zt), (r - t0, zt), (r - ts, zt - sh['taper'])], 48), 'rolled_steel', 'S355 ML plate', 'thicker first can, the extra on the inside, square edge: no bevel outside', parent=g_mp)
    # ---- weld beads where a visitor stands: tower base inside and transition piece outside
    m = Mesh()
    for q in L['sections'][0]['cans'][:-1]:
        z = q['z1']; r = od(z) / 2 - wall(z - .01); lathe([(r, z + .012), (r - .004, z), (r, z - .012)], seg, closed=False, m=m)
    for i, q in enumerate(L['sections'][0]['cans'][1:4]):
        for k in range(q['long_seams']): r = od(q['z0']) / 2 - q['t'] - .002; box(.006, .03, q['z1'] - q['z0'] - .03, pol(r, (i % 2) * PI / 2 + k * 2 * PI / q['long_seams'] + .5, (q['z0'] + q['z1']) / 2), rotz((i % 2) * PI / 2 + k * 2 * PI / q['long_seams'] + .5), m)
    S.add('weld_seams_tower_inside', m, 'weld', 'weld metal', 'submerged arc weld', parent=g_tw)
    m = Mesh()
    for q in L['tp_cans'][:-1]: z = q['z1']; r = od(z) / 2; lathe([(r, z - .013), (r + .004, z), (r, z + .013)], seg, closed=False, m=m)
    S.add('weld_seams_tp_outside', m, 'weld', 'weld metal', 'submerged arc weld under paint', parent=g_tp)
    # ---- flanges and bolts
    for i, f in enumerate(F):
        p = [g_mp, g_tw, g_top, g_top, g_top, g_top][i]; lod = i in (0, 1, 5); sg = seg if lod else 40
        S.add(f'{f["id"]}_ring_below', lathe(flange_outline(f['lo'], False), sg), 'cast_paint', 'S355 NL forged ring', 'ring rolled, turned, welded to the shell', (0, 0, f['z']), parent=[g_mp, g_tp, g_top, g_top, g_top, g_top][i], rides_tower=i > 0, z_ref=f['z'])
        if f['hi']: S.add(f'{f["id"]}_ring_above', lathe(flange_outline(f['hi'], True), sg), 'cast_paint', 'S355 NL forged ring', 'ring rolled, turned, welded to the shell', (0, 0, f['z']), parent=[g_tp, g_tw, g_top, g_top, g_top, g_top][i], rides_tower=i > 0, z_ref=f['z'])
        S.many(f'{f["id"]}_bolts', bolt_mesh(f, lod), 'galvanised', [(pol(f['lo']['r_bc'], 2 * PI * (k + .5) / f['n'], f['z']), rotz(2 * PI * (k + .5) / f['n'])) for k in range(f['n'])], p, '10.9 stud, nut 10, washer 300 HV', 'rolled thread, tensioned hydraulically', bolt=f'M{f["d"]}', preload_kN=round(f['lo']['bolt']['Fp'] / 1e3), rides_tower=i > 0, z_ref=f['z'])
    f = F[1]; b = f['lo']['bolt']; tu = f['hi']['tf']; R_ = b['af'] / 2000; zt_ = tu + (b['wt'] + b['m']) / 1000; m = Mesh(); w_ = .009
    box(R_ + .0, w_, .0012, (-R_ / 2, 0, zt_ + .0006), m=m); box(.0012, w_, b['m'] / 1000, (-R_ - .0006, 0, zt_ - b['m'] / 2000), m=m); box(b['wod'] / 2000 - R_, w_, .0012, (-(R_ + b['wod'] / 2000) / 2, 0, tu + b['wt'] / 1000 + .0006), m=m); box(.05, w_, .0012, (-b['wod'] / 2000 - .025, 0, tu + .0006), m=m)
    for i, gg in ((0, g_mp), (1, g_tw)): S.many(f'{F[i]["id"]}_paint_marks', m, 'cast_paint', [(pol(F[i]['lo']['r_bc'], 2 * PI * (k + .5) / F[i]['n'], F[i]['z']), rotz(2 * PI * (k + .5) / F[i]['n'])) for k in range(F[i]['n'])], gg, 'paint marker', 'drawn by hand after the second round', colour='signal red', note='one stroke over stud, nut, washer and flange: if the nut turns the line breaks', rides_tower=i > 0)
    tensioner(S, L, f, g_tw)
    # ---- door
    R = rotz(d['az']); zc = d['z0'] + d['h'] / 2; rm = od(zc) / 2 - wall(zc) / 2; n = 24; inn, out = oval(d['w'], d['h'], n), oval(d['w'] + 2 * d['frame_t'], d['h'] + 2 * d['frame_t'], n); m = Mesh(); x0, x1 = -d['frame_d'] / 2, d['frame_d'] / 2
    for i in range(n):
        j = (i + 1) % n; P = lambda o, k, x: (x, o[k][0], o[k][1])
        m.poly([P(out, i, x0), P(out, j, x0), P(out, j, x1), P(out, i, x1)][::-1]); m.poly([P(inn, i, x0), P(inn, j, x0), P(inn, j, x1), P(inn, i, x1)])
        m.poly([P(inn, i, x1), P(inn, j, x1), P(out, j, x1), P(out, i, x1)][::-1]); m.poly([P(inn, i, x0), P(inn, j, x0), P(out, j, x0), P(out, i, x0)])
    S.add('door_frame', m, 'paint_marine', 'S355 NL thick plate', 'cut, rolled, butt welded into the shell, toes ground', pol(rm, d['az'], zc), R, g_tw, rides_tower=True, z_ref=zc)
    m = Mesh(); o2 = oval(d['w'] + 2 * d['frame_t'] + .012, d['h'] + 2 * d['frame_t'] + .012, 40)
    for r_ in (od(zc) / 2 + .002, od(zc) / 2 - wall(zc) - .002): P_ = [pol(r_, d['az'] + u / r_, zc + z) for u, z in o2]; rr = [.011 if i % 2 else .008 for i in range(41)]; tube(P_ + P_[:1], rr, 5, m, caps=False)
    S.add('door_weld', m, 'weld', 'weld metal', 'hand welded in many runs, toes ground outside', parent=g_tw, rides_tower=True, z_ref=zc)
    m = Mesh()
    for z, r_ in ((tb + F[1]['hi']['h'], od(tb) / 2), (tb - F[1]['lo']['h'], od(tb) / 2)): lathe([(r_, z - .014), (r_ + .004, z), (r_, z + .014)], seg, closed=False, m=m); ri_ = r_ - wall(z); lathe([(ri_, z + .014), (ri_ - .004, z), (ri_, z - .014)], seg, closed=False, m=m)
    S.add('weld_seams_base_flange', m, 'weld', 'weld metal', 'narrow gap submerged arc weld, ring to shell', parent=g_tw, rides_tower=True)
    m = Mesh(); o = oval(d['w'] + .10, d['h'] + .10, n); 
    for i in range(n): j = (i + 1) % n; m.poly([(0, *o[i]), (0, *o[j]), (.05, *o[j]), (.05, *o[i])][::-1])
    m.poly([(.05, *p) for p in o]); m.poly([(0, *p) for p in o][::-1]); tube([(.09, -.32, -.1), (.09, -.32, .25)], .016, 6, m)
    for z in (-.7, 0, .7): box(.05, .16, .09, (.03, d['w'] / 2 + .09, z), m=m)
    hinge = np.array([rm + d['frame_d'] / 2, d['w'] / 2 + .12, 0]); Q = rotz(d['az']) @ rotz(math.radians(-105)); S.add('door_leaf', m, 'paint_marine', 'S355 plate, rubber seal', 'welded, painted', R @ hinge + Q @ np.array([0, -d['w'] / 2 - .12, 0]) + (0, 0, zc), Q, g_tw, rides_tower=True, z_ref=zc)
    # ---- platforms, ladder, lift, cables
    la = math.radians(G['ladder_azimuth_deg']); nw, nd = 2.7, 1.45
    for p in L['platforms']:
        r = p['r']; w = min(nw, 1.0 * r); q = prism(platform_outline(r, la, w, nd, 44), p['z'] - .008, p['z'])
        for y in (-.36 * r, .0, .36 * r): x = math.sqrt(r * r - y * y); x1 = x - (nd + .1 if abs(y) < w / 2 else .1); box(x + x1 - .1, .1, .2, rotz(la) @ ((x1 - x + .1) / 2, y, p['z'] - .108), rotz(la), q)
        R0 = rotz(la); e = [R0 @ (math.sqrt(r * r - w * w / 4) - .1, -w / 2, p['z']), R0 @ (r - nd, -w / 2, p['z']), R0 @ (r - nd, w / 2, p['z']), R0 @ (math.sqrt(r * r - w * w / 4) - .1, w / 2, p['z'])]
        if p['id'] != 'platform_airtight': rail(e, m=q)
        S.add(p['id'], q, 'galvanised', 'S355 chequer plate on beams', 'cut, welded, galvanised, bolted to welded brackets', parent=g_tw if p['z'] < tb + 5 else g_top, rides_tower=p['z'] > tb, z_ref=p['z'])
    lm = 2.8; nl = int((tt - 1.2 - L['z_airtight']) / lm); pl, pc = [], []; rl = lambda z, k: od(z) / 2 - wall(z) - k
    for i in range(nl):
        z = L['z_airtight'] + i * lm; a, b = max(z, tb + .01), z + lm; tilt = math.atan2(rl(b, 0) - rl(a, 0), b - a); Rt = np.array([(math.cos(tilt), 0, math.sin(tilt)), (0, 1, 0), (-math.sin(tilt), 0, math.cos(tilt))])
        dy = .75; pl.append((rotz(la) @ (rl(a, .33), -dy, z), rotz(la) @ rotz(PI) @ Rt.T)); pc.append((rotz(la) @ (rl(a, .16), 1.02, z), rotz(la) @ Rt))
    S.many('ladder', ladder_module(), 'galvanised', pl, None, 'aluminium 6082 T6', 'extruded, bolted in 2.8 m lengths to welded studs', rides_tower=True)
    m = Mesh()
    for y in (-.2, .2): box(.05, .02, lm, (0, y, lm / 2), m=m)
    for i in range(4): box(.02, .4, .03, (0, 0, (i + .5) * lm / 4), m=m)
    for y in (-.12, 0, .12): tube([(-.05, y, 0), (-.05, y, lm)], .045, 6, m, caps=False)
    S.many('cable_ladder', m, 'cable', pc, None, 'XLPE 66 kV cable, stainless cleats', 'laid in the yard, clamped every 0.7 m', rides_tower=True)
    if L['damper']:  # pendulum: stack of plates on four rods, hung under the top platform, and the ring of buffers it leans on in a storm
        q = damper_shape(L); rd, hd, zt, ln, np_ = q['r'], q['h'], q['z_hang'], q['length'], q['plates']; zb = q['z_block']; m = Mesh()
        for i in range(np_): z = (i / np_ - .5) * hd; lathe([(0, z), (rd, z), (rd, z + hd / np_ - .012), (0, z + hd / np_ - .012)], 28, closed=False, m=m)
        S.add('sway_damper_mass', m, 'cast_paint', 'S355 plates', 'cut, stacked, clamped by the four rods', (0, 0, zb), None, g_top, rides_tower=True, z_ref=zt, pendulum_length_m=ln, mass_kg=q['mass_kg'], free_swing_m=L['damper'].get('free_swing_m'), stop_m=L['damper'].get('stop_m'), swings=True, colour='signal yellow')
        m = Mesh(); k_ = q['rod_at'] * .7071; [tube([(x, y, zt), (x, y, zb)], q['rod_d'] / 2, 5, m, caps=False) for x in (-k_, k_) for y in (-k_, k_)]; S.add('sway_damper_rods', m, 'galvanised', 'S355 rod 50', 'threaded, pinned at both ends', None, None, g_top, rides_tower=True, z_ref=zt)
        m = Mesh(); R_ = q['ring_in'] + q['ring_tube'] / 2; tube([pol(R_, 2 * PI * i / 48, zb) for i in range(49)], q['ring_tube'] / 2, 8, m, caps=False); [tube([pol(R_, 2 * PI * (i + .5) / q['brackets'], zb), pol(q['wall_in'], 2 * PI * (i + .5) / q['brackets'], zb)], .07, 6, m, caps=False) for i in range(q['brackets'])]; S.add('sway_damper_stop_ring', m, 'galvanised', 'S355 tube 194', 'bent, welded to eight brackets on the shell', None, None, g_top, rides_tower=True, z_ref=zb)
        m = Mesh(); [tube([pol(q['ring_in'], 2 * PI * i / q['buffers'], zb), pol(q['ring_in'] - q['buffer'], 2 * PI * i / q['buffers'], zb)], .125, 10, m) for i in range(q['buffers'])]; S.add('sway_damper_buffers', m, 'rubber', 'cellular polyurethane 250 x 250', 'cast, bolted on; changed after every storm that used them and every five years', None, None, g_top, rides_tower=True, z_ref=zb)
    m = Mesh(); w, dp, h = .95, .75, 2.25
    for x in (-dp / 2, dp / 2):
        for y in (-w / 2, w / 2): box(.05, .05, h, (x, y, h / 2), m=m)
    for z in (.03, h): box(dp + .05, w + .05, .06, (0, 0, z), m=m)
    for y in (-w / 2, w / 2): box(dp, .01, 1.15, (0, y, .62), m=m)
    box(.01, w, 1.15, (dp / 2, 0, .62), m=m); box(.3, .5, .28, (0, 0, h + .17), m=m); tube([(0, .1, h + .3), (0, .1, h + 9)], .008, 4, m); tube([(0, -.1, h + .3), (0, -.1, h + 9)], .008, 4, m)
    S.add('service_lift', m, 'cast_paint', 'aluminium frame, steel wire', 'bought in, 250 kg, climbs its own wire', rotz(la) @ (rl(L['z_door_deck'], .72), .18, 0) + (0, 0, L['z_door_deck'] + .1), rotz(la), rides_tower=True, z_ref=L['z_door_deck'])
    m = Mesh()
    for k in range(3): box(.9, .78, 2.2, pol(od(tb) / 2 - 1.05, PI + (k - 1) * .82 / (od(tb) / 2 - 1.05), 1.1), rotz(PI + (k - 1) * .82 / (od(tb) / 2 - 1.05)), m); box(.02, .5, .3, pol(od(tb) / 2 - 1.52, PI + (k - 1) * .82 / (od(tb) / 2 - 1.05), 1.7), rotz(PI + (k - 1) * .82 / (od(tb) / 2 - 1.05)), m)
    S.add('switchgear', m, 'cast_paint', '66 kV gas insulated switchgear', 'bought in, lifted onto the deck before the tower goes on', (0, 0, L['z_door_deck']), parent=g_tw, rides_tower=True, z_ref=L['z_door_deck'])
    # ---- transition piece outside: skirt, deck, rail, stairs, crane, boat landing, anodes
    ro = od(tb) / 2; zd = L['z_ext_deck']; dw = 3.1; zk0, zk1 = -3.0 * min(1, s * 1.2), L['zmp'] + F[0]['hi']['h'] + .45; gk, tk = .13, .025
    S.add('tp_skirt', lathe([(ro + gk, zk0), (ro + gk + tk, zk0), (ro + gk + tk, zk1), (ro, zk1 + .25), (ro, zk1 + .25 - tk), (ro + gk, zk1 - tk)], seg), 'paint_marine', 'S355 ML plate', 'rolled, welded to the shell above the flange', parent=g_tp, colour='traffic yellow RAL 1023')
    S.add('skirt_seal', lathe([(ro, zk0 + .1), (ro + gk, zk0 + .1), (ro + gk, zk0 + .3), (ro, zk0 + .3)], 40), 'rubber', 'EPDM', 'moulded lip seal, bolted segments', parent=g_tp)
    A = [2 * PI * k / 40 for k in range(41)]; ba = math.radians(G['boat_landing_azimuth_deg']); hw_ = .42 / ro; q = lathe([(ro + 1.12, zd - .04), (ro + dw, zd - .04), (ro + dw, zd), (ro + 1.12, zd)], 40); lathe([(ro + .02, zd - .04), (ro + 1.12, zd - .04), (ro + 1.12, zd), (ro + .02, zd)], 36, ba + hw_, ba + 2 * PI - hw_, m=q);  # hatch for the boat ladder
    lathe([(ro + dw - .1, zd - .3), (ro + dw, zd - .3), (ro + dw, zd - .04), (ro + dw - .1, zd - .04)], 40, m=q)
    for k in range(16): a = 2 * PI * (k + .5) / 16; box(dw - .1, .14, .24, pol(ro + dw / 2 - .05, a, zd - .16), rotz(a), q); tube([pol(ro, a, zd - 1.9), pol(ro + dw * .72, a, zd - .28)], .07, 6, q, caps=False)
    S.add('external_platform', q, 'galvanised', 'S355 beams, steel grating', 'welded, galvanised, bolted to brackets', parent=g_tp); S.add('external_railing', rail([pol(ro + dw - .06, a, zd) for a in A], n=4), 'paint_marine', 'S355 tube', 'bent, welded, painted yellow', parent=g_tp, colour='traffic yellow RAL 1023')
    m = Mesh(); Rd = rotz(d['az']); ns = 11; rise = d['z0'] - .05 - zd; lx = ro + .75
    box(1.3, 1.5, .05, Rd @ (ro + .75, 0, 0) + (0, 0, d['z0'] - .05), Rd, m)
    for i in range(ns): f_ = (i + .5) / ns; box(1.0, .27, .035, Rd @ (lx, .75 + (1 - f_) * rise * .95, 0) + (0, 0, zd + f_ * rise), Rd, m)
    for x in (-.5, .5): tube([Rd @ (lx + x, .75 + rise * .95, 0) + (0, 0, zd), Rd @ (lx + x, .75, 0) + (0, 0, d['z0'] - .08)], .05, 4, m)
    rail([Rd @ (lx + .55, .75 + rise * .95, 0) + (0, 0, zd), Rd @ (lx + .55, .75, 0) + (0, 0, d['z0'] - .05), Rd @ (lx + .55, -.75, 0) + (0, 0, d['z0'] - .05), Rd @ (ro + .1, -.75, 0) + (0, 0, d['z0'] - .05)], m=m)
    for y in (-.7, .7): tube([Rd @ (lx + .55, y, 0) + (0, 0, zd), Rd @ (lx + .55, y, 0) + (0, 0, d['z0'] - .07)], .05, 5, m)
    S.add('door_stairs', m, 'galvanised', 'S355, grating', 'welded, galvanised', parent=g_tp)
    ca = math.radians(G['crane_azimuth_deg']); c = pol(ro + dw - .75, ca, zd); m = Mesh(); tube([c, c + (0, 0, 2.7)], [.24, .2], 12, m); tube([c + (0, 0, 2.55), c + (0, 0, 3.15)], .3, 12, m); jib = pol(1, ca + .5); e = c + (0, 0, 2.95) + jib * 4.6 + (0, 0, 2.3); tube([c + (0, 0, 2.95), e], [.16, .09], 8, m); tube([c + jib * .5 + (0, 0, 2.2), c + jib * 1.9 + (0, 0, 3.75)], .07, 6, m); tube([e, e - (0, 0, 3.4)], .012, 4, m); box(.16, .16, .3, e - (0, 0, 3.5), m=m); box(.5, .6, .45, c - jib * .45 + (0, 0, 2.9), rotz(ca + .5), m)
    S.add('platform_crane', m, 'paint_marine', 'S355 and bought-in winch', 'davit crane, 2 t at 4.6 m', parent=g_tp, colour='traffic yellow RAL 1023')
    ba = math.radians(G['boat_landing_azimuth_deg']); Rb = rotz(ba); rf = ro + 1.45; gauge = 1.0; m = Mesh(); zf0, zf1 = zk0 + 1.1, min(L['zmp'] + 3.4, zd - 2.4)
    for y in (-gauge, gauge): tube([Rb @ (ro + gk + .3, y, 0) + (0, 0, zf0 - .7), Rb @ (rf - .18, y, 0) + (0, 0, zf0 - .35), Rb @ (rf, y, 0) + (0, 0, zf0 + .2), Rb @ (rf, y, 0) + (0, 0, zf1 - .2), Rb @ (rf - .18, y, 0) + (0, 0, zf1 + .35), Rb @ (ro + .1, y, 0) + (0, 0, zf1 + .7)], .228, 10, m)
    zz = np.linspace(zf0 + .9, zf1 - .9, 4)
    for z in zz:
        for y in (-gauge, gauge): x = math.sqrt((ro + .1) ** 2 - y * y); tube([Rb @ (x, y, 0) + (0, 0, z), Rb @ (rf, y, 0) + (0, 0, z)], .162, 8, m, caps=False)
    S.add('boat_landing', m, 'paint_marine', 'S355 tube 457 x 20', 'bent, welded to skirt and shell, painted yellow', parent=g_tp, colour='traffic yellow RAL 1023')
    m = Mesh(); 
    for y in (-gauge, gauge): tube([Rb @ (rf + .16, y, 0) + (0, 0, zz[1]), Rb @ (rf + .16, y, 0) + (0, 0, zz[2])], .1, 8, m)
    S.add('fender_rubber', m, 'rubber', 'SBR rubber', 'moulded strips, bolted, replaced when worn', parent=g_tp)
    n1 = int((zd + 1.1 - zf0) / lm) + 1; S.many('boat_ladder', 0 or ladder_module(), 'galvanised', [(Rb @ (ro + .62, 0, 0) + (0, 0, zd + 1.1 - (k + 1) * lm), Rb) for k in range(n1)], g_tp, 'S355 tube, galvanised', 'welded, hung on bolted brackets')
    m = Mesh(); zr = zf1 + .8; box(1.2, 1.4, .05, Rb @ (ro + .75, 1.05, 0) + (0, 0, zr), Rb, m); rail([Rb @ (ro + .2, 1.7, 0) + (0, 0, zr), Rb @ (ro + 1.3, 1.7, 0) + (0, 0, zr), Rb @ (ro + 1.3, .45, 0) + (0, 0, zr)], m=m); S.add('rest_platform', m, 'galvanised', 'S355 grating', 'welded, galvanised', parent=g_tp)
    m = Mesh(); za = [zk0 - 1.2, zk0 - 1.2 - .30 * (L['wd'] + zk0), zk0 - 1.2 - .60 * (L['wd'] + zk0)]; rc = ro + .42
    for z in za: tube([pol(rc, a, z) for a in np.linspace(0, 2 * PI, 41)], .11, 6, m, caps=False)
    for k in range(8): a = 2 * PI * (k + .5) / 8; tube([pol(rc, a, zk0 + .3), pol(rc, a, za[-1])], .11, 6, m)
    S.add('anode_cage', m, 'paint_marine', 'S355 tube 219 x 12.5', 'welded ring frame, hung from the skirt', parent=g_tp)
    m = Mesh(); box(.17, .2, 1.9, m=m); [tube([(0, 0, z * .95), (0, 0, z * 1.12), (-.14, 0, z * 1.12)], .03, 5, m) for z in (-1, 1)]
    zl = lambda j, i: za[j] - (za[j] - za[j + 1]) * (i + .5) / 3; S.many('anodes', m, 'galvanised', [(pol(rc + .235, 2 * PI * (k + .5) / 8, zl(j, i)), rotz(2 * PI * (k + .5) / 8)) for j in (0, 1) for k in range(8) for i in range(3)], g_tp, 'Al Zn In alloy', 'cast on a steel tube core, welded to the cage legs')
    zg = zk0 - .15; m = bump_shell(ro, zg - .30 * L['wd'], zg, .11, 48, 10, 3); bump_shell(ro + gk + tk, zk0, -.4, .07, 64, 3, 4, m)
    S.add('marine_growth', m, 'concrete', 'mussels, then soft growth deeper down', 'grows by itself: thickest just under low water', parent=g_mp, colour='dark olive brown', thickness_m=.11, note='adds width for the waves to push on: 0.1 m is in the 50 year wave sum')
    # ---- mudline
    g = S.group('mudline'); zm = L['zmud']; rs = ro + 2.2 * ro; hb = 1.6 * max(s, .5); rng = np.random.default_rng(15); d50 = G['scour_rock_d50'] * max(.6, s)
    S.add('scour_filter', lathe([(ro + .02, zm - .3), (rs + 3, zm - .3), (rs + 3, zm + .02), (rs + 2.2, zm + .3), (ro + .02, zm + .3)], 48), 'concrete', 'crushed rock 22 to 90 mm', 'dropped down a fall pipe before piling', parent=g)
    na, nr = 60, 8; A = np.linspace(0, 2 * PI, na + 1); Rr = np.array([ro + .02, *np.linspace(ro + 1.2, rs - hb, nr - 3), rs - .4, rs + .5]); top = lambda r: zm + (hb - .15 if r < rs - hb + .01 else .32 + (hb - .47) * max(0, rs + .5 - r) / (hb + .5)); Zr = np.array([[top(r) + rng.uniform(-.17, .17) for _ in range(na)] for r in Rr]); Zr = np.hstack([Zr, Zr[:, :1]]); P = np.stack([Rr[:, None] * np.cos(A), Rr[:, None] * np.sin(A), Zr], 2); m = Mesh()
    for i in range(len(Rr) - 1):
        for j in range(na): m.poly([P[i, j], P[i + 1, j], P[i + 1, j + 1]]); m.poly([P[i, j], P[i + 1, j + 1], P[i, j + 1]])
    S.add('scour_armour_body', m, 'concrete', 'quarried rock', 'dropped after the cable is in', parent=g)
    for j in range(3):
        P = []; sz = d50 * (.8, 1.05, 1.4)[j]
        for k in range((900, 560, 220)[j]): r = math.sqrt(rng.uniform((ro + .3) ** 2, (rs + .9) ** 2)); a = rng.uniform(0, 2 * PI); q_, _ = np.linalg.qr(rng.normal(size=(3, 3))); q_ = q_ * np.sign(np.linalg.det(q_)); P.append((pol(r, a, top(r) + rng.uniform(-.12, .22) * sz), q_))
        mm = rock(j); mm.p = [p * sz for p in mm.p]; S.many(f'scour_rock_{"abc"[j]}', mm, 'concrete', P, g, 'granite or gneiss, 2650 kg/m3', 'quarried, graded, dropped')
    ce = math.radians(150); hz = zm + 3.2; cp = [pol(ro - .7, ce, hz + 6), pol(ro - .75, ce, hz + 2.2), pol(ro - .35, ce, hz + .7), pol(ro + .4, ce, hz - .15), pol(ro + 2.2, ce, hz - 1.1), pol(ro + 5, ce, zm + hb + .25), pol(ro + 9, ce, zm + hb + .1), pol(rs + 3, ce, zm + .45), pol(rs + 14, ce, zm - .4)]
    S.add('array_cable', tube(cp, .085, 8), 'cable', '66 kV XLPE, 3 x 630 mm2 aluminium', 'pulled in through the pile wall with a winch on the airtight deck', parent=g); S.add('cable_protection', tube(cp[2:8], [.17, .16, .16, .15, .15, .13], 8), 'rubber', 'cast polyurethane shells', 'snaps into the hole in the pile wall', parent=g)
    return S, S.write(path)
