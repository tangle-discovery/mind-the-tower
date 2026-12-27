"""Cover and roof of the nacelle: laminate panels with foam ribs, flanges, louvres, hatches, helihoist deck, masts, lightning rods. Frame NAC.
Main sizes come from layout.py. Panel joints, rib spacing, laminate thickness, hatch and louvre sizes are assumed here and marked (a)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from kit import *
from layout import *

TOP, LOW = 'cover_top', 'cover'
X0, X1 = N.x; ZS = N.split_z
RINGS = [X0, q(200), q(5000), X1]                                     # joints between the three rings (a)
RIBS = [q(v) for v in (-4000, -3100, -2200, -900, 1100, 2050, 3050, 4600, 5400, 6500, 7350, 8700)]   # hoop ribs; the crane columns stand at four of them (a)
GEL, LAM, FD, FT, GAP = 1.2, 9., 88., 10., 14.                          # gelcoat, laminate with gelcoat, flange depth inwards, flange thickness, rubber between flanges (a)
RIB_H, RIB_W, SKIN = 85., 110., 5.                                     # foam rib height and width, laminate over it (a)
TOWER_R = Y.gear_od / 2; HOLE_R = TOWER_R + q(150)
COLY = q(4650) + 80; COLT = q(8950) + 30                               # the crane columns as `access` built them: middle of the column, and top of the eaves beam on it
G_ = lambda up: TOP if up else LOW


# ------------------------------------------------------------------ the skin as a surface
_px = np.r_[np.arange(X0, X1, q(50)), X1]
def _p1(x): p = cover_section(x, 96); hw = p[0, 0]; return hw, (p[24, 1] - p[72, 1]) / 2, (p[24, 1] + p[72, 1]) / 2, 2 * math.log(math.cos(pi / 4)) / math.log(p[12, 0] / hw)
_pt = np.array([_p1(x) for x in _px])
def par(x): return [np.interp(x, _px, _pt[:, i]) for i in range(4)]      # half width, half height, middle height, exponent of the outline
def wall_y(x, z): hw, hz, zc, e = par(x); return hw * np.maximum(1 - np.abs((z - zc) / hz) ** e, 0) ** (1 / e)
def roof_z(x, y, s=1): hw, hz, zc, e = par(x); return zc + s * hz * np.maximum(1 - np.abs(y / hw) ** e, 0) ** (1 / e)
def _F(p): hw, hz, zc, e = par(p[..., 0]); return (np.abs(p[..., 1] / hw) ** e + np.abs((p[..., 2] - zc) / hz) ** e) ** (1 / e)
def _unit(v): return v / np.linalg.norm(v, axis=-1, keepdims=True)
def _grad(f, p, h=8.): return _unit(np.stack([f(p + np.eye(3)[i] * h) - f(p - np.eye(3)[i] * h) for i in range(3)], -1))
def nrm(p): return _grad(_F, np.asarray(p, float))
@functools.lru_cache(None)
def _tab(up, x):
    hw, hz, zc, e = par(x); th0 = math.atan2(ZS - zc, float(wall_y(x, ZS))); th = np.linspace(th0, pi - th0, 1601) if up else np.linspace(pi - th0, 2 * pi + th0, 1601)
    r = (np.abs(np.cos(th) / hw) ** e + np.abs(np.sin(th) / hz) ** e) ** (-1 / e); y, z = r * np.cos(th), zc + r * np.sin(th); d = np.diff(np.c_[y, z], axis=0); ds = np.linalg.norm(d, axis=1); an = np.unwrap(np.arctan2(d[:, 1], d[:, 0])); tu = np.r_[0, np.abs(np.diff(an))]
    w = .5 * ds / ds.sum() + .5 * tu / tu.sum(); return np.r_[0, np.cumsum(w)] / w.sum(), th, y, z, np.r_[0, np.cumsum(ds)]
def pts(up, x, t): """points on the outside: t runs 0 to 1, for the roof half from left (+y) over the top to the right, for the lower half back underneath"""; tt, th, y, z, s = _tab(up, round(float(x), 1)); return np.stack([np.full(np.shape(t), float(x)), np.interp(t, tt, y), np.interp(t, tt, z)], -1)
def t_at(up, x, y, z): tt, th, *_ = _tab(up, round(float(x), 1)); a = math.atan2(z - par(x)[2], y); a = (a if a > -pi / 2 else a + 2 * pi) if up else a % (2 * pi); a = a + 2 * pi if not up and a < th[0] - 1e-6 else a; return float(np.interp(a, th, tt))
def t_wall(up, x, s, z): return t_at(up, x, s * float(wall_y(x, z)), z)
def t_roof(up, x, y): return t_at(up, x, y, float(roof_z(x, y, 1 if up else -1)))
def _arc(up, x, t): tt, th, y, z, s = _tab(up, round(float(x), 1)); return float(np.interp(t, tt, s))
def t_in(up, x, t, d): """t moved d millimetres along the outline"""; tt, th, y, z, s = _tab(up, round(float(x), 1)); return float(np.interp(np.interp(t, tt, s) + d, s, tt))
def t_every(up, x, step, ends=60.):
    tt, th, y, z, s = _tab(up, round(float(x), 1)); n = int((s[-1] - 2 * ends) // step); return np.interp(np.linspace(ends, s[-1] - ends, n + 1), s, tt)

def wall(s, x, z, d=0., inside=False): """a place on the side wall, z outwards, y up; d deep in the wall; inside=True looks into the room"""; p = np.array([x, s * float(wall_y(x, z)), z]); n = nrm(p); return aim(p - n * d, -n if inside else n)
def roof(x, y, d=0., inside=False): """a place on the roof, z outwards, x along the nacelle"""; p = np.array([x, y, float(roof_z(x, y))]); n = nrm(p); return aim(p - n * d, -n if inside else n, (0, 1, 0))
def belly(x, y, d=0., inside=False): p = np.array([x, y, float(roof_z(x, y, -1))]); n = nrm(p); return aim(p - n * d, -n if inside else n, (0, 1, 0))
_R1 = par(X1); BULGE = q(220)
def rear_x(y, z): r = (np.abs(y / _R1[0]) ** _R1[3] + np.abs((z - _R1[2]) / _R1[1]) ** _R1[3]) ** (1 / _R1[3]); return X1 + GAP / 2 + LAM + BULGE * (1 - np.minimum(r, 1.2) ** 4)
def rear_p(y, z): y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float)); return np.stack([rear_x(y, z), y, z], -1)
def rear_n(p): return _grad(lambda v: v[..., 0] - rear_x(v[..., 1], v[..., 2]), p)
def rear(y, z, d=0., inside=False): p = rear_p(y, z); n = rear_n(p); return aim(p - n * d, -n if inside else n)


# ------------------------------------------------------------------ solids that follow the skin
def _fix(V, F): m = _mesh_signed(V, F); return m
def _mesh_signed(V, F):
    V, F = np.asarray(V, float), np.asarray(F); a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; o = V.mean(0); vol = np.einsum('ij,ij->i', a - o, np.cross(b - o, c - o)).sum(); return from_mesh(V, F if vol > 0 else F[:, ::-1])
def slab(P, Nn, d0, d1):
    """closed solid between depth d0 and d1 under a grid of surface points"""
    nu, nv = P.shape[:2]; V = np.concatenate([(P - Nn * d0).reshape(-1, 3), (P - Nn * d1).reshape(-1, 3)]); k = nu * nv; i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing='ij'); a, b, c, e = (i * nv + j).ravel(), (i * nv + j + 1).ravel(), ((i + 1) * nv + j).ravel(), ((i + 1) * nv + j + 1).ravel()
    F = [np.c_[a, b, e], np.c_[a, e, c], np.c_[a, e, b] + k, np.c_[a, c, e] + k]
    rim = np.r_[np.arange(nv), nv - 1 + nv * np.arange(1, nu), (nu - 1) * nv + np.arange(nv - 2, -1, -1), nv * np.arange(nu - 2, 0, -1)]; r2 = np.roll(rim, -1); F += [np.c_[rim, r2 + k, r2], np.c_[rim, rim + k, r2 + k]]; return _mesh_signed(V, np.concatenate(F))
def carry(P, Nn, sec):
    """an outline (across, depth) carried along points on the skin"""
    P, Nn = np.asarray(P, float), np.asarray(Nn, float); t = _unit(np.gradient(P, axis=0)); B_ = _unit(np.cross(t, Nn)); s = np.array(sec, float); area = .5 * np.sum(s[:, 0] * np.roll(s[:, 1], -1) - np.roll(s[:, 0], -1) * s[:, 1]); s = s if area > 0 else s[::-1]; n, k = len(P), len(s)
    V = (P[:, None] + s[None, :, 0, None] * B_[:, None] - s[None, :, 1, None] * Nn[:, None]).reshape(-1, 3); i, j = [m.ravel() for m in np.meshgrid(np.arange(n - 1), np.arange(k), indexing='ij')]; a, b, c, e = i * k + j, i * k + (j + 1) % k, (i + 1) * k + j, (i + 1) * k + (j + 1) % k; tr = np.array(triangulate([s]))
    return _mesh_signed(V, np.concatenate([np.c_[a, b, e], np.c_[a, e, c], tr[:, ::-1], tr + (n - 1) * k]))
def hoop(up, x, sec, t0=0., t1=1., n=60): """outline carried round the skin at station x; across = along x"""; P = pts(up, x, np.linspace(t0, t1, n)); return carry(P, nrm(P), [(-a if up else -a, d) for a, d in sec])
def along(up, tf, x0, x1, sec, n=None): """outline carried along x; tf: t, or a function of x"""; xs = np.linspace(x0, x1, n or max(2, int((x1 - x0) / 350) + 2)); P = np.array([pts(up, x, tf(x) if callable(tf) else tf) for x in xs]); return carry(P, nrm(P), sec)
def drape(solid, fn, size=160.):
    """bend a flat thing lying on z=0 onto the skin: fn(u, v) gives surface points and normals"""
    def w(v): v = np.asarray(v); p, n = fn(v[:, 0], v[:, 1]); return p + n * v[:, 2:3]
    return solid.refine_to_length(size).warp_batch(w)
def on_wall(s, xc, zc): return lambda u, v: (lambda p: (p, nrm(p)))(np.stack([xc - s * u, s * wall_y(xc - s * u, zc + v), zc + v], -1))
def on_roof(xc, yc, a=0): c, k = math.cos(math.radians(a)), math.sin(math.radians(a)); return lambda u, v: (lambda x, y: (lambda p: (p, nrm(p)))(np.stack([x, y, roof_z(x, y)], -1)))(xc + c * u - k * v, yc + k * u + c * v)
def on_rear(yc, zc): return lambda u, v: (lambda p: (p, rear_n(p)))(rear_p(yc + u, zc + v))


# ------------------------------------------------------------------ small fasteners of our own (rows of hundreds)
def hexa(af, h): r = af / math.sqrt(3); a = np.arange(6) * pi / 3; ring_ = lambda k, z: np.c_[k * r * np.cos(a), k * r * np.sin(a), 0 * a + z]; return Manifold.hull_points(np.concatenate([ring_(1, 0), ring_(1, h * .75), ring_(.86, h)]))
SHANK = {}                                                               # every fastener below tells how long its shank is, so that `drill_all` can make the holes
def _tool(s, d, l): SHANK[id(s)] = (d, l); return s
@functools.lru_cache(None)
def tbolt(d, grip, dome=False):
    """through bolt: head on z=0, washer, nut and washer under the grip"""
    af, h, w = BOLT[d][1:]; t = .16 * d; head = Manifold.hull_points(np.array([[r * math.cos(a), r * math.sin(a), z] for r, z in ((.95 * d, 0), (.85 * d, .28 * d), (.45 * d, .5 * d)) for a in np.arange(12) * pi / 6])) if dome else hexa(af, h).translate((0, 0, t))
    return _tool(join(head, cyl(w, t, 0, n=12), cyl(d, grip + 1.4 * d, 0, n=8).translate((0, 0, -grip - 1.4 * d)), cyl(w, t, 0, n=8).translate((0, 0, -grip - t)), Manifold.extrude(CrossSection.circle(af / math.sqrt(3), 6), .8 * d).translate((0, 0, -grip - t - .8 * d))), d, grip)
@functools.lru_cache(None)
def hbolt(d, l=None): """head and washer; the shank sits in a blind hole"""; af, h, w = BOLT[d][1:]; t = .16 * d; l = l or 2 * d; return _tool(join(hexa(af, h).translate((0, 0, t)), cyl(w, t, 0, n=14), cyl(d, l, 0, n=8).translate((0, 0, -l))), d, l)
@functools.lru_cache(None)
def head(d): """head and washer alone, for screws that are drawn in one solid with what they hold"""; af, h, w = BOLT[d][1:]; t = .16 * d; return join(hexa(af, h).translate((0, 0, t)), cyl(w, t + .4, 0, n=14).translate((0, 0, -.4)))
@functools.lru_cache(None)
def phead(d): return Manifold.hull_points(np.array([[r * math.cos(a), r * math.sin(a), z] for r, z in ((d, -.4), (d, .3 * d), (.6 * d, .6 * d)) for a in np.arange(10) * pi / 5]))
@functools.lru_cache(None)
def pan(d): """pan head screw"""; return _tool(join(Manifold.hull_points(np.array([[r * math.cos(a), r * math.sin(a), z] for r, z in ((d, 0), (d, .3 * d), (.6 * d, .6 * d)) for a in np.arange(10) * pi / 5])), cyl(d, 1.4 * d, 0, n=8).translate((0, 0, -1.4 * d))), d, 1.4 * d)
def drill_all(A):
    """a hole for every bolt, in everything it goes through. A part that stands in many places is drilled as its first place asks"""
    M, D = [], []
    for p in A.parts:
        if id(p['solid']) in SHANK: d, l = SHANK[id(p['solid'])]; M += p['at']; D += [(d, l)] * len(p['at'])
    M, D = np.array(M), np.array(D); a = M[:, :3, 3]; b = a - M[:, :3, 2] * D[:, 1:]; lo, hi = np.minimum(a, b) - D[:, :1], np.maximum(a, b) + D[:, :1]
    skip = ('paint', 'streak', 'run', 'grime', 'text', 'name_', 'note', 'stencil', 'number', 'mesh', 'net', 'sealant', 'grating', 'cable', 'conductor')
    for p in A.parts:
        if id(p['solid']) in SHANK or any(w in p['name'] for w in skip): continue
        m = p['at'][0]; q8 = np.array(p['solid'].bounding_box()).reshape(2, 3); c = np.array([[q8[i, 0], q8[j, 1], q8[k, 2], 1] for i in (0, 1) for j in (0, 1) for k in (0, 1)]) @ m.T; near = np.flatnonzero((lo <= c[:, :3].max(0)).all(1) & (hi >= c[:, :3].min(0)).all(1))
        if not len(near): continue
        me = p['solid'].to_mesh(); W_ = np.asarray(me.vert_properties)[:, :3] @ m[:3, :3].T + m[:3, 3]; tr = W_[np.asarray(me.tri_verts)]; tl, th = tr.min(1), tr.max(1); v = np.linalg.inv(m); t = []
        for k in near:
            if ((tl <= hi[k]) & (th >= lo[k])).all(1).any(): d, l = D[k]; t.append(mv(cyl(d + .7, l + 1.4, 0, n=8).translate((0, 0, -l - .7)), v @ M[k]))
        if t:
            s = cut(p['solid'], t)
            if not s.is_empty(): p['solid'] = s
@functools.lru_cache(None)
def stripe(d): af, h, w = BOLT[d][1:]; return join(Manifold.cube((d * .3, w * .62, .6), True).translate((0, w * .28, h + .16 * d + .2)), Manifold.cube((d * .3, .8, h), True).translate((0, af * .53, h / 2 + .16 * d)))
def bolts(A, name, d, grip, at, g, mat='bolt_zinc', mark=True, dome=False, **k):
    A.add(name, tbolt(d, grip, dome), mat, at, group=g, **k)
    if mark: A.add(name + '_paint', stripe(d), 'marking_red', [a @ RX(180) @ T(0, 0, grip - 0.) for a in at] if dome else at, group=g)
@functools.lru_cache(None)
def mesh_panel(w, h, p=50, d=4):
    """welded wire mesh, wires in two layers"""
    a = [Manifold.cube((d, h, d), True).translate((x, 0, d * .52)) for x in np.linspace(-w / 2 + d, w / 2 - d, max(2, int(w / p) + 1))]; b = [Manifold.cube((w, d, d), True).translate((0, y, -d * .52)) for y in np.linspace(-h / 2 + d, h / 2 - d, max(2, int(h / p) + 1))]; return join(a + b)


@functools.lru_cache(None)
def clip(d, h=0): """saddle clip for a wire or conduit along z; its foot stands h under the wire towards -x"""; return join(ring(d + 5, d, 16, 0, n=16), box(4, d * 2.6, 16, 0).translate((-d / 2 - 2 - h, 0, 8)), box(h + 3, 14, 14, 0).translate((-d / 2 - 1 - h / 2, 0, 8)) if h > 3 else box(3, d * .8, 16, 0).translate((-d / 2 - 1.2, 0, 8)), phead(5).rotate((0, 90, 0)).translate((-d / 2 - h, d, 8)), phead(5).rotate((0, 90, 0)).translate((-d / 2 - h, -d, 8))).translate((0, 0, -8))
def wire(A, name, path, d, mat, g, step=600, r=None, out=None, h=0, clip_mat='stainless', drop=None, **k):
    """wire, tube or conduit with its clips; out: function that gives the direction from the wire to the free side at a point"""
    p = np.asarray(path, float); p = bends(p, r) if r else p; A.add(name, pipe(p, d, r=0), mat, group=g, **k); o = []
    for m in stations(p, step):
        if drop and drop(m[:3, 3]): continue
        u = np.array(out(m[:3, 3]) if out else (0, 0, 1) if abs(m[2, 2]) < .8 else (-1, 0, 0), float); t = m[:3, 2]; u = u - (u @ t) * t; u /= np.linalg.norm(u); w = np.eye(4); w[:3, 0], w[:3, 1], w[:3, 2], w[:3, 3] = u, np.cross(t, u), t, m[:3, 3]; o.append(w)
    A.add(name + '_clip', clip(d, h), clip_mat, o, group=g)


# ------------------------------------------------------------------ openings: (place, width, height, corner radius). Local x is horizontal, y up or across
LUG = q(2550), q(1550)                                                                    # the bedplate's tail lifting lugs, one a side (agreed with the coordinator)
LIFT, LIFT_W = (q(2585), q(1550)), 730.                                                   # hatch over each lug, 706 clear: between two hoops, two stringers, the deck beam and two deck joists (a)
HATCH_A, HATCH_B = (q(-1550), q(-2600)), (q(7890), q(-1300))                                     # roof hatches (a)
WIN = [(s, q(x), q(7700)) for s in (1, -1) for x in (-1550, 3825, 6930)]; WW, WH = 620, 420       # windows (a)
LV = [(s, q(5950), q(z), up) for s in (1, -1) for z, up in ((6000, True), (2700, False))]; LW, LH = q(860), q(1300)      # louvres in the side walls (a)
INL = (1, q(3800), q(5230)); IW, IH = q(1300), q(1340)                                            # the air inlet of `cooling` stands behind this one
RL = [(s * q(2400), q(6500)) for s in (1, -1)]; RLW, RLH = q(1500), q(1700)                      # louvres in the rear wall (a)
DOOR = dict(w=q(2400), z0=q(660), z1=q(3060))                                                    # rear door, two leaves (a)
BHX, BHY = N.hatch['x'], N.hatch['y']
DRAINS = [(q(x), s * q(y)) for x, y in ((-3800, 1030), (3800, 1500), (5950, 1500)) for s in (1, -1)]                     # floor drains in the belly (a)
PIPES = [(PORT.coolant[k][0][0], PORT.coolant[k][0][1]) for k in (0, 1)]
def blocks(m=0.):
    """every opening as a solid; m: how much further the ribs stay away"""
    c = lambda pl, w, h, r: mv(extrude(rect(w + 2 * m, h + 2 * m, r + m), 900).translate((0, 0, -500)), pl); up, lo, re = [], [], []
    up += [c(roof(*HATCH_A), 900, 900, 60), c(roof(*HATCH_B), 720, 720, 60)] + [c(roof(LIFT[0], s * LIFT[1]), LIFT_W, LIFT_W, 45) for s in (1, -1)] + [c(wall(s, x, z), WW, WH, 90) for s, x, z in WIN] + [c(wall(s, x, z), LW, LH, 30) for s, x, z, u in LV if u] + [c(wall(*INL), IW, IH, 30)] + [cyl(270 + 2 * m, q(900), 0).translate((x, y, float(roof_z(x, y)) - q(500))) for x, y in PIPES]
    up += [cyl(190 + 2 * m, q(1100), 0).translate((x, s * COLY, q(9100))) for x in N.columns_x[1:3] for s in (1, -1)]
    lo += [cyl(60 + 3.4 * m, 300, 0, n=24).translate((x, y, N.z[0] - 150)) for x, y in DRAINS] + [c(wall(s, x, z), LW, LH, 30) for s, x, z, u in LV if not u] + [cyl(2 * (HOLE_R + m), q(900), 0, n=180).translate((0, 0, N.z[0] - q(400))), extrude(rect(BHX[1] - BHX[0] + 2 * m, 2 * BHY + 2 * m, 40), q(700)).translate((sum(BHX) / 2, 0, N.z[0] - q(300)))]
    re += [c(rear(y, z), RLW, RLH, 30) for y, z in RL] + [c(rear(0, (DOOR['z0'] + DOOR['z1']) / 2), DOOR['w'], DOOR['z1'] - DOOR['z0'], 30)]; return up, lo, re


# ------------------------------------------------------------------ panels, flanges, seals, bolts
def flange_sec(s): """moulded flange with a radius to the skin; s=+1: panel lies on the +a side"""; h = GAP / 2; return [(s * h, LAM - 2), (s * (h + 34), LAM - 2), (s * (h + 34), LAM), (s * (h + 16), LAM + 5), (s * (h + FT), LAM + 18), (s * (h + FT), FD - 3), (s * (h + FT - 3), FD), (s * h, FD)]
SEAL = [(-GAP / 2, 12.), (GAP / 2, 12.), (GAP / 2, FD - 14), (-GAP / 2, FD - 14)]      # the rubber lies 12 under the skin: a dark joint 14 wide
ROW, STEP = 60., 250.                                                    # screws of the panel edges: 60 either side of the joint, 250 apart
BAR = [(ROW - 18, LAM), (ROW + 18, LAM), (ROW + 18, LAM + 5), (ROW - 18, LAM + 5)]
@functools.lru_cache(None)
def edge_screw():
    """M12 with a washer outside, through skin and backing bar, nut inside. z=0 is the skin"""
    g = LAM + 5; return join(hexa(18, 7.5).translate((0, 0, 2.5)), cyl(24, 2.6, 0, n=12), cyl(12, g + 15, 0, n=6).translate((0, 0, -g - 15)), Manifold.extrude(CrossSection.circle(18 / math.sqrt(3), 6), 10).translate((0, 0, -g - 10)))
@functools.lru_cache(None)
def screw_sealant(): return lathe([(11.4, -.6), (15.8, -.6), (11.4, 2.3)], 11)
def edge_places(up, x, side, step=STEP):
    """screw places beside a ring joint; side +1 downwind of it, -1 upwind"""
    xs = x + side * ROW; P = pts(up, xs, t_every(up, xs, step, 125)); return [aim(p, n) for p, n in zip(P, nrm(P))]
def split_places(up, t, xa, xb):
    """screw places along a joint that runs along x: t 0, 1 the split, .5 the middle of roof and belly"""
    n = int((xb - xa - 2 * 125) // STEP); o = []
    for x in np.linspace(xa + 125, xb - 125, n + 1):
        L = _tab(up, round(float(x), 1))[4][-1]; k = _arc(up, x, t)
        for a in ((k + ROW,) if t == 0 else (k - ROW,) if t == 1 else (k - ROW, k + ROW)): tt = _tab(up, round(float(x), 1)); p = pts(up, x, float(np.interp(a, tt[4], tt[0]))); o.append(aim(p, nrm(p)))
    return o
def panel_screws(up):
    """every screw of the panel edges of one half, body only"""
    o = [m for x, sd in ((RINGS[0], 1), (RINGS[1], -1), (RINGS[1], 1), (RINGS[2], -1), (RINGS[2], 1), (RINGS[3], -1)) for m in edge_places(up, x, sd)]
    for i in range(3): o += [m for t in (0., .5, 1.) for m in split_places(up, t, RINGS[i] + ROW, RINGS[i + 1] - ROW)]
    def free(m):
        x, y, z = m[:3, 3]; side = abs(z - ZS) < 90; a = abs(y)
        if a < 45 or up and abs(x - MX) < q(232) and min(abs(y - v) for v in MY) < q(232): return False                                # the middle flange; the feet of the masts
        if up and (abs(a - q(4430)) < 26 or a > q(4000) and min(abs(x - v) for v in (q(-3600), q(8950))) < 26): return False                 # the lightning conductors
        return not (side and min(abs(x - v) for v in (q(-2700), q(4850), q(9250))) < 44)                                                # the downspouts
    H_ = _holes(up); return [m for m in o if free(m) and not any(_near(m[:3, 3], h) for h in H_)]
def drill(ats, d=13.4): return at_all(cyl(d, 60, 0, n=8).translate((0, 0, -40)), ats) if ats else None
def copper_sec(s): h = GAP / 2 + FT; return [(s * h, FD - 24), (s * (h + 1), FD - 24), (s * (h + 1), FD + 1), (s * (h - FT + 1), FD + 1), (s * (h - FT + 1), FD), (s * h, FD)]

def waves(P):
    """depth of the faint waves in the gelcoat: 0 to 0.7 mm (a). Slow bulges from the mould, and the hoop ribs printing through"""
    x, y, z = P[..., 0], P[..., 1], P[..., 2]; w = .18 * (1 + np.sin(x / 210 + 1.3 * np.sin(z / 900)) * np.sin(z / 260 + y / 310 + x / 1500)); return w + .34 * sum(np.exp(-((x - r) / q(75)) ** 2) for r in RIBS)
def panels(A, up_c, lo_c):
    why = 'keeps salt air and rain off the machine; made in pieces that a truck can carry'; how = 'vacuum infused glass and polyester in a female mould, gelcoat first, flanges moulded in'
    names = ('left', 'right')
    SC = {up: panel_screws(up) for up in (True, False)}; DR = {up: (np.array([m[:3, 3] for m in SC[up]]), [drill([m]) for m in SC[up]]) for up in SC}
    def dr(up, solid, m=30): b = np.array(solid.bounding_box()).reshape(2, 3); P, D = DR[up]; return [D[k] for k in np.flatnonzero(((P > b[0] - m) & (P < b[1] + m)).all(1))]
    for up in (True, False):
        c = up_c if up else lo_c; A.add('panel_edge_screw', edge_screw(), 'bolt_zinc', SC[up], group=G_(up), why='pulls the edge of the skin down on its bar; the row you see beside every joint', how='M12 A4, washer 24, 250 apart'); A.add('edge_screw_sealant', screw_sealant(), 'silicone_grey', SC[up], group=G_(up), why='a little sealant under each washer', how='squeezed out when the screw went home')
        bars = [hoop(up, x + 0, [(sd * a, d) for a, d in BAR], .004, .996, 128) for x, sd in ((RINGS[0], 1), (RINGS[1], -1), (RINGS[1], 1), (RINGS[2], -1), (RINGS[2], 1), (RINGS[3], -1))]
        for b in bars:
            for k in cut(b, c, dr(up, b), box(3e4, 90, 3e4, 0)).decompose(): A.add('edge_backing_bar', k, 'aluminium', group=G_(up), why='spreads the pull of the edge screws', how='flat bar 36 x 5, glued to the skin')
        for i in range(3):
            for t, sg in ((0., (1,)), (1., (-1,)), (.5, (1, -1))):
                for e in sg:
                    b = along(up, t, RINGS[i] + ROW + 40, RINGS[i + 1] - ROW - 40, [(e * a, d) for a, d in BAR], 26)
                    for k in cut(b, c, dr(up, b)).decompose(): A.add('edge_backing_bar', k, 'aluminium', group=G_(up))
    for i in range(3):
        xa, xb = RINGS[i] + GAP / 2, RINGS[i + 1] - GAP / 2; xs = np.unique(np.r_[np.linspace(xa, xb, int((xb - xa) / q(190)) + 2), [x + d for x in RIBS if xa + 90 < x < xb - 90 for d in (-q(75), 0, q(75))]]); xs = xs[np.r_[True, np.diff(xs) > 25]]; xs[-1] = xb
        for up in (True, False):
            for h in (0, 1):
                e = .0005; ts = np.linspace(.5 * h, .5 * h + .5, 64); P = np.array([pts(up, x, ts) for x in xs]); lo = ts[0], ts[-1]; Nn = nrm(P)
                # the edge along the joint is pulled back by half the rubber
                for r in range(len(xs)): d0, d1 = _unit(P[r, 1] - P[r, 0]), _unit(P[r, -2] - P[r, -1]); P[r, 0] += d0 * GAP / 2; P[r, -1] += d1 * GAP / 2
                gel = slab(P, Nn, waves(P)[..., None], GEL); c = (up_c if up else lo_c) + dr(up, gel); gel = cut(gel, c); lam = slab(P, Nn, GEL, LAM)
                fl = [hoop(up, RINGS[i + k_], flange_sec(1 - 2 * k_), t_in(up, RINGS[i + k_], lo[0], GAP / 2), t_in(up, RINGS[i + k_], lo[1], -GAP / 2), n=64) for k_ in (0, 1)] + [along(up, t, xa, xb, flange_sec(sg)) for t, sg in ((ts[0], 1), (ts[-1], -1))]
                fl = [f for f in fl]; body = cut(join(lam, fl), c); body = _trim(body, up, h)
                nm = f'{"roof" if up else "lower"}_panel'; A.add(nm + '_gelcoat', gel, 'gelcoat', group=G_(up), why='the weather side: smooth, white, holds the lightning mesh under it', how='sprayed in the mould 1.2 mm thick'); A.add(nm + '_laminate', body, 'laminate', group=G_(up), why=why, how=how)
    # rubber, copper edge, bolts at ring joints
    for j, x in enumerate(RINGS):
        for up in (True, False):
            c = up_c if up else lo_c; s = join([cut(hoop(up, x, SEAL, t_in(up, x, a_, GAP / 2), t_in(up, x, b_, -GAP / 2), n=64), c) for a_, b_ in ((0., .5), (.5, 1.))]); A.add('ring_joint_rubber', s, 'rubber', group=G_(up), why='seals the joint and takes the noise out of it', how='EPDM strip, glued on one flange')
            if 0 < j < 3: A.add('lightning_mesh_edge', cut(hoop(up, x, copper_sec(1), .01, .99, n=128), c), 'copper', group=G_(up), why='brings the copper mesh of one panel to the next', how='mesh folded over the flange before infusion')
            P = pts(up, x, t_every(up, x, 250, 110)); Nn = nrm(P); at = [aim(p + np.array([GAP / 2 + FT, 0, 0]) - n * 52, (1, 0, 0)) for p, n in zip(P, Nn)]; at = [m for m in at if abs(m[1, 3]) > 60 and not any(_near(m[:3, 3], o) for o in _holes(up))]
            bolts(A, 'ring_joint_bolt', 16, GAP + 2 * FT, at, G_(up), why='panels come off one by one with the crane', how='M16 A4 with nut, 250 apart')
    # along the split and along the middle of roof and belly
    for i in range(3):
        xa, xb = RINGS[i] + 20, RINGS[i + 1] - 20; n = int((xb - xa - 200) // 250); xx = np.linspace(xa + 110, xb - 110, n + 1)
        for t in (0., 1.):
            A.add('split_joint_rubber', along(True, t, RINGS[i] + .2, RINGS[i + 1] - .2, SEAL), 'rubber', group=LOW, why='the upper half sits down on this strip', how='EPDM hollow strip')
            p = np.array([pts(True, x, t) for x in xx]); nn = nrm(p); at = [aim(a + np.array([0, 0, GAP / 2 + FT]) - m * np.array([1, 1, 0]) * 52, (0, 0, 1)) for a, m in zip(p, nn)]; bolts(A, 'split_joint_bolt', 16, GAP + 2 * FT, at, TOP, why='out they come and the upper half lifts off', how='M16 A4, 250 apart')
        for up in (True, False):
            c = up_c if up else lo_c; s = cut(along(up, .5, RINGS[i] + .2, RINGS[i + 1] - .2, SEAL), c); A.add('middle_joint_rubber', s, 'rubber', group=G_(up)); A.add('lightning_mesh_edge', cut(along(up, .5, xa, xb, copper_sec(1)), c), 'copper', group=G_(up))
            p = np.array([pts(up, x, .5) for x in xx]); at = [aim(a + np.array([0, (GAP / 2 + FT), 0]) + np.array([0, 0, -52 if up else 52]), (0, 1, 0)) for a in p]; at = [m for m in at if not any(_near(m[:3, 3], o) for o in _holes(up))]; bolts(A, 'middle_joint_bolt', 16, GAP + 2 * FT, at, G_(up))
def _trim(body, up, h): return body
_H = {}
def _holes(up):
    if up not in _H: _H[up] = blocks(30)[0 if up else 1]
    return _H[up]
def _near(p, s): b = s.bounding_box(); return all(b[i] < p[i] < b[i + 3] for i in range(3)) and not (Manifold.cube((2, 2, 2), True).translate(tuple(p)) ^ s).is_empty()


# ------------------------------------------------------------------ ribs
def hat(w, h, foot=58): """foam core, and the laminate over it with its two feet"""; a, b, d = w / 2, w / 2 * .72, LAM; s = SKIN; return [(-a, d), (a, d), (b, d + h), (-b, d + h)], [(-a - foot, d), (-a, d), (-b, d + h), (b, d + h), (a, d), (a + foot, d), (a + foot, d + 2), (a + s + 4, d + s), (b + s, d + h + s * .6), (b + s * .6, d + h + s), (-b - s * .6, d + h + s), (-b - s, d + h + s * .6), (-a - s - 4, d + s), (-a - foot, d + 2)]
def stringer_t(up): X = q(2500); return [t_wall(up, X, s, q(z)) for s in (1, -1) for z in ((5700, 7100, 8500) if up else (3500, 2000, 900))] + [t_roof(up, X, q(y)) for y in ((-3700, -2050, -1000, 1000, 2050, 3700) if up else (-3700, -2050, -900, 900, 2050, 3700))]
MATS = [(RIBS[a], RIBS[a + 1]) for a in (4, 5, 6, 9, 10)]; MATZ = ((4560, 5600), (5800, 7000))                 # bays with sound mats (a)
def has_mat(s, xa, z0): return any(xa == a for a, _ in MATS) and not ((s, xa) == (1, RIBS[6]) or z0 > 5700 and xa == RIBS[8])
def ribs(A, up_c, lo_c):
    foam, skin = hat(RIB_W, RIB_H); f2, s2 = hat(84, 58, 48); why = 'stiffens the thin skin against wind of 70 m/s'; how = 'PVC foam strip glued on the skin, two layers of glass over it'
    for up in (True, False):
        c = up_c if up else lo_c
        for x in RIBS:
            cx = c if up or x != RIBS[-1] else c + [box(q(240), 54, q(360), 0).translate((x, s * q(4620), q(436))) for s in (1, -1)]     # room for the bolted joint in the side beam of `access`
            for h in (0, 1):
                sd = 1 if (h == 0) == up else -1; e0, e1 = t_wall(up, x, sd, ZS + (130 if up else -130)), t_roof(up, x, sd * 125); a, b = min(e0, e1), max(e0, e1)
                for nm, sec, mat in (('hoop_rib_foam', foam, 'foam_core'), ('hoop_rib_laminate', skin, 'laminate')):
                    s = cut(hoop(up, x, [(u, v + (2.8 if x > q(8200) else 0)) for u, v in sec], a, b, 60), cx)
                    for k in [k for k in s.decompose() if k.volume() > 2e5]: A.add(nm, k, mat, group=G_(up), why=why, how=how)
        T_ = stringer_t(up); cs = c + [box(q(700), q(480), q(900), 0).translate((MX + q(140), y, float(roof_z(MX, y)))) for y in MY if up and y]    # the backing plates of the outer masts lie here
        xs = sorted(RIBS + RINGS)
        for xa, xb in zip(xs, xs[1:]):
            a, b = [x + sg * ((RIB_W / 2 + 60) if x in RIBS else ROW + 45) for x, sg in ((xa, 1), (xb, -1))]
            if b - a < 200: continue
            for t in T_:
                for nm, sec, mat in (('stringer_foam', f2, 'foam_core'), ('stringer_laminate', s2, 'laminate')):
                    s = cut(along(up, t, a, b, sec, 8 if xa < RIBS[1] else 6 if xa > q(8200) else None), cs)
                    for k in [k for k in s.decompose() if k.volume() > 1e5]: A.add(nm, k, mat, group=G_(up), why='carries the skin from hoop to hoop', how=how)


def layup(A, up_c, lo_c):
    """what a moulded panel shows inside: laps of the glass cloth, and the plugs where the resin came in"""
    xs = sorted(RIBS + RINGS)
    for up in (True, False):
        c = up_c if up else lo_c
        for xa, xb in zip(xs, xs[1:]):
            if xb - xa < 600 or xb < RIBS[2] + 1 or up and xa > q(8200): continue
            xm = (xa + xb) / 2 + (90 if xb - xa > 1200 else 0)
            for h in (0, 1):
                sd = 1 if (h == 0) == up else -1; e = [t_wall(up, xm, sd, ZS + (110 if up else -110)), t_roof(up, xm, sd * 60)]; s = cut(hoop(up, xm, [(-62, LAM - .4), (62, LAM - .4), (62, LAM), (58, LAM + 1.6), (-58, LAM + 1.6), (-62, LAM)], min(e), max(e), 50), c)
                for k in [k for k in s.decompose() if k.volume() > 5e3]: A.add('glass_cloth_lap', k, 'laminate', group=G_(up), why='two webs of cloth overlap by 120 here', how='biaxial glass 1270 wide')
                tq = np.interp(np.linspace(.06, .94, 7), [0, 1], [min(e), max(e)]); tq = np.array([t for t in tq if min(abs(_arc(up, xm, t) - _arc(up, xm, u)) for u in stringer_t(up)) > 130]); P = pts(up, xm + 170, tq); P = np.array([p for p in P if not (up and has_mat(sd, xa, 0) and p[2] < q(7150))]); Nn = nrm(P); at = [aim(p - n * LAM, -n) for p, n in zip(P, Nn)]; at = [m for m in at if not _near(m[:3, 3], c) and not (not up and q(300) < m[2, 3] < q(660)) and abs(abs(m[1, 3]) - q(4040)) > 170]; A.add('resin_port_plug', lathe([(0, 0), (24, 0), (22, 3), (9, 5), (7, 11), (0, 12)], 14), 'adhesive', at, group=G_(up), why='the resin was drawn in here', how='cut off and sealed')


# ------------------------------------------------------------------ rear wall and front collar
def rear_screws(up):
    c = np.array([0, _R1[2]]); P = pts(up, X1, t_every(up, X1, STEP, 235))[:, 1:]; P = P + (c - P) / np.linalg.norm(P - c, axis=1)[:, None] * ROW; ys = np.arange(-q(4400), q(4401), q(8800) / 35); Q = np.concatenate([rear_p(P[:, 0], P[:, 1]), rear_p(ys, ZS + (ROW if up else -ROW))]); n = rear_n(Q); return [aim(p, m) for p, m in zip(Q, n)]
def collar_screws(up):
    o = []
    for t in t_every(up, X0, STEP, 125):
        a, b = collar_p(0., up, np.array([t]))[0], collar_p(1., up, np.array([t]))[0]; l = np.linalg.norm(b - a)
        if l > 340: p = b + (a - b) / l * (ROW - GAP / 2); o.append(aim(p, collar_n(up, np.array([t]))[0]))
    return o
def add_edge_screws(A, at, up): A.add('panel_edge_screw', edge_screw(), 'bolt_zinc', at, group=G_(up)); A.add('edge_screw_sealant', screw_sealant(), 'silicone_grey', at, group=G_(up)); A.add('edge_screw_plate', cut(plate(44, 44, 5, r=6), cyl(13.4, 20, 0, n=8).translate((0, 0, -5))), 'aluminium', [m @ T(0, 0, -LAM - 5) for m in at], group=G_(up), why='stands in for the bar where the edge is curved two ways')
def rear_wall(A, rc):
    for up in (True, False):
        tv = np.r_[np.linspace(.0, .27, 28), np.linspace(.28, .497, 24)] if up else np.r_[np.linspace(.5 + .003, .72, 24), np.linspace(.73, 1, 28)]; O = pts(up, X1, tv); u = np.sin(np.linspace(-1, 1, 49) * pi / 2)
        y = np.abs(O[:, 1:2]) * u[None]; z = np.repeat(O[:, 2:3], 49, 1); z[0 if up else -1] += (1 if up else -1) * GAP / 2; P = rear_p(y, z); Nn = rear_n(P)
        lam = [slab(P, Nn, GEL, LAM)]; fs = [(GAP / 2, 1.5), (GAP / 2 + LAM - .5, 1.5), (GAP / 2 + LAM + 14, LAM + 8), (GAP / 2 + FT + 3, LAM + 22), (GAP / 2 + FT, FD), (GAP / 2, FD)]
        lam += [hoop(up, X1, fs, .0, 1., 128)]; yy = np.linspace(-1, 1, 30) * (_R1[0] - 100); L = rear_p(yy, ZS); lam += [carry(L, rear_n(L), [((-1 if up else 1) * a, d) for a, d in flange_sec(1)])]
        rs = rear_screws(up); add_edge_screws(A, rs, up); rd = drill(rs); A.add('rear_wall_gelcoat', cut(slab(P, Nn, 0, GEL), rc, rd), 'gelcoat', group=G_(up)); A.add('rear_wall_laminate', cut(join(lam), rc, rd), 'laminate', group=G_(up), why='closes the nacelle downwind; carries door, air outlets and drains', how='vacuum infused, bolted on like the rings')
        rr = _R(60)
        foam, skin = hat(RIB_W, RIB_H); zr = (ZS + q(90), q(9450)) if up else (q(330), ZS - q(90))
        for yv in (-3650, -1200 if up else -1420, 0, 1200 if up else 1420, 3650):
            top = float(roof_z(X1, q(yv), 1)) - FD - 40; bot = float(roof_z(X1, q(yv), -1)) + FD + 40; a, b = (zr[0], min(zr[1], top)) if up else (max(zr[0], bot), zr[1]); L = rear_p(q(yv), np.linspace(a, b, 16)); 
            for nm, sec, mat in (('rear_rib_foam', foam, 'foam_core'), ('rear_rib_laminate', skin, 'laminate')):
                for k in [k for k in cut(carry(L, rear_n(L), sec), rr).decompose() if k.volume() > 2e5]: A.add(nm, k, mat, group=G_(up))
    x_ = rear_p(np.linspace(-1, 1, 30) * (_R1[0] - 60), ZS); A.add('split_joint_rubber', carry(x_, rear_n(x_), SEAL), 'rubber', group=LOW)
    ys = np.arange(-q(4400), q(4401), q(8800) / 35); p = rear_p(ys, ZS); n = rear_n(p); bolts(A, 'split_joint_bolt', 16, GAP + 2 * FT, [aim(a - b * 52 + [0, 0, GAP / 2 + FT], (0, 0, 1)) for a, b in zip(p, n)], TOP)
def _R(m): return blocks(m)[2]

AXS = np.array([math.cos(math.radians(TILT)), 0, -math.sin(math.radians(TILT))]); UPS = np.array([math.sin(math.radians(TILT)), 0, math.cos(math.radians(TILT))]); C0 = np.array([0, 0, SHAFT_Z])      # shaft line, and square to it
LIPX, LIPR = G.rotor_open_end_x - q(120), G.rotor_ro + q(125)             # the lip reaches 120 over the open end of the rotor and stands 30 clear of its ribs (a)
def collar_p(w, up, t):
    """w 0 at the lip (a circle square to the shaft), 1 at the first ring"""
    c0 = C0 + AXS * LIPX; tf = math.asin((ZS - c0[2]) / (LIPR * UPS[2])); tt, th, *_ = _tab(up, round(float(X0), 1)); th_ = np.interp(t, tt, th); f = (th_ - th[0]) / (th[-1] - th[0]); A0, A1 = (tf, pi - tf) if up else (pi - tf, 2 * pi + tf); b = A0 + (A1 - A0) * f
    fr = c0 + LIPR * (np.cos(b)[..., None] * np.array([0, 1., 0]) + np.sin(b)[..., None] * UPS); bk = pts(up, X0, t) - [GAP / 2, 0, 0]; return fr * (1 - w) + bk * w
def collar_n(up, t): t = np.clip(t, .003, .997); a = collar_p(1., up, t) - collar_p(0., up, t); b = collar_p(.5, up, t + .002) - collar_p(.5, up, t - .002); n = _unit(np.cross(a, b)); c = collar_p(.5, up, t) - np.array([X0, 0, par(X0)[2]]); return n * np.sign((n * c).sum(-1, keepdims=True))
def at_station(P0, P1, X): """points on the collar's rulings at station X of the shaft"""; a, b = (P0 - C0) @ AXS, (P1 - C0) @ AXS; f = ((X - a) / (b - a))[:, None]; return P0 * (1 - f) + P1 * f
def rad(P): d = P - C0; return _unit(d - (d @ AXS)[:, None] * AXS)
def collar(A):
    why = 'closes the wedge between the upright cover and the tilted generator'; ZE = G.rotor_open_end_x
    for up in (True, False):
        g = G_(up)
        for h in (0, 1):
            ts = np.linspace(.5 * h + .0006, .5 * h + .4994, 64); w = np.linspace(0, 1, 6); P = np.array([collar_p(v, up, ts) for v in w]); n0 = collar_n(up, ts); n = np.array([n0] * 6)
            cs = [m for m in collar_screws(up) if (m[1, 3] > 0) == ((h == 0) == up)]; add_edge_screws(A, cs, up); cd = [drill(cs)] if cs else []; A.add('front_collar_gelcoat', cut(slab(P, n, 0, GEL), *cd), 'gelcoat', group=g); fl = hoop(up, X0, flange_sec(-1), t_in(up, X0, .5 * h, GAP / 2), t_in(up, X0, .5 * h + .5, -GAP / 2), 64); sd = [carry(collar_p(np.linspace(0, .97, 5)[:, None], up, np.full(5, t)) if False else np.array([collar_p(v, up, np.array([t]))[0] for v in np.linspace(.02, .97, 5)]), np.repeat(collar_n(up, np.array([t])), 5, 0), [(e * a, d) for a, d in flange_sec(1)]) for t, e in ((.5 * h, 0), (.5 * h + .5, 0)) if e]
            A.add('front_collar_laminate', cut(join(slab(P, n, GEL, LAM), fl, sd), *cd), 'laminate', group=g, why=why, how='laid up on a turned plug, bolted to the first ring')
            A.add('collar_lip', carry(P[0], n0, [(-2, LAM), (30, LAM), (30, LAM + 20), (22, LAM + 27), (4, LAM + 27), (-2, LAM + 20)]) if h == h else None, 'foam_core', group=g, why='stiff edge: rain runs round it, not into the gap')
            # two rings that stand between the three fins of the rotor, and a brush in front of them
            for X, rin, th, nm, mat in ((ZE - q(32), G.rotor_ro + q(52), 3, 'collar_labyrinth_ring', 'aluminium'), (ZE - q(14), G.rotor_ro + q(52), 3, 'collar_labyrinth_ring', 'aluminium'), (ZE - q(52), G.rotor_ro + q(15), 4, 'collar_brush', 'plastic_black')):
                Q = at_station(P[0], P[-1], X); Q = Q - n0 * LAM; R_ = rad(Q); I = C0 + AXS * X + R_ * rin; I = I + AXS * ((Q - I) @ AXS)[:, None]; A.add(nm, slab(np.array([Q, I]), np.broadcast_to(AXS, (2, *Q.shape)), -th / 2, th / 2), mat, group=g, why='stands between two fins of the rotor and keeps spray out of the generator' if 'ring' in nm else 'sweeps the rotor clean of salt', how='rolled strip in quarters, put in from outside')
                A.add('collar_ring_angle', carry(Q, n0, [(th / 2 + .2, 0), (th / 2 + 12, 0), (th / 2 + 12, 2), (th / 2 + 2, 2), (th / 2 + 2, 12), (th / 2 + .2, 12)]), 'aluminium', group=g)
            # stiffeners where the wedge is wide
            for t in np.linspace(.5 * h + .03, .5 * h + .47, 9):
                a, b = collar_p(0., up, np.array([t]))[0], collar_p(1., up, np.array([t]))[0]; l = np.linalg.norm(b - a)
                if l < 520: continue
                L = np.array([a + (b - a) * v for v in np.linspace(170 / l, 1 - 82 / l, 4)]); nn = np.repeat(collar_n(up, np.array([t])), 4, 0); f2, s2 = hat(84, 45, 48); A.add('collar_rib_foam', carry(L, nn, f2), 'foam_core', group=g, why='stiffens the wide lower part of the collar'); A.add('collar_rib_laminate', carry(L, nn, s2), 'laminate', group=g)


# ------------------------------------------------------------------ louvres, windows, hatches, doors
def louvre(A, pl, w, h, g, name='louvre'):
    with A.inside(pl):
        fr = join(extrude(rect(w + 90, h + 90, 40) - rect(w - 50, h - 50, 10), 10, 2), extrude(rect(w - 4, h - 4, 26) - rect(w - 50, h - 50, 10), 110).translate((0, 0, -108)))
        A.add(name + '_frame', fr, 'aluminium', group=g, why='holds blades and net, lands on the skin with a rubber bead', how='welded sheet, powder coated'); A.add(name + '_gasket', extrude(rect(w + 82, h + 82, 36) - rect(w + 2, h + 2, 28), 3).translate((0, 0, -3)), 'rubber', group=g)
        n = int((h - 90) / 75); blade = Manifold.extrude(poly([(-52, 34), (-50, 34), (-10, 2), (24, -34), (24, -48), (27, -48), (27, -33), (-8, 5), (-49, 37), (-52, 37)]), w - 56).rotate((90, 0, 90)).translate((-(w - 56) / 2, 0, 0))
        blade = mv(blade, np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.]])) if False else Manifold.extrude(poly([(34, -52), (37, -52), (37, -49), (5, -8), (-33, 27), (-48, 27), (-48, 24), (-34, 24), (2, -10), (34, -50)]), w - 56).rotate((90, 0, 90)).translate((-(w - 56) / 2, 0, -28))
        A.add(name + '_blade', blade, 'aluminium', [T(0, -h / 2 + 70 + (h - 130) * i / (n - 1), 0) for i in range(n)], group=g, why='lets air through and turns the rain back', how='extruded weather blade')
        A.add(name + '_net', mesh_panel(round(w - 52), round(h - 52), 25, 2).translate((0, 0, -100)), 'stainless', group=g, why='keeps birds out'); A.add(name + '_net_bar', join(*[box(w - 52, 25, 4, 0).translate((0, s * (h / 2 - 40), -94)) for s in (1, -1)]), 'aluminium', group=g)
        A.add(name + '_drip_sill', extrude(poly([(0, 0), (70, -22), (70, -34), (67, -34), (67, -24), (0, -3)]), w + 60).rotate((90, 0, 0)).rotate((0, 0, 90)).translate((-(w + 60) / 2, -h / 2 - 46, 10)) if False else box(w + 60, 4, 70, 1).rotate((18, 0, 0)).translate((0, -h / 2 - 46, 40)), 'aluminium', group=g)
        k = [T(x, s * (h / 2 + 32), 10) for x in np.linspace(-w / 2, w / 2, 7) for s in (1, -1)] + [T(s * (w / 2 + 32), y, 10) for y in np.linspace(-h / 2 + 60, h / 2 - 60, 8) for s in (1, -1)]; A.add(name + '_screw', pan(8), 'stainless', k, group=g)
def window(A, pl, g):
    with A.inside(pl):
        A.add('window_frame', extrude(rect(WW + 110, WH + 110, 140) - rect(WW - 40, WH - 40, 75), 14, 3), 'aluminium', group=g, why='daylight for the people inside', how='cast ring, screwed'); A.add('window_gasket', extrude(rect(WW + 100, WH + 100, 135) - rect(WW - 30, WH - 30, 80), 4).translate((0, 0, -4)), 'rubber', group=g)
        A.add('window_pane', Manifold.hull(extrude(rect(WW - 44, WH - 44, 72), 8).translate((0, 0, 2)) + extrude(rect(WW - 200, WH - 200, 60), 8).translate((0, 0, 34))) - Manifold.hull(extrude(rect(WW - 56, WH - 56, 66), 8).translate((0, 0, -4)) + extrude(rect(WW - 210, WH - 210, 55), 8).translate((0, 0, 28))), 'polycarbonate', group=g)
        A.add('window_inner_frame', extrude(rect(WW + 90, WH + 90, 130) - rect(WW - 30, WH - 30, 80), 8, 2).translate((0, 0, -LAM - 8)), 'laminate', group=g)
        per = [(x, s * (WH / 2 + 26)) for x in np.linspace(-WW / 2 + 60, WW / 2 - 60, 5) for s in (1, -1)] + [(s * (WW / 2 + 26), y) for y in (-100, 0, 100) for s in (1, -1)]; A.add('window_screw', tbolt(8, 14 + LAM + 8, True), 'stainless', [T(x, y, 14) for x, y in per], group=g)
def hatch(A, pl, w, g):
    with A.inside(pl):
        A.add('hatch_coaming', join(extrude(rect(w, w, 60) - rect(w - 24, w - 24, 48), 190).translate((0, 0, -90)), extrude(rect(w + 160, w + 160, 130) - rect(w - 2, w - 2, 59), 8, 2)), 'gelcoat', group=g, why='a kerb 100 high, so that water on the roof stays out', how='moulded frame, bonded and bolted'); A.add('hatch_coaming_bolt', hbolt(10, LAM + 9), 'stainless', [T(x, y, 8) for a in np.linspace(-w / 2 + 40, w / 2 - 40, 5) for s in (1, -1) for x, y in ((a, s * (w / 2 + 46)), (s * (w / 2 + 46), a))], group=g)
        A.add('hatch_seal', extrude(rect(w + 4, w + 4, 62) - rect(w - 26, w - 26, 47), 14, 4).translate((0, 0, 100)), 'rubber', group=g); lid = lambda o, a, b: extrude(rect(w + 60 - 2 * o, w + 60 - 2 * o, 90 - o), b - a, 3).translate((0, 0, a))
        A.add('hatch_lid', join(lid(0, 150, 156), extrude(rect(w + 60, w + 60, 90) - rect(w + 48, w + 48, 84), 100).translate((0, 0, 54))), 'gelcoat', group=g, why='way out to the roof', how='sandwich, laminate on foam'); A.add('hatch_lid_foam', lid(8, 118, 150), 'foam_core', group=g); A.add('hatch_lid_inner_skin', lid(8, 114, 118), 'laminate', group=g)
        A.add('hatch_no_slip', lid(110, 156, 158), 'paint_deck', group=g)
        for s in (1, -1):
            A.add('hatch_hinge', join(box(110, 70, 8, 2).translate((w / 2 - 60, 0, 160)), cyl(26, 74, 2, n=16).rotate((90, 0, 0)).translate((w / 2 + 44, 37, 150)), box(60, 66, 8, 2).translate((w / 2 + 14, 0, 160)), box(8, 66, 140, 2).translate((w / 2 + 44, 0, 76)), box(70, 66, 8, 2).translate((w / 2 + 76, 0, 12))), 'stainless', T(0, s * w * .3, 0), group=g); A.add('hatch_hinge_bolt', hbolt(10), 'stainless', [T(w / 2 - 95 + 40 * i, s * w * .3 + j * 20, 164) for i in (0, 1) for j in (1, -1)] + [T(w / 2 + 90, s * w * .3 + j * 20, 16) for j in (1, -1)], group=g)
            a, b = np.array([w / 2 - 60, s * (w / 2 - 50), -70]), np.array([-w * .22, s * (w / 2 - 50), 92]); m = a + (b - a) * .56; u_ = (b - a) / np.linalg.norm(b - a); A.add('gas_strut_body', pipe([a + u_ * 14, m], 28), 'paint_dark', group=g, why='lifts the lid and holds it in wind'); A.add('gas_strut_rod', pipe([m, b - u_ * 14], 12), 'ground', group=g); A.add('gas_strut_end', join(sphere(26, 16), box(30, 12, 44, 2)), 'stainless', [T(*a), T(*b)], group=g)
            A.add('hatch_latch', join(box(56, 34, 12, 2).translate((-w / 2 + 43, 0, 107.8)), cyl(20, 50, 2).translate((-w / 2 + 50, 0, 62)), box(120, 22, 12, 4).translate((-w / 2 + 90, 0, 62)), box(26, 30, 70, 3).translate((-w / 2 + 25.3, 0, 40))), 'stainless', T(0, s * w * .28, 0), group=g)
        A.add('hatch_grab_handle', pipe([(-w * .12, -120, 114), (-w * .12, -120, 70), (-w * .12, 120, 70), (-w * .12, 120, 114)], 18, r=22), 'paint_yellow', group=g); A.add('hatch_label', plate(260, 130, 1, r=6).rotate((180, 0, 0)).translate((-w * .28 + 150, 0, 113)), 'label_yellow', group=g); A.add('hatch_label_text', text('HARNESS ON', 26, .6).rotate((180, 0, 0)).translate((-w * .28 + 150, 0, 112)), 'plastic_black', group=g)
def lift_hatch(A, pl, g):
    """bolted cover over a lifting lug of the bedplate: the sling of the tail goes straight up through it"""
    w = LIFT_W - 4; W2 = 800; k = [(a, e * 385) for a in np.linspace(-330, 330, 6) for e in (1, -1)]; k = k + [(b, a) for a, b in k]; f = [(a, e * 424) for a in np.linspace(-390, 390, 5) for e in (1, -1)]; f = f + [(b, a) for a, b in f if abs(a) < 380]
    with A.inside(pl):
        A.add('lift_hatch_frame', join(extrude(rect(w, w, 43) - rect(w - 20, w - 20, 33), 105).translate((0, 0, -60)), extrude(rect(890, 890, 100) - rect(w - 2, w - 2, 42), 8, 1.5), extrude(rect(W2 + 6, W2 + 6, 60) - rect(w - 2, w - 2, 42), 8, 1).translate((0, 0, 37)), *[extrude([(0, 0), (26, 0), (26, 4), (4, 29.4), (0, 29.4)], 6).rotate((90, 0, 0)).translate((w / 2 - .5, 3 + y, 7.8)).rotate((0, 0, 90 * i)) for i in range(4) for y in (-231, 0, 231)]), 'aluminium', group=g, why='frame of the hatch over the tail lifting lug; 706 x 706 clear for a 200 mm pin with its sling', how='welded plate, bedded in sealant and screwed to the roof')
        A.add('lift_hatch_frame_bolt', hbolt(10, LAM + 9), 'stainless', [T(x, y, 8) for x, y in f], group=g)
        A.add('lift_hatch_gasket', extrude(rect(W2 + 2, W2 + 2, 58) - rect(w - 16, w - 16, 35), 5, .8).translate((0, 0, 45)), 'rubber', group=g, why='keeps the rain out for the 25 years between two lifts', how='EPDM sheet, punched')
        A.add('lift_hatch_cover', extrude(rect(W2 + 6, W2 + 6, 60), 12, 3).translate((0, 0, 50)), 'gelcoat', group=g, why='comes off with 24 screws when the head is lifted', how='solid laminate 12 mm, gelcoat outside')
        A.add('lift_hatch_cover_rib', join(*[box(w - 60, 60, 36, 4).translate((0, y, 32.2)) for y in (-190, 190)], *[box(60, w - 60, 36, 4).translate((x, 0, 32.2)) for x in (-190, 190)]), 'laminate', group=g, why='a man may step on the cover')
        A.add('lift_hatch_bolt', tbolt(10, 25), 'stainless', [T(x, y, 62) for x, y in k], group=g, how='M10 A4 with nut')
        A.add('lift_hatch_handle', join(*[pipe([(x, -75, 63), (x, -75, 108), (x, 75, 108), (x, 75, 63)], 16, r=20) for x in (-250, 250)], *[join(plate(46, 60, 5, r=6), *[phead(8).translate((e * 15, 20 * (1 if y > 0 else -1), 5)) for e in (1, -1)]).translate((x, y, 62)) for x in (-250, 250) for y in (-75, 75)]), 'paint_yellow', group=g, why='two men take the cover off: 14 kg')
        A.add('lift_hatch_label', plate(300, 150, .8, r=6).translate((0, 0, 62)), 'label_yellow', group=g); A.add('lift_hatch_label_text', join(text('TAIL LIFT LUG', 30, .6).translate((0, 28, 0)), text('PIN 200  SLING UP', 20, .6).translate((0, -28, 0))).translate((0, 0, 62.8)), 'plastic_black', group=g)
def rear_door(A):
    g, w, h = LOW, DOOR['w'], DOOR['z1'] - DOOR['z0']; pl = rear(0, (DOOR['z0'] + DOOR['z1']) / 2)
    with A.inside(pl):
        A.add('door_frame', join(extrude(rect(w - 2, h - 2, 28) - rect(w - 90, h - 90, 8), 120).translate((0, 0, -100)), extrude(rect(w + 120, h + 120, 60) - rect(w - 90, h - 90, 8), 8, 2)), 'paint_grey', group=g, why='opens downwind over the crane hatch, for long parts', how='folded and welded steel, painted'); A.add('door_frame_bolt', tbolt(12, LAM + 8), 'bolt_zinc', [T(x, s * (h / 2 + 34), 8) for x in np.linspace(-w / 2, w / 2, 11) for s in (1, -1)] + [T(s * (w / 2 + 34), y, 8) for y in np.linspace(-h / 2 + 120, h / 2 - 120, 9) for s in (1, -1)], group=g)
        lw, lh = w / 2 - 50, h - 100
        for s in (1, -1):
            with A.inside(T(s * (lw / 2 + 4), 0, 0)):
                A.add('door_leaf', join(extrude(rect(lw, lh, 12), 6, 1).translate((0, 0, 14)), extrude(rect(lw, lh, 12) - rect(lw - 12, lh - 12, 8), 54).translate((0, 0, -36))), 'gelcoat', group=g); A.add('door_leaf_foam', extrude(rect(lw - 14, lh - 14, 8), 46).translate((0, 0, -32)), 'foam_core', group=g); A.add('door_leaf_inner_skin', extrude(rect(lw - 14, lh - 14, 8), 4).translate((0, 0, -36)), 'laminate', group=g)
                A.add('door_stiffener', channel(lw - 160, 80, 40, 4).rotate((0, 90, 0)).translate((0, 0, -58)) if False else rhs(lw - 160, 40, 60, 4).translate((0, 0, -56)), 'galvanised', [T(0, y, 0) for y in (-lh * .33, 0, lh * .33)], group=g)
                A.add('door_hinge', join(cyl(34, 160, 3).rotate((90, 0, 0)).translate((s * (lw / 2 + 2), 80, 37.4)), box(180, 60, 8, 2).translate((s * (lw / 2 - 90), 0, 24.2)), box(34, 60, 8, 2).translate((s * (lw / 2 + 21), 0, 24.4))), 'stainless', [T(0, y, 0) for y in (-lh * .38, 0, lh * .38)], group=g); A.add('door_hinge_bolt', hbolt(12), 'stainless', [T(s * (lw / 2 - x), y + v, 28) for y in (-lh * .38, 0, lh * .38) for x in (50, 120) for v in (16, -16)], group=g)
                A.add('door_lock_rod', pipe([(-s * (lw / 2 - 70), -lh / 2 + 28, -76), (-s * (lw / 2 - 70), lh / 2 - 28, -76)], 22), 'stainless', group=g, why='bolts the leaf top and bottom at one turn of the handle'); A.add('door_lock_guide', join(box(60, 40, 12, 2).translate((0, 0, -42)), ring(44, 24, 40, 2).rotate((90, 0, 0)).translate((0, 20, -76)), box(20, 36, 20, 2).translate((0, 0, -52))), 'galvanised', [T(-s * (lw / 2 - 70), y, 0) for y in (-lh * .42, -lh * .2, lh * .2, lh * .42)], group=g)
                A.add('door_handle', join(cut(box(80, 180, 44, 5).translate((0, 0, -72)), cyl(23, 200, 0, n=20).rotate((90, 0, 0)).translate((0, 100, -76))), cyl(24, 60, 2).translate((0, 0, -146)), box(34, 220, 16, 6).translate((0, -80, -148))), 'plastic_black', T(-s * (lw / 2 - 70), -120, 0), group=g); A.add('door_window_frame', extrude(rect(300, 420, 60) - rect(230, 350, 36), 12, 3).translate((0, lh * .17 + 40, 20)), 'aluminium', group=g); A.add('door_window', extrude(rect(232, 352, 36), 8).translate((0, lh * .17 + 40, 21)), 'polycarbonate', group=g)
        A.add('door_seal', extrude(rect(w - 91, h - 91, 7) - rect(w - 136, h - 136, 6), 12.5, 3).translate((0, 0, -49)), 'rubber', group=g); A.add('door_middle_strip', box(70, lh, 8, 2).translate((0, 0, 24.1)), 'gelcoat', group=g); A.add('door_rain_hood', box(w + 116, 8, 130, 2).rotate((12, 0, 0)).translate((0, h / 2 + 38, 72)), 'gelcoat', group=g)
def belly_hatch(A):
    xa, xb = BHX; g = LOW; z = N.z[0]
    A.add('belly_hatch_coaming', extrude(rect(xb - xa - 4, 2 * BHY - 4, 38) - rect(xb - xa - 28, 2 * BHY - 28, 26), q(190)).translate(((xa + xb) / 2, 0, z)), 'gelcoat', group=g, why='stiff frame round the crane opening; the tail rises away from it, so its end shows outside')
    L_, w = xb - xa - 40, BHY - 20; xm = (xa + xb) / 2
    A.add('belly_hatch_seal', join(*[box(6.4, 2 * BHY - 80, 34, 1).translate((xm + s * (L_ / 2 + 2.9), 0, z + 26)) for s in (1, -1)], box(L_, 10.4, 40, 1).translate((xm, 0, z + 26)), box(L_ - 60, 46, 6, 2).translate((xm, 0, z + 53.8))), 'rubber', group=g, why='closes the joint between the two leaves and at their ends', how='EPDM, lip over the joint')
    for s in (1, -1):
        with A.inside(T((xa + xb) / 2, s * (w / 2 + 5), z)):
            A.add('belly_hatch_leaf', extrude(rect(L_, w, 24), 6, 1), 'gelcoat', group=g, why='opens downwards so that the crane can reach the ship', how='sandwich panel'); A.add('belly_hatch_foam', extrude(rect(L_ - 8, w - 8, 20), 40).translate((0, 0, 6)), 'foam_core', group=g); A.add('belly_hatch_inner_skin', extrude(rect(L_, w, 24), 5).translate((0, 0, 46)), 'laminate', group=g)
            A.add('belly_hatch_beam', rhs(L_ - 120, 60, 60, 4).translate((0, 0, 81)), 'galvanised', [T(0, y, 0) for y in (-w * .3, w * .3)], group=g); A.add('belly_hatch_cross_beam', rhs(w * .6 - 60, 60, 60, 4).rotate((0, 0, 90)).translate((0, 0, 81)), 'galvanised', [T(x, 0, 0) for x in (-L_ * .4, 0, L_ * .4)], group=g)
            # the axis lies outside, under the edge of the opening: only so the leaf swings down clear of its frame
            hx = [T(q(v), 0, 0) for v in (-800, -250, 300)]; ax, az = w / 2 + 13, -22; k = lambda y0, y1: box(150, abs(y1 - y0), 8, 1).translate((0, s * (y0 + y1) / 2, -4)); kn = lambda xs, n: join(*[cyl(36, n, 2, n=20).rotate((0, 90, 0)).translate((x_, s * ax, az)) for x_ in xs]); arm = lambda xs, n, e: join(*[box(n, 30, 18, 1).translate((x_ + n / 2, s * (ax + e * 19), -13)) for x_ in xs])
            A.add('belly_hatch_hinge_leaf', cut(join(k(w / 2 - 170, w / 2 - 8), kn((-24.5,), 49), arm((-24.5,), 49, -1)), cyl(16.4, 400, 0, n=16).rotate((0, 90, 0)).translate((-200, s * ax, az))), 'galvanised', hx, group=g, why='the axis lies outside the opening, so the leaf swings down clear of its frame', how='welded, hot dip galvanised')
            A.add('belly_hatch_hinge_frame', cut(join(k(w / 2 + 34, w / 2 + 170), kn((-75, 25.5), 49.5), arm((-75, 25.5), 49.5, 1)), cyl(16.4, 400, 0, n=16).rotate((0, 90, 0)).translate((-200, s * ax, az))), 'galvanised', hx, group=g)
            A.add('belly_hatch_hinge_pin', join(cyl(16, 158, 1, n=16).rotate((0, 90, 0)).translate((-79, 0, 0)), cyl(26, 6, 1, n=16).rotate((0, 90, 0)).translate((-81.2, 0, 0))), 'stainless', [m @ T(0, s * ax, az) for m in hx], group=g)
            A.add('belly_hatch_hinge_bolt', hbolt(12, 30), 'stainless', [m @ T(u, s * y_, -8) @ RX(180) for m in hx for u in (-50, 50) for y_ in (w / 2 - 140, w / 2 - 75, w / 2 + 75, w / 2 + 140)], group=g)
            bx_ = [T(x + s * 90, 0, 0) for x in (-L_ * .25, L_ * .25)]; A.add('belly_hatch_bolt', join(box(140, 60, 16, 2).translate((0, -s * (w / 2 - 60), 59)), cyl(28, 205, 3).rotate((90 * s, 0, 0)).translate((0, -s * (w / 2 - 155), 82)), cyl(14, 60, 2, n=12).translate((0, -s * (w / 2 - 130), 84))), 'stainless', bx_, group=g, why='four of them hold the leaves shut from inside')
            A.add('belly_hatch_keeper', cut(box(70, 22, 52, 3).translate((0, -s * (w / 2 + 40), 77)), cyl(29, 100, 0, n=24).rotate((90, 0, 0)).translate((0, -s * (w / 2 + 40) + 50, 82))), 'galvanised', bx_, group=g, why='the bolt of the other leaf goes in here')
def tower_seal(A):
    r, z = HOLE_R, N.z[0]; g = LOW; n = 48
    X, Y_ = np.meshgrid(np.linspace(-r - 60, r + 60, 40), np.linspace(-r - 60, r + 60, 40), indexing='ij'); P = np.stack([X, Y_, roof_z(X, Y_, -1)], -1); under_ = slab(P, np.broadcast_to([0, 0, -1.], P.shape), -900, .5)
    A.add('tower_opening_ring', cut(lathe([(r - 12, z - 400), (r - .6, z - 400), (r - .6, z + q(158)), (r + 70, z + q(158)), (r + 70, z + q(168)), (r - 12, z + q(168))], 180), under_), 'laminate', group=g, why='stiffens the edge of the big round opening', how='laid up on a turned plug, bonded')
    a = 360 / n; seg = lambda r0, r1, h: Manifold.extrude(CrossSection.non_zero(np.array([(rr * math.cos(math.radians(t)), rr * math.sin(math.radians(t))) for rr, ts in ((r1, np.linspace(-a / 2 + .12, a / 2 - .12, 5)), (r0, np.linspace(a / 2 - .12, -a / 2 + .12, 5))) for t in ts])), h)
    A.add('tower_brush_holder', seg(r - 44, r - 12.4, 26).translate((0, 0, z - 28)), 'aluminium', [RZ(i * a) for i in range(n)], group=g, why='brushes close the gap to the turning tower top', how='extruded holder, 7.5 degrees each'); A.add('tower_brush', seg(TOWER_R + 6, r - 44.4, 9).translate((0, 0, z - 20)), 'plastic_black', [RZ(i * a) for i in range(n)], group=g); A.add('tower_brush_screw', pan(8).rotate((180, 0, 0)), 'stainless', [RZ(i * a + b) @ T(r - 28, 0, z - 28) for i in range(n) for b in (-2, 2)], group=g)
def openings(A):
    for s, x, z, up in LV: louvre(A, wall(s, x, z), LW, LH, G_(up))
    louvre(A, wall(*INL), IW, IH, TOP, 'inlet_louvre')
    for y, z in RL: louvre(A, rear(y, z), RLW, RLH, TOP, 'rear_louvre')
    for s, x, z in WIN: window(A, wall(s, x, z), TOP)
    hatch(A, roof(*HATCH_A), 900, TOP); hatch(A, roof(*HATCH_B), 720, TOP); [lift_hatch(A, roof(LIFT[0], s * LIFT[1]), TOP) for s in (1, -1)]; rear_door(A); belly_hatch(A); tower_seal(A)


# ------------------------------------------------------------------ helihoist deck
HD = N.helideck; BX = N.columns_x[1:3]
def helideck(A):
    g = TOP; xa, xb = HD['x']; yb, zt = HD['y'], HD['z']; gh = 40; zb = zt - gh; hb = q(240); L_ = 2 * COLY + q(240)
    A.add('deck_main_beam', ibeam(L_, hb, q(240), q(17), q(10)).rotate((0, 0, 90)), 'paint_grey', [T(x, 0, zb - hb / 2) for x in BX], group=g, why='carries the hoist deck on the crane columns, not on the laminate', how='HEB 240, galvanised and painted')
    lt = zb - hb; lb = COLT; leg = [T(x, s * COLY, 0) for x in BX for s in (1, -1)]; A.add('deck_leg', join(cyl(q(139.7), lt - lb - 30, 0).translate((0, 0, lb + 15)) - cyl(q(119.7), lt, 0).translate((0, 0, lb + 20)), plate(q(240), q(240), 15, r=10).translate((0, 0, lb)), plate(q(240), q(240), 15, r=10).translate((0, 0, lt - 15))), 'paint_grey', leg, group=g, why='goes through the roof and stands on the crane column', how='pipe with two welded plates'); A.add('deck_leg_bolt', hbolt(20, 14.6), 'bolt_zinc', [m @ T(a * q(85), b * q(85), lb + 15) for m in leg for a in (1, -1) for b in (1, -1)], group=g)
    A.add('deck_leg_stiffener', extrude([(0, 0), (q(110), 0), (q(110), 20), (20, q(200)), (0, q(200))], 12).rotate((90, 0, 0)), 'paint_grey', [m @ RZ(90 * i) @ T(q(68), 6, lb + 15) @ RX(0) for m in leg for i in (0, 1, 2, 3)], group=g)
    for m in leg:
        x, y = m[0, 3], m[1, 3]; w = roof(x, y); A.add('deck_leg_boot', boot(x, y, q(139.7) / 2, 235, 205, 290), 'rubber', group=g, why='keeps rain out where the leg goes through'); A.add('boot_clamp', ring(q(139.7) + 26, q(139.7) + 18.6, 12, 1), 'stainless', T(x, y, w[2, 3] + 262), group=g); A.add('boot_screw', pan(8), 'stainless', [w @ p @ T(0, 0, 6) for p in polar(16, 212)], group=g)
    A.add('deck_beam_end_plate', plate(q(240), hb, 12, r=4, c=1).rotate((90, 0, 0)), 'paint_grey', [T(x, s * L_ / 2 + (12 if s > 0 else 0), zb - hb / 2) for x in BX for s in (1, -1)], group=g); A.add('deck_beam_stiffener', box(q(113), 12, hb - 2 * q(17) - 1, 1), 'paint_grey', [T(x + e * q(62), s * (COLY + d), zb - hb / 2) for x in BX for s in (1, -1) for e in (1, -1) for d in (-q(62), q(62))], group=g, why='the leg pushes here')
    js = [xa, BX[0], BX[1], xb]; ny, nx = 6, 6; ys = np.array([-yb + 110, *(-yb + 2 * yb / ny * np.arange(1, ny)), yb - 110]); hj = q(160); bh = q(240) / 2 + 2
    for i in range(3):
        a, b = js[i] + (14 if i == 0 else bh), js[i + 1] - (14 if i == 2 else bh); A.add('deck_joist', ibeam(b - a, hj, q(82), q(7.4), q(5)), 'galvanised', [T((a + b) / 2, y, zb - hj / 2) for y in ys], group=g, why='carries the grating', how='IPE 160')
        A.add('deck_edge_channel', channel(b - a, hj, q(65), 8), 'galvanised', [T((a + b) / 2, s * (yb + 6), zb - hj / 2) @ RZ(0 if s > 0 else 180) for s in (1, -1)], group=g)
        if i < 2: A.add('deck_joist_plate', box(q(178), 10, hj * .62, 1), 'galvanised', [T(js[i + 1] + s * (q(5.2) + q(89)), y + q(2.6) + 5, zb - hj / 2) @ RZ(0 if s > 0 else 180) for y in ys for s in (1, -1)], group=g, why='joins the joist to the web of the main beam', how='plate 10 mm, welded to the web, two bolts in the joist'); A.add('deck_joist_bolt', tbolt(12, 10 + q(5)), 'bolt_zinc', [T(js[i + 1] + s * (q(150)), y + q(2.6) + 10, zb - hj / 2 + z) @ RX(-90) for y in ys for s in (1, -1) for z in (-30, 30)], group=g)
    A.add('deck_end_channel', channel(2 * yb + 70, hj, q(65), 8).rotate((0, 0, 90)), 'galvanised', [T(xb + 20, 0, zb - hj / 2) @ RZ(180), T(xa - 20, 0, zb - hj / 2)], group=g)
    pw, pl = (xb - xa) / nx, 2 * yb / ny; gr = [T(xa + (i + .5) * pw, -yb + (j + .5) * pl, zt) for i in range(nx) for j in range(ny)]; lift = [m for m in gr if max(abs(m[0, 3] - LUG[0]) - pw / 2, abs(abs(m[1, 3]) - LUG[1]) - pl / 2) < 0]; gr = [m for m in gr if not any(m is n for n in lift)]
    A.add('deck_liftout_grating', grating(round(pw) - 6, round(pl) - 6, gh, 50, 5), 'galvanised', lift, group=g, why='comes out so that the sling of the tail lug can go up through the deck', how='as the others, held by four clips')
    A.add('deck_grating', grating(round(pw) - 6, round(pl) - 6, gh, 50, 5), 'galvanised', gr, group=g, why='rotor wash of the helicopter goes through it', how='pressed bars, hot dip galvanised'); A.add('grating_clip', join(box(60, 40, 5, 1), cyl(16, 10, 1, n=12), cyl(8, 36, 0, n=8).translate((0, 0, -36))), 'stainless', [c_ for c_ in [m @ T(a * (pw / 2 - 90), b * (pl / 2 - 22), 2.6) for m in gr + lift for a in (1, -1) for b in (1, -1)] if max(abs(c_[0, 3] - (xa + xb) / 2), abs(c_[1, 3])) > 2160 and abs(c_[1, 3]) < yb - 90], group=g)
    # marks: a yellow field of 4 m with a white border, words at two sides
    c = (xa + xb) / 2; pb = [box(pw - 6, pl - 6, 40, 0).translate((m[0, 3], m[1, 3], zt)) for m in lift]; po = [box(pw + 2, pl + 2, 40, 0).translate((m[0, 3], m[1, 3], zt)) for m in lift]
    fp = plate(980, 980, 3, r=20); at = [T(c + (i - 1.5) * 1000, (j - 1.5) * 1000, zt) for i in range(4) for j in range(4)]; hit = lambda s_: any(not (s_ ^ b).is_empty() for b in po); why = 'the place where the winch man comes down: 4 m square, yellow'; how = 'riveted sheet with gritted paint'; free = [m for m in at if not hit(mv(fp, m))]; A.add('hoist_field', fp, 'paint_yellow', free, group=g, why=why, how=how)
    for m in at:
        if any(m is n for n in free): continue
        k = mv(fp, m); A.add('hoist_field_cut', cut(k, po), 'paint_yellow', group=g, why='cut along the grating that lifts out'); [A.add('hoist_field_liftout', k ^ b, 'paint_yellow', group=g, why='rides on the grating that lifts out') for b in pb if not (k ^ b).is_empty()]
    bd = extrude(rect(4240, 4240, 40) - rect(4020, 4020, 20), 3).translate((c, 0, zt)); A.add('hoist_field_border', cut(bd, po), 'marking_white', group=g); [A.add('hoist_field_border', bd ^ b, 'marking_white', group=g) for b in pb if not (bd ^ b).is_empty()]
    A.add('hoist_field_words', text('WINCH ONLY', 224, 1.5), 'plastic_black', [T(c - 1350, 0, zt + 3) @ RZ(-90), T(c + 1350, 0, zt + 3) @ RZ(90)], group=g); A.add('hoist_field_ring', ring(1900, 1650, 1.5, 0), 'marking_red', T(c, 0, zt + 3), group=g)
    lx = [m @ T(a * 330 + 40, b * 420, 3) for m in lift for a in (1, -1) for b in (1, -1)]; A.add('liftout_ring', join(torus(78, 9).translate((-34, 0, 6)), box(26, 40, 10, 2, True), *[phead(8).translate((4, e * 13, 9.6)) for e in (1, -1)]), 'stainless', lx, group=g, why='hook the sling here to take the grating out'); A.add('liftout_text', text('LIFT OUT', 70, .8), 'plastic_black', [m @ T(40, 300, 3) for m in lift], group=g)
    # rail 1.5 m with mesh, two gates
    ht = 1500; per = [((xa, -yb), (xb, -yb), 5), ((xb, -yb), (xb, yb), 6), ((xb, yb), (xa, yb), 5), ((xa, yb), (xa, -yb), 6)]; posts, gates = [], []
    for (p, q_, n) in per:
        p, q_ = np.array(p), np.array(q_); d = (q_ - p) / n; l = np.linalg.norm(d); a = math.degrees(math.atan2(d[1], d[0]))
        for i in range(n):
            o = p + d * i; posts.append(T(*o, zt) @ RZ(a)); m = T(*(o + d / 2), zt) @ RZ(a); gate = (abs(d[1]) > 1 and abs((o + d / 2)[1] + yb - l / 2) < 5)
            nm = 'rail_gate' if gate else 'rail_panel'; W_ = l - 60 - 30; A.add(nm + '_frame', (extrude(rect(W_, 1250, 30) - rect(W_ - 60, 1190, 6), 30).rotate((90, 0, 0)).translate((0, 15, 790))), 'paint_yellow' if gate else 'paint_red', m, group=g, why='opens inwards only' if gate else 'a guard 1.5 m high round the deck', how='welded square tube, galvanised and painted'); A.add(nm + '_mesh', mesh_panel(round(W_ - 61), 1189, 50, 4).rotate((90, 0, 0)).translate((0, 0, 790)), 'paint_yellow' if gate else 'paint_red', m, group=g)
            A.add('rail_kick_plate', box(l - 64, 5, 150, 1).translate((0, 0, 88)), 'paint_red', m, group=g)
            if gate:
                mi = d[1] < 0; sw = (lambda k: k.mirror((1, 0, 0))) if mi else (lambda k: k); sm = -1 if mi else 1
                A.add('gate_hinge', join(cyl(24, 70, 2, n=16).translate((-8, 43, 0)), box(46, 8, 50, 1).translate((23, 19.2, 35)), box(8, 28, 50, 1).translate((0, 31, 35)), box(40, 8, 50, 1).translate((-35, 34.3, 35))) if not mi else sw(join(cyl(24, 70, 2, n=16).translate((-8, 43, 0)), box(46, 8, 50, 1).translate((23, 19.2, 35)), box(8, 28, 50, 1).translate((0, 31, 35)), box(40, 8, 50, 1).translate((-35, 34.3, 35)))), 'stainless', [m @ T(-sm * W_ / 2, 0, z) for z in (330, 1180)], group=g); A.add('gate_latch', sw(join(box(90, 30, 60, 4).translate((-20, 30.3, 0)), box(150, 12, 24, 3).translate((10, 51, 0)), cyl(16, 24, 2).rotate((-90, 0, 0)).translate((-40, 50, 0)), box(80, 14, 18, 4).translate((-70, 78, 0)))), 'stainless', m @ T(sm * (W_ / 2 - 10), 0, 1000), group=g)
            else: A.add('rail_panel_clip', join(box(14.6, 28, 40, 1), box(34, 6, 40, 1).translate((-9.7, -18.3, 0)), head(10).rotate((90, 0, 0)).translate((-12, -21.3, 0))), 'stainless', [m @ T(s * (W_ / 2 + 7.5), 0, z) @ (np.eye(4) if s > 0 else np.diag([-1., 1, 1, 1]) @ np.diag([1., 1, 1, 1])) if s > 0 else m @ T(-(W_ / 2 + 7.5), 0, z) @ RZ(180) for s in (1, -1) for z in (260, 1300)], group=g)
        A.add('rail_top', rhs(np.linalg.norm(q_ - p) - 62, 50, 60, 4), 'paint_red', T(*((p + q_) / 2), zt + ht) @ RZ(a), group=g)
    A.add('rail_post', join(rhs(ht - 34, 60, 60, 5).rotate((0, 90, 0)).translate((0, 0, (ht - 34) / 2 + 8)), box(150, 100, 12, 2).translate((0, 0, 6))), 'paint_red', posts, group=g); A.add('rail_post_bolt', hbolt(16, 12), 'bolt_zinc', [m @ T(a * 55, b * 34, 12) for m in posts for a in (1, -1) for b in (1, -1)], group=g)
    A.add('deck_edge_light', join(cyl(90, 30, 3), Manifold.hull(cyl(80, 40, 4)).translate((0, 0, 30))), 'lamp_green', [posts[i] @ T(0, 0, ht + 26) for i in range(0, len(posts), 3)], group=g, why='shows the deck at night; steady green means the rotor is locked')
    # steps up from the roof at both gates
    yg = -yb + pl / 2
    for x, s in ((xa, -1), (xb, 1)):
        rz = float(roof_z(x + s * 400, yg)); H_ = zt - rz; A.add('deck_step', grating(260, 800, 30, 34, 3), 'galvanised', [T(x + s * (190 + 270 * i), yg, zt - H_ * (i + 1) / 3) for i in range(2)], group=g); A.add('deck_step_side', extrude([(60, 0), (620, -H_ + 10), (720, -H_ + 10), (720, -H_ + 60), (120, 40 - 60), (60, 0)], 8).rotate((90, 0, 0)), 'galvanised', [T(x, yg + e * 405 + 4, zt - 6) @ (np.eye(4) if s > 0 else RZ(180) @ T(0, 8, 0)) for e in (1, -1)], group=g)


# ------------------------------------------------------------------ roof: walk strips, eye rails, lifting points, names
def worn(w, l, n):
    """bare spots of a walk strip, more of them along its middle"""
    rg = np.random.default_rng(int(w + 3 * l)); o = []; lw = w > l
    for _ in range(n):
        u, v = rg.uniform(-.46, .46), rg.normal(0, .13); c = np.array([u * w, v * l] if lw else [v * w, u * l]); k = 14; a = np.arange(k) * 2 * pi / k; rr = rg.uniform(14, 62) * (1 + rg.normal(0, .22, k)); st = rg.uniform(1, 2.6); p = np.c_[rr * np.cos(a) * (st if lw else 1), rr * np.sin(a) * (1 if lw else st)] + c; o.append(CrossSection.non_zero(p))
    return CrossSection.batch_boolean(o, OpType.Add)
def boot(x, y, rp, rb, h0, h1):
    """rubber boot round an upright pipe: the skirt lies on the slope, the neck stands"""
    m = roof(x, y); a = np.arange(48) * 2 * pi / 48; z = m[2, 3]; up_ = lambda r, h: np.c_[x + r * np.cos(a), y + r * np.sin(a), 0 * a + z + h]; on = lambda r, h: (np.c_[r * np.cos(a), r * np.sin(a), 0 * a + h, 0 * a + 1] @ m.T)[:, :3]
    outer = Manifold.hull_points(np.concatenate([on(rb - 42, 1), on(rb - 42, 6), up_(rp + 9, h0)])); inner = Manifold.hull_points(np.concatenate([on(rb - 50, -4), on(rb - 50, 1), up_(rp + 1, h0 - 8)])); s = join(cut(outer, inner), mv(ring(2 * rb, 2 * rb - 100, 6, 1), m), cyl(2 * rp + 18, h1 - h0 + 6, 2).translate((x, y, z + h0 - 6))); return cut(s, cyl(2 * rp + .4, h1 + 900, 0, n=48).translate((x, y, z - 400)))
def strip(A, x0, x1, y0, y1):
    # the paint stops before every joint and its two rows of screws
    for v in RINGS[1:3]:
        if x0 < v < x1: strip(A, x0, v - 95, y0, y1); strip(A, v + 95, x1, y0, y1); return
    if y0 < 0 < y1: strip(A, x0, x1, y0, -95); strip(A, x0, x1, 95, y1); return
    w, l = x1 - x0, y1 - y0; A.add('walk_strip', drape(extrude(rect(w, l, 40) - worn(w, l, int(max(w, l) / 170)), 3.), on_roof((x0 + x1) / 2, (y0 + y1) / 2)), 'paint_deck', group=TOP, why='sand in the paint: the only place to walk', how='rolled on between tapes'); A.add('walk_strip_edge', drape(extrude(rect(w + 60, l + 60, 60) - rect(w + 4, l + 4, 42), 2.), on_roof((x0 + x1) / 2, (y0 + y1) / 2)), 'paint_yellow', group=TOP)
def roof_things(A):
    g = TOP; strip(A, q(-1000), q(470), q(-3050), q(-2150)); strip(A, q(-3300), q(-2150), q(-3050), q(3050)); strip(A, q(7560), q(8230), q(-2300), q(-1830)); strip(A, q(7940), q(8230), q(-780), q(2350)); [strip(A, q(-900), q(7900), *sorted((s * q(3390), s * q(3870)))) for s in (1, -1)]
    for s in (1, -1):
        xs = np.arange(q(-3050), q(8001), 600); p = np.array([[x, s * q(4230), float(roof_z(x, s * q(4230)))] for x in xs]); n = nrm(p); A.add('eye_rail', pipe(p + n * 90, 30, r=0), 'stainless', group=g, why='people hook their harness here and walk the whole roof', how='tube 30 x 3, passed through the posts'); A.add('eye_rail_post', join(cyl(18, 76, 0, n=12), box(110, 60, 8, 2, True), ring(44, 30, 26, 2).rotate((0, 90, 0)).translate((-13, 0, 90)), *[phead(10).translate((a * 40, 0, 8)) for a in (1, -1)]), 'stainless', [roof(x, s * q(4230)) for x in xs], group=g); A.add('eye_rail_backing', join(plate(130, 80, 6, r=8), *[hexa(17, 8).translate((a * 40, 0, 6)) for a in (1, -1)]), 'stainless', [roof(x, s * q(4230), LAM, True) for x in xs if min(abs(x - r) for r in RIBS + RINGS) > 180], group=g)
    lp = [(q(x), s * q(4040)) for x in (-2650, -280, 680, 3800, 5950, 9330) for s in (1, -1)]
    A.add('lifting_pad', join(plate(240, 240, 15, r=20, c=2), lug(130, 25, 52).translate((0, 0, 15))), 'paint_yellow', [roof(x, y) for x, y in lp], group=g, why='four of these lift one roof panel, all twelve the upper half', how='welded S355, bolted through to a plate inside'); A.add('lifting_pad_bolt', tbolt(20, 15 + LAM + 15), 'bolt_zinc', [roof(x, y) @ T(a * 88, b * 88, 15) for x, y in lp for a in (1, -1) for b in (1, -1)], group=g); A.add('lifting_pad_backing', plate(240, 240, 15, [(a * 88, b * 88, 22) for a in (1, -1) for b in (1, -1)], 20, 2), 'galvanised', [roof(x, y, LAM + 1.6, True) for x, y in lp], group=g)
    for x, y in PIPES:
        w = roof(x, y); A.add('pipe_boot', boot(x, y, 168.3 / 2, 186, 105, 190), 'rubber', group=g, why='the coolant mains go up to the cooler here; the boot is their only seal', how='moulded EPDM, glued and screwed down'); A.add('boot_clamp', ring(168.3 + 26, 168.3 + 18.6, 12, 1), 'stainless', T(x, y, w[2, 3] + 165), group=g); A.add('boot_screw', pan(8), 'stainless', [w @ p @ T(0, 0, 6) for p in polar(16, 163)], group=g)
    # names: 15 MW on the flanks, A01 on flanks, tail and roof
    for s in (1, -1):
        A.add('name_15_mw', drape(text('15 MW', q(1250), 1.6), on_wall(s, q(1250), q(6640))), 'paint_blue', group=TOP, why='what it is', how='cut foil'); A.add('name_a01', drape(text('A01', q(1100), 1.6), on_wall(s, q(2400), q(2500))), 'plastic_black', group=LOW, why='which one it is, to be read from a boat')
    A.add('name_a01', drape(text('A01', q(1000), 1.6), on_roof(q(-1300), q(1290), -90)), 'plastic_black', group=TOP); A.add('name_a01', drape(text('A01', q(700), 1.6), on_rear(0, q(8000))), 'plastic_black', group=TOP)


# ------------------------------------------------------------------ masts, lightning, instruments
MX = q(9400); BXM = MX - q(139.7) / 2 - 14.5 - 40; ZB = N.cooler['z'][1] + q(350); MY = (-q(3700), 0., q(3700))
def masts(A):
    g = TOP
    for y in MY:
        z0 = float(roof_z(MX, y)); A.add('mast_pipe', pipe([(MX, y, max(float(roof_z(MX + a * q(210), y + b * q(210))) for a in (1, -1) for b in (1, 0, -1)) + 34.2), (MX, y, ZB + q(500))], q(139.7), 6), 'galvanised', group=g, why='carries rod, sensors and lights above the wake of the cooler', how='pipe 139.7 x 6, galvanised'); zf = max(float(roof_z(MX + a * q(210), y + b * q(210))) for a in (1, -1) for b in (1, 0, -1)) + 14; A.add('mast_foot', join(plate(q(360), q(360), 20, r=20, c=2), *[mv(extrude([(0, 0), (q(100), 0), (q(100), 15), (15, q(170)), (0, q(170))], 10).rotate((90, 0, 0)), RZ(90 * i + 45) @ T(q(68), 5, 20)) for i in range(4)]), 'galvanised', T(MX, y, zf), group=g); A.add('mast_foot_wedge', cut(extrude(rect(q(420), q(420), 30), 300).translate((MX, y, zf - 300)), slab(*_grid_roof(MX, y, q(700)), -.3, 700)), 'gelcoat', group=g, why='levels the foot on the sloping roof', how='solid laminate, ground to fit, painted over'); A.add('mast_foot_bolt', hbolt(20, 34), 'bolt_zinc', [T(MX + a * q(140), y + b * q(140), zf + 20) for a in (1, -1) for b in (1, -1)], group=g)
        bp = [roof(MX, y + b * q(140), LAM + 3, True) for b in (1, -1)]; A.add('mast_backing_plate', plate(q(360), 90, 12, r=10), 'galvanised', bp, group=g, why='spreads the pull of the mast bolts under the skin'); A.add('mast_backing_bolt', hbolt(20, 40), 'bolt_zinc', [m @ T(a * q(140), 0, 12) for m in bp for a in (1, -1)], group=g)
        A.add('lightning_rod', lathe([(0, 0), (17, 0), (17, 500), (11, 540), (11, 1700), (8, 1760), (8, 2150), (0, 2200)], 16), 'stainless', T(MX, y, ZB + q(520)), group=g, why='takes the strike before the sensors do', how='turned rod 1.4404'); A.add('lightning_rod_holder', join(cyl(q(139.7), 14, 2), cut(cyl(60, 110, 4), cyl(34.6, 200, 0).translate((0, 0, 19.8))), head(12).rotate((0, 90, 0)).translate((30, 0, 80))), 'stainless', T(MX, y, ZB + q(500)), group=g)
        yy = y + q(70) + 24; wire(A, 'down_conductor', [(MX, yy, ZB + q(600)), (MX, yy, zf + 150), (MX + q(130), yy, zf + 132), (MX + q(222), yy, zf + 40)] + [tuple(v) for v in rline(np.linspace(MX + q(250), q(9700) - 12, 4), np.full(4, yy), 10)], 14, 'copper', TOP, 600, r=50, h=14, out=lambda p: (0, 1, 0), drop=lambda p: p[2] < zf + 200, why='95 mm2 copper: the strike goes to the ring on the roof and down at four corners')
    A.add('mast_cross_beam', cut(rhs(2 * MY[2] + q(700), 120, 80, 5).rotate((0, 0, 90)), *[cyl(17, 100, 0, n=12).rotate((0, 90, 0)).translate((-50, y + s * 80, 0)) for y in MY for s in (1, -1)]), 'galvanised', T(BXM, 0, ZB), group=g, why='one arm for all the sensors'); A.add('mast_beam_clamp', join(ring(q(139.7) + 24, q(139.7), 100, 2).translate((0, 0, -50)), box(q(60), 110, 100, 3).translate((-q(95), 0, 0)) if False else box(14, 200, 140, 2).translate((-q(139.7) / 2 - 7, 0, 0)), *[cyl(16, 104, 1).rotate((0, -90, 0)).translate((-q(76), s * 80, 0)) for s in (1, -1)], *[head(16).rotate((0, -90, 0)).translate((-q(139.7) / 2 - 14.7 - 80, s * 80, 0)) for s in (1, -1)]), 'galvanised', [T(MX, y, ZB) for y in MY], group=g)
    pol = join([cyl(q(139.7) + .4, 9e3, 0).translate((MX, y, N.cooler['z'][0] - 900)) for y in MY])
    for a, b in ((0, 1), (1, 2)):
        for k, (u, v) in enumerate(((q(350), q(2900)), (q(2900), q(350)))): z0 = N.cooler['z'][0]; o = q(38) * (1 - 2 * k); A.add('mast_brace', max(cut(pipe([(MX + o, MY[a], z0 + u), (MX + o, MY[b], z0 + v)], 48.3), pol).decompose(), key=lambda m: m.volume()), 'galvanised', group=g)
        zc = N.cooler['z'][0] + q(1625); A.add('mast_brace_cross', join(cyl(60, 2 * q(38) - 47.6, 2).translate((0, 0, -q(38) + 23.8)), *[head(16).rotate((0, 180 if e < 0 else 0, 0)).translate((0, 0, e * (q(38) + 24.4))) for e in (1, -1)]), 'galvanised', T(MX, (MY[a] + MY[b]) / 2, zc) @ RY(90), group=g, why='ties the two braces where they cross')
def _grid_roof(x, y, w): X, Y_ = np.meshgrid(np.linspace(x - w / 2, x + w / 2, 5), np.linspace(y - w / 2, y + w / 2, 5), indexing='ij'); P = np.stack([X, Y_, roof_z(X, Y_)], -1); return P, nrm(P)
def instruments(A):
    g = TOP; bx = BXM; zt = ZB + 60; at = lambda y, z=0: T(bx, q(y), zt + z)
    post = lambda n, y, h, d=48.3: (A.add('sensor_post', join(cyl(d, h, 1), box(120, 90, 10, 2, True), *[head(10).translate((a * 44, b * 30, 10)) for a in (1, -1) for b in (1, -1)]), 'stainless', at(y), group=g))
    for y in (-2600, 2600):                                                   # ultrasonic wind sensors
        post('u', y, 900); A.add('ultrasonic_sensor_body', lathe([(0, 0), (50, 0), (62, 12), (62, 120), (48, 150), (0, 150)]), 'paint_grey', at(y, 900), group=g, why='measures wind speed and direction without moving parts'); A.add('ultrasonic_sensor_arms', join([pipe([(53 * math.cos(a), 53 * math.sin(a), 138), (110 * math.cos(a), 110 * math.sin(a), 170), (110 * math.cos(a), 110 * math.sin(a), 300), (75 * math.cos(a), 75 * math.sin(a), 330)], 14, r=20) for a in np.arange(4) * pi / 2 + pi / 4]), 'stainless', at(y, 900), group=g)
    for y in (-1300, 1300):                                                   # vane and cups on a fork
        post('v', y, 700); A.add('vane_fork', pipe([(0, -260, 160), (0, -260, 0), (0, 260, 0), (0, 260, 160)], 34, r=60), 'stainless', at(y, 716.8), group=g); A.add('wind_vane', join(cyl(44, 150, 4), box(420, 10, 14, 2).translate((60, 0, 165)), extrude([(0, -10), (190, -90), (210, 90), (0, 40)], 5).rotate((90, 0, 0)).translate((190, 2, 165)), sphere(34).translate((-150, 0, 165))), 'plastic_black', at(y, 876.6) @ T(0, -260, 0), group=g, why='old fashioned second opinion on the wind direction')
        cup = lambda a: mv(cut(sphere(90), sphere(82), box(100, 100, 100, 0).translate((0, 50, 0))), RZ(a) @ T(140, 0, 165)); A.add('cup_anemometer', join(cyl(44, 165, 4), cyl(30, 30, 2).translate((0, 0, 150)), *[mv(cyl(10, 110, 0, n=8), RZ(a) @ T(0, 0, 165) @ RY(90)) for a in (0, 120, 240)], *[cup(a) for a in (0, 120, 240)]), 'plastic_black', at(y, 876.6) @ T(0, 260, 0), group=g)
    for y in (-3400, 3400):
        A.add('obstruction_light', join(cyl(210, 20, 2), lathe([(0, 20), (90, 20), (92, 60), (92, 180), (70, 215), (0, 222)])), 'lamp_red', at(y, 150), group=g, why='flashes red for aircraft', how='bought, medium intensity'); A.add('obstruction_light_base', join(box(260, 200, 150, 8, True), *[gland(16).rotate((0, 90, 0)).translate((130, b, 50)) for b in (-40, 40)]), 'paint_grey', at(y, 0), group=g); A.add('obstruction_light_guard', join(*[torus(250, 8).translate((0, 0, z)) for z in (190, 325)], *[cyl(8, 185, 0, n=8).translate((125 * math.cos(a), 125 * math.sin(a), 149.6)) for a in np.arange(6) * pi / 3]), 'stainless', at(y), group=g)
    A.add('vhf_antenna', join(cyl(40, 180, 4), lathe([(0, 170), (12, 170), (5, 1900), (0, 1905)], 12)), 'plastic_white', at(-700), group=g, why='marine radio'); A.add('satellite_puck', lathe([(0, 0), (70, 0), (75, 20), (60, 70), (0, 90)]), 'plastic_white', [at(500), at(760)], group=g, why='position and time'); A.add('ice_sensor', join(cyl(80, 200, 5), cyl(20, 60, 2).translate((0, 0, 200)), box(90, 90, 12, 2, True)), 'stainless', at(150), group=g, why='stops the rotor when ice grows')
    A.add('visibility_sensor', join(box(120, 110, 160, 6, True), pipe([(0, 40, 120), (0, 300, 180), (0, 420, 130)], 40, r=60), pipe([(0, -40, 120), (0, -300, 180), (0, -420, 130)], 40, r=60), *[cyl(70, 90, 4).rotate((0, 0, 0)).translate((0, s * 420, 70)) for s in (1, -1)]), 'paint_white', at(1950), group=g, why='dims the lights in clear air')
    for y, a in ((-3050, 200), (3050, 160)): A.add('camera', join(box(90, 70, 20, 3, True), cyl(40, 90, 2), box(260, 100, 100, 10).rotate((0, 12, 0)).translate((40, 0, 140)), cyl(70, 20, 2).rotate((0, 102, 0)).translate((168, 0, 112)), box(320, 120, 5, 1).rotate((0, 12, 0)).translate((50, 0, 200)), box(20, 20, 40, 1).translate((40, 0, 195))), 'plastic_white', at(y) @ RZ(a), group=g, why='watches blades, deck and sea')
    A.add('sensor_junction_box', join(box(140, 380, 300, 6), box(10, 360, 280, 3).translate((-74, 0, 0)), *[gland(14).rotate((180, 0, 0)).translate((x, y, -150)) for y in np.linspace(-150, 150, 6) for x in (-25, 30)]), 'stainless', T(bx - q(110), q(-420), ZB - 120), group=g); bxp = roof(q(9560), q(-330)); zr = float(roof_z(MX, 0)); ends = [(bxp @ np.array([-128, -75 + 30 * i, 55, 1.]))[:3] for i in range(6)]
    A.add('sensor_cable', [cable([(bx - q(110) - (25 if i % 2 else -30), q(-420) - 150 + 60 * i, ZB - 292), (bx - q(60), q(-300) + 20 * i, ZB - 600), (bx + 10, q(-90) + 13 * i, ZB - 1300), (bx + 10, q(-90) + 13 * i, zr + 900), (bx + 10, q(-150) + 13 * i, zr + 350), (MX - 20, q(-330) + 14 * i, zr + 190), tuple(ends[i])], 11, 60) for i in range(6)], 'cable_black', group=g); A.add('cable_tie', cable_tie(80), 'plastic_black', [T(bx + 10, q(-90) + 33, z) for z in np.arange(zr + 1000, ZB - 1300, 350)], group=g)
    A.add('cable_entry_box', join(box(200, 240, 110, 6, True), box(212, 252, 6, 2).translate((0, 0, 112)), box(280, 200, 5, 1, True), *[gland(11).rotate((0, -90, 0)).translate((-100, -75 + 30 * i, 55)) for i in range(6)]), 'stainless', bxp, group=g, why='takes the wires of all sensors through the roof'); A.add('cable_entry_screw', pan(8), 'stainless', [bxp @ T(a * 125, b * 80, 5) for a in (1, -1) for b in (1, -1)], group=g)
    wire(A, 'sensor_cable_beam', [(bx, q(-3300), ZB - 72), (bx, q(3300), ZB - 72)], 20, 'cable_black', g, 450)
    x, y = q(-3700), q(-3000); z = float(roof_z(x, y)); A.add('wind_sock_pole', join(cyl(60, 2576, 3).translate((x, y, z + 24)), mv(cyl(60.0, 60, 2), T(x, y, z + 4)) if False else mv(join(plate(220, 220, 14, r=12), cyl(80, 40, 3)), roof(x, y))), 'paint_white', group=g, why='the pilot looks at it first'); k = [(110 - 14 * i) for i in range(6)]
    for i in range(5): A.add('wind_sock', cut(cyl(2 * k[i], 330, 0, 2 * k[i + 1], 24), cyl(2 * k[i] - 4, 334, 0, 2 * k[i + 1] - 4, 24).translate((0, 0, -2))), 'canvas' if i % 2 == 0 else 'marking_white', T(x + 60 + 330 * i * .97, y, z + 2450 - 70 * i) @ RY(90 + 12), group=g)
    A.add('wind_sock_ring', join(torus(226, 10).rotate((0, 90 + 12, 0)).translate((x + 60, y, z + 2450)), pipe([(x + 30.2, y, z + 2560), (x + 60, y, z + 2560)], 12), pipe([(x + 30.2, y, z + 2340), (x + 62, y, z + 2340)], 12)), 'stainless', group=g)


# ------------------------------------------------------------------ inside: brackets, bonding, mats, marks
def brackets(A):
    yc = COLY + 80
    for x in N.columns_x:
        for s in (1, -1):
            for z in ((1500, 3680, 5000, 6930, 7900) if x == N.columns_x[2] else (1500, 3300, 5000, 6650, 7900)):
                z = q(z); up = z > ZS; g = G_(up); pl = wall(s, x, z, 0, True); d = LAM + RIB_H + SKIN; c0 = (pl @ np.array([0, 0, d + 69, 1.]))[:3]; ye = COLY + 80
                with A.inside(pl):
                    A.add('cover_bracket_saddle', sweep([(-70, -4), (70, -4), (70, 4), (-70, 4)], [(-125, 0, LAM + 7.4), (-68, 0, LAM + 7.4), (-50, 0, d + 6), (50, 0, d + 6), (68, 0, LAM + 7.4), (125, 0, LAM + 7.4)], up=(0, 1, 0)), 'galvanised', group=g, why='grips the rib and spreads the load into the skin', how='pressed plate 8 mm'); A.add('cover_bracket_bolt', tbolt(16, LAM + 11.6, True), 'stainless', [T(a * 100, b * 45, 0) @ RX(180) for a in (1, -1) for b in (1, -1)], group=g)
                    A.add('cover_bracket_rubber', lathe([(0, 0), (48, 0), (48, 8), (40, 14), (40, 46), (48, 52), (48, 58), (0, 58)]), 'rubber', T(0, 0, d + 10.2), group=g, why='keeps the hum of the generator out of the skin')
                pe = np.array([x, s * (ye + 14), c0[2]]); m = aim(c0, pe - c0); L_ = float(np.linalg.norm(pe - c0)); fl = T(x, s * ye, c0[2]) @ RX(-90 * s); v = np.linalg.inv(m); an = np.arange(24) * pi / 12; e1 = (v @ pl @ np.c_[48 * np.cos(an), 48 * np.sin(an), 0 * an + d + 68.4, 0 * an + 1].T).T[:, :3]; hh = 14 + max(0, e1[:, 2].max()); foot = Manifold.hull_points(np.concatenate([e1, np.c_[48 * np.cos(an), 48 * np.sin(an), 0 * an + hh]]))
                A.add('cover_bracket_arm', cut(join(cyl(q(60), L_ + 12 - hh + 4, 0).translate((0, 0, hh - 4)), foot), mv(box(400, 400, 100, 0).translate((0, 0, -50 + 13.7)), v @ fl)), 'galvanised', m, group=g); A.add('cover_bracket_end_plate', plate(156, q(180), 13.6, r=8), 'galvanised', fl, group=g, why='bolts to the flange of the crane column'); A.add('cover_bracket_arm_bolt', hbolt(16, 13), 'bolt_zinc', [fl @ T(a * 52, b * q(64), 13.6) for a in (1, -1) for b in (1, -1)], group=g)
def inside(A):
    foil = lambda: None
    for up in (True, False):                                                 # copper braids over the joints
        g = G_(up)
        for x in RINGS[1:3]:
            for s, z in [(s, z) for s in (1, -1) for z in ((5200, 8000) if up else (3900, 1300))]:
                p = wall(s, x, q(z), LAM, True); A.add('bonding_braid', sweep([(-12, -2), (12, -2), (12, 2), (-12, 2)], bends([(-150, 0, 4), (-60, 0, 30), (-24, 0, 100), (24, 0, 100), (60, 0, 30), (150, 0, 4)], 20), up=(0, 1, 0)), 'copper_tinned', p, group=g, why='carries the lightning current from ring to ring'); A.add('bonding_braid_bolt', hbolt(10), 'stainless', [p @ T(a * 135, 0, 6) for a in (1, -1)], group=g)
        for i in range(3):
            for s in (1, -1): x = (RINGS[i] + RINGS[i + 1]) / 2; k = [(RIBS[a] + RIBS[a + 1]) / 2 for a in (1, 5, 10)][i]; A.add('panel_stencil', text(f'{"TOP" if up else "LOW"} {"L" if s > 0 else "R"}{i + 1}', 110, .8), 'plastic_black', wall(s, k, q(7450 if up else 3900), LAM, True), group=g)
    for s in (1, -1):                                                        # sound mats low on the upper walls, held by discs
        for xa, xb in MATS:
            for z0, z1 in MATZ:
                if not has_mat(s, xa, z0): continue
                X, Z = np.meshgrid(np.linspace(xa + 128, xb - 128, 6), np.linspace(q(z0), q(z1), 5), indexing='ij'); P = np.stack([X, s * wall_y(X, Z), Z], -1); A.add('sound_mat', slab(P, nrm(P), LAM + .3, LAM + 40), 'insulation', group=TOP, why='quiet inside, no dripping water', how='closed cell foam, pressed over pins'); A.add('sound_mat_disc', join(cyl(60, 2, .5, n=16), cyl(8, 8, 1, n=8)), 'galvanised', [wall(s, x, z, LAM + 40, True) for x in np.linspace(xa + 260, xb - 260, 2) for z in np.linspace(q(z0) + 140, q(z1) - 140, 3)], group=TOP)
    for i, k in ((0, .28), (0, .72), (1, .3), (1, .8), (2, .7)):                # guide cones on the split, between two bolts
        xa, xb = RINGS[i] + 20, RINGS[i + 1] - 20; n = int((xb - xa - 200) // 250); xx = np.linspace(xa + 110, xb - 110, n + 1); a = int(k * n); x = (xx[a] + xx[a + 1]) / 2; h = GAP / 2 + FT
        for s in (1, -1):
            y = lambda d: s * (float(wall_y(x, ZS)) - d); A.add('split_guide_cone', lathe([(0, 0), (30, 0), (30, 52), (8, 140), (0, 144)]), 'galvanised', T(x, y(134), ZS - h), group=LOW, why='finds the place when the upper half comes down', how='turned, bolted')
            A.add('split_guide_arm', join(box(90, 148, 12, 2).translate((x, y(100), ZS - h - 6.3)), cyl(26, 22, 2).translate((x, y(134), ZS - h - 32))), 'galvanised', group=LOW); A.add('split_guide_eye', cut(box(90, 160, 12, 2).translate((x, y(106), ZS + h + 6.3)), cyl(64, 60, 0).translate((x, y(134), ZS))), 'galvanised', group=TOP, why='slips over the cone')


# ------------------------------------------------------------------ conductors, water, conduits, lamps, small things
def outline(up, x, y0, y1, off, n=40):
    """points on one outline between two t values, off outside the skin (negative: inside)"""
    P = pts(up, x, np.linspace(y0, y1, n)); return P + nrm(P) * off
def rline(xs, ys, off): P = np.stack([np.asarray(xs, float), np.asarray(ys, float), roof_z(np.asarray(xs, float), np.asarray(ys, float))], -1); return P + nrm(P) * off
def on_stringer(up): T_ = stringer_t(up); return lambda p: min(abs(_arc(up, p[0], t_at(up, p[0], p[1], p[2])) - _arc(up, p[0], t)) for t in T_) < 115
def conductors(A):
    g = TOP; up_ = lambda p: nrm(p); xr, xf, yc = q(9700), q(-4300), q(4430)
    for s in (1, -1): wire(A, 'roof_conductor', rline(np.linspace(xf, xr, 60), np.full(60, s * yc), 10), 14, 'copper', g, 750, out=up_, why='ring round the roof: the rods, the rails and the mesh in the panels all join it', how='bare copper 14 mm')
    for x in (xr, xf): wire(A, 'roof_conductor', rline(np.full(60, x), np.linspace(-yc + 15, yc - 15, 60), 10), 14, 'copper', g, 750, out=up_)
    cr = [roof(x + dx, y + dy, -10) for x, dx in ((xr, 0), (xf, 0)) for y, dy in ((yc, -8), (-yc, 8))] + [roof(xr - 8, y + q(70) + 24, -10) for y in MY]; A.add('conductor_cross_clamp', join(box(60, 60, 8, 2).translate((0, 0, 11.4)), *[head(8).translate((a * 20, b * 20, 15.4)) for a in (1, -1) for b in (1, -1)]), 'bronze', cr, group=g)
    for x in (q(-3600), q(8950)):
        for s in (1, -1):
            wire(A, 'wall_conductor', outline(True, x, t_roof(True, x, s * (yc + 15)), t_wall(True, x, s, q(4900)), 10), 14, 'copper', g, 700, out=up_, why='down to the frame, four times'); A.add('conductor_test_box', join(box(140, 200, 70, 6, True), box(148, 208, 5, 1).translate((0, 0, 72)), gland(14).rotate((-90, 0, 0)).translate((0, 100, 24)), *[phead(6).translate((a * 58, b * 86, 74)) for a in (1, -1) for b in (1, -1)]), 'stainless', wall(s, x, q(4780)), group=g, why='opens to measure the earth once a year'); A.add('conductor_test_label', plate(90, 60, .8, r=4), 'label_yellow', wall(s, x, q(4780), -75), group=g)
            low = outline(False, x, t_wall(False, x, s, q(4180)), t_wall(False, x, s, q(700)), -LAM - 84, 30); wire(A, 'earth_lead', low, 20, 'cable_earth', LOW, 420, out=lambda p: -nrm(p), h=72, drop=on_stringer(False), why='carries the strike on to the frame')
            A.add('earth_jumper', pipe(bends([tuple(wall(s, x, q(z), LAM + d, True)[:3, 3]) for z, d in ((4740, 2), (4700, 40), (4460, 122), (4330, 122))] + [tuple(low[0])], 30), 20, r=0), 'cable_earth', group=LOW, why='unbolt it before the upper half goes up')
def water(A):
    ug = q(4520)
    for s in (1, -1):
        A.add('roof_gutter', along(True, lambda x: t_roof(True, x, s * ug), q(-3000), q(9500), [(-20, 0), (20, 0), (20, -3), (-14, -3), (-14, -34), (-20, -34)] if s < 0 else [(-20, 0), (20, 0), (20, -34), (14, -34), (14, -3), (-20, -3)], 50) - box(26, 300, 300, 0).translate((q(8950), s * ug, float(roof_z(q(8950), ug)))), 'aluminium', group=TOP, why='catches the water of the roof before it runs over windows and louvres', how='extruded angle, bonded')
        for x in (q(-2700), q(4850), q(9250)):
            t0, t1 = t_roof(True, x, s * (ug + 162)), t_wall(True, x, s, ZS + 60); P = outline(True, x, t0, t1, 62, 44); wire(A, 'downspout', P, 75, 'plastic_grey', TOP, 1300, out=lambda p: nrm(p), h=16, why='rain leaves the roof here'); A.add('downspout_inlet', box(150, 130, 105, 8, True), 'plastic_grey', roof(x, s * (ug + 88)), group=TOP); A.add('downspout_socket', ring(90, 75.6, 44, 2), 'plastic_grey', aim(P[0], P[1] - P[0]) @ T(0, 0, -6), group=TOP)
            t2, t3 = t_wall(False, x, s, ZS - 120), t_wall(False, x, s, q(700)); P = outline(False, x, t2, t3, 62, 40); wire(A, 'downspout', P, 75, 'plastic_grey', LOW, 1300, out=lambda p: nrm(p), h=16); m = aim(P[0], P[0] - P[1]); A.add('downspout_funnel', lathe([(38, -20), (44, -20), (44, 10), (66, 70), (62, 70), (38, 8)]), 'plastic_grey', m, group=LOW, why='the pipe parts here when the upper half goes up'); e = P[-1]; A.add('downspout_shoe', pipe([e, e + _unit(P[-1] - P[-2]) * 60, e + _unit(P[-1] - P[-2]) * 90 + nrm(P[-1]) * 90], 84, 4, r=60), 'plastic_grey', group=LOW)
    for x, y in DRAINS:
        m = belly(x, y, 0, True); A.add('belly_drain', lathe([(24, -70), (30, -70), (30, 0), (38, 0), (38, -4), (70, -4), (70, LAM + 6), (24, LAM + 6)]) if False else join(lathe([(24, -70), (30, -70), (30, LAM), (68, LAM), (68, LAM + 6), (24, LAM + 6)])), 'stainless', m, group=LOW, why='lets out what gets in: rain, condensate, a burst hose'); A.add('belly_drain_grid', join(*[box(4, 124, 5, 0).translate((x_, 0, LAM + 8.5)) for x_ in np.arange(-48, 49, 12)], ring(136, 118, 5, 1).translate((0, 0, LAM + 6))), 'stainless', m, group=LOW); A.add('belly_drain_screw', pan(5), 'stainless', [m @ p @ T(63, 0, LAM + 11) for p in [RZ(45 + 90 * i) for i in range(4)]], group=LOW)
def conduits(A):
    g = TOP; din = lambda p: -nrm(p); d = LAM + RIB_H + SKIN + 14
    for i, x in enumerate((q(9500), q(9545), q(9590))): wire(A, 'sensor_conduit', outline(True, x, t_roof(True, x, q(-330)), t_wall(True, x, -1, q(5044)), -92, 60), 25, 'plastic_grey', g, 620, out=din, h=66, drop=on_stringer(True), why='wires of the masts on their way to the control cabinet', how='plastic conduit on stand-offs')
    pb = wall(-1, q(9545), q(4830), LAM, True); A.add('cover_plug_box', join(box(260, 340, 130, 6, True), box(268, 348, 8, 2).translate((0, 0, 130)), *[gland(25).rotate((-90, 0, 0)).translate((x, 170, 83 - 0)) for x in (-45, 0, 45)]), 'paint_grey', pb, group=g, why='unplug here before the upper half is lifted'); A.add('cover_plug', join(cyl(70, 60, 3), cyl(60, 40, 3).translate((0, 0, 60)), box(90, 90, 10, 2)), 'plastic_black', [pb @ T(x, -175.2, 70) @ RX(90) for x in (-60, 60)], group=g); A.add('cover_plug_label', plate(150, 60, .8, r=4), 'label_yellow', pb @ T(0, 60, 134), group=g); A.add('cover_plug_text', text('UNPLUG BEFORE LIFT', 9, .5), 'plastic_black', pb @ T(0, 60, 134.8), group=g)
    for s in (1, -1):
        xs = np.linspace(RIBS[0], q(9480), 70); P = rline(xs, np.full(70, s * q(4120)), -d); A.add('lamp_conduit', pipe(P, 25, r=0), 'plastic_grey', group=g, why='feeds the lamps under the roof'); o = []
        for x in RIBS: p = rline([x], [s * q(4120)], -d)[0]; n = nrm(p); m = np.eye(4); t = np.array([1., 0, 0]); u = _unit(-n - (-n @ t) * t); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = u, np.cross(t, u), t, p; o.append(m)
        A.add('lamp_conduit_clip', clip(25), 'stainless', o, group=g)
        L = [roof(x, s * q(4330), LAM + RIB_H + SKIN, True) for x in (RIBS[1], RIBS[3], RIBS[4], RIBS[6], RIBS[8], RIBS[10])]
        A.add('roof_lamp_body', join(extrude(rect(96, 300, 46), 42, 6), *[cyl(8, 46, 0, n=10).translate((0, a * 128, 0)) for a in (1, -1)]), 'plastic_grey', L, group=g, why='light from above, so that nobody works in his own shadow', how='bulkhead lamp, IP66'); A.add('roof_lamp_glass', extrude(rect(78, 236, 38), 34, 12).translate((0, 0, 42)), 'lamp', L, group=g)
        A.add('roof_lamp_guard', join(*[pipe([(-46, y, 40), (-46, y, 84), (46, y, 84), (46, y, 40)], 5, r=16) for y in (-70, 0, 70)], pipe([(0, -128, 40), (0, -128, 86), (0, 128, 86), (0, 128, 40)], 5, r=20)), 'stainless', L, group=g); A.add('lamp_junction_box', join(box(90, 90, 50, 4, True), box(94, 94, 4, 1).translate((0, 0, 52)), gland(12).rotate((-90, 0, 0)).translate((0, 45, 25)), gland(12).rotate((90, 0, 0)).translate((0, -45, 25))), 'plastic_grey', [roof(x + 90, s * q(4120), LAM + RIB_H + SKIN + 28 - 60, True) @ T(0, 0, 0) for x in ()], group=g) if False else None
        A.add('lamp_cable', [cable([tuple(rline([x + 30], [s * (q(4120) + 18)], -d)[0]), tuple(rline([x + 55], [s * q(4165)], -d - 25)[0]), tuple(rline([x + 20], [s * q(4190)], -d - 8)[0])], 10, 14) for x in (RIBS[1], RIBS[3], RIBS[4], RIBS[6], RIBS[8], RIBS[10])], 'cable_grey', group=g)
def small_things(A):
    # the lower half stands on the side beams of the floor frame
    ys, zb = N.side_beam_y[1] + 60, N.beam_top; zs = np.linspace(zb - 225, zb - 20, 6); X = [x for x in np.arange(q(-2350), q(8700), 850) if min(abs(x - v) for v in RIBS + RINGS) > 170]
    for x in X:
        for s in (1, -1):
            w = lambda z, d: (lambda p: p - nrm(p) * d)(np.array([x, float(wall_y(x, z)), z])); o = [(ys + 11, zs[0]), (ys + 11, zs[-1])] + [tuple(w(z, LAM + 11)[1:]) for z in zs[::-1]]; m = np.eye(4) if s > 0 else np.diag([1, -1, 1, 1.]); gs = Manifold.extrude(CrossSection.non_zero(np.array(o)), 10).rotate((90, 0, 90)); U = np.linspace(x - 85, x + 85, 3); Pp = np.array([[(u, float(wall_y(u, z)), z) for z in np.linspace(zs[0] - 20, zs[-1] + 20, 6)] for u in U]); so = join(gs.translate((x - 60, 0, 0)), gs.translate((x + 50, 0, 0)), box(170, 12, 236, 2).translate((x, ys + 6, zb - 120)), slab(Pp, nrm(Pp), LAM + .3, LAM + 12)); so = so if s > 0 else so.mirror((0, 1, 0)); A.add('sill_bracket', so, 'galvanised', group=LOW, why='the lower half of the cover stands on the floor frame here', how='welded plate 10 mm')
            zz = [zs[1], zs[-2]]; A.add('sill_bracket_bolt', tbolt(16, LAM + 14, True), 'stainless', [wall(s, x + a * 25, z, 0) for z in zz for a in (1, -1)], group=LOW); A.add('sill_beam_bolt', hbolt(16, 11.4), 'bolt_zinc', [T(x + a * 25, s * (ys + 12), z) @ RX(-90 * s) for z in (zb - 60, zb - 180) for a in (1, -1)], group=LOW)
    # ladder for the roof hatch, hung on the wall
    lx, ly = q(500), q(7260); m0 = wall(-1, lx, ly, LAM + RIB_H + SKIN, True); hk = [wall(-1, x, ly, LAM + RIB_H + SKIN, True) for x in (RIBS[3], RIBS[4])]
    A.add('hatch_ladder', ladder(3000, 400).rotate((0, 0, 90)).translate((0, 0, -1500)).rotate((0, 90, 0)) if False else mv(ladder(3000, 400), np.array([[0, 0, 1., -1500], [0, 1., 0, 0], [-1., 0, 0, 50], [0, 0, 0, 1]])), 'aluminium', m0, group=TOP, why='hooks into the hatch kerb; hangs here so that the crane can pass', how='bought'); A.add('ladder_hook', join(box(60, 460, 8, 2).translate((0, 0, 4)), *[box(60, 40, 12.2, 1).translate((0, y, 14)) for y in (-200, 200)], *[pipe([(0, y, 4), (0, y, 96), (0, y + 60, 96)], 14, r=16) for y in (-225, 175)], *[head(10).translate((0, y, 8)) for y in (-120, 120)]), 'galvanised', hk, group=TOP); A.add('ladder_strap', sweep([(-15, -1), (15, -1), (15, 1), (-15, 1)], bends([(0, 215, 30), (0, 215, 90), (0, -215, 90), (0, -215, 30)], 14), up=(1, 0, 0)), 'canvas', [h @ T(45, 0, 0) for h in hk], group=TOP)
    # harness points on the ribs, plates, numbers, stickers
    for x in (RIBS[1], RIBS[3], RIBS[4], RIBS[6], RIBS[9], RIBS[10]):
        for s in (1, -1): m = wall(s, x, q(8650), LAM + RIB_H + SKIN, True); A.add('harness_eye', join(plate(90, 120, 8, r=10), cut(eyebolt(16).translate((0, 0, 8)), box(60, 60, 60, 0).translate((0, 0, -29.5))), *[head(10).translate((a * 30, b * 45, 8)) for a in (1, -1) for b in (1, -1)]), 'paint_yellow', m, group=TOP, why='22 kN: hook on before the hatch opens')
    for up in (True, False):
        for i in range(3):
            for s in (1, -1):
                x = [(RIBS[a] + RIBS[a + 1]) / 2 for a in (1, 5, 10)][i]; m = wall(s, x, q(7300 if up else 3720), LAM, True)
                for n, so, mt in data_plate([f'PANEL {"T" if up else "L"}{i + 1}{"L" if s > 0 else "R"}', f'{640 + 35 * i if up else 580 + 35 * i} KG  4 POINTS'], 200, 90): A.add('panel_' + n, so, mt, m, group=G_(up))
    for k, (up, s, x, z, tx) in enumerate([(True, 1, -2600, 5700, 'R1 OK'), (True, -1, 2500, 8050, 'GLUED 14/3'), (True, 1, 7000, 8300, 'NO DRILL'), (True, -1, 5900, 8300, 'NO DRILL'), (False, 1, 2600, 3000, 'R2 OK'), (False, -1, 6900, 2700, 'KEEP DRY'), (True, -1, -3500, 6000, 'TOP R1  UP'), (True, 1, 1600, 8300, 'MESH TESTED')]):
        m = wall(s, q(x), q(z), LAM, True); A.add('fitter_note', text(tx, 60, .6), 'plastic_black', m, group=G_(up), why='somebody was here', how='marker pen')
    for i, x in enumerate(N.columns_x):
        for s in (1, -1):
            for z in (1500, 5000, 6650): A.add('bracket_number', text(f'C{i + 1}{"L" if s > 0 else "R"}', 55, .6), 'plastic_black', wall(s, x + q(230), q(z), LAM, True), group=G_(q(z) > ZS))
    for s, x, z in WIN: A.add('window_label', plate(120, 60, .8, r=5), 'label_white', wall(s, x, z - q(330), LAM, True), group=TOP); A.add('window_label_text', text('DO NOT LEAN', 11, .5), 'plastic_black', wall(s, x, z - q(330), LAM + .8, True), group=TOP)
    # outside: words at the hatches, rust under the deck legs and the louvres
    for x, y in (HATCH_A, HATCH_B): A.add('no_step', drape(text('NO STEP', 70, .8), on_roof(x, y + (q(720) if y < 0 else 0), 0)), 'paint_red', group=TOP)
    m = roof(q(-1450), q(-1500)); A.add('roof_rescue_box', join(box(900, 420, 330, 16, True), box(916, 436, 40, 10).translate((0, 0, 340)), *[box(60, 12, 70, 3).translate((a * 280, -216, 300)) for a in (1, -1)]), 'plastic_yellow', m @ T(0, 0, 40), group=TOP, why='rope, stretcher and descender for whoever is on the roof', how='bought, bolted on rubber feet'); A.add('rescue_box_foot', cyl(60, 40, 4), 'rubber', [m @ T(a * 380, b * 150, 0) for a in (1, -1) for b in (1, -1)], group=TOP); A.add('rescue_box_text', text('RESCUE', 110, 1), 'plastic_black', m @ T(0, 0, 400), group=TOP)
    for x, y, tx in ((HD['x'][0], 0, 'MAX 3 PERSONS'), (HD['x'][1], 0, 'ROTOR LOCKED?')):
        e = -1 if x < sum(HD['x']) / 2 else 1; m = T(x - e * 30, y, HD['z'] + 1180) @ RZ(-90 * e) @ RX(90); A.add('deck_sign', plate(620, 200, 3, r=12), 'marking_white', m, group=TOP); A.add('deck_sign_text', text(tx, 52, .8), 'plastic_black', m @ T(0, 0, 3), group=TOP)


# ------------------------------------------------------------------ repairs. Rain streaks and grime are not parts: the gelcoat material carries them
def repairs(A):
    RNG = np.random.default_rng(7)
    for s in (1, -1):                                                        # gelcoat brushed on by hand, never the same white
        for x, z, w, h in ((-2450, 5350, 420, 300), (4760, 6900, 260, 520), (7900, 6400, 520, 340), (7300, 3300, 360, 260), (900, 1500, 460, 300), (-1100, 3650, 280, 420)):
            x, z = q(x + s * 170), q(z); a = np.arange(28) * 2 * pi / 28; e = 2 / 5; k = 1 + RNG.normal(0, .025, 28); pg = np.c_[w / 2 * k * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** e, h / 2 * k * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** e]; A.add('gelcoat_repair', drape(Manifold.extrude(poly(pg), 1.4).translate((0, 0, -.6)), on_wall(s, x, z), 110), 'paint_white', group=G_(z > ZS), why='a crane hook touched it: ground out, filled, painted by hand', how='two coats with a brush')
        for x, z in ((-2450, 5350), (7300, 3300)): A.add('repair_date', drape(text('REP 06', 34, 1.8), on_wall(s, q(x + s * 170), q(z) - 118)), 'plastic_black', group=G_(q(z) > ZS))


def build():
    A = Asm('cover', F.NAC); u, l, r = blocks(0); ur, lr, rr = blocks(45)
    panels(A, u, l); ribs(A, ur, lr); layup(A, *[join(b) for b in blocks(75)[:2]]); rear_wall(A, r); collar(A); openings(A); helideck(A); roof_things(A); masts(A); instruments(A); brackets(A); inside(A); conductors(A); water(A); conduits(A); small_things(A); repairs(A); drill_all(A)
    return A


if __name__ == '__main__':
    A = build(); print(A.pieces(), 'pieces', A.kinds(), 'kinds', sum(p['solid'].num_tri() * len(p['at']) for p in A.parts), 'triangles')
