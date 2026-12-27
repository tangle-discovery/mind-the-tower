"""FOUNDATION: monopile, bolted joint F0, transition piece, skirt, platform, davit, boat landing, J tubes, anode cage, growth, scour stones, sea bed.
World frame, millimetres. Sizes read from layout.py; sizes chosen here are assumed unless the comment says otherwise.
Split with `tower`: this file ends at z = 15 000 with the lower ring of the tower base joint F1 (holes only). The tower brings the upper ring and the 176 studs.
Outside deck, door stairs, davit and everything below are here."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from kit import *
from layout import *

R = W.pile_od / 2                                   # outside radius of pile and transition piece
F0, F1 = W.flanges['F0_pile_tp'], W.flanges['F1_tower_base']
DECK, RP, BED = W.tp_platform_z, W.tp_platform_r, W.seabed
SK = NS(z0=-3000, z1=F0['z'] + 710, gap=130, t=25)   # skirt over the joint: cad/support (calculated there)
SK_R = R + SK.gap + SK.t                            # outside of the skirt
LAND, DAV, DOOR = W.boat_landing_azimuth, W.davit_azimuth, W.door['azimuth']
AIR = DECK - 1350                                   # airtight deck, cad/support/layout.py z_airtight
JT = NS(az=(100, 125), r=R + 660, ri=4250, od=457, wall=16, bend=3000)                     # J tubes: 2.5 to 3 cable diameters inside (a)
CAGE = NS(r=R + 300, od=219, legs=8, rings=(-4200, -12300, -20400))                        # anode cage: cad/support page model
CAB = 165                                           # 66 kV three core array cable, outside diameter (a)
rng = np.random.default_rng(15)


def P(az, r=0., z=0.): return RZ(az) @ T(r, 0, z)
def loc(az): return RZ(az)
def wall_at(z):
    s = [r for r in W.sections if r[0] <= z + 1]; return s[-1][2]
def wrap(s, rad, edge=150):
    """a flat thing lying on z=0 (x to the right, y up) bent round the cylinder of radius rad, at azimuth 0, seen from outside"""
    s = s.refine_to_length(edge)
    def f(v): a = v[:, 0] / rad; q = rad + v[:, 2]; return np.c_[q * np.cos(a), q * np.sin(a), v[:, 1]]
    return s.warp_batch(f)
def blob(w, h, n=26, rough=.28, seed=0):
    g = np.random.default_rng(seed); a = np.arange(n) * 2 * pi / n; k = 1 + rough * (g.normal(size=n) * .5 + .5 * np.sin(a * 3 + g.uniform(0, 6)) * g.normal()); k = np.clip(k, .45, 1.6)
    return CrossSection.non_zero(np.c_[w / 2 * k * np.cos(a), h / 2 * k * np.sin(a)])
def seam(rad, w=38, h=4, inside=False):
    """cap of a ring weld on a 10 m can: flat bead, one solid, z=0 in its middle"""
    s = -1 if inside else 1; return lathe([(rad - 3 * s, -w / 2), (rad + s * h * .7, -w * .32), (rad + s * h, 0), (rad + s * h * .7, w * .32), (rad - 3 * s, w / 2)], 144)
def seam_line(l, w=34, h=4): return mv(extrude([(-w / 2, -3), (w / 2, -3), (w * .3, h * .8), (0, h), (-w * .3, h * .8)], l), RZ(90))          # along z, bulging to +x
def tube(path, od, wall=0, r=None, n=16): return pipe(path, od, wall, r, n)
def node_weld(p, d, od, leg=16):
    """bead round the foot of a brace: at p, brace direction d"""
    a = np.arange(6) * pi / 3; return mv(lathe(np.c_[od / 2 + leg * .25 + leg * .65 * np.cos(a), leg * .65 * np.sin(a)], 24), aim(p, d))
def hx(d, h=None): """plain hex head for long rows"""; return _hx(d, h or BOLT[d][2])
@functools.lru_cache(None)
def _hx(d, h): af = BOLT[d][1]; return join(cyl(af * 1.35, max(2, d * .14), 0, n=16), hull([(af / math.sqrt(3) * math.cos(a), af / math.sqrt(3) * math.sin(a), z) for a in np.arange(6) * pi / 3 for z in (1, h * .82)] + [(af * .46 * math.cos(a), af * .46 * math.sin(a), h) for a in np.arange(12) * pi / 6]))
@functools.lru_cache(None)
def cap_nut(d): return join(_hx(d, BOLT[d][2]), cyl(d, BOLT[d][2] + d * .5, d * .08, n=12))


# ------------------------------------------------------------------ the pile
def pile(A):
    top = F0['z']; neck = 260                                                               # lower ring with its neck, 160 + 100
    bounds = sorted({r[0] for r in W.sections if r[0] < top} | {top - neck}); shoe = 2700; cans = {}
    for a, b in zip(bounds, bounds[1:]):
        n = math.ceil((b - a) / 4000 - 1e-6); h = (b - a) / n; t = wall_at((a + b) / 2)
        for i in range(n):
            z = a + i * h
            if z < W.pile_toe + 10: continue
            cans.setdefault((round(h), t), []).append((z, h))
    k = 0
    for (h_, t), zs in cans.items():
        h = zs[0][1]; mat = 'steel_plate' if zs[-1][0] + h <= BED + 10 else 'paint_grey'
        A.add('pile_can', ring(2 * R, 2 * (R - t), h - 1.5, 4, 144), mat, [T(0, 0, z + .7) for z, _ in zs], why='one ring of plate: two half shells, wall by depth', how='plasma cut, rolled, submerged arc welded inside and out, ultrasound tested')
        A.add('pile_long_seam', seam_line(h - 60), 'weld', [P(a, R, z + 30) for i, (z, _) in enumerate(zs) for a in (20 + 47 * int(round(z / 1000)) % 180, 200 + 47 * int(round(z / 1000)) % 180)], how='submerged arc, turned from can to can so that no four plates meet')
        A.add('pile_long_seam_inside', seam_line(h - 60), 'weld', [P(a, R - t, z + 30) @ RZ(180) for i, (z, _) in enumerate(zs) for a in (20 + 47 * int(round(z / 1000)) % 180, 200 + 47 * int(round(z / 1000)) % 180)])
    zsm = sorted(z for v in cans.values() for z, _ in v); A.add('pile_ring_weld', seam(R), 'weld', [T(0, 0, z) for z in zsm + [top - neck]]); A.add('pile_ring_weld_inside', seam(R - 82, inside=True), 'weld', [T(0, 0, z) for z in zsm if z < BED + 2000])
    # the shoe: first can, extra thickness inside, tapered
    h0 = (-40000 - W.pile_toe) / math.ceil((-40000 - W.pile_toe) / 4000); t0, t1 = wall_at(W.pile_toe + 5), 130
    A.add('driving_shoe', lathe([(R - t1, 0), (R - 6, 0), (R, 6), (R, h0 - 2), (R - t0, h0 - 2), (R - t0, shoe + 140), (R - t1, shoe), ], 180), 'steel_plate', T(0, 0, W.pile_toe), why='thicker foot so that a dent made by a boulder cannot grow while the pile is driven', how='thick plate, taper 1 to 3 planed on the inside')
    # length marks, every metre a stripe, every fifth with its number
    zs = [z for z in range(int(W.pile_toe) + 1000, -21000, 1000)]
    for a in (0, 120, 240):
        A.add('penetration_mark', wrap(plate(420, 60, 1.2), R + .1), 'marking_white', [P(a, 0, z) for z in zs], why='read against the gripper while the hammer works')
    for z in zs:
        if z % 5000 == 0: A.add('penetration_number', wrap(text(str(int((z - W.pile_toe) / 1000)), 420, 1.2), R + .1), 'marking_white', [P(a + 6.5, 0, z) for a in (0, 120, 240)])
    A.add('soil_scratch_band', wrap(join(*[Manifold.cube((float(rng.uniform(10, 40)), float(rng.uniform(2000, 9000)), 1.)).translate((float(rng.uniform(-15000, 15000)), float(rng.uniform(0, 26000)), 0)) for _ in range(140)]), R + .05, 700), 'steel_worn', T(0, 0, W.pile_toe + 500), why='hammer marks: sand and stones scored the plate on the way down')
    A.add('lifting_trunnion_scar', wrap(ring(640, 560, 6, 2, 40), R), 'weld', [P(a, 0, -22500) for a in (0, 180)], why='where the upending trunnions were cut off and ground')


# ------------------------------------------------------------------ joint F0: two rings, studs, seals, bolting platform
def ring_L(up, f, wall, neck=100):
    """ring flange with its neck, joint face at z=0, body upwards"""
    ri, t, n, h = f['id'] / 2, f['t'], f['n'], f['d'] + 6
    b = lathe([(ri + 4, 0), (R - 3, 0), (R, 3), (R, t + neck), (R - wall, t + neck), (R - wall, t + 26), (R - wall - 7, t + 8), (R - wall - 26, t), (ri + 4, t), (ri, t - 4), (ri, 4)], 180)
    return cut(b, at_all(cyl(h, t + 4, 0, n=16).translate((0, 0, -2)), polar(n, f['bcd'] / 2))) if up else None
@functools.lru_cache(None)
def big_stud(d, l):
    """stud threaded at both ends, middle at z=0"""
    r, q, p = d / 2, d / 2 - 3.4, 6; tl = d * 1.9; k = 6; s = tl / k; o = [(0, -l / 2)]
    for sgn in (-1, 1):
        z0 = -l / 2 if sgn < 0 else l / 2 - tl
        for i in range(k): o += [(q, z0 + i * s), (r, z0 + (i + .5) * s)]
        o += [(q, z0 + tl)] + ([(r * .93, z0 + tl + 4)] if sgn < 0 else [])
        if sgn < 0: o += [(r * .93, l / 2 - tl - 4)]
    return lathe(o + [(0, l / 2)], 16)
@functools.lru_cache(None)
def big_nut(d): af, h = BOLT[d][1], .8 * d; return _hex_c(af, h) - cyl(d * 1.005, h + 2, 0, n=20).translate((0, 0, -1))
def _hex_c(af, h): p = [(af / math.sqrt(3) * math.cos(a), af / math.sqrt(3) * math.sin(a)) for a in np.arange(6) * pi / 3]; return hull([(x, y, z) for x, y in p for z in (h * .08, h * .92)] + [(x * .9, y * .9, z) for x, y in p for z in (0, h)])
def joint(A):
    z, t, n, d, rb = F0['z'], F0['t'], F0['n'], F0['d'], F0['bcd'] / 2
    hi = ring_L(True, F0, wall_at(z + 100)); lo = ring_L(True, F0, wall_at(z - 100))
    A.add('tp_bottom_ring_flange', hi, 'paint_white', T(0, 0, z), why='joint F0: can be seen, measured and pulled again', how='seamless rolled ring, turned, drilled on a rotary table')
    A.add('pile_top_ring_flange', lo, 'primer_red', T(0, 0, z) @ RX(180), why='takes the hammer, then the transition piece', how='seamless rolled ring, faces machined flat after welding')
    wt = 12; g = 2 * t + 2 * wt; l = 5 * math.ceil((g + 2 * .8 * d + 18 + d) / 5); st = d / 2 - 9                       # calculated as cad/support: one diameter of free thread for the puller
    pl = polar(n, rb, z); A.add('f0_stud_m80', big_stud(d, l), 'bolt_zinc', each(pl, T(0, 0, st - 8)), why='holds 415 MN m of tower on the pile, pulled to 3041 kN', how='turned, threads rolled after heat treatment')
    A.add('f0_washer', lathe([(d / 2 + 1, 0), (BOLT[80][3] / 2, 0), (BOLT[80][3] / 2, wt), (d / 2 + 1, wt)], 24), 'bolt_zinc', each(pl, T(0, 0, t)) + each(pl, T(0, 0, -t - wt)))
    A.add('f0_nut', big_nut(80), 'bolt_zinc', each(pl, T(0, 0, t + wt)) + each(pl, T(0, 0, -t - wt - .8 * d))); af = BOLT[80][1]
    stripe = join(box(af * .5, 9, 1.4, 0).translate((d / 2 + af * .06, 0, .8 * d + .5)), box(1.4, 9, .8 * d, 0).translate((af / 2 + 1.0, 0, .4 * d)), box(16, 9, 1.4, 0).translate((af / 2 + 8, 0, .6)))
    a = rng.uniform(-3, 3, n); A.add('f0_torque_stripe', mv(stripe, T(0, 0, 0)), 'marking_red', [m @ T(0, 0, t + wt) @ RZ(90 + float(q)) for m, q in zip(pl, a)] + [m @ T(0, 0, -t - wt) @ RX(180) @ RZ(90 + float(q)) for m, q in zip(pl, a)], why='shows at a glance if a nut has moved')
    A.add('f0_stud_cap', lathe([(d / 2 + 4, 0), (d / 2 + 9, 0), (d / 2 + 9, 70), (d / 2 - 6, 96), (0, 100), (0, 95), (d / 2 - 9, 91), (d / 2 + 4, 68)], 20), 'plastic_yellow', each(pl[::1], T(0, 0, t + wt + .8 * d + 3))[: int(n * .72)], why='grease cap, the last quarter is off for this year\'s check')
    A.add('f0_shim', mv(extrude(common_ring(4560, R - 4, 0, 16), .7), T(0, 0, z - .35)), 'stainless', [RZ(33), RZ(214)], why='gap over 0.34 mm is filled, or the studs wear out')
    for k in range(n): A.add('f0_bolt_number', text(str(k + 1), 40, .8), 'plastic_black', T(0, 0, z + t) @ P(360 * k / n + float(rng.uniform(-.1, .1)), F0['id'] / 2 + 88) @ RZ(90 + float(rng.uniform(-6, 6))), why='written by hand on every one when it was pulled')
    A.add('f0_outer_sealant', lathe([(R, -14), (R + 9, -8), (R + 12, 0), (R + 9, 8), (R, 14)], 144), 'rubber', T(0, 0, z), why='keeps salt air out of the joint')
    strap = join(pipe(spline([(0, 0, -330), (-60, 0, -240), (-150, 0, 0), (-60, 0, 240), (0, 0, 330)], 20), 22, r=0))
    es = polar(6, F0['id'] / 2 - 40, z, 11); A.add('f0_earth_lead', strap, 'cable_earth', es, why='lightning and leakage current pass the joint without the bolts')
    lugp = join(box(8, 45, 80, 2).translate((0, 0, 0)), cyl(26, 50, 2, n=16).translate((0, 0, 26))); A.add('f0_earth_lug', lugp, 'copper_tinned', each(es, T(4, 0, 340)) + each(es, T(4, 0, -340) @ RX(180)))
    A.add('f0_earth_boss', join(box(90, 60, 60, 6).translate((60, 0, 0)), mv(bolt(16, 20), T(4, 0, 0) @ RY(-90))), 'stainless', each(es, T(6, 0, 370)) + each(es, T(6, 0, -370)))
def common_ring(ri, ro, a0, a1, n=24):
    a = np.radians(np.linspace(a0, a1, n)); return np.r_[np.c_[ro * np.cos(a), ro * np.sin(a)], np.c_[ri * np.cos(a), ri * np.sin(a)][::-1]]


# ------------------------------------------------------------------ general helpers for the outside
def polar_solid(prof, n):
    """a ring whose section changes round the axis: prof(angle in radians) gives a closed outline (r, z), always with the same number of points"""
    a = np.arange(n) * 2 * pi / n; Q = np.array([prof(t) for t in a]); m = Q.shape[1]; V = np.stack([Q[..., 0] * np.cos(a)[:, None], Q[..., 0] * np.sin(a)[:, None], Q[..., 1]], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(n), np.arange(m), indexing='ij'); p, q, s, t = i * m + j, i * m + (j + 1) % m, ((i + 1) % n) * m + j, ((i + 1) % n) * m + (j + 1) % m
    f = np.concatenate([np.stack([p, s, t], -1).reshape(-1, 3), np.stack([p, t, q], -1).reshape(-1, 3)]); s = Manifold(_mesh(V, f)); return s if s.volume() > 0 else Manifold(_mesh(V, f[:, ::-1]))
def _mesh(v, f):
    from manifold3d import Mesh; return Mesh(vert_properties=np.asarray(v, np.float32), tri_verts=np.asarray(f, np.uint32))
def waves(seed, k=5, lo=2, hi=9):
    g = np.random.default_rng(seed); c = [(int(g.integers(lo, hi)), g.uniform(0, 6.28), g.uniform(.5, 1) / k * 1.6) for _ in range(k)]; return lambda a: sum(w * np.sin(n * a + p) for n, p, w in c)
def rust_run(w, h, seed=0):
    """a stain that starts wide at an edge and runs down in fingers"""
    g = np.random.default_rng(seed); n = 9; x = np.linspace(-w / 2, w / 2, n); low = [-h * g.uniform(.15, 1) * (1 - .6 * abs(2 * v / w)) for v in x]; o = [(-w / 2, 0), (w / 2, 0)]
    for v, l in zip(x[::-1], low[::-1]): o += [(v + w * .035, l * .55), (v + w * .008, l), (v - w * .008, l), (v - w * .035, l * .55)]
    return poly(o).offset(1.5, JoinType.Round, 2, 8)
def tongue(w, lo, hi, seed, n=34, end=.12):
    """a long upright patch with torn sides and fingers at both ends"""
    g = np.random.default_rng(seed); t = np.linspace(0, 1, n); e = np.minimum(1, np.minimum(t, 1 - t) * 6 + end); k = lambda: w / 2 * e * (.78 + .22 * np.sin(t * 9 + g.uniform(0, 6)) + g.normal(0, .10, n)); z = lo + (hi - lo) * t; l, r = np.maximum(k(), w * .03), np.maximum(k(), w * .03); return CrossSection.non_zero(np.r_[np.c_[r, z], np.c_[-l, z][::-1]])
def rail(A, pts, prefix='rail', h=1100, step=1300, toe=True, mat='paint_yellow', side=0, kn=(.36, .68), posts=None):
    """railing: tube 48 on top, two knee rails, toe board, posts with a foot shoe and two bolts. pts: foot points"""
    p = np.asarray(pts, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; n = max(2, int(math.ceil(s[-1] / step)) + 1); at = np.linspace(0, s[-1], n)
    if len(p) <= 5: at = np.unique(np.r_[np.concatenate([np.linspace(a, b, max(2, int(math.ceil((b - a) / step)) + 1)) for a, b in zip(s, s[1:])]), s])
    q = np.c_[[np.interp(at, s, p[:, i]) for i in range(3)]].T; d = np.c_[[np.interp(np.minimum(at + 5, s[-1]), s, p[:, i]) - np.interp(np.maximum(at - 5, 0), s, p[:, i]) for i in range(3)]].T; pl = [T(*x) @ RZ(math.degrees(math.atan2(v[1], v[0]))) for x, v in zip(q, d)]
    r = 0 if len(p) > 5 else 70
    A.add(prefix + '_post', _post(h), mat, pl); A.add(prefix + '_top_tube', pipe(p + [0, 0, h], 48.3, r=r, n=10), mat)
    A.add(prefix + '_post_shoe', _shoe(), 'galvanised', pl)
    for i, k in enumerate(kn): A.add(prefix + '_knee_tube', pipe(p + [0, 0, h * k], 33.7, r=r and 50, n=8), mat)
    if toe: A.add(prefix + '_toe_board', sweep([(0, -3), (100, -3), (100, 3), (0, 3)], p + [0, 0, 12], up=(0, 0, 1)), mat)
@functools.lru_cache(None)
def _post(h): return cyl(48.3, h - 20, 1, n=12)
@functools.lru_cache(None)
def _shoe(): return join(box(150, 90, 10, 1, True), lathe([(24.5, 8), (31, 8), (31, 74), (24.5, 74)], 16), *[_hx(12, 7.5).translate((x, 0, 10)) for x in (-56, 56)], mv(_hx(10, 6), T(0, 31, 46) @ RX(-90)))
def sector_grating(r0, r1, a0, a1, h=40, p=44, holes=None, t=3.5):
    """welded bar grating cut to a sector, bars along the middle radius, top at z=0"""
    am = (a0 + a1) / 2; hw = r1 * math.sin(math.radians((a1 - a0) / 2)); out = poly(common_ring(r0, r1, a0 - am, a1 - am, 9)); out = out - holes if holes is not None else out; inner = out.offset(-4, JoinType.Miter)
    b = CrossSection.batch_boolean([rect(r1 - r0 + 400, t).translate(((r0 + r1) / 2, y)) for y in np.arange(-hw + p * .6, hw, p)], OpType.Add) ^ out; c = CrossSection.batch_boolean([rect(6, 2 * hw + 50).translate((x, 0)) for x in np.arange(r0 + 60, r1, 120)], OpType.Add) ^ out
    return join(Manifold.extrude(b, h).translate((0, 0, -h)), Manifold.extrude(c, 6).translate((0, 0, -6.6)), Manifold.extrude(out - inner, h).translate((0, 0, -h))).rotate((0, 0, am))
def tread_plate(outline, t=8, pitch=62):
    """tear plate: a real plate with raised lozenges on top (top of the plate at z=0)"""
    o = poly(outline); x0, y0, x1, y1 = o.bounds(); z = CrossSection.hull_points([(-14, 0), (0, 3.6), (14, 0), (0, -3.6)]); inn = o.offset(-20, JoinType.Miter); L_ = []
    for i, x in enumerate(np.arange(x0 + 20, x1, pitch / 2)):
        for j, y in enumerate(np.arange(y0 + 20 + (i % 2) * pitch / 2, y1, pitch)): L_.append(z.rotate(45 if (i + j) % 2 else -45).translate((x, y)))
    k = CrossSection.batch_boolean(L_, OpType.Add); return join(Manifold.extrude(o, t).translate((0, 0, -t)), Manifold.extrude(k ^ inn, 2.2).translate((0, 0, -.7)))


# ------------------------------------------------------------------ transition piece: cans, coat, skirt, letters, wear
def jt_path(): return bends([(JT.ri, 0, AIR + 90), (JT.ri, 0, 11830), (JT.r, 0, 10030), (JT.r, 0, -25800), (JT.r + 2150, 0, -26803)], [JT.bend, JT.bend, 3500], 10)
def tp(A):
    neck = 100; z0, z1 = F0['z'] + F0['t'] + neck, DECK - F1['t'] - neck; b = [z0, (z0 + 10000) / 2, 10000, (10000 + z1) / 2, z1]; hole = at_all(pipe(jt_path()[:26], JT.od + 6, r=0, n=24), [P(a) for a in JT.az])
    for lo, hi in zip(b, b[1:]):
        t = wall_at((lo + hi) / 2); s = ring(2 * R, 2 * (R - t), hi - lo - 1.5, 3, 180).translate((0, 0, lo + .7)); s = s - hole if lo < 10950 < hi else s
        A.add('tp_can', s, 'paint_white', why='transition piece shell, 61 and 59.5 mm plate', how='plasma cut, rolled, submerged arc welded, blasted, sprayed')
        k = int(lo / 1000) * 47 % 180; k += 12 if lo > 9900 else 0; A.add('tp_long_seam_inside', seam_line(hi - lo - 40), 'weld', [P(a, R - t, lo + 20) @ RZ(180) for a in (k, k + 180)]); A.add('tp_long_seam', seam_line(hi - lo - 40, h=7), 'paint_yellow', [P(a, R, lo + 20) for a in (k, k + 180)])
    A.add('tp_ring_weld_inside', seam(R - 60.5, inside=True), 'weld', [T(0, 0, z) for z in b]); A.add('tp_ring_weld', seam(R, 40, 7), 'paint_yellow', [T(0, 0, z) for z in b[1:]])
    A.add('tp_top_ring_flange', ring_L(True, F1, wall_at(DECK - 100)), 'paint_white', T(0, 0, DECK) @ RX(180), why='the tower stands on this face; the tower brings the studs', how='seamless rolled ring, turned, drilled')
    coat = ring(2 * R + 6, 2 * R + .2, DECK - 6 - (SK.z1 + 260), .8, 180).translate((0, 0, SK.z1 + 260)); A.add('tp_yellow_coat', coat - hole, 'paint_yellow', why='seen from the sea by day, RAL 1023, 0.6 mm glass flake epoxy drawn 3 mm thick', how='sprayed in three coats')
def skirt(A):
    z0, z1, a, b = SK.z0, SK.z1, R + SK.gap, SK_R; s = lathe([(a, z0), (b - 3, z0), (b, z0 + 3), (b, z1), (R + 3, z1 + 250), (R + 3, z1 + 215), (a, z1 - 25)], 180)
    ports = polar(4, b - 40, 5000, 10); s = s - at_all(cyl(300, 200, 0, n=32).rotate((0, 90, 0)).translate((-80, 0, 0)), ports); A.add('tp_skirt', s, 'paint_yellow', why='hangs 8 m over the joint and keeps the sea out of it', how='25 mm plate, rolled, welded to the shell above the flange')
    A.add('skirt_ring_weld', seam(b, 36, 6), 'paint_yellow', [T(0, 0, z) for z in (-80, 2840)]); A.add('skirt_top_weld', seam(R + 6, 60, 12), 'paint_yellow', T(0, 0, z1 + 252)); A.add('skirt_long_seam', seam_line(2840, h=6), 'paint_yellow', [P(q, b, z) for q, z in ((25, -2970), (205, -2970), (72, -40), (252, -40), (25, 2880), (205, 2880))])
    A.add('skirt_inspection_cover', join(cyl(420, 14, 3, n=40), *[mv(_hx(20, 12.5), T(185 * math.cos(q), 185 * math.sin(q), 14)) for q in np.arange(12) * pi / 6], pipe([(-60, 0, 10), (-60, 0, 60), (60, 0, 60), (60, 0, 10)], 14, r=18)), 'paint_yellow', [P(q, b, 5000) @ RY(90) @ RZ(90) for q in (10, 100 + 0, 190, 280)][:4], why='look at the joint without lifting anything')
    A.add('skirt_cover_gasket', ring(420, 300, 5, 1, 40), 'rubber', [P(q, b - 5, 5000) @ RY(90) for q in (10, 100, 190, 280)])
    lip = lathe([(a, 0), (a, 220), (a - 18, 220), (a - 22, 130), (R + 26, 84), (R + 1, 30), (R - 0 + 1, 8), (R + 34, 30), (a - 24, 76), (a - 20, 0)], 144); A.add('skirt_lip_seal', lip, 'rubber', [T(0, 0, z0 + 90), T(0, 0, z0 + 520)], why='two lips against the pile: breathing sea water kills a joint', how='moulded EPDM, vulcanised to a ring')
    A.add('skirt_seal_clamp_bar', extrude(common_ring(a - 28, a - 18, -8.6, 8.6, 9), 60), 'stainless', [RZ(20 * i) @ T(0, 0, z0 + 90 + 150) for i in range(18)] + [RZ(20 * i) @ T(0, 0, z0 + 520 + 150) for i in range(18)]); A.add('skirt_seal_bolt', join(_hx(16, 10), cyl(16, 48, 1, n=8).translate((0, 0, -46))), 'stainless', [P(5 * i, b, z) @ RY(90) for i in range(72) for z in (z0 + 270, z0 + 700)])
    A.add('skirt_centring_block', join(box(110, 260, 300, 14), box(16, 300, 340, 3).translate((60, 0, 0))), 'rubber', polar(16, R + 58, 1500, 11.25) , why='centres the skirt while the transition piece comes down')
    A.add('skirt_vent_pipe', join(pipe([(a - 30, 0, 0), (b + 90, 0, 0), (b + 90, 0, 160)], 60, 5, r=70), ring(150, 60, 14).rotate((0, 90, 0)).translate((b, 0, 0))), 'stainless', [P(q, 0, 5400) for q in (60, 240)])
    A.add('skirt_lifting_lug', lug(230, 30, 70), 'paint_yellow', [P(q, R + 80, z1 + 180) for q in (45, 135, 225, 315)])
def letters(A):
    for q in (45, 165, 255): A.add('number_letters', wrap(text('A01', 1750, 1.4), R + 3.1, 200), 'plastic_black', P(q, 0, 9300), why='the turbine is called by this name on the radio', how='sprayed through a stencil')
    A.add('number_retro_strip', wrap(plate(3900, 90, 1.3), R + 3.1), 'marking_white', [P(q, 0, z) for q in (45, 165, 255) for z in (8150, 10450)], why='shines back in a torch or search light')
def wear(A):
    """chips to grey primer and rusting steel, runs from edges, droppings, repairs, salt. Thin solids on the coat, denser where boats and shackles hit"""
    g = np.random.default_rng(4)
    for i in range(64):
        sk = i % 3 != 0; rad = SK_R if sk else R + 3; q = LAND + float(g.normal(0, 12)) if i % 4 else float(g.uniform(0, 360)); z = float(g.uniform(700, 5400) if sk else g.uniform(6200, 13800)); w = float(g.uniform(45, 170)); h = w * float(g.uniform(.7, 1.7))
        A.add('coat_chip_primer', wrap(extrude(blob(w, h, 20, .30, i), 1.0), rad + .1, 60), 'paint_grey', P(q, 0, z), why='knocked by shackles and boat hooks down to the primer')
        if i % 5 < 3: A.add('coat_chip_rust', wrap(extrude(blob(w * .55, h * .5, 16, .35, 200 + i), 1.6), rad + .1, 60).translate((0, 0, float(g.uniform(-.1, .1)) * h)), 'rust', P(q, 0, z)); A.add('coat_chip_run', wrap(extrude(rust_run(w * .32, h * float(g.uniform(1.0, 3.4)), 300 + i), .9), rad + .1, 90), 'rust', P(q, 0, z - h * .1))
    for i in range(20):                                                                     # from the strut doublers and brackets
        for z, w, h in ((12890, 70, 1100), (14600, 90, 800)): A.add('rust_run', wrap(extrude(rust_run(w * float(g.uniform(.3, 1.2)), h * float(g.uniform(.3, 1.3)), i + int(z)), .9), R + 3.1), 'rust', P(B0 + 18 * i + float(g.uniform(-1.6, 1.6)), 0, z))
    for i in range(30): A.add('rust_run_skirt', wrap(extrude(rust_run(float(g.uniform(18, 80)), float(g.uniform(200, 1700)), 60 + i), .9), SK_R + .1), 'rust', P(float(g.uniform(0, 360)), 0, (SK.z1 - 22, 2820, 3420)[i % 3]))
    for i in range(30): A.add('bird_dropping', wrap(extrude(rust_run(float(g.uniform(14, 50)), float(g.uniform(150, 1100)), 100 + i), 1.1), R + 3.1), 'marking_white', P(float(g.uniform(0, 360)), 0, float(g.uniform(11000, 14300))))
    s0, s1 = strut_line(); d = s1 - s0
    for i in range(20):
        for k in range(1 + i % 3): u = float(g.uniform(.25, .9)); A.add('strut_dropping', wrap(extrude(blob(float(g.uniform(40, 90)), float(g.uniform(120, 560)), 18, .32, 500 + 7 * i + k), 1.2), 84.2, 40), 'marking_white', loc(B0 + 18 * i) @ aim(s0 + d * u, d) @ RZ(90 + float(g.uniform(-16, 16))), why='gulls sit on the ring beam above')
    for i in range(9): w, h = float(g.uniform(350, 1100)), float(g.uniform(300, 900)); A.add('coat_repair_patch', wrap(extrude(rect(w, h, 40).offset(0), .7), R + 3.1), 'plastic_yellow', P(float(g.uniform(0, 360)), 0, float(g.uniform(6500, 13200))), why='touched up by rope workers, the yellow never matches')
    for i in range(3): A.add('salt_line', wrap(extrude(poly([(x, 9 * math.sin(x / 170 + i) + 6 * math.sin(x / 61)) for x in np.linspace(-15000, 15000, 220)] + [(x, 13 + 9 * math.sin(x / 170 + i) + 6 * math.sin(x / 47)) for x in np.linspace(15000, -15000, 220)]), .8), SK_R + .1, 400), 'marking_white', P(120 * i, 0, 1500 + 260 * i), why='mark of the water level: dried spray above the tide')
def marks(A):
    """painted on: compass, heights; welded on: pad eyes, earth bosses, plates"""
    comp = lambda az: (45 - az) % 360                                                       # downwind, x, is north east: wind from the south west (a)
    for i in range(24):
        az = 15 * i; c = comp(az); n = {0: 'N', 45: 'NE', 90: 'E', 135: 'SE', 180: 'S', 225: 'SW', 270: 'W', 315: 'NW'}.get(c, f'{c:03d}'); A.add('compass_letter', wrap(text(n, 330 if not n[0].isdigit() else 190, 1.2), R + 3.1), 'plastic_black', P(az, 0, 12560), why='a boat asks for the lee side by its compass name'); A.add('compass_tick', wrap(plate(24, 130, 1.2), R + 3.1), 'plastic_black', P(az, 0, 12270))
    for q in (LAND + 21, 150):
        for z in range(7, 14): A.add('height_number', wrap(text(str(z), 260, 1.2), R + 3.1), 'plastic_black', P(q, 0, z * 1000)); A.add('height_bar', wrap(plate(420, 45, 1.2), R + 3.1), 'plastic_black', P(q, 0, z * 1000 - 500))
    A.add('rope_access_pad_eye', (extrude(CrossSection.hull_points([(0, -60), (0, 60), (50, 45), (75, 20), (75, -20), (50, -45)]) - circle(34, 12).translate((42, 0)), 16)).translate((0, 0, -8)).rotate((90, 0, 0)), 'paint_yellow', [P(15 * i + 4, R + 2, z) for i in range(24) for z in (14250, 6350)], why='rope workers hang here to paint'); eb = join(cyl(60, 40, 3, n=20), _hx(16, 10).translate((0, 0, 40)))
    A.add('earth_boss', eb, 'stainless', [P(B0 + 18 * i + 3, R + 1, 14560) @ RY(90) for i in range(0, 20, 2)]); A.add('deck_earth_lead', pipe(spline([(R + 46, 0, 14560), (R + 120, 0, 14500), (R + 200, -90, 14650), (R + 260, -240, 14800), (R + 300, -270, 14850)], 18), 18, r=0, n=8), 'cable_earth', [loc(B0 + 18 * i + 3) for i in range(0, 20, 2)], why='ties deck and shell together for lightning')
    for q in (LAND - 20, 100): A.add('type_plate', wrap(plate(700, 480, 4, r=15), R + 3), 'data_plate', P(q, 0, 7400)); A.add('type_plate_text', wrap(join(*[text(t, 54, 1).translate((0, y, 4)) for t, y in (('A01  15 MW', 150), ('TP 142 T', 60), ('F0 M80 X 156', -30), ('S355 ML', -120))]), R + 3), 'plastic_black', P(q, 0, 7400))
def strut_line(): return np.array([R + 10, 0, 13060.]), np.array([R + 1900, 0, DECK - 40 - 240 - 6.])


# ------------------------------------------------------------------ main platform
BAY, B0 = 18, DAV                                     # 20 radial brackets, one of them under the davit
HATCH = B0 - BAY / 2                                  # boat ladder comes up here
RIM = RP - 95                                         # outside of the ring beam
def platform(A):
    br = [B0 + BAY * i for i in range(20)]; h = 240; zb = DECK - 40 - h / 2; l = RIM - 85 - R - 20
    A.add('platform_bracket_beam', cut(ibeam(l, h, 200, 15, 10), at_all(cyl(70, 40, 0, n=20).rotate((90, 0, 0)).translate((0, 20, 0)), [T(x, 0, 0) for x in (-700, 0, 700)])).translate((R + 20 + l / 2, 0, zb)), 'galvanised', [loc(q) for q in br], why='carries the deck, one every 18 degrees', how='rolled section, cut, drilled, dipped in zinc')
    A.add('platform_bracket_end_plate', join(box(20, 260, 300, 2).translate((R + 12, 0, zb)), *[mv(_hx(24, 15), T(R + 22, y, zb + z) @ RY(90)) for y in (-105, 105) for z in (-95, 0, 95)]), 'galvanised', [loc(q) for q in br])
    A.add('platform_doubler_plate', wrap(plate(420, 330, 10, r=40), R + 3), 'paint_yellow', [P(q, 0, zb - 10) for q in br] + [P(q, 0, 13060) for q in br], why='spreads the load into the shell')
    s0, s1 = strut_line(); d = s1 - s0
    A.add('platform_strut', pipe([s0, s1], 168.3, 10, r=0, n=20), 'paint_yellow', [loc(q) for q in br], how='tube, ends coped on a pipe cutter'); A.add('platform_strut_weld', node_weld(s0 + d * .008, d, 180, 14), 'paint_yellow', [loc(q) for q in br])
    A.add('platform_strut_head', join(box(420, 150, 12, 1).translate((s1[0], 0, s1[2] + 4)), extrude(poly([(-150, 0), (170, 0), (60, -230), (-60, -230)]), 14).translate((0, 0, -7)).rotate((90, 0, 0)).translate((s1[0], 0, s1[2])), *[mv(_hx(20, 12), T(s1[0] + x, y, s1[2] - 2) @ RX(180)) for x in (-170, 170) for y in (-52, 52)]), 'galvanised', [loc(q) for q in br])
    ch = poly([(RIM - 85, 0), (RIM, 0), (RIM, 280), (RIM - 85, 280), (RIM - 85, 266), (RIM - 9, 266), (RIM - 9, 14), (RIM - 85, 14)]); seg = CrossSection.revolve(ch, 220, BAY - .06).translate((0, 0, DECK - 290))
    A.add('platform_ring_beam', seg, 'galvanised', [RZ(q + .03) for q in br], how='channel rolled to 7.5 m radius'); A.add('platform_ring_splice', join(wrap(plate(300, 200, 12), RIM), *[mv(_hx(20, 12), RZ(a) @ T(RIM + 12, 0, z) @ RY(90)) for a in (-.85, -.45, .45, .85) for z in (-55, 55)]), 'galvanised', [P(q, 0, DECK - 150) for q in br])
    A.add('platform_inner_angle', CrossSection.revolve(poly([(R + 28, 0), (R + 108, 0), (R + 108, 8), (R + 36, 8), (R + 36, 70), (R + 28, 70)]), 220, BAY - 2.4).translate((0, 0, DECK - 112 + 0)), 'galvanised', [RZ(q + 1.2) for q in br])
    for rr in (R + 850, R + 1750):
        c = 2 * rr * math.sin(math.radians(BAY / 2)) * .985 - 40; A.add('platform_stringer', ibeam(c, 160, 82, 7.4, 5).rotate((0, 0, 90)).translate((rr * math.cos(math.radians(BAY / 2)), 0, DECK - 40 - 80)), 'galvanised', [loc(q + BAY / 2) for q in br]); A.add('platform_stringer_cleat', join(box(90, 8, 130, 1), *[mv(_hx(16, 10), T(x, 4, z) @ RX(-90)) for x in (-25, 25) for z in (-35, 35)]), 'galvanised', [loc(q + BAY / 2) @ T(rr * math.cos(math.radians(BAY / 2)) + 45, y * (c / 2 - 2), DECK - 120) @ RZ(0 if y > 0 else 180) for q in br for y in (-1, 1)])
    # deck: bays; the bay at the davit's right hand is plate for setting loads down, one bay has the ladder hatch
    rm = R + 1290; hb = lambda q: abs((q + BAY / 2 - HATCH + 180) % 360 - 180) < 1; pb = lambda q: abs((q - B0 + 180) % 360 - 180) < 1 or abs((q - BAY - B0 + 180) % 360 - 180) < 1
    g = .22; std = [q for q in br if not hb(q) and not pb(q)]; q0 = [RZ(q) for q in std]
    A.add('deck_grating_inner', sector_grating(R + 40, rm - 5, g, BAY - g), 'galvanised', [m @ T(0, 0, DECK) for m in q0], why='water and wind go through, boots do not', how='bars and twisted rods forged together, dipped in zinc')
    A.add('deck_grating_outer', sector_grating(rm + 5, RIM - 4, g, BAY - g), 'galvanised', [m @ T(0, 0, DECK) for m in q0])
    hole = rect(800, 800, 20).translate((R + 640, 0)); A.add('deck_grating_hatch_bay', sector_grating(R + 40, rm - 5, g - 9, 9 - g, holes=hole), 'galvanised', P(HATCH, 0, DECK)); A.add('deck_grating_outer', sector_grating(rm + 5, RIM - 4, g, BAY - g), 'galvanised', RZ(HATCH - 9) @ T(0, 0, DECK))
    A.add('deck_laydown_plate', tread_plate(common_ring(R + 40, RIM - 4, g, BAY - g, 13), 10, 80), 'paint_deck', [RZ(q) @ T(0, 0, DECK) for q in br if pb(q)], why='loads are set down here, oil does not run through')
    clip = join(box(60, 34, 4, .5).translate((0, 0, 3)), box(12, 34, 34, .5).translate((0, 0, -15)), _hx(10, 6.4).translate((0, 0, 5))); A.add('grating_clip', clip, 'stainless', [RZ(q + a) @ T(r, 0, DECK) for q in std for a in (.9, BAY - .9) for r in (R + 160, R + 1180, R + 1420, RIM - 160)], why='grating that lifts in a storm falls on a boat')
    # hatch over the ladder
    with A.inside(P(HATCH, R + 640, DECK)):
        A.add('ladder_hatch_frame', extrude(rect(880, 880, 20) - rect(800, 800, 12), 60).translate((0, 0, -46)), 'paint_yellow'); A.add('ladder_hatch_lid', join(tread_plate(rect(860, 860, 16), 5, 62), *[Manifold.cube((800, 6, 40), True).translate((0, y, -24)) for y in (-250, 0, 250)]), 'alu_tread', T(400, 0, 26) @ RY(-68 + 180) @ RX(180) @ T(-420, 0, 0) @ T(0, 0, 0) if False else T(430, 0, 26) @ RY(72) @ T(-430, 0, 0), why='lies shut when nobody climbs')
        A.add('hatch_hinge', join(cyl(22, 120, 2, n=16).rotate((90, 0, 0)).translate((0, 60, 0)), box(70, 110, 6, 1).translate((36, 0, -8))), 'stainless', [T(436, y, 24) for y in (-300, 300)]); A.add('hatch_gas_strut', join(pipe([(0, 0, 0), (120, 0, 190)], 28, r=0), pipe([(100, 0, 158), (215, 0, 340)], 12, r=0)), 'stainless', [T(150, y, 30) for y in (-415, 415)])
    # drains of the plated bays
    A.add('deck_drain_grid', join(ring(170, 130, 10, 1), *[Manifold.cube((134, 7, 8), True).translate((0, y, 4)) for y in range(-50, 51, 20)]), 'stainless', [P(B0 + 9 + 18 * i, RIM - 260, DECK - 5) for i in (0, 1)]); pth = [(RIM - 260, 0, DECK - 20), (RIM - 260, 0, DECK - 420), (R + 120, 0, DECK - 900), (R + 120, 0, 9000)]
    for q in (B0 + 5.2, B0 + 9 + 18):
        with A.inside(loc(q)): A.run('deck_drain_pipe', [(x, 0, z) for x, _, z in pth], 88.9, 'stainless', clamp=1500, wall=3)
    # toe strip at the tower, rail with gates
    A.add('deck_gap_strip', lathe([(R + 8, 0), (R + 44, 0), (R + 44, 6), (R + 14, 6), (R + 10, 30), (R + 5, 30)], 180), 'rubber', T(0, 0, DECK), why='keeps dropped nuts out of the gap')
def deck_rail(A):
    rr = RIM - 45; arc = lambda a, b: np.c_[rr * np.cos(np.radians(np.linspace(a, b, 60))), rr * np.sin(np.radians(np.linspace(a, b, 60))), np.full(60, DECK)]; w = math.degrees(650 / rr); w2 = math.degrees(1000 / rr); lg = B0 + 27
    rail(A, arc(LAND + w, lg - w2), 'deck_rail'); rail(A, arc(lg + w2, LAND - w + 360), 'deck_rail')
    for q, hw, nm in ((LAND, 610, 'gangway_gate'), (lg, 960, 'loading_gate')):
        with A.inside(P(q, rr * math.cos(math.radians(w if hw < 700 else w2)), DECK)):
            n = 1 if hw < 700 else 2
            for k in range(n):
                m = np.eye(4) if n == 1 else RZ(180 * k); W_ = hw * 2 / n - 40; y0 = -hw + 20 if n == 1 else -hw + 20
                fr = join(pipe([(0, y0, 150), (0, y0, 1100), (0, y0 + W_, 1100), (0, y0 + W_, 150), (0, y0, 150)], 42.4, r=0, n=10), *[pipe([(0, y0, z), (0, y0 + W_, z)], 26.9, r=0, n=8) for z in (390, 630, 870)]); A.add(nm, fr, 'paint_yellow', m, why='opens inwards only, falls shut by itself'); A.add('gate_hinge', join(cyl(60, 90, 3, n=16).translate((0, y0 - 28, -45)), box(20, 70, 50, 2).translate((0, y0 - 6, 0))), 'stainless', [m @ T(0, 0, z) for z in (260, 960)]); A.add('gate_spring', helix(34, 5, 9, 9, 10).translate((0, y0 - 28, 320)), 'stainless', m)
            A.add('gate_latch', join(box(40, 90, 120, 4), pipe([(-20, 0, 20), (-70, 0, 20), (-70, 0, 90)], 14, r=12)), 'stainless', T(-10, hw - 60, 1000)); inw, out = T(-26, 0, 620) @ RY(-90) @ RZ(-90), T(26, 0, 620) @ RY(90) @ RZ(90); A.add('gate_sign', plate(420, 300, 3, r=15), 'label_yellow', [inw, out])
            A.add('gate_sign_text', join(text('KEEP SHUT', 50, .8).translate((0, 60, 3)), text('FALL 15 M', 50, .8).translate((0, -40, 3))), 'plastic_black', inw); A.add('gate_sign_text', join(text('A01', 110, .8).translate((0, 60, 3)), text('4 PERSONS MAX', 34, .8).translate((0, -70, 3))), 'plastic_black', out)
    A.add('gangway_bumper', join(box(140, 1500, 220, 20), *[mv(_hx(24, 15), T(-72, y, 0) @ RY(-90)) for y in (-600, 0, 600)]), 'rubber', P(LAND, RIM + 82, DECK - 150), why='the gangway tip of the vessel leans here')
def stairs(A):
    """from the deck up to the door; the tower brings door and frame, its sill at z 17 000"""
    top = W.door['sill'] - 50; H_ = top - DECK; n = 10; rise = H_ / n; go = 235; xi, xo = R + 60, R + 1360
    with A.inside(P(DOOR, 0, 0)):
        A.add('door_landing_grating', grating(xo - xi - 20, 1500, 40, 41, 3.5), 'galvanised', T((xi + xo) / 2, 0, top)); fr = join(*[channel(1560, 160, 60, 8).rotate((0, 0, 90)).translate((x, 0, 0)) for x in (xi + 5, xo - 5)], *[ibeam(xo - xi - 60, 120, 64, 6, 5).translate(((xi + xo) / 2, y, 0)) for y in (-740, 0, 740)]); A.add('door_landing_frame', fr, 'galvanised', T(0, 0, top - 122))
        A.add('door_landing_post', join(rhs(H_ - 200, 100, 100, 6).rotate((0, 90, 0)), box(200, 200, 14, 2).translate((0, 0, -(H_ - 200) / 2 + 7)), *[_hx(16, 10).translate((x, y, -(H_ - 200) / 2 + 14)) for x in (-72, 72) for y in (-72, 72)]), 'galvanised', [T(xo - 60, y, DECK + (H_ - 200) / 2) for y in (-700, 700)]); A.add('door_landing_wall_bracket', join(box(16, 220, 220, 2).translate((8, 0, 0)), extrude(poly([(0, 0), (160, 0), (160, -40), (0, -200)]), 12).translate((0, 0, -6)).rotate((90, 0, 0)).translate((10, 0, 100))), 'galvanised', [T(R + 1, y, top - 300) for y in (-600, 600)])
        y0 = -760; run = go * n; xs = (xi + 260, xo - 40); a = math.degrees(math.atan2(H_ - rise, run - go))
        A.add('stair_stringer', mv(channel(math.hypot(run, H_), 200, 60, 8), T(0, y0 - run / 2, DECK + H_ / 2 - 60) @ RZ(90) @ RX(0) @ RY(-math.degrees(math.atan2(H_, run)))), 'galvanised', [T(xs[0], 0, 0), T(xs[1], 0, 0)], how='channel, drilled for the treads'); tr = join(grating(xs[1] - xs[0] - 12, go + 30, 32, 38, 3), box(xs[1] - xs[0] - 12, 34, 6, 1).translate((0, -(go + 30) / 2 + 17, 0)), *[box(6, go, 60, 1).translate((s_ * ((xs[1] - xs[0]) / 2 - 4), 0, -28)) for s_ in (1, -1)])
        A.add('stair_tread', tr, 'galvanised', [T(sum(xs) / 2, y0 - go * (n - i) + go / 2 + 10, DECK + rise * i) for i in range(1, n)]); A.add('stair_tread_bolt', mv(_hx(12, 7.5), RY(90)), 'stainless', [T(xs[1] + 31, y0 - go * (n - i) + go / 2 + 10 + y, DECK + rise * i - 28) for i in range(1, n) for y in (-80, 80)])
        for x in xs: rail(A, [(x, y0 - run + 40, DECK + 60), (x, y0, top)], 'stair_rail', 1000, 900, toe=False, kn=(.5,))
        rail(A, [(xs[1], y0 + 10, top), (xs[1] , 740, top), (R + 90, 740, top)], 'landing_rail')
        A.add('door_mat', join(plate(700, 480, 14, r=10), *[Manifold.cube((680, 8, 8), True).translate((0, y, 17)) for y in range(-210, 211, 30)]), 'rubber', T(R + 470, 0, top) @ RZ(90))
        A.add('landing_earth_lead', pipe(spline([(R + 30, 640, top - 60), (R + 60, 660, top - 400), (R + 40, 640, top - 900), (R + 20, 640, DECK + 60)], 20), 18, r=0), 'cable_earth')
def davit(A):
    """2 t davit crane (a), on the bracket at the davit azimuth. Column axis at local 0,0; jib along local x"""
    r = RIM - 640
    with A.inside(P(DAV, r, DECK)):
        A.add('davit_base_flange', cut(ring(860, 420, 32, 3), at_all(cyl(33, 40, 0, n=16).translate((0, 0, -2)), polar(16, 370))), 'paint_yellow'); A.add('davit_base_bolt', join(cap_nut(30), cyl(30, 90, 2, n=12).translate((0, 0, -89))), 'bolt_zinc', polar(16, 370, 32)); A.add('davit_base_stripe', box(60, 7, 1.2, 0), 'marking_red', polar(16, 385, 33, 0)); A.add('davit_under_ring', ring(860, 420, 30, 2), 'galvanised', T(0, 0, -72)); A.add('davit_pedestal', lathe([(230, 30), (254, 30), (254, 1500), (300, 1500), (300, 1530), (230, 1530)], 48), 'paint_yellow', how='tube with a turned head flange'); A.add('davit_gusset', extrude(poly([(252, 30), (360, 30), (360, 60), (270, 260), (252, 260)]), 14).translate((0, 0, -7)).rotate((90, 0, 0)), 'paint_yellow', polar(8, 0, 0, 22.5)); A.add('davit_pedestal_weld', torus(516, 18, 48), 'weld', T(0, 0, 34))
        A.add('davit_support_beam', ibeam(700, 200, 160, 14, 9), 'galvanised', [T(0, y, -172) @ RZ(90) for y in (0,)] + [T(-300, 0, -172) @ RZ(90), T(300, 0, -172) @ RZ(90)]); A.add('davit_ladder_rung', pipe([(250, -170, 0), (340, -170, 0), (340, 170, 0), (250, 170, 0)], 22, r=40), 'galvanised', [RZ(150) @ T(0, 0, z) for z in range(300, 1500, 280)])
        A.add('davit_slew_bearing', join(ring(620, 420, 46, 3), ring(600, 420, 40, 3).translate((0, 0, 50))), 'machined', T(0, 0, 1530)); A.add('davit_slew_bolt', _hx(16, 10), 'bolt_zinc', polar(24, 288, 1620, 0)); A.add('davit_slew_gear_motor', join(cyl(170, 260, 8), ring(210, 60, 30, 3).translate((0, 0, -20)), box(120, 90, 70, 6).translate((110, 0, 150))), 'paint_grey', T(-270, 240, 1330))
        with A.inside(RZ(48)):
            A.add('davit_column', join(lathe([(0, 0), (300, 0), (300, 25), (215, 40), (205, 900), (150, 1060), (0, 1060)], 40), box(520, 26, 420, 6).translate((120, 150, 800)), box(520, 26, 420, 6).translate((120, -150, 800))), 'paint_yellow', T(0, 0, 1626))
            piv = np.array([260, 0, 2560.]); el = 24; tip = piv + 4300 * np.array([math.cos(math.radians(el)), 0, math.sin(math.radians(el))]); m = T(*piv) @ RY(-el)
            hb = lambda x, b, h: [(x, sy * b / 2, sz * h / 2) for sy in (1, -1) for sz in (1, -1)]; A.add('davit_jib', join(hull(hb(-120, 250, 330) + hb(700, 250, 360)), hull(hb(700, 250, 360) + hb(4250, 130, 170)), cyl(190, 270, 4).rotate((90, 0, 0)).translate((0, 135, 0)), *[box(18, 262, 372, 2).translate((x, 0, 0)) for x in (700, 1200)]), 'paint_yellow', m, how='box welded from four plates'); A.add('davit_pivot_pin', join(cyl(80, 380, 4).rotate((90, 0, 0)).translate((0, 190, 0)), *[cyl(130, 12, 2).rotate((90, 0, 0)).translate((0, y, 0)) for y in (190, -178)]), 'machined', T(*piv))
            c0, c1 = np.array([330, 0, 1880.]), piv + mv3(RY(-el), (1100, 0, -190)); u = (c1 - c0) / np.linalg.norm(c1 - c0); mid = c0 + u * 760; A.add('davit_luffing_cylinder', join(pipe([c0, mid], 120, r=0, n=24), pipe([mid - u * 30, mid + u * 12], 140, r=0, n=24), pipe([c0 - u * 10, c0 + u * 50], 136, r=0, n=24)), 'paint_dark'); A.add('davit_cylinder_rod', pipe([mid, c1], 70, r=0, n=24), 'ground'); A.add('davit_cylinder_eye', join(ring(150, 60, 70, 4).translate((0, 0, -35)), cyl(58, 240, 3).translate((0, 0, -120))), 'machined', [T(*c0) @ RX(90), T(*c1) @ RX(90)]); A.add('davit_cylinder_bracket', extrude(poly([(-250, -130), (60, -90), (90, 0), (60, 80), (-250, 130)]), 20).translate((0, 0, -10)).rotate((90, 0, 0)), 'paint_yellow', [T(c0[0], y, c0[2]) for y in (60, -60)])
            # winch on the back of the column
            w = T(-430, 0, 2160); A.add('davit_winch_drum', lathe([(0, -170), (190, -170), (190, -155), (118, -155)] + [(112 + 6 * math.cos(t), -150 + 300 * t / (2 * pi * 20)) for t in np.linspace(0, 40 * pi, 160)] + [(118, 155), (190, 155), (190, 170), (0, 170)], 32), 'galvanised', w @ RX(90)); A.add('davit_winch_rope_layer', join(*[torus(248, 13, 28).translate((0, 0, z)) for z in np.arange(-140, 40, 14.5)]), 'steel_worn', w @ RX(90)); A.add('davit_winch_frame', join(*[extrude(rect(420, 440, 40) - circle(90), 14).rotate((90, 0, 0)).translate((0, y, 0)) for y in (195, -181)], box(300, 380, 18, 2).translate((60, 0, -220))), 'paint_yellow', w); A.add('davit_winch_motor', join(cyl(200, 330, 8), *[ring(232, 190, 6, .5, 32).translate((0, 0, z)) for z in range(60, 300, 18)], box(130, 110, 90, 8).translate((130, 0, 160)), ring(260, 100, 24, 2).translate((0, 0, -8))), 'paint_blue', w @ T(0, 200, 0) @ RX(-90)); A.add('davit_winch_gearbox', join(cyl(260, 130, 10), at_all(_hx(10, 6), polar(8, 110, 130))), 'paint_grey', w @ T(0, -196, 0) @ RX(90))
            sh = tip + np.array([60, 0, 40]); A.add('davit_head_sheave', lathe([(20, -22), (150, -22), (150, -16), (132, -6), (132, 6), (150, 16), (150, 22), (20, 22)], 40), 'machined', T(*sh) @ RX(90)); A.add('davit_head_cheek', extrude(CrossSection.hull_points([(-200, -80), (-200, 80), (60, 175), (60, -175), (165, 60), (165, -60)]), 12).rotate((90, 0, 0)), 'paint_yellow', [T(*sh) @ RY(-el) @ T(0, y, 0) for y in (44, -32)]); A.add('davit_head_pin', join(cyl(40, 120, 2).translate((0, 0, -60)), _hx(30, 18).translate((0, 0, 50))), 'machined', T(*sh) @ RX(90))
            hk = np.array([sh[0] + 145, 0, 1500.]); A.add('davit_rope', pipe([(-430, 0, 2284), tuple(sh + [-30, 0, 146]), tuple(sh + [100, 0, 105]), tuple(sh + [145, 0, 0]), tuple(hk + [0, 0, 280])], 13, r=0, n=8), 'steel_worn', why='13 mm wire, turn resistant')
            A.add('davit_hook_ball', join(lathe([(0, 0), (40, 0), (95, 60), (105, 130), (80, 200), (30, 250), (22, 290), (0, 290)], 32)), 'paint_orange', T(*hk)); t = np.linspace(-20, 250, 22); hp = np.c_[70 * np.cos(np.radians(t)), 0 * t, 70 * np.sin(np.radians(t)) * -1 - 150]; A.add('davit_hook', join(pipe(np.r_[[(0, 0, 10)], [(0, 0, -50)], [(-30, 0, -75)], hp[::-1][1:]], 34, r=0, n=12), box(8, 24, 110, 2).rotate((0, 24, 0)).translate((38, 0, -92))), 'paint_orange', T(*hk))
            A.add('davit_load_plate', join(plate(1180, 190, 3, r=20)), 'marking_white', m @ T(1900, -108, 0) @ RX(90) @ RZ(0)); A.add('davit_load_text', text('SWL 2 T  R 4.6 M', 76, 1), 'plastic_black', m @ T(1900, -111, 0) @ RX(90)); A.add('davit_jib_lamp', join(box(200, 120, 60, 10), box(170, 100, 8, 1).translate((0, 0, -32))), 'aluminium', m @ T(3300, 0, -150)); A.add('davit_jib_lamp_glass', box(160, 90, 8, 1), 'lamp', m @ T(3300, 0, -188))
            A.add('davit_hose', [pipe(spline([(-250, y, 1700), (60, y * 1.1, 1690), (240, y * .8, 1760), tuple(c0 + [40, y * .5, 60])], 26), 16, r=0) for y in (90, 130)], 'hose_black'); A.add('davit_jib_cable', pipe(spline([(-200, 150, 2100), (100, 180, 2500), tuple(piv + mv3(RY(-el), (500, 140, 60))), tuple(piv + mv3(RY(-el), (1900, 115, 40))), tuple(piv + mv3(RY(-el), (3250, 85, -40)))], 40), 12, r=0), 'cable_black')
        with A.inside(T(-560, -560, 0) @ RZ(200)):
            A.add('davit_power_unit', join(box(620, 420, 700, 12, True).translate((0, 0, 120)), box(560, 360, 40, 6, True).translate((0, 0, 820))), 'paint_grey'); A.add('davit_power_unit_feet', join(*[box(60, 440, 120, 3, True).translate((x, 0, 0)) for x in (-240, 240)]), 'galvanised'); A.add('davit_power_unit_door', join(box(560, 14, 620, 4).translate((0, 217, 470)), *[box(400, 8, 14, 2).translate((0, 226, z)) for z in range(260, 420, 30)], box(30, 26, 120, 5).translate((230, 232, 520))), 'paint_grey'); A.add('davit_pendant', join(box(80, 60, 220, 12), *[cyl(26, 16, 3, n=16).rotate((-90, 0, 0)).translate((0, 28, z)) for z in (-70, -25, 20, 65)]), 'plastic_yellow', T(-160, 262, 640)); A.add('davit_pendant_cable', cable([(-160, 262, 750), (-200, 330, 800), (-260, 300, 500), (-300, 240, 260), (-290, 205, 200)], 14, 26), 'cable_black')
def mv3(m, p): return (m[:3, :3] @ np.array(p, float))


# ------------------------------------------------------------------ boat landing: local frame at its azimuth, x outwards, y along the shell
BL = NS(x=R + 1450, y=900, od=457, z0=-1700, z1=7000, lad=R + 640, rest=8450)
def shell_x(y, z): r = SK_R if z < SK.z1 else R + 3; return math.sqrt(r * r - y * y)
def boat_landing(A):
    c = BL; lv = (-600, 1900, 4500, 6700)
    with A.inside(loc(LAND)):
        fe = bends([(shell_x(c.y, 0) - 10, 0, c.z0 - 500), (c.x, 0, c.z0 - 60), (c.x, 0, c.z1 + 60), (shell_x(c.y, 9000) - 10, 0, c.z1 + 560)], 620, 9)
        A.add('fender_tube', pipe(fe, c.od, 20, r=0, n=32), 'paint_yellow', [T(0, y, 0) for y in (-c.y, c.y)], why='the vessel pushes its bow against these two tubes while people step over', how='bent hot, coped, welded to doublers')
        for y in (-c.y, c.y):
            for i, z in enumerate(lv):
                a = np.array([shell_x(y, z) - 12, y, z]); b = np.array([c.x - 190, y, z]); A.add('fender_brace', pipe([a, b], 323.9, 16, r=0, n=24), 'paint_yellow'); A.add('fender_brace_weld', join(node_weld(a + [22, 0, 0], (1, 0, 0), 323, 16), node_weld(b - [30, 0, 0], (1, 0, 0), 323, 16)), 'paint_yellow')
                A.add('fender_doubler_plate', wrap(plate(560, 560, 16, r=90), shell_x(0, z)), 'paint_yellow', P(math.degrees(math.asin(y / shell_x(0, z))), 0, z))
                if i < 3:
                    a2 = np.array([shell_x(y, z) + 30, y, z + 190]); b2 = np.array([c.x - 200, y, lv[i + 1] - 190]); A.add('fender_diagonal', pipe([a2, b2], 168.3, 10, r=0, n=18), 'paint_yellow'); d = b2 - a2; A.add('fender_diagonal_weld', join(node_weld(a2 + d * .02, d, 172, 12), node_weld(b2 - d * .02, d, 172, 12)), 'paint_yellow')
        for z in (lv[0], lv[3]): A.add('fender_cross_tube', pipe([(c.x - 90, -c.y + 190, z), (c.x - 90, c.y - 190, z)], 219.1, 12.5, r=0, n=24), 'paint_yellow')
        rub = [T(c.x, y, 0) @ RZ(0) for y in (-c.y, c.y)]                                     # scraped to black where the vessel pushes
        for j, m in enumerate(rub):
            tall = lambda k, w, lo, hi, sd: wrap(extrude(tongue(w, lo, hi, sd, 44, .62), 1 + 1.1 * k), c.od / 2 + .1, 48)
            A.add('fender_scrape_brown_edge', tall(0, 330, -380, 5560, 40 + j), 'rust', m, why='brown rim where the coat lifts'); A.add('fender_scrape_bare', tall(1, 285, -350, 5380, 50 + j), 'steel_worn', m, why='yellow gone to bare steel on the side of the vessel only')
            for i in range(11): g = np.random.default_rng(300 + i + 40 * j); w, h = float(g.uniform(25, 95)), float(g.uniform(500, 2300)); A.add('fender_rubber_smear', wrap(extrude(tongue(w, -h / 2, h / 2, 300 + i + 40 * j, 22, .3), 3.2), c.od / 2 + .1, 48), 'rubber', m @ RZ(float(g.uniform(-28, 28))) @ T(0, 0, float(g.uniform(700, 4300))), why='black from the bow fender of the crew boat')
            for i in range(9): g = np.random.default_rng(700 + i + 40 * j); w = float(g.uniform(30, 90)); A.add('fender_chip', wrap(extrude(blob(w, w * 1.4, 16, .3, 700 + i + 40 * j), 1.2), c.od / 2 + .1, 40), 'paint_grey', m @ RZ(float(g.uniform(-70, 70))) @ T(0, 0, float(g.uniform(5400, 6900))))
        for y in (-1, 1): A.add('fender_wear_pad', join(*[box(46, 170, 880, 14).translate((0, 0, 940 * k)) for k in range(4)]), 'rubber', T(c.x - 40, y * (c.y + c.od / 2 + 18), 1100) @ RZ(90 * y) if False else T(c.x - 60, y * (c.y + c.od / 2 + 20), 1100) @ RZ(90 * y))
        # ladder from the water to the rest platform
        top = c.rest + 1150; n = int((top + 1700) / 2800); step = (top + 1700) / (n * 10); A.add('boat_ladder_section', boat_ladder(step * 10), 'galvanised', [T(c.lad, 0, -1700 + i * step * 10) for i in range(n)], why='square rungs on edge: a boot does not slip, a hand holds', how='square bar through drilled stiles, welded')
        zz = np.linspace(-1200, c.rest - 500, 7); A.add('boat_ladder_bracket', join(box(620 - (SK_R - R) + 10, 70, 14, 1).translate((-(620 - 155) / 2 - 2, 0, 0)), box(14, 90, 120, 1).translate((-6, 0, 0)), *[mv(_hx(16, 10), T(1, 0, z) @ RY(90)) for z in (-36, 36)]), 'galvanised', [T(c.lad - 24, y, z) for z in zz for y in (-262, 262)]); A.add('boat_ladder_joint_plate', join(plate(60, 260, 8).translate((0, 0, 0)), *[_hx(12, 7.5).translate((0, y, 8)) for y in (-95, -40, 40, 95)]), 'stainless', [T(c.lad, y * 251, -1700 + i * step * 10) @ RZ(0 if y > 0 else 180) @ RY(90) @ RX(90) @ RY(0) @ RX(-90) @ RY(0) if False else T(c.lad, y * 236, -1700 + i * step * 10) @ RX(-90 * y) for i in range(1, n) for y in (-1, 1)])
        A.add('fall_arrest_rail', join(extrude(rect(34, 22) - rect(24, 14).translate((0, 4)), top + 1500).translate((0, 0, -1500))), 'aluminium', T(c.lad + 46, 0, 0)); A.add('fall_arrest_rail_clip', box(26, 60, 40, 3), 'stainless', [T(c.lad + 24, 0, -1700 + step * 10 * i + step * 2.5 + 3 * step * k) for i in range(n) for k in range(3)])
        A.add('ladder_guard_tube', pipe([(c.lad + 40, 0, -900), (c.lad + 330, 0, -760), (c.lad + 330, 0, 6300), (c.lad + 40, 0, 6440)], 114.3, 8, r=230, n=20), 'paint_yellow', [T(0, y, 0) for y in (-430, 430)], why='bumper: keeps a boat that slipped off the tubes away from the climber'); A.add('ladder_guard_stay', pipe([(c.lad + 330, 0, 0), (c.lad + 60, 0, 0)], 60.3, 5, r=0, n=14), 'paint_yellow', [T(0, y, z) for y in (-430, 430) for z in (900, 2800, 4700)])
        # tide board
        A.add('tide_board', plate(300, 9000, 12, r=20), 'marking_white', T(shell_x(1500, 0) + 70, 1500, 1900) @ RZ(17) @ RY(90) @ RZ(90), why='marks of the water level, read from the boat'); tb = T(shell_x(1500, 0) + 83, 1500, 0) @ RZ(17) @ RY(90) @ RZ(90)
        for z in range(-2, 7): A.add('tide_board_figure', text(str(abs(z)), 200, 1.2), 'plastic_black', tb @ T(-40, z * 1000 + 100, 0))
        A.add('tide_board_tick', join(plate(80, 100, 1.2)), 'plastic_black', [tb @ T(105, z * 200 - 2500, 0) for z in range(0, 44)]); A.add('tide_board_bracket', box(90, 60, 40, 3), 'stainless', [T(shell_x(1500, 0) + 30, 1500, z) @ RZ(17) for z in (-2200, 0, 2200, 4400, 6000)])
    rest_platform(A)
@functools.lru_cache(None)
def boat_ladder(h):
    s = h / 10; return join(*[box(60, 16, h - 4, 1.5).translate((0, y, h / 2)) for y in (-222, 222)], *[box(25, 470, 25, 2).rotate((45, 0, 0)).translate((0, 0, s * (i + .5))) if False else mv(box(25, 470, 25, 2), T(0, 0, s * (i + .5)) @ RY(45)) for i in range(10)])
def rest_platform(A):
    c = BL; z = c.rest; x0, x1, y0, y1 = R + 90, R + 1560, -1150, 2250
    with A.inside(loc(LAND)):
        hole = rect(760, 700, 20).translate((c.lad + 30, 0)); out = poly([(x0, y0), (x1, y0), (x1, y1), (x0 - 330, y1), (x0 - 60, 900)]); out = out - circle(2 * R + 60, 180); gr = CrossSection.batch_boolean([rect(3000, 3.5).translate(((x0 + x1) / 2, y)) for y in np.arange(y0 + 25, y1, 41)] + [rect(6, y1 - y0).translate((x, (y0 + y1) / 2)) for x in np.arange(x0 - 300, x1, 100)], OpType.Add) ^ (out - hole); edge = (out - hole) - (out - hole).offset(-5, JoinType.Miter)
        A.add('rest_platform_grating', Manifold.extrude(gr + edge, 40), 'galvanised', T(0, 0, z - 40), why='nobody climbs more than 9 m without a rest')
        A.add('rest_platform_beam', join(*[ibeam(x1 - (R + 14), 160, 82, 7.4, 5).translate(((x1 + R + 14) / 2, y, 0)) for y in (y0 + 45, 560)], ibeam(x1 - (R - 300), 160, 82, 7.4, 5).translate(((x1 + R - 300) / 2, y1 - 45, 0)), ibeam(y1 - y0, 160, 82, 7.4, 5).rotate((0, 0, 90)).translate((x1 - 41, (y0 + y1) / 2, 0))), 'galvanised', T(0, 0, z - 40 - 82)); st = [[(R + 5, y, z - 1150), (R + 1150, y, z - 200)] for y in (y0 + 45, 560)] + [[(shell_x(y1 - 45, 9000), y1 - 45, z - 1150), (R + 1100, y1 - 45, z - 200)]]; A.add('rest_platform_strut', [pipe(q, 88.9, 6, r=0, n=16) for q in st], 'paint_yellow'); A.add('rest_platform_strut_weld', [node_weld(np.array(q[0]) + (np.array(q[1]) - np.array(q[0])) * .02, np.array(q[1]) - np.array(q[0]), 92, 10) for q in st], 'paint_yellow')
        rail(A, [(R + 130, y0 + 40, z), (x1 - 40, y0 + 40, z), (x1 - 40, y1 - 40, z), (shell_x(y1, 9000) + 120, y1 - 40, z)], 'rest_platform_rail', 1100, 1200)
        # fall arrest block over the lower ladder
        arm = pipe([(R + 5, 330, z + 2300), (c.lad + 60, 330, z + 2300), (c.lad + 60, 0, z + 2300)], 60.3, 5, r=120, n=16); A.add('fall_arrest_arm', arm, 'paint_yellow'); A.add('fall_arrest_block', join(cyl(210, 90, 12).rotate((0, 90, 0)).translate((-45, 0, 0)), box(60, 90, 90, 8).translate((0, 0, 120)), box(100, 60, 50, 6).translate((0, 0, -115))), 'plastic_blue', T(c.lad + 60, 0, z + 2080), why='the wire is clipped on before the step from the boat'); A.add('fall_arrest_wire', pipe([(c.lad + 60, 0, z + 1950), (c.lad + 110, 0, 1400)], 6, r=0, n=6), 'stainless', floats=True); A.add('fall_arrest_tag_line', cable([(c.lad + 110, 0, 1400), (c.lad + 118, 6, 700), (c.lad + 100, -8, 100), (c.lad + 130, 10, -600)], 12, 24), 'rope', floats=True); A.add('fall_arrest_hook', join(torus(60, 13, 20).rotate((90, 0, 0)), cyl(22, 60, 3, n=14).translate((0, 0, 28))), 'stainless', T(c.lad + 110, 0, 1340), floats=True)
        A.add('rest_platform_sign', plate(640, 420, 3, r=20), 'label_white', P(17, R + 4, z + 1500) @ RY(90) @ RZ(90)); A.add('rest_platform_sign_text', join(*[text(t, 52, .8).translate((0, y, 0)) for t, y in (('A01', 120), ('CLIP ON', 30), ('ONE PERSON', -50), ('ON THE LADDER', -130))]), 'plastic_black', P(17, R + 7, z + 1500) @ RY(90) @ RZ(90))
    # upper ladder, rest platform to main deck, comes up through the hatch
    with A.inside(P(HATCH, R + 330, 0)):
        h = DECK + 20 - z; n = 3; A.add('upper_ladder_section', boat_ladder(h / n), 'galvanised', [T(0, 0, z + i * h / n) for i in range(n)]); A.add('upper_ladder_bracket', join(box(320, 60, 12, 1).translate((-160, 0, 0)), box(12, 130, 130, 1).translate((-321, 0, 0))), 'galvanised', [T(0, y, q) for q in np.linspace(z + 500, DECK - 700, 4) for y in (-240, 240)]); hoop = pipe(np.c_[360 * np.sin(np.radians(np.linspace(-12, 192, 20))) * 1.95 + 40, 370 * np.cos(np.radians(np.linspace(-12, 192, 20))), 0 * np.linspace(0, 1, 20)], 30, r=0, n=6); A.add('ladder_cage_hoop', hoop, 'galvanised', [T(0, 0, q) for q in np.linspace(z + 2300, DECK - 330, 6)]); A.add('ladder_cage_bar', Manifold.cube((8, 40, DECK - 330 - z - 2300 + 40)), 'galvanised', [T(40 + 702 * math.sin(math.radians(a)) + 12, 370 * math.cos(math.radians(a)) - 20, z + 2280) for a in (35, 65, 90, 115, 145)])


# ------------------------------------------------------------------ J tubes, cables, hang-off
def bed_z(r, a=0): return BED + 900 * min(1, max(0, (14500 - r) / 6500)) ** .8 + (0 if r < 14500 else 0)
def j_tubes(A):
    p = jt_path(); od = JT.od; ats = [loc(a) for a in JT.az]; A.add('j_tube', pipe(p, od, JT.wall, r=0, n=28), 'paint_yellow', ats, why='leads the 66 kV cable from the sea bed up into the transition piece', how='tube bent by induction, welded, coated')
    end, d = p[-1], p[-1] - p[-2]; d = d / np.linalg.norm(d); b = lathe([(od / 2 - 16, -30), (od / 2 - 6, 60), (od / 2 + 60, 330), (od / 2 + 170, 520), (od / 2 + 190, 520), (od / 2 + 194, 545), (od / 2 + 160, 545), (od / 2 + 40, 345), (od / 2 + 14, 80), (od / 2 + 14, -30)][::1], 48); A.add('j_tube_bell_mouth', b, 'paint_yellow', [m @ aim(end, d) for m in ats], why='lets the cable slide in without a sharp edge')
    fl = join(ring(od + 190, od, 36, 3, 40).translate((0, 0, 1)), ring(od + 190, od, 36, 3, 40).translate((0, 0, -37)), *[mv(cap_nut(27), P(22.5 * i, od / 2 + 58, 37)) for i in range(0, 16)], *[mv(_hx(27, 17), P(22.5 * i, od / 2 + 58, -37) @ RX(180)) for i in range(0, 16)]); A.add('j_tube_flange_joint', fl, 'paint_yellow', [m @ T(JT.r, 0, z) for m in ats for z in (7300, -3500, -13500)]); A.add('j_tube_flange_gasket', ring(od + 60, od, 2.4, 0, 40).translate((0, 0, -1.2)), 'rubber', [m @ T(JT.r, 0, z) for m in ats for z in (7300, -3500, -13500)])
    clamp = join(*[common(ring(od + 44, od + 2, 160, 2, 40), box(1000, 1000, 400, 0).translate((s * 506, 0, 0))) for s in (1, -1)], *[box(40, 90, 160, 3).translate((s * 27, y * (od / 2 + 62), 80)) for s in (1, -1) for y in (1, -1)], *[mv(join(_hx(24, 15).translate((0, 0, 48)), cyl(24, 100, 0, n=12).translate((0, 0, -50)), _hx(24, 19).rotate((180, 0, 0)).translate((0, 0, -48))), T(0, y * (od / 2 + 68), z) @ RY(90)) for y in (1, -1) for z in (45, 115)]).translate((0, 0, -80)); zs = [(6500, R + 3), (4100, SK_R), (700, SK_R), (-2400, SK_R)]
    A.add('j_tube_clamp', clamp, 'paint_yellow', [m @ T(JT.r, 0, z) for m in ats for z in [q[0] for q in zs] + [q + 0 for q in CAGE.rings]]); A.add('j_tube_clamp_liner', ring(od + 1.5, od + .1, 150, 0, 40).translate((0, 0, -75)), 'rubber', [m @ T(JT.r, 0, z) for m in ats for z in [q[0] for q in zs] + list(CAGE.rings)])
    for z, r in zs: l = JT.r - od / 2 - 18 - r; A.add('j_tube_standoff', join(box(l + 8, 24, 300, 2).translate((r + l / 2, 0, z)), box(l + 8, 260, 24, 2).translate((r + l / 2, 0, z))), 'paint_yellow', ats); A.add('j_tube_doubler', wrap(plate(420, 460, 14, r=60), r), 'paint_yellow', [m @ T(0, 0, z) for m in ats])
    # where it goes through the shell: reinforcing plates outside and inside
    q = pipe(p[:26], od + 4, r=0, n=24); zc = 10930; A.add('j_tube_penetration_plate', wrap(plate(900, 1300, 25, r=200), R + 3) .translate((0, 0, zc)) - q, 'paint_yellow', ats, why='puts back the steel cut out of the shell'); A.add('j_tube_penetration_plate_inside', wrap(plate(900, 1300, 25, r=200), R - 60 - 26).translate((0, 0, zc)) - q, 'paint_white', ats)
    # cable: one piece from the hang-off to the bed and away
    r1 = [(end[0] + 900, end[2] - 700), (end[0] + 2300, BED + 1500), (11800, BED + 1130), (14000, BED + 640), (17000, BED + 180), (20500, BED + 95), (24500, BED + 60), (26300, BED + 40)]; path = np.r_[p, spline(np.r_[[p[-1]], [(r, 0, z) for r, z in r1]], 46)[1:]]; path[0, 2] = AIR + 760
    A.add('array_cable_66kv', pipe(path, CAB, r=0, n=16), 'cable_black', ats, why='brings the current of the neighbours and takes ours away: three cores of copper, armoured'); n0 = len(p); tail = path[n0 - 2:]
    A.add('cable_bend_restrictor', lathe([(CAB / 2 + 3, 0), (168, 0), (168, 60), (132, 95), (132, 150), (150, 175), (150, 208), (CAB / 2 + 3, 208)], 24), 'plastic_black', [m @ s_ for m in ats for s_ in stations(tail, 212, 420)[:17]], why='interlocking halves: the cable cannot bend tighter than 3 m', how='cast polyurethane, clipped round the cable by hand')
    A.add('cable_outer_serving_stripe', lathe([(CAB / 2 - 1, -14), (CAB / 2 + 1.5, -14), (CAB / 2 + 1.5, 14), (CAB / 2 - 1, 14)], 16), 'marking_white', [m @ s_ for m in ats for s_ in stations(tail, 1000, 4500)], why='yarn stripe each metre')
    # hang-off on the airtight deck
    z = AIR; x = JT.ri
    for i, m in enumerate(ats):
        with A.inside(m @ T(x, 0, z)):
            A.add('hang_off_base_flange', cut(ring(720, od + 4, 40, 3, 48), at_all(cyl(33, 60, 0, n=14).translate((0, 0, -5)), polar(16, 305))), 'paint_yellow'); A.add('hang_off_split_plate', join(*[common(ring(690, CAB + 6, 45, 3, 48), box(800, 398, 200, 0).translate((0, s * 201, 0))) for s in (1, -1)]), 'stainless', T(0, 0, 40), why='in halves, so that it closes round the cable once it is pulled in'); A.add('hang_off_bolt', join(cap_nut(30), cyl(30, 110, 2, n=12).translate((0, 0, -109))), 'bolt_zinc', polar(16, 305, 85)); A.add('hang_off_stripe', box(50, 7, 1.2, 0), 'marking_red', polar(16, 322, 86)); A.add('hang_off_housing', lathe([(CAB / 2 + 2, 45), (240, 45), (240, 75), (200, 80), (200, 330), (222, 330), (222, 355), (CAB / 2 + 4, 355)], 48), 'stainless', T(0, 0, 40), why='filled with resin round the fanned armour wires: carries the weight of 45 m of cable'); A.add('armour_clamp_bolt', _hx(20, 12.5), 'bolt_zinc', polar(12, 211, 395)); A.add('armour_wire_end', cyl(6, 70, .5, n=8), 'galvanised', polar(40, CAB / 2 + 8, 395)); A.add('cable_end_cap', lathe([(0, 0), (CAB / 2 + 6, 0), (CAB / 2 + 6, 80), (60, 140), (0, 140)], 32), 'rubber', T(0, 0, 640)); lbl = text(f'ARRAY {i + 1}', 60, 1)
            t_ = DECK - 100 - (z + 700)
            for k, col in enumerate(('cable_red',) * 3): a = 90 + 120 * k; e = np.array([-300, 220 * (k - 1), t_ + 700]); A.add('cable_core_66kv', cable([(42 * math.cos(math.radians(a)), 42 * math.sin(math.radians(a)), 700), (60 * math.cos(math.radians(a)), 60 * math.sin(math.radians(a)), 850), (-220, 200 * (k - 1), 1000), tuple(e)], 62, 30), col); A.add('core_phase_band', ring(68, 62.5, 40, 1, 24), ('plastic_black', 'marking_white', 'plastic_grey')[k], T(e[0], e[1], e[2] - 90)); A.add('core_cleat', join(box(110, 110, 46, 6)) - cyl(63, 80, 0, n=20).translate((0, 0, -40)), 'plastic_black', T(e[0], e[1], e[2] - 170))
            A.add('core_cleat_rail', channel(700, 60, 40, 5).rotate((0, 0, 90)), 'galvanised', T(-370, 0, t_ + 530)); A.add('core_cleat_rail_post', box(50, 50, t_ + 520, 3, True), 'galvanised', [T(-370, y, 0) for y in (-320, 320)]); A.add('cable_label', join(plate(420, 110, 3, r=8), lbl.translate((0, 0, 3))), 'label_white', T(203, 0, 230) @ RY(90) @ RZ(90)); A.add('armour_earth_lead', cable([(200, 120, 300), (330, 230, 240), (380, 330, 60), (420, 480, 24)], 22, 20), 'cable_earth')


# ------------------------------------------------------------------ anode cage, growth
@functools.lru_cache(None)
def anode():
    """flush cast block on a bent tube, eaten round by a few years of work: block outwards of x=0"""
    g = np.random.default_rng(8); b = hull([(x, y * w, z) for z, k in ((-930, .9), (-870, 1), (870, 1), (930, .9)) for x, w in ((95, 115 * k), (190 + 65 * k, 85 * k), (210 + 65 * k, 60 * k)) for y in (1, -1)]).refine_to_length(75); n = g.normal(size=(400, 3)); ctr = g.uniform((100, -110, -930), (280, 110, 930), (90, 3))
    def f(v): d = np.linalg.norm(v[:, None] - ctr[None], axis=2); dep = (np.clip(1 - d / 80, 0, 1) ** 1.5 * 16).max(1); return np.c_[v[:, 0] - dep * (v[:, 0] > 120), v[:, 1] * (1 - dep / 110), v[:, 2]]
    return b.warp_batch(f)
def cage(A):
    c = CAGE; legs = [22.5 + 45 * i for i in range(c.legs)]; z0, z1 = SK.z0 + 900, c.rings[-1] - 500
    A.add('anode_cage_ring', torus(2 * c.r, c.od, 144), 'paint_yellow', [T(0, 0, z) for z in c.rings], why='holds anodes and J tubes; nothing may be welded to a pile that was hammered', how='tube rolled to radius, welded'); A.add('anode_cage_leg', pipe([(0, 0, z0), (0, 0, z1)], c.od, 12.5, r=0, n=24), 'paint_yellow', [P(q, c.r) for q in legs]); A.add('anode_cage_leg_cap', cyl(c.od + 16, 20, 3), 'paint_yellow', [P(q, c.r, z) for q in legs for z in (z0 - 4, z1 - 16)]); A.add('anode_cage_node_weld', node_weld((0, 0, 0), (0, 0, 1), c.od, 18), 'paint_yellow', [P(q, c.r, z + s * 118) for q in legs for z in c.rings for s in (1, -1)])
    A.add('anode_cage_hanger_plate', join(box(90, 30, 760, 3).translate((-c.od / 2 - 15, 0, 0)), box(110, 220, 22, 3).translate((-c.od / 2 - 12, 0, 300)), box(110, 220, 22, 3).translate((-c.od / 2 - 12, 0, -300))), 'paint_yellow', [P(q, c.r, -2560) for q in legs]); A.add('anode_cage_guide_pad', join(box(120, 260, 420, 20), box(20, 300, 460, 3).translate((64, 0, 0))), 'rubber', [P(q, R + 100, z + 0) for q in legs for z in (c.rings[1], c.rings[2])], why='rubber shoe: the cage rests on the pile and does not scratch it')
    sp = [z for a, b in zip(c.rings, c.rings[1:]) for z in np.linspace(a - 1500, b + 1500, 3)][:5]; at = [P(q, c.r + c.od / 2 + 35, float(z)) for q in legs for z in sp]
    A.add('anode', anode(), 'zinc_anode', at, why='40 blocks of aluminium zinc indium, 200 kg each, rust away instead of the pile', how='cast round a steel tube'); core = pipe([(-45, 0, -1130), (150, 0, -1130), (150, 0, 1130), (-45, 0, 1130)], 76.1, r=130, n=14); A.add('anode_core_tube', core, 'steel_plate', at); A.add('anode_weld', join(node_weld((-30, 0, 1130), (1, 0, 0), 76, 10), node_weld((-30, 0, -1130), (1, 0, 0), 76, 10)), 'weld', at)
def growth_shell(rad, z0, z1, amp, na, nz, seed, ragged=(300, 300)):
    g = np.random.default_rng(seed); w1, w2, w3 = waves(seed), waves(seed + 1, 9, 3, 60), waves(seed + 2, 11, 3, 90); N = g.uniform(0, 1, (na, nz)); N = (N + np.roll(N, 1, 0) + np.roll(N, 1, 1)) / 3; k = [0]
    def prof(a):
        i = k[0]; k[0] += 1; lo, hi = z0 + ragged[0] * w2(a), z1 + ragged[1] * w3(a); t = np.linspace(0, 1, nz); env = np.minimum(1, np.minimum(t, 1 - t) * 7) ** .6; r = rad + 2 + amp * env * np.clip(.35 + .9 * (N[i] - .5) * 2 + .35 * w1(a + t * 2), .05, 1.4); return np.r_[np.c_[r, lo + (hi - lo) * t], [[rad - .5, hi + 1], [rad - .5, lo - 1]]]  # r grows from the plate to full depth over a seventh of the height
    return polar_solid(prof, na)
def growth(A):
    A.add('marine_growth_skirt', growth_shell(SK_R, -2990, 60, 70, 300, 26, 11, (0, 170)), 'marine_growth', why='mussels and weed up to the tide line', how='grows by itself, thickest just under low water'); A.add('marine_growth_pile', growth_shell(R, -12300, -3060, 95, 220, 44, 12, (700, 0)), 'marine_growth'); A.add('marine_growth_soft', growth_shell(R, -20800, -10900, 34, 200, 40, 13, (700, 300)), 'marine_growth', why='thinner and softer with depth')
    sl = {od: [growth_shell(od / 2, 0, 1000, a, 22, 12, 40 + i, (30, 30)) for i in range(2)] for od, a in ((JT.od, 60), (CAGE.od, 45))}
    for i in range(2):
        A.add('growth_sleeve_large', sl[JT.od][i], 'marine_growth', [P(a, JT.r, z) @ RZ(37 * k) for j, a in enumerate(JT.az) for k, z in enumerate(range(-3100, 100, 1000)) if (k + j) % 2 == i] + [loc(LAND) @ T(BL.x, y, z) @ RZ(71 * k) for y in (-BL.y, BL.y) for k, z in enumerate((-1500, -540)) if k % 2 == i] + [P(a, JT.r, z) @ RZ(37 * k) for j, a in enumerate(JT.az) for k, z in enumerate(range(-12000, -4600, 1050)) if (k + j) % 2 == i])
        A.add('growth_sleeve_small', sl[CAGE.od][i], 'marine_growth', [P(22.5 + 45 * n, CAGE.r, z) @ RZ(53 * k + n * 40) for n in range(8) for k, z in enumerate((-4100, -5050 - 330 * (n % 3), -8200 + 300 * (n % 4), -11000)) if (k + n) % 2 == i and not (4 < k)])
    g = np.random.default_rng(77)
    for i in range(120): w, h = float(g.uniform(50, 420)), float(g.uniform(300, 1300)); A.add('algae_film', wrap(extrude(tongue(w, -h / 2, h / 2, 900 + i, 16), 1.2 + .02 * i), SK_R + .1), 'marine_growth', P(float(g.uniform(0, 360)), 0, float(g.uniform(-150, 420))), why='green-black slime, as high as the spring tide wets the steel')
    g = np.random.default_rng(21); cl = []
    for i in range(5): q = g.normal(size=(60, 3)); q /= np.linalg.norm(q, axis=1)[:, None]; cl.append(join(*[hull((q[12 * j:12 * j + 12] * [34, 60, 46] + g.uniform((-10, -90, -80), (30, 90, 80))) * 1.0) for j in range(5)]))
    pl = [[] for _ in cl]
    for i in range(420): z = float(g.normal(150, 190)) if i % 2 else float(-3000 + 3300 * g.beta(2, 1.6)); pl[i % 5].append(P(float(g.uniform(0, 360)), SK_R + 25, z) @ RX(float(g.uniform(0, 360))) @ np.diag([1, *(2 * [float(g.uniform(.6, 1.7))]), 1]))
    for c, p in zip(cl, pl): A.add('mussel_clump', c, 'marine_growth', p, why='each a fist of mussels on the skirt')
    weed = [sweep([(-2, -16), (2, -16), (2, 16), (-2, 16)], spline([(0, 0, 0), (30, 20 * k, -120), (22, -18 * k, -300), (50, 12 * k, -520 - 60 * k)], 12), scale=np.linspace(1.2, .25, 12)) for k in (1, 2)]
    for i, w in enumerate(weed): A.add('weed_strand', w, 'marine_growth', [P(float(g.uniform(0, 360)), SK_R + 6, float(g.uniform(-1500, 420))) @ RX(float(g.uniform(-12, 12))) for _ in range(70)])


# ------------------------------------------------------------------ sea bed, scour protection
def sea_bed(A):
    w1, w2, w3 = waves(5), waves(6, 5, 3, 14), waves(7, 6, 8, 30); rr = np.r_[R + 6, np.linspace(R + 700, 26000, 46)]
    def top(a):
        x, y = rr * math.cos(a), rr * math.sin(a); rip = 45 * np.sin((x * .8 + y * .6) / 330 + 1.2 * np.sin((x * -.6 + y * .8) / 2300)) * np.clip((rr - 15500) / 2500, 0, 1); return np.c_[rr, BED + 60 * w1(a) * np.clip((rr - 9000) / 9000, 0, 1) + rip - 70 * np.clip((rr - 15000) / 1500, 0, 1) * np.clip((19500 - rr) / 3000, 0, 1)]
    A.add('sea_bed', polar_solid(lambda a: np.r_[top(a), [[26000 - 500 + 260 * w3(a), BED - 3200 + 300 * w2(a)], [R + 6, BED - 3400]]], 200), 'sand', why='dense sand; the block shows the first metres, the pile goes on 42 m deeper'); pg = lathe([(0, -3400), (R - 95, -3400), (R - 95, -40), (R - 1300, 90), (R - 3000, 30), (1500, 150), (0, 120)], 90); A.add('soil_plug', pg.refine_to_length(900).warp_batch(lambda v: np.c_[v[:, :2], v[:, 2] + (v[:, 2] > -900) * 45 * np.sin(v[:, 0] / 700) * np.cos(v[:, 1] / 900)]), 'sand', T(0, 0, BED), why='the sand inside stays where it was, the pile cuts round it')
    g = np.random.default_rng(31); N = g.uniform(-1, 1, (150, 24)); fr = np.linspace(R + 8, 16200, 24); k = [0]
    def fp(a): i = k[0]; k[0] += 1; h = np.clip((16200 - fr) / 2200, 0, 1); return np.r_[np.c_[fr, BED + 20 + 420 * h + 60 * N[i] * h], [[16000, BED - 260], [R + 8, BED - 260]]]
    A.add('scour_filter_layer', polar_solid(fp, 150), 'rock', why='gravel 22 to 90 mm: keeps the sand from being sucked out between the stones', how='dropped down a fall pipe before the pile')
def stones(A):
    g = np.random.default_rng(15); sh = []
    for i in range(8):
        q = g.normal(size=(34, 3)); q /= np.abs(q).max(1)[:, None] ** .55 * np.linalg.norm(q, axis=1)[:, None] ** .45; s = hull(q * g.uniform(.86, 1.05, (34, 1)) * [.60, .46, .36] * 1.0); sh.append(s)
    def field(name, n, lo, hi, r0, r1, lift, why):
        pl = [[] for _ in sh]; pts = []; tries = 0
        while len(pts) < n and tries < n * 60:
            tries += 1; r = math.sqrt(g.uniform(r0 * r0, r1 * r1)); a = float(g.uniform(0, 360)); sz = float(g.uniform(lo, hi)); x, y = r * math.cos(math.radians(a)), r * math.sin(math.radians(a))
            if r > 7600 and any(abs(r * math.sin(math.radians(a - q))) < 330 + sz * .5 and math.cos(math.radians(a - q)) > 0 for q in JT.az): continue
            if any((x - u) ** 2 + (y - v) ** 2 < (.40 * (sz + w)) ** 2 for u, v, w in pts): continue
            pts.append((x, y, sz)); z = BED + 20 + 420 * min(1, max(0, (16200 - r) / 2200)) + sz * lift; pl[len(pts) % 8].append(T(x, y, z) @ RZ(float(g.uniform(0, 360))) @ RX(float(g.normal(0, 24))) @ RY(float(g.normal(0, 24))) @ np.diag([sz, sz, sz, 1.]))
        for s, p in zip(sh, pl): A.add(name, s, 'rock', p, why=why, how='quarried, graded, dropped down a fall pipe')
    field('scour_armour_stone', 420, 1000, 1500, R + 620, 15300, .27, 'about 1 t each: the current speeds up round the pile and would dig a hole of 13 m'); field('scour_filter_stone', 300, 380, 640, R + 420, 16800, .55, 'fills the gaps between the big ones')
    blk = hull([(x * (200 - 60 * k), y * (200 - 60 * k), z) for x in (1, -1) for y in (1, -1) for z, k in ((-110, 1), (-20, 0), (20, 0), (110, 1))]); rows = [(r, y) for r in range(17600, 22000, 440) for y in (-880, -440, 0, 440, 880)]
    for a in JT.az:
        A.add('cable_mattress_block', blk, 'rock', [P(a) @ T(r, y, BED + 130 + (150 if y == 0 else 70 if abs(y) < 500 else 0)) @ RX(0 if y == 0 else -14 * np.sign(y)) for r, y in rows], why='concrete mattress: holds the cable down until the sand has covered it', how='blocks cast on ropes'); A.add('cable_mattress_rope', [pipe([(17300, y, BED + 130 + h), (22300, y, BED + 130 + h)], 18, r=0, n=6) for y, h in ((-960, 0), (-360, 70), (360, 70), (960, 0))], 'rope', loc(a))


# ------------------------------------------------------------------ inside: airtight deck, bolting platform, ladder, lamps
def inside(A):
    ri = R - 59.5 - 6; zf = F0['z'] - 1150; rb = F0['id'] / 2 - 70
    # airtight deck
    hz = (60, 4060); holes = [cyl(2 * 310, 80, 0, n=40).translate((JT.ri * math.cos(math.radians(a)), JT.ri * math.sin(math.radians(a)), -40)) for a in JT.az] + [cyl(780, 80, 0, n=40).translate((hz[1] * math.cos(math.radians(hz[0])), hz[1] * math.sin(math.radians(hz[0])), -40))]
    A.add('airtight_deck_plate', cut(ring(2 * ri, .02, 12, 0, 144) if False else cyl(2 * ri, 12, 1, n=144).translate((0, 0, -12)), holes), 'paint_deck', T(0, 0, AIR), why='shuts the wet pile off: no oxygen, no rust, no gas in the tower', how='12 mm plate, seal welded'); A.add('airtight_deck_seal_weld', seam(ri - 1, 26, 12, True), 'weld', T(0, 0, AIR + 6)); A.add('airtight_deck_plate_seam', extrude(poly([(-9, 0), (9, 0), (0, 3)]), 8600).rotate((90, 0, 0)).translate((0, 4300, 0)), 'weld', [T(x, 0, AIR) for x in (-1500, 1500)])
    for y in (-3000, -1200, 1200, 3000): l = 2 * math.sqrt((ri - 12) ** 2 - (abs(y) + 100) ** 2); A.add('airtight_deck_beam', ibeam(l, 300, 150, 14, 9).translate((0, y, 0)), 'paint_white', T(0, 0, AIR - 12 - 151)) 
    A.add('airtight_deck_stiffener', join(*[Manifold.cube((10, 1780, 120), True).translate((x, y, 0)) for x in np.arange(-3000, 3001, 600) for y in (-2100, 0)] + [Manifold.cube((10, 1780, 120), True).translate((x, 2100, 0)) for x in (-3000, -2400, -1800, 1200) if False]), 'paint_white', T(0, 0, AIR - 12 - 61)); A.add('airtight_deck_knee', extrude(poly([(0, 0), (-260, 0), (0, -360)]), 14).rotate((90, 0, 0)).translate((ri, 7, 0)), 'paint_white', [P(q, 0, AIR - 14) for q in range(0, 360, 15) if all(abs(q - a) > 6 for a in JT.az)])
    with A.inside(P(hz[0], hz[1], AIR)):
        A.add('watertight_hatch_coaming', ring(800, 772, 180, 2, 48), 'paint_yellow'); A.add('watertight_hatch_lid', join(lathe([(0, 0), (424, 0), (424, 40), (400, 48), (100, 78), (0, 80)], 48), box(120, 60, 60, 4).translate((-430, 0, 10))), 'paint_yellow', T(-440, 0, 196) @ RY(-105) @ T(440, 0, 0), why='shut and dogged: opened only after a gas test'); A.add('watertight_hatch_gasket', torus(790, 16, 48), 'rubber', T(0, 0, 184)); A.add('watertight_hatch_dog', join(cyl(24, 120, 2, n=14), box(24, 90, 20, 3).translate((0, 30, 110)), cyl(44, 24, 2, n=16).translate((0, 0, 40))), 'stainless', polar(6, 440, 70, 30, 90))
    vp = [(ri - 260, 0, AIR - 340), (ri - 260, 0, AIR + 520), (ri - 520, 0, AIR + 520), (ri - 520, 0, AIR + 380)]
    with A.inside(loc(20)): A.add('gas_vent_pipe', pipe(vp, 88.9, 4, r=110, n=18), 'stainless', why='lets the pile breathe through a valve'); A.add('gas_vent_sleeve', ring(170, 90, 60, 3), 'paint_yellow', T(ri - 260, 0, AIR)); A.add('gas_vent_valve', join(pipe_flange(88.9), box(90, 120, 110, 10), cyl(24, 120, 2, n=14).translate((0, 0, 40)).rotate((90, 0, 0)), torus(170, 16, 28).rotate((90, 0, 0)).translate((0, -160, 0)), box(150, 10, 14, 2).translate((0, -160, 0)), box(14, 10, 150, 2).translate((0, -160, 0))), 'paint_red', T(ri - 260, 0, AIR + 300))
    # bolting platform under F0, hung from the transition piece
    sec = 12; A.add('bolting_platform_panel', tread_plate(common_ring(760, rb, .25, 30 - .25, 9), 6, 200), 'alu_tread', [RZ(30 * i) @ T(0, 0, zf) for i in range(sec)], why='stand here to pull the lower nuts of the joint'); A.add('bolting_platform_beam', ibeam(rb - 700, 160, 82, 7.4, 5).translate(((rb + 700) / 2, 0, 0)), 'galvanised', [P(30 * i, 0, zf - 6 - 81) for i in range(sec)]); A.add('bolting_platform_ring', join(CrossSection.revolve(poly([(rb - 60, 0), (rb, 0), (rb, 120), (rb - 8, 120), (rb - 8, 8), (rb - 60, 8)]), 120, 360), CrossSection.revolve(poly([(700, 0), (760, 0), (760, 150), (752, 150), (752, 8), (700, 8)]), 48, 360)), 'galvanised', T(0, 0, zf - 160)); A.add('bolting_platform_centre_lid', join(tread_plate(circle(1500, 48), 6, 100), pipe([(-90, 0, 0), (-90, 0, 60), (90, 0, 60), (90, 0, 0)], 16, r=18).translate((560, 0, 0))), 'alu_tread', T(0, 0, zf + 6)); hr = rb - 30
    A.add('bolting_platform_hanger', join(pipe([(hr, 0, zf - 60), (hr, 0, 6320), (R - 66, 0, 6620)], 30, r=0, n=12), mv(cap_nut(30), T(hr, 0, zf - 150) @ RX(180))), 'galvanised', [loc(30 * i + 4) for i in range(sec)]); A.add('bolting_platform_hanger_lug', join(box(80, 26, 170, 4), box(14, 150, 240, 3).translate((40, 0, 0))), 'paint_white', [P(30 * i + 4, R - 61 - 48, 6640) for i in range(sec)]); A.add('bolting_platform_edge_seal', extrude(common_ring(rb, R - 73, 0, 29.6, 12), 6), 'rubber', [RZ(30 * i) @ T(0, 0, zf - 10) for i in range(sec)], why='no tool falls 34 m to the sand')
    lad = 60; h = AIR + 100 - zf; n = 4
    with A.inside(P(lad, hz[1] + 230, 0)):
        A.add('inner_ladder_section', boat_ladder(h / n), 'aluminium', [T(0, 0, zf + i * h / n) for i in range(n)]); A.add('inner_ladder_bracket', join(box(ri - hz[1] - 230, 50, 8, 1).translate(((ri - hz[1] - 230) / 2, 0, 0)), box(8, 110, 110, 1).translate((ri - hz[1] - 234, 0, 0))), 'galvanised', [T(0, y, z) for y in (-238, 238) for z in np.arange(6900, AIR - 500, 1500)]); A.add('inner_fall_arrest_rail', extrude(rect(30, 20) - rect(20, 12).translate((0, 4)), h), 'stainless', T(-40, 0, zf))
    lamp = join(box(1270, 90, 80, 12), *[box(30, 60, 40, 4).translate((x, 0, 56)) for x in (-450, 450)]); L_ = [P(q, ri - 120, z) @ RY(90) @ RZ(90) @ RX(180) for z in (7400, 12300) for q in (10, 82, 154, 226, 298)]; A.add('inner_lamp_body', lamp, 'plastic_grey', [m @ T(0, 0, 0) for m in L_]); A.add('inner_lamp_diffuser', box(1220, 80, 26, 10), 'lamp', [m @ T(0, 0, -50) for m in L_])
    for z in (7400, 12300): A.add('inner_conduit', pipe(np.array([((ri - 40) * math.cos(t), (ri - 40) * math.sin(t), z + 180) for t in np.radians(np.linspace(8, 84 if z > 9000 else 300, 60))]), 25, r=0, n=8), 'galvanised'); A.add('inner_conduit_clip', join(box(36, 22, 36, 3), box(8, 22, 80, 1).translate((32, 0, 0)), box(20, 22, 12, 1).translate((24, 0, 0)), mv(_hx(6, 4), T(28, 0, 29) @ RY(-90))), 'stainless', [P(q, ri - 40, z + 180) for q in range(10, 84 if z > 9000 else 300, 8)])
    A.add('inner_junction_box', join(box(80, 260, 200, 10), *[mv(gland(20), T(0, y, -100) @ RX(180)) for y in (-70, 0, 70)], *[mv(_hx(6, 4), T(-40, y, z) @ RY(-90)) for y in (-110, 110) for z in (-80, 80)]), 'plastic_grey', [P(q, ri - 45, z + 330) for z in (7400, 12300) for q in (46, 118, 262)][:5])
    # strain gauges and corrosion probes, wired to the measuring box
    sg = [P(45 * i + 5, ri, 8300) for i in range(8)]; A.add('strain_gauge_cover', join(box(26, 200, 160, 8).translate((-10, 0, 0)), *[mv(_hx(8, 5), T(-23, y, z) @ RY(-90)) for y in (-80, 80) for z in (-60, 60)]), 'stainless', sg, why='counts what the storms take from the steel'); A.add('strain_gauge_cable', pipe(np.array([((ri - 12) * math.cos(t), (ri - 12) * math.sin(t), 8460 + 8 * math.sin(9 * t)) for t in np.radians(np.linspace(5, 330, 90))]), 12, r=0, n=6), 'cable_blue')
    A.add('strain_gauge_cable_clip', box(22, 18, 40, 3), 'plastic_black', [P(q, ri - 10, 8462) for q in range(8, 330, 9)])
    for i, t_ in enumerate(('F0  156 x M80  3041 kN', 'NO ENTRY BELOW DECK WITHOUT GAS TEST')): A.add('inner_sign', wrap2(plate(900, 260, 3, r=12), ri - 4), 'label_yellow', P((75, 40)[i], 0, (6300, AIR + 800)[i])); A.add('inner_sign_text', wrap2(text(t_, (56, 34)[i], 1).translate((0, 0, 3)), ri - 4), 'plastic_black', P((75, 40)[i], 0, (6300, AIR + 800)[i]))
def deck_inside(A):
    """what stands and hangs round the airtight deck: people pull the tower base studs from here"""
    ri = R - 66
    with A.inside(P(60, 4060, AIR)): rail(A, [(-560, -640, 0), (-560, 640, 0), (470, 640, 0)], 'hatch_rail', 1100, 1200); rail(A, [(470, -640, 0), (-560, -640, 0)], 'hatch_rail', 1100, 1200)
    with A.inside(P(205, ri - 520, AIR)):                                                     # dehumidifier with its duct
        A.add('dehumidifier_case', join(box(620, 900, 1150, 14, True).translate((0, 0, 90)), *[box(80, 900, 90, 4, True).translate((x, 0, 0)) for x in (-220, 220)]), 'paint_white', why='dry air under the bolts: 40 percent humidity stops rust', how='bought'); A.add('dehumidifier_door', join(box(14, 820, 980, 5).translate((-316, 0, 665)), *[box(10, 560, 16, 2).translate((-325, 0, z)) for z in range(260, 480, 34)], *[box(26, 26, 110, 5).translate((-330, 370, z)) for z in (420, 900)]), 'paint_grey'); A.add('dehumidifier_display', box(8, 150, 90, 2), 'screen', T(-326, -180, 1000)); A.add('dehumidifier_lamp', cyl(22, 14, 3, n=16), 'lamp_green', T(-322, 40, 1000) @ RY(-90)); A.add('dehumidifier_duct', pipe([(60, 0, 1240), (60, 0, 1390), (120, 900, 1390)], 200, 1.5, r=160, n=24), 'stainless'); A.add('dehumidifier_duct_collar', ring(222, 200, 40, 2, 32), 'galvanised', T(60, 0, 1240)); A.add('dehumidifier_filter', box(40, 420, 300, 4), 'filter_paper', T(318, 0, 760)); A.add('dehumidifier_cable', cable([(0, -430, 900), (60, -600, 700), (240, -820, 300), (470, -1000, 60)], 18, 24), 'cable_grey')
    rng2 = np.random.default_rng(9)
    with A.inside(P(300, 3300, AIR) @ RZ(12)):                                                # crate with the caps that are off this year
        A.add('cap_crate', cut(box(820, 620, 420, 4, True), box(770, 570, 420, 0, True).translate((0, 0, 22))), 'wood'); A.add('cap_crate_batten', join(*[box(22, 80, 420, 2, True).translate((sx * 420, y, 0)) for sx in (1, -1) for y in (-240, 240)]), 'wood'); A.add('stud_cap_in_crate', lathe([(44, 0), (49, 0), (49, 70), (34, 96), (0, 100), (0, 95), (31, 91), (44, 68)], 16), 'plastic_yellow', [T(-310 + 104 * i + float(rng2.uniform(-4, 4)), -230 + 115 * j, 24 + 102 * k) @ RZ(float(rng2.uniform(0, 90))) for k in range(2) for i in range(7) for j in range(5) if k == 0 or (i + j) % 3], why='caps of the joint below, off for the check')
    with A.inside(P(332, 3500, AIR) @ RZ(-20)): A.add('hydraulic_pump_skid', join(box(700, 480, 40, 5, True).translate((0, 0, 60)), *[box(60, 480, 60, 4, True).translate((x, 0, 0)) for x in (-300, 300)]), 'paint_dark'); A.add('pump_tank', box(380, 360, 260, 14, True), 'paint_orange', T(-130, 0, 100)); A.add('pump_motor', join(cyl(180, 280, 10), *[ring(204, 172, 5, .5, 28).translate((0, 0, z)) for z in range(50, 250, 16)]), 'paint_blue', T(-130, 0, 360)); A.add('pump_handle_frame', pipe([(-330, -220, 100), (-330, -220, 720), (330, -220, 720), (330, -220, 100)], 30, r=70), 'galvanised', [np.eye(4), T(0, 440, 0)]); A.add('pump_gauge', join(cyl(110, 40, 4, n=32), cyl(18, 60, 1, n=12).translate((0, 0, -60))), 'stainless', T(150, -60, 420) @ RX(60)); A.add('pump_valve_block', join(box(160, 220, 120, 8), *[mv(_hx(16, 14), T(82, y, 0) @ RY(90)) for y in (-70, 0, 70)]), 'machined', T(170, 0, 200)); A.add('pump_hose', [cable([(260, y, 200), (520, y * 2 - 60, 120), (760, y * 3, 30), (980 + y, 420 - y, 22), (700, 900 + y, 22), (250, 820 + y, 24)], 20, 50) for y in (-70, 0, 70)], 'hose_black'); A.add('pump_gauge_glass', cyl(96, 4, 1, n=32), 'glass', T(150, -60, 420) @ RX(60) @ T(0, 0, 40))
    A.add('tensioner_head', join(lathe([(48, 0), (118, 0), (118, 150), (100, 158), (100, 232), (92, 240), (48, 240)], 36), box(60, 50, 40, 5).translate((130, 0, 110)), pipe([(-60, 0, 236), (-60, 0, 300), (60, 0, 300), (60, 0, 236)], 14, r=24)), 'machined', [P(332, 4350, AIR), P(337, 4380, AIR)], why='237 mm across, 8 mm from the shell: pulls one M80 to 3041 kN')
    # tray along the wall with the earth ring and lines to the lamps, marks on the floor
    r = ri - 90; A.add('airtight_deck_tray', join(CrossSection.revolve(poly([(r - 60, 0), (r - 58, 0), (r - 58, 50), (r - 60, 50)]), 160, 200), CrossSection.revolve(poly([(r + 58, 0), (r + 60, 0), (r + 60, 50), (r + 58, 50)]), 160, 200), *[mv(box(124, 20, 8, 0), P(a, r, 5)) for a in np.arange(2, 200, 4)]), 'galvanised', RZ(135) @ T(0, 0, AIR + 560)); A.add('airtight_tray_bracket', join(box(170, 30, 6, 1).translate((20, 0, -3)), extrude(poly([(100, -6), (40, -6), (100, -110)]), 6).rotate((90, 0, 0)).translate((0, 3, 0))), 'galvanised', [P(a, r, AIR + 560) for a in range(138, 334, 12)]); t = np.radians(np.linspace(137, 333, 110))
    for i, (d, m) in enumerate(((30, 'cable_black'), (30, 'cable_black'), (18, 'cable_grey'), (18, 'cable_blue'))): q = r - 38 + 26 * i + 3 * np.sin(t * 11 + i); A.add('airtight_tray_cable', pipe(np.c_[q * np.cos(t), q * np.sin(t), 0 * t + AIR + 570 + d / 2], d, r=0, n=7), m)
    A.add('earth_ring_bar', CrossSection.revolve(rect(6, 50).translate((ri - 24, 0)), 160, 288), 'copper', RZ(128) @ T(0, 0, AIR + 330), why='all earth leads of the foot meet on this bar'); A.add('earth_ring_standoff', join(cyl(30, 22, 2, n=14), _hx(10, 7).translate((0, 0, 28))), 'bronze', [P(a, ri, AIR + 330) @ RY(-90) for a in range(130, 414, 12)]); A.add('earth_ring_lug', join(box(8, 30, 70, 1), mv(_hx(12, 8), RY(-90) @ T(0, 0, 3)), cyl(18, 50, 2, n=12).translate((0, 0, -80))), 'copper_tinned', [P(a, ri - 31, AIR + 330) for a in range(136, 408, 24)]); A.add('earth_ring_lead', pipe(spline([(ri - 31, 0, AIR + 245), (ri - 40, 20, AIR + 160), (ri - 30, 30, AIR + 90), (ri - 12, 34, AIR + 12)], 14), 14, r=0, n=8), 'cable_earth', [loc(a) for a in range(136, 408, 24)])
    A.add('floor_mark_hatch', extrude(rect(1500, 1500, 30) - rect(1380, 1380, 20), .8), 'label_yellow', P(60, 4060 - 40, AIR)); A.add('floor_mark_text', text('GAS TEST FIRST', 110, .9), 'label_yellow', P(60, 3130, AIR) @ RZ(90)); A.add('boot_scuff', [extrude(blob(float(rng2.uniform(80, 700)), float(rng2.uniform(60, 300)), 20, .3, 600 + i), .5) for i in range(1)], 'rust', [P(float(rng2.uniform(0, 360)), float(rng2.uniform(800, 4300)), AIR) @ RZ(float(rng2.uniform(0, 360))) @ np.diag([float(rng2.uniform(.2, .9)), float(rng2.uniform(.2, .9)), 1, 1]) for _ in range(26)], why='rust from boots and bolts, trodden in')
    # the wet inside of the pile
    for i in range(44): z = float(rng2.uniform(-24000, 3300)); w = R - wall_at(z) - .1; A.add('pile_inner_rust', wrap2(extrude(tongue(float(rng2.uniform(150, 1500)), 0, float(rng2.uniform(500, 3600)), 800 + i, 18, .4), .9), w - 1.5, 260), 'rust', P(float(rng2.uniform(0, 360)), 0, z - 1200), why='nobody comes here: the last oxygen has made it')
    A.add('pile_inner_water_mark', lathe([(R - 86, -45), (R - 88.5, -30), (R - 88.5, 30), (R - 86, 45)], 144), 'rust', [T(0, 0, z) for z in (-1300, 420)], why='where the water inside stood while the pile was open')
def wrap2(s, rad, edge=150):
    """the same, on the inside of a cylinder: read from the middle"""
    def f(v): a = -v[:, 0] / rad; q = rad - v[:, 2]; return np.c_[q * np.cos(a), q * np.sin(a), v[:, 1]]
    return s.refine_to_length(edge).warp_batch(f)


# ------------------------------------------------------------------ things on the deck
def deck_things(A):
    xo = RIM - 45
    # tool container
    with A.inside(P(38, R + 1120, DECK)):
        w, l, h = 1250, 2400, 2150; pts = []; m = 24
        cor = lambda L_, n: [(x, 0 if (i // 2) % 2 else 26) for i, x in enumerate(np.linspace(-L_ / 2, L_ / 2, n))]
        side = lambda L_: extrude(poly(cor(L_, 40) + [(L_ / 2, -5), (-L_ / 2, -5)]).offset(0), h - 260)
        A.add('tool_container_wall', [side(l - 160).rotate((0, 0, -90)).translate((w - 40, 0, 130)), side(w - 160).rotate((0, 0, 0)).translate((w / 2, l / 2 - 40, 130)), side(w - 160).rotate((0, 0, 180)).translate((w / 2, -l / 2 + 40, 130))], 'paint_blue', how='corrugated sheet, welded'); A.add('tool_container_frame', join(*[box(90, 90, h, 5, True).translate((x, y, 0)) for x in (45, w - 45) for y in (-l / 2 + 45, l / 2 - 45)], *[box(90, l, 110, 5).translate((x, 0, z)) for x in (45, w - 45) for z in (75, h - 75)], *[box(w, 90, 110, 5).translate((w / 2, y, z)) for y in (-l / 2 + 45, l / 2 - 45) for z in (75, h - 75)]), 'paint_blue'); A.add('tool_container_roof', join(box(w - 100, l - 100, 6, 1), *[box(w - 200, 30, 14, 3).translate((0, y, 6)) for y in np.arange(-l / 2 + 180, l / 2 - 100, 160)]), 'paint_blue', T(w / 2, 0, h - 30)); A.add('tool_container_corner_casting', box(130, 130, 118, 8) - box(60, 70, 200, 5) - box(200, 60, 50, 5), 'cast_raw', [T(x, y, z) for x in (60, w - 60) for y in (-l / 2 + 60, l / 2 - 60) for z in (58, h - 56)]); A.add('tool_container_floor', box(w - 100, l - 100, 30, 1), 'wood', T(w / 2, 0, 146))
        for s in (-1, 1): A.add('tool_container_door', join(box(40, l / 2 - 100, h - 280, 4), *[box(12, l / 2 - 240, 60, 3).translate((-22, 0, z)) for z in (-700, 0, 700)]), 'paint_blue', T(40, s * (l / 4 - 45), h / 2)); A.add('container_lock_bar', join(cyl(34, h - 240, 2, n=14).translate((0, 0, -(h - 240) / 2)), *[box(50, 60, 40, 4).translate((10, 0, z)) for z in (-900, -300, 300, 900)], box(20, 260, 36, 4).translate((-24, s * 110, -200))), 'galvanised', T(-6, s * 160, h / 2)); A.add('container_door_hinge', cyl(38, 120, 3, n=16), 'galvanised', [T(12, s * (l / 2 - 88), z) for z in (300, 800, 1300, 1800)])
        A.add('container_twist_lock', join(cyl(90, 60, 4, n=20), box(150, 150, 14, 2).translate((0, 0, -4)), box(140, 22, 22, 3).translate((90, 0, 30))), 'galvanised', [T(x, y, -2) for x in (60, w - 60) for y in (-l / 2 + 60, l / 2 - 60)]); A.add('container_sign', plate(520, 200, 2, r=10), 'marking_white', T(18, 340, 1700) @ RY(-90) @ RZ(-90)); A.add('container_sign_text', text('TOOLS A01', 66, 1), 'plastic_black', T(15.5, 340, 1700) @ RY(-90) @ RZ(-90))
    # navigation lights, fog horn, solar panel, battery box
    for q in (LAND + 12, LAND + 192):
        with A.inside(P(q, xo - 90, DECK)):
            A.add('nav_light_post', join(cyl(88.9, 1700, 1, n=20), box(200, 200, 14, 2, True), *[_hx(16, 10).translate((x, y, 14)) for x in (-70, 70) for y in (-70, 70)]), 'galvanised'); A.add('nav_light_base', join(lathe([(0, 0), (150, 0), (150, 20), (100, 40), (100, 130), (0, 130)], 32), box(70, 60, 60, 6).translate((110, 0, 80))), 'paint_yellow', T(0, 0, 1700)); A.add('nav_light_lens', lathe([(0, 0), (92, 0)] + [(96 + 5 * (i % 2), 8 + i * 9) for i in range(18)] + [(80, 175), (0, 188)], 32), 'polycarbonate', T(0, 0, 1830), why='yellow, five sea miles, all lamps of the farm flash together'); A.add('nav_light_core', cyl(60, 120, 4), 'lamp', T(0, 0, 1850)); A.add('nav_light_bird_spike', cyl(5, 150, 1, n=6), 'stainless', [T(0, 0, 2010) @ RZ(60 * i) @ RY(22) @ T(0, 0, 0) for i in range(6)]); A.add('nav_light_cable', cable([(110, 0, 1780), (170, 10, 1600), (60, 40, 1200), (48, 30, 400), (60, 50, 20)], 16, 26), 'cable_black')
    with A.inside(P(LAND - 16, xo - 200, DECK)):
        A.add('fog_horn_stand', join(cyl(114.3, 1000, 1, n=20), box(260, 260, 14, 2, True), box(420, 420, 12, 2).translate((0, 0, 1000))), 'galvanised'); A.add('fog_horn_emitter', join(cyl(380, 170, 14), *[mv(lathe([(16, 0), (30, 0), (60, 40), (66, 40), (66, 46), (56, 46), (24, 8), (16, 8)], 20), P(60 * i, 182, 85) @ RY(90)) for i in range(6)]), 'plastic_grey', [T(0, 0, 1010 + 185 * i) for i in range(4)], why='two miles in fog, once every thirty seconds'); A.add('fog_horn_cap', lathe([(0, 0), (215, 0), (215, 16), (60, 70), (0, 74)], 32), 'plastic_grey', T(0, 0, 1750))
    with A.inside(P(150, xo - 330, DECK)):
        tilt = 38; A.add('solar_panel_frame', join(box(1680, 40, 35, 2).translate((0, 480, 0)), box(1680, 40, 35, 2).translate((0, -480, 0)), box(40, 1000, 35, 2).translate((840, 0, 0)), box(40, 1000, 35, 2).translate((-840, 0, 0))), 'aluminium', T(0, 0, 1450) @ RZ(90) @ RX(tilt)); A.add('solar_panel_cell', box(152, 152, 4, 0) if False else plate(152, 152, 4, r=14), 'glass', [T(0, 0, 1450) @ RZ(90) @ RX(tilt) @ T(-728 + 161.7 * i, -404 + 161.6 * j, 6) for i in range(10) for j in range(6)], why='feeds the lanterns when the grid is off'); A.add('solar_panel_back', box(1660, 960, 5, 1), 'plastic_white', T(0, 0, 1450) @ RZ(90) @ RX(tilt) @ T(0, 0, 2)); A.add('solar_panel_stand', join(*[rhs(1260, 60, 60, 4).rotate((0, 90, 0)).translate((0, y, 630)) for y in (-560, 560)], rhs(1180, 60, 60, 4).rotate((0, 0, 90)).translate((0, 0, 1240)), *[box(180, 180, 12, 2, True).translate((0, y, 0)) for y in (-560, 560)]), 'galvanised')
        A.add('battery_box', join(box(420, 800, 560, 10, True).translate((0, 0, 60)), box(440, 820, 24, 6, True).translate((0, 0, 620)), box(330, 60, 60, 2, True).translate((0, 330, 0)), box(330, 60, 60, 2, True).translate((0, -330, 0)), *[box(14, 60, 90, 4).translate((-216, y, 560)) for y in (-250, 250)], *[box(8, 420, 10, 2).translate((-211, 0, z)) for z in range(200, 380, 30)]), 'paint_grey', T(-60, 0, 0)); A.add('solar_panel_cable', cable([(0, 200, 1400), (-40, 300, 1100), (-20, 380, 800), (-60, 380, 640)], 14, 20), 'cable_black')
    # life ring, extinguisher, stretcher box, measuring box, signs, lamps
    for q in (LAND + 9, 75, 195, 235):
        with A.inside(P(q, xo - 62, DECK)): A.add('life_ring', torus(640, 100, 40), 'paint_orange', T(-40, 0, 680) @ RY(90), why='with 30 m of line and a light that burns in water'); A.add('life_ring_band', join(*[mv(ring(112, 101, 60, 2, 20), RX(45 + 90 * i) @ T(0, 0, 0) @ T(0, 320, 0) @ RX(0) @ T(0, 0, -30)) for i in range(4)]), 'marking_white', T(-40, 0, 680)); A.add('life_ring_holder', join(box(16, 420, 60, 3).translate((26, 0, 330)), box(16, 60, 600, 3).translate((26, 0, 640)), box(130, 60, 12, 2).translate((-30, 0, 350))), 'stainless'); A.add('life_ring_line', join(*[torus(230 + 16 * (i % 3), 9, 24).translate((0, 0, i * 9)) for i in range(7)]), 'rope', T(-110, 0, 640) @ RY(90)); A.add('life_ring_light', join(cyl(70, 160, 8), lathe([(0, 160), (30, 160), (26, 200), (0, 212)], 16)), 'plastic_yellow', T(-60, 330, 300))
    with A.inside(P(168, R + 190, DECK)):
        A.add('measuring_box', join(box(260, 600, 760, 12), box(16, 560, 700, 5).translate((-136, 0, 0)), box(24, 30, 120, 5).translate((-150, 230, 0)), *[box(20, 40, 70, 4).translate((-140, -285, z)) for z in (-240, 240)], *[mv(gland(22), T(x, y, -380) @ RX(180)) for x in (-60, 50) for y in (-200, -100, 0, 100, 200)]), 'plastic_grey', T(0, 0, 1150), why='reads anode potential, strain, tilt and scour depth'); A.add('measuring_box_frame', join(*[channel(1500, 60, 40, 5).rotate((0, 90, 0)).translate((150, y, 760)) for y in (-220, 220)], *[box(40, 520, 40, 2).translate((150, 0, z)) for z in (840, 1460)]), 'galvanised'); A.add('measuring_box_plate', join(plate(200, 120, 1.5, r=5), *[text(t, 18, .6).translate((0, y, 1.4)) for t, y in (('CP MONITOR', 28), ('A01', -8), ('24 V DC', -40))]), 'data_plate', T(-145, -80, 1330) @ RY(-90) @ RZ(-90))
        for i, y in enumerate((-200, -100, 0, 100, 200)): A.add('measuring_cable', cable([(50, y, 745), (60, y * .9, 560), (120, y * .5 + 20, 300), (130, y * .4, -30)], 18, 20), ('cable_blue', 'cable_grey')[i % 2])
    for q in (-108, 20, 100, 215): lp = P(q, xo + 8, DECK); A.add('deck_lamp_post', join(pipe([(0, 0, 60), (0, 0, 2300), (-420, 0, 2560)], 60.3, r=200, n=14), box(24, 150, 200, 2).translate((-12 + 0, 0, 180))), 'galvanised', lp); A.add('deck_lamp_head', join(box(380, 190, 70, 14), *[box(8, 160, 26, 1).translate((x, 0, 44)) for x in range(-150, 151, 30)]), 'aluminium', lp @ T(-560, 0, 2600) @ RY(-14)); A.add('deck_lamp_glass', box(330, 150, 10, 3), 'lamp', lp @ T(-568, 0, 2563) @ RY(-14))
    for i in (-1, 1): lp = P(LAND + 7 * i, RIM - 130, DECK - 300); A.add('landing_flood_light', join(box(300, 260, 90, 12), *[box(260, 8, 40, 1).translate((0, y, 60)) for y in range(-100, 101, 25)], pipe([(0, -145, 0), (0, -145, 150), (0, 145, 150), (0, 145, 0)], 20, r=30)), 'aluminium', lp @ RY(28)); A.add('landing_flood_glass', box(260, 220, 10, 3), 'lamp', lp @ RY(28) @ T(0, 0, -49))
    with A.inside(P(-118, R + 190, DECK)): A.add('extinguisher_box', join(box(280, 360, 760, 20), box(12, 320, 700, 8).translate((-144, 0, 0)), box(20, 60, 26, 4).translate((-154, 130, 0))), 'paint_red', T(0, 0, 780)); A.add('extinguisher_box_stand', join(*[box(50, 50, 400, 3, True).translate((60, y, 0)) for y in (-140, 140)]), 'galvanised')
    with A.inside(P(128, R + 1950, DECK)): A.add('rescue_box', join(box(560, 2050, 480, 24, True).translate((0, 0, 70)), box(590, 2080, 60, 18, True).translate((0, 0, 540)), *[box(500, 70, 72, 3, True).translate((0, y, 0)) for y in (-800, 0, 800)], *[box(16, 90, 70, 5).translate((-300, y, 530)) for y in (-700, 0, 700)]), 'plastic_yellow', why='stretcher, first aid, rope set'); A.add('rescue_box_text', text('RESCUE', 190, 1.5), 'plastic_black', T(-281.5, 0, 320) @ RY(-90) @ RZ(-90))
    # cable tray and conduit under the deck, all round
    r = R + 420; A.add('under_deck_tray', join(*[CrossSection.revolve(poly([(r - 100, 0), (r - 98, 0), (r - 98, 58), (r - 100, 58)]), 200, 300), CrossSection.revolve(poly([(r + 98, 0), (r + 100, 0), (r + 100, 58), (r + 98, 58)]), 200, 300)], *[mv(box(202, 24, 10, 0), P(a, r, 6)) for a in np.arange(2, 300, 3.5)]), 'galvanised', RZ(-10) @ T(0, 0, DECK - 370)); A.add('under_deck_tray_hanger', join(box(240, 40, 8, 1).translate((0, 0, -4)), *[cyl(12, 90, 1, n=8).translate((x, 0, 0)) for x in (-112, 112)]), 'galvanised', [P(B0 + 18 * i, r, DECK - 370) for i in range(20) if ((B0 + 18 * i + 10) % 360) < 298])
    for i, (m, d) in enumerate((('cable_black', 26), ('cable_black', 26), ('cable_grey', 18), ('cable_orange', 14), ('cable_blue', 16))): g = np.random.default_rng(i); t = np.radians(np.linspace(-6, 285, 150)); A.add('under_deck_cable', pipe(np.c_[(r - 66 + 33 * i + 5 * np.sin(t * 7 + i)) * np.cos(t), (r - 66 + 33 * i + 5 * np.sin(t * 7 + i)) * np.sin(t), 0 * t + DECK - 370 + 12 + d / 2], d, r=0, n=7), m)
    A.add('tool_bucket', join(lathe([(110, 0), (150, 0), (165, 280), (155, 280), (141, 8), (0, 8), (0, 0)], 28), pipe(np.c_[160 * np.cos(np.linspace(0, pi, 14)), 0 * np.linspace(0, 1, 14), 275 + 150 * np.sin(np.linspace(0, pi, 14))], 6, r=0, n=6)), 'plastic_black', P(29, R + 700, DECK)); A.add('mooring_rope_coil', join(*[torus(520 - 26 * (i % 4), 28, 28).translate((0, 0, 14 + 25 * (i // 4))) for i in range(12)]), 'rope', P(208, R + 1900, DECK + 2))


def build():
    A = Asm('foundation', F.WORLD)
    for f in (pile, joint, tp, skirt, letters, wear, marks, platform, deck_rail, stairs, davit, boat_landing, j_tubes, cage, growth, sea_bed, stones, inside, deck_inside, deck_things): f(A)
    return A
