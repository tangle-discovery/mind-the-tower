"""Bedplate and yaw system: the hollow iron elbow, the slewing ring under it, ten drives, the brake, grease, sensors and everything a person needs inside.
Frame NAC: origin on the yaw axis at the tower top face, x downwind, z up.
(a) = size assumed here, (c) = calculated (analysis/nacelle/...), anything else is read from layout.py.
The casting is drawn as a field (soft where the mould made it) and then cut with crisp tools (sharp where the machine shop made it): iron under a 4 mm coat of paint, bare where it was faced.
"""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent)); from kit import *; from layout import *
import hashlib, os, tempfile

# ------------------------------------------------------------------ numbers
Z0, Z1 = B.foot_z                                                      # foot flange, machined face and cast top
ZL = Z0 - q(12); LIP = q(90)                                           # spigot into the yaw ring; thickness of the lip that carries the calipers (cad/nacelle/bed.py)
R_LIP, R_II = Y.caliper_r[0] + q(1), Y.inner_ring_r[0]
R_BOSS, R_BO = q(249.5), q(347); Z_BOSS = Z1 + q(60); Z_ECC = Z_BOSS + q(30)   # bore and outside of a drive boss, its top, top of the eccentric ring
R_FF = q(3185)                                                         # rim of the foot flange between the bosses (a)
R_SF = G.stator_bcd / 2 + q(125)                                       # rim of the stator seat (a)
XF = B.nose_face_x; XS = G.stator_flange_x[1]; XB = XF + MB.nose_flange_t; R_NB = q(1365)     # seat of the nose, seat of the stator, back of the flange; bore of the flange
DRV = [Y.drive_start + 360 * i / Y.drives for i in range(Y.drives)]
WEB_T, WEB_R, WEB_AT = q(120), q(450), .5                              # bulkhead (c): analysis/nacelle/bedplate: on a foot that gives, the tube alone tires out (damage 4.1 in 25 years), with this bulkhead and an even wall of 165 it does not (0.4)
FLOOR = q(790)                                                         # floor inside the elbow, one step under the sill of the door (a)
NOSE = np.linalg.inv(F.NAC) @ F.SHAFTZ                                 # shaft frame seen from the nacelle: z along the shaft
PAINT = 4.                                                             # coat on the casting, drawn three times thicker than it is so that it survives (a)
AO, TO = B.aft_opening, B.top_opening

# ------------------------------------------------------------------ the elbow's own coordinates
_t = np.linspace(0, 1, 1601); _c = np.array([elbow(t)[0] for t in _t]); _g = np.array([elbow(t)[1] for t in _t]); _s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(_c, axis=0), axis=1))]; LEN = _s[-1]
def wall(t): return np.interp(t, [0, .5, 1], B.wall)
def surf(t, phi, inside=False):
    """point on the skin: phi 0 on the outer bend (aft, top), 90 to the left (+y), 180 on the inner bend"""
    p, g = elbow(t); a = math.radians(phi); n = np.array([g[2], 0, -g[0]]); r = elbow_r(t, wall(t) if inside else 0); return p + r * (math.cos(a) * n + math.sin(a) * np.array([0, 1., 0]))
def skin(t, phi, lift=0, inside=False, turn=0):
    """place on the skin: z out of the iron, x forward along the elbow"""
    e = 1e-3; t = min(max(t, e), 1 - e); p = surf(t, phi, inside); a = surf(t + e, phi, inside) - surf(t - e, phi, inside); b = surf(t, phi + .1, inside) - surf(t, phi - .1, inside); a /= np.linalg.norm(a); n = np.cross(b, a); n /= np.linalg.norm(n)
    ax = elbow(t)[0]; n = n if (n @ (p - ax) > 0) != inside else -n; m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = a, np.cross(n, a), n, p; return m @ T(0, 0, lift) @ RZ(turn)
def upright(p, n, up=(0, 0, 1)):
    """place at p on a wall whose normal is n: z out of the wall, x up"""
    n = np.array(n, float); n /= np.linalg.norm(n); u = np.array(up, float); x = u - (u @ n) * n; x /= np.linalg.norm(x); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, np.cross(n, x), n, p; return m
def wall_at(az, z, inside=False):
    """where a level ray at height z meets the casting's skin: (point, normal)"""
    a = math.radians(az); lo, hi = 0., 6000.; d = np.array([math.cos(a), math.sin(a), 0]); i = int(np.argmin(abs(_c[:, 2] - z))); o = np.array([_c[i, 0], 0, z])
    f = lambda p: _dist(p, inside)
    for _ in range(40):
        m = (lo + hi) / 2
        if f(o + d * m) < 0: lo = m
        else: hi = m
    p = o + d * lo; e = 2.; n = np.array([f(p + e * v) - f(p - e * v) for v in np.eye(3)]); n /= np.linalg.norm(n); return p, (-n if inside else n)
def _dist(p, inside=False):
    i = int(np.argmin(((_c - [p[0], 0, p[2]]) ** 2).sum(1))); d = np.array([p[0], 0, p[2]]) - _c[i]; d -= (d @ _g[i]) * _g[i]; t = _t[i]; return math.sqrt(d @ d + p[1] ** 2) - elbow_r(t, wall(t) if inside else 0)
def frame3(o, x, z):
    """place from an origin, an x direction and a z direction"""
    z = np.array(z, float) / np.linalg.norm(z); x = np.array(x, float); x = x - (x @ z) * z; x /= np.linalg.norm(x); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, np.cross(z, x), z, o; return m
def _top():
    ts = np.linspace(.3, .95, 400); i = int(np.argmin([abs(surf(t, 0)[0] - TO['at'][0]) for t in ts])); return ts[i]
T_TOP = _top()
STEP = 5 * 360 / Y.gear_z; SEATS = (180 - STEP, 72 + STEP, STEP)                                                   # azimuths of the two lubricating pinions and of the twist sensor: five teeth beside the arms of the floor, a gap of the small gear on a tooth of the ring (c)
PADS = [(s, x) for s in (1, -1) for x in (q(1500), -q(1070))]          # side bracket pads, as B.side_brackets says
LUGS = [(.045, 38), (.045, -38), (.88, 42), (.88, -42)]                # cast lifting lugs (a)

# ------------------------------------------------------------------ a few parts of my own
@functools.lru_cache(None)
def hx(d, l=10):
    """plain hex screw with washer, washer on z=0"""
    af, h, D = _B(d)[1], _B(d)[2], _B(d)[3]; w = max(1.5, .16 * d); r = af / math.sqrt(3); return join(Manifold.extrude(CrossSection.circle(r, 6), h * .82).translate((0, 0, w)), Manifold.extrude(CrossSection.circle(r, 6), h * .18, scale_top=(.86, .86)).translate((0, 0, w + h * .82)), Manifold.extrude(CrossSection.circle(D / 2, 14), w), Manifold.extrude(CrossSection.circle(d / 2, 8), l + .5).translate((0, 0, -l)))
def _B(d): return BOLT[d] if d in BOLT else BOLT[min(BOLT, key=lambda k: abs(k - d))]
@functools.lru_cache(None)
def tail(d, l=None):
    """nut and thread end on z=0"""
    af = _B(d)[1]; w = max(1.5, .16 * d); l = l or .45 * d; return join(Manifold.extrude(CrossSection.circle(af / math.sqrt(3), 6), .8 * d).translate((0, 0, w)), Manifold.extrude(CrossSection.circle(_B(d)[3] / 2, 14), w), Manifold.extrude(CrossSection.circle(d * .47, 10), w + .8 * d + l))
@functools.lru_cache(None)
def stripe(d, l=None): """torque mark across nut and washer"""; af = _B(d)[1]; h = .16 * d + .8 * d; return join(box(af * .62, d * .14, 1.2, 0).translate((af * .28 + d * .15, 0, h + .4)), box(1.2, d * .14, h, 0).translate((af / 2 + .4, 0, h / 2)), box(d * .35, d * .14, 1.2, 0).translate((af / 2 + d * .12, 0, .16 * d + .5)))
@functools.lru_cache(None)
def stud_(d, below, over):
    """stud with nut and washer on z=0, `over` = thread that stands out over the nut; the thread is drawn only where it shows"""
    w = .16 * d; h = w + .8 * d; p = _B(d)[0]; k = max(2, int(over / p)); r = d / 2; q_ = r - .6 * p; t = [(0, h - 1), (q_, h - 1)]; [t.extend([(r, h + (i + .5) * p), (q_, h + (i + 1) * p)]) for i in range(k)]; t.append((0, h + k * p)); af = _B(d)[1]
    hx_ = Manifold.extrude(CrossSection.circle(af / math.sqrt(3), 6), .8 * d); hx_ = hx_ ^ lathe([(0, 0), (af * .5, 0), (af * .585, .13 * d), (af * .585, .67 * d), (af * .5, .8 * d), (0, .8 * d)], 24)
    return join(lathe(t, 14), hx_.translate((0, 0, w)), Manifold.extrude(CrossSection.circle(_B(d)[3] / 2, 24), w), Manifold.extrude(CrossSection.circle(d * .46, 14), below + 1).translate((0, 0, -below)))
def sector(r0, r1, a0, a1, n=20): a = np.radians(np.linspace(a0, a1, n + 1)); return poly(np.r_[np.c_[r1 * np.cos(a), r1 * np.sin(a)], np.c_[r0 * np.cos(a[::-1]), r0 * np.sin(a[::-1])]])
def arc(r, a0, a1, z, step=4): a = np.radians(np.linspace(a0, a1, max(3, int(abs(a1 - a0) / step) + 1))); return np.c_[r * np.cos(a), r * np.sin(a), 0 * a + z]
def cp(r, a, z): return (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z)
def rz(a, r, z): return RZ(a) @ T(r, 0, z)


# ------------------------------------------------------------------ the casting
def _smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def _smax(a, b, k): return -_smin(-a, -b, k)
def _elb(P):
    """elbow coordinates of points: length along the centre line, distance across it in its plane (towards the outer bend)"""
    global _tree
    try: _tree
    except NameError:
        from scipy.spatial import cKDTree
        ex = np.arange(1, 60) * q(10.); _ec = np.r_[_c[0] - ex[::-1, None] * _g[0], _c, _c[-1] + ex[:, None] * _g[-1]]; _tree = cKDTree(_ec[:, ::2]), _ec, np.r_[np.repeat(_g[:1], 59, 0), _g, np.repeat(_g[-1:], 59, 0)], np.r_[-ex[::-1], _s, LEN + ex]
    k, c, g, s = _tree; i = k.query(P[:, ::2])[1]; d = P - c[i]; al = d[:, 0] * g[i, 0] + d[:, 2] * g[i, 2]; n = d[:, 0] * g[i, 2] - d[:, 2] * g[i, 0]; j = np.clip(i + np.where(al > 0, 1, -1), 0, len(c) - 1); kap = np.where(j != i, (g[j, 0] * g[i, 2] - g[j, 2] * g[i, 0]) / np.where(j != i, s[j] - s[i], 1), 0); return s[i] + al / np.clip(1 - n * kap, .15, 4), n
def field(P, known=None):
    """the pattern: below zero there is iron, and each number after a join is the radius of the hollow the pattern maker leaves there"""
    x, y, z = P.T; S3, n = known if known is not None else _elb(P); t = np.interp(S3, _s, _t); R = elbow_r(t); hyp = np.hypot(n, y); fO = hyp - R; fI = fO + wall(t); rr = np.hypot(x, y); mx = lambda *a: np.maximum.reduce(np.broadcast_arrays(*a))
    A = _smin(fO, np.maximum(rr - R_FF, z - Z1), q(230))                                                                 # foot flange with its big fillet
    for a in DRV:                                                                                                       # ten bosses
        c = cp(Y.drive_r, a, 0); k = np.flatnonzero((np.hypot(x - c[0], y - c[1]) < q(640)) & (z < Z_BOSS + q(200)))
        if not len(k): continue
        u, v = math.cos(math.radians(a)), math.sin(math.radians(a)); d = np.maximum(np.hypot(x[k] - c[0], y[k] - c[1]) - R_BO, z[k] - Z_BOSS - q(8)); w = x[k] * u + y[k] * v; A[k] = _smin(A[k], _smin(d, mx(abs(y[k] * u - x[k] * v) - R_BO * .86, abs(w - q(3150)) - q(260), z[k] - Z1 - q(10)), q(50)), q(70))
    m = np.linalg.inv(NOSE); Xs = P @ m[2, :3] + m[2, 3]; rs = np.hypot(P @ m[0, :3] + m[0, 3], y); A = _smin(A, np.maximum(rs - R_SF - q(8), Xs - XB - q(6)), q(110))       # nose flange, trimmed in front by the turning tool
    C = _smax(_smax(fI, Z1 - z, q(70)), XB - Xs, q(70)); s0 = float(np.interp(WEB_AT, _t, _s)); web = mx(abs(S3 - s0) - WEB_T / 2, WEB_R - hyp); bead = np.hypot(np.maximum(abs(S3 - s0) - q(75), 0), hyp - WEB_R - q(75)) - q(75); C = _smax(C, -_smin(web, bead, q(60)), q(150))    # core: leaves flanges and bulkhead standing
    A = _smax(A, -C, q(16)); return mx(A, Z0 - q(45) - z, XS - q(45) - Xs)     # both ends of the pattern are flat, with stock for the first cut

def _steps(a, b, base, spots):
    """stations from a to b, `base` apart, closer round the spots (from, to, step)"""
    o = [a]; full = np.linspace(a, b, 4000); d = np.full(4000, 1. / base)
    for lo, hi, st in spots: far = np.maximum(np.maximum(lo - full, full - hi), 0); d = np.maximum(d, 1. / (st + far * .35))
    c = np.r_[0, np.cumsum((d[1:] + d[:-1]) / 2 * np.diff(full))]; n = int(math.ceil(c[-1])); return np.interp(np.linspace(0, c[-1], n + 1), c, full)
def _net(relax=2):
    """closed mesh of the pattern on a grid that follows the elbow (along, round, out): one corner in every cell the skin runs through, one square for every grid edge it crosses. Then every corner is moved exactly onto the skin"""
    s0 = float(np.interp(WEB_AT, _t, _s)); S1 = _steps(-q(80), LEN + q(200), q(150), [(-q(20), q(200), q(27)), (s0 - q(130), s0 + q(130), q(34)), (LEN - q(330), LEN + q(150), q(34))])
    F1 = np.arange(-180, 180, 2.4) + .37; ex = np.interp(S1, [0, q(700), q(1500), LEN - q(500), LEN], [q(880), q(700), q(440), q(440), q(760)])
    t = np.interp(S1, _s, _t); ro = elbow_r(t); ri = ro - wall(t); u1, u2, u3 = np.linspace(0, 1, 22)[:-1], np.linspace(0, 1, 10)[:-1], np.linspace(0, 1, 18); r = np.concatenate([q(300) + (ri - q(50) - q(300))[:, None] * u1, (ri - q(50))[:, None] + (ro - ri + q(100))[:, None] * u2, (ro + q(50))[:, None] + (ex - q(50))[:, None] * u3], 1)
    i = lambda v: np.stack([np.interp(S1, _s, v[:, k]) + (np.minimum(S1, 0) * _g[0, k] + np.maximum(S1 - LEN, 0) * _g[-1, k]) for k in range(3)], 1); C, D = i(_c), np.stack([np.interp(S1, _s, _g[:, k]) for k in range(3)], 1); D /= np.linalg.norm(D, axis=1)[:, None]; N = np.stack([D[:, 2], 0 * D[:, 0], -D[:, 0]], 1); a = np.radians(F1); co, si = np.cos(a)[None, :, None], np.sin(a)[None, :, None]
    nn, yy = r[:, None, :] * co, r[:, None, :] * si; P = (C[:, None, None] + nn[..., None] * N[:, None, None]); P[..., 1] += yy; sh = nn.shape; A = field(P.reshape(-1, 3), (np.broadcast_to(S1[:, None, None], sh).ravel(), nn.ravel())).reshape(sh); A[0] = A[-1] = 500; A[..., 0] = A[..., -1] = 500
    ins = A < 0; R_ = lambda a_: np.roll(a_, -1, 1); c = sum(w[i0:sh[0] - 1 + i0, :, k0:sh[2] - 1 + k0].astype(np.int8) for w in (ins, R_(ins)) for i0 in (0, 1) for k0 in (0, 1)); on = (c > 0) & (c < 8); cell = np.argwhere(on); num = np.full(on.shape, -1, np.int64); num[on] = np.arange(len(cell)); Q = []; nf = sh[1]
    for ax in range(3):
        u, w = (ax + 1) % 3, (ax + 2) % 3
        if ax == 1: df = ins != R_(ins); inn = ins
        else: lo = [slice(None)] * 3; hi = [slice(None)] * 3; lo[ax], hi[ax] = slice(0, -1), slice(1, None); df = ins[tuple(lo)] != ins[tuple(hi)]; inn = ins[tuple(lo)]
        e = np.argwhere(df); out = inn[tuple(e.T)]
        def cl(du, dw): v = e.copy(); v[:, u] -= du; v[:, w] -= dw; v[:, 1] %= nf; return num[tuple(v.T)]
        q_ = np.stack([cl(1, 1), cl(0, 1), cl(0, 0), cl(1, 0)], 1); q_[~out] = q_[~out][:, ::-1]; Q.append(q_)
    Q = np.concatenate(Q); assert Q.min() >= 0, 'the pattern sticks out of the grid'
    p = 0
    for w in range(8): k = cell + [w & 1, w >> 1 & 1, w >> 2]; k[:, 1] %= nf; p = p + P[tuple(k.T)] / 8
    size = np.linalg.norm(P[tuple(cell.T)] - P[tuple((cell + [1, 0, 1]).T)], axis=1)[:, None]
    def grad(x): e = q(6.); return np.stack([field(x + d) - field(x - d) for d in np.eye(3) * e], 1) / 2 / e
    def onto(x, g): v = field(x)[:, None]; return x - np.clip(v / np.maximum((g * g).sum(1)[:, None], .2), -size, size) * g
    g = grad(p); p = onto(p, g); i = np.concatenate([Q[:, k] for k in range(4)] * 2); j = np.concatenate([Q[:, (k + 1) % 4] for k in range(4)] + [Q[:, (k + 3) % 4] for k in range(4)]); deg = np.bincount(i, minlength=len(p))[:, None]
    for _ in range(relax): m = np.stack([np.bincount(i, p[j, k], len(p)) for k in range(3)], 1) / deg; p = p * .5 + m * .5; g = grad(p); p = onto(p, g)
    g = grad(p); p = onto(p, g); g /= np.linalg.norm(g, axis=1)[:, None] + 1e-9; d1 = np.linalg.norm(p[Q[:, 0]] - p[Q[:, 2]], axis=1); d2 = np.linalg.norm(p[Q[:, 1]] - p[Q[:, 3]], axis=1); s_ = (d1 <= d2)[:, None]
    F_ = np.concatenate([np.where(s_, Q[:, [0, 1, 2]], Q[:, [0, 1, 3]]), np.where(s_, Q[:, [0, 2, 3]], Q[:, [1, 2, 3]])]); a, b, c = p[F_[:, 0]], p[F_[:, 1]], p[F_[:, 2]]; F_ = F_ if (a * np.cross(b, c)).sum() > 0 else F_[:, ::-1]; return p, F_, g
def crisp(e=0.):
    """what the pattern has with clean edges: rim of the foot flange, bosses, side pads, lugs. e = how much smaller"""
    k = q(18); o = [lathe([(q(2830), Z0 - q(60)), (R_FF + 3 - e, Z0 - q(60)), (R_FF + 3 - e, Z1 - k), (R_FF + 3 - e - k * .35, Z1 - k * .35), (R_FF + 3 - e - k, Z1 - e), (q(2830), Z1 - e)], 180)]
    o += [mv(lathe([(0, Z0 - q(60) - Z_BOSS), (R_BO + 3 - e, Z0 - q(60) - Z_BOSS), (R_BO + 3 - e, q(4) - k), (R_BO + 3 - e - k, q(4) + 4 - e), (0, q(4) + 4 - e)], 72), rz(a, Y.drive_r, Z_BOSS)) for a in DRV]
    for sg, px in PADS:                                                                                                  # side pads for the rear frame, on a foot that spreads
        rw = lambda x: math.sqrt(q(2880) ** 2 - x * x); sec = lambda f, y0, c_: [(px + a * (f - (c_ if j == 0 else 0)), sg * (y0 if y0 else rw(px + a * f)), q(900) + b * (f - (c_ if j == 1 else 0))) for a in (1, -1) for b in (1, -1) for j in (0, 1)]
        fb = q(262) - e; o.append(hull(sec(q(214) - e, q(3005) - e, q(14)) + sec(fb, None, q(14)))); mid = lambda f, up_: [(px + a * f, sg * (rw(px + a * f) + up_), q(900) + b * f) for a in (1, -1) for b in (1, -1)]; o.append(hull(mid(fb + q(75), q(50) - e) + mid(fb + q(75), 0) + mid(fb - q(5), q(160) - e)))
    # rims round door and top hatch: a level step on a shell that runs parallel to the skin, its edge broken in three
    for off, gr in ((7, 262), (15, 236), (26, 214), (40, 196), (56, 182), (70, 172), (79, 162), (84, 148)): o.append(common(door_shell(q(off) - e, q(150)), door_bar(q(gr) - e)))
    o += hatch_ribs(e) + [tail_pad(e, s_, *lg) for s_ in (1, -1) for lg in ((0., 0.), (q(16), q(14)), (q(38), q(26)), (q(66), q(36)))]
    r = TO['d'] / 2; o.append(mv(lathe([(r - q(30), -q(200)), (r + q(340) - e, -q(200)), (r + q(262) - e, -q(100)), (r + q(218) - e, -q(45)), (r + q(188) - e, 0), (r + q(172) - e, q(26)), (r + q(165) - e, q(48)), (r + q(155) - e, q(58)), (r + q(135) - e, q(66) - e), (r - q(30), q(66) - e)], 90), skin(T_TOP, 0)))
    o += [x for m in STAND_AT for x in stand_pad(e, m)]
    for l in LUGS:
        ol = CrossSection.hull_points([((q(168) - e) * math.cos(a), (q(168) - e) * math.sin(a)) for a in np.linspace(0, pi, 25)] + [(-q(168) + e, -q(330)), (q(168) - e, -q(330))]); w = q(73) - e; b = extrude(ol, 2 * w, q(12)).translate((0, 0, -w)).rotate((90, 0, 0)); o.append(mv(b, lug_place(*l)))
        g_ = CrossSection.hull_points([(-q(235) + e, -q(330)), (q(235) - e, -q(330)), (q(235) - e, -q(180)), (q(170) - e, -q(110) - e), (-q(170) + e, -q(110) - e), (-q(235) + e, -q(180))]); w = q(125) - e; o.append(mv(extrude(g_, 2 * w, q(45)).translate((0, 0, -w)).rotate((90, 0, 0)), lug_place(*l)))
    return o
TL = dict(az=math.degrees(math.atan2(1550, 2550)), r=q(math.hypot(2550, 1550)) - q(70), z=(q(1280), q(2020)), w=q(740), eye=q(2330), R=q(250), t=q(140), pin=q(200), row=[q(1355), q(1510), q(1665), q(1945)], key=q(1805))      # tail lugs of the one lift: rope over x 2550, y 1550
def tail_frame(s_): c_, n_ = math.cos(math.radians(TL['az'])), s_ * math.sin(math.radians(TL['az'])); return frame3((TL['r'] * c_, TL['r'] * n_, 0), (0, 0, 1), (c_, n_, 0))       # on the milled pad: x up, z out of the wall
def tail_pad(e, s_, lay=0., grow=0.):
    M = tail_frame(s_); (a, b), w = TL['z'], TL['w'] / 2; a, b, w = a - grow, b + grow, w + grow; loc = lambda x, y, z: (M @ np.array([x, y, z, 1.]))[:3]; top = [loc(x, y, q(4) - e - z - lay) for x0, k in ((a, 1), (b, -1)) for y0 in (-1, 1) for x, y, z in ((x0 + k * q(14), y0 * (w - e), 0), (x0 + k * e, y0 * (w - q(14)), 0), (x0 + k * e, y0 * (w - e), q(14)))]
    low = []
    for x, y in ((a - q(130), -w - q(110)), (a - q(130), w + q(110)), (b + q(170), -w - q(110)), (b + q(170), w + q(110)), (b + q(170), 0), (a - q(130), 0)): az = s_ * TL['az'] + math.degrees(y / TL['r']); p, n = wall_at(az, x); low.append(p - n * (q(20) + e))
    return hull(top + low)
# seven feet of the oil pipes on the inside of the elbow: place, away from the iron, long way of the foot. From the frames machine/parts/services.py makes (oil_pipe_stand_foot, 4c7345d), each 30 mm further in: the thread ends in the boss and not in the wall, where a tapped hole eats up to 0.9 of its 25 years (analysis/nacelle/bedplate/hole_spots.py)
STANDS = [((-4769.6, 482.6, 3393.5), (0.2109, -0.3136, 0.9258), (0.9766, 0.0276, -0.2131)), ((-4043.1, 537.5, 3157.1), (0.4177, -0.3276, 0.8475), (0.9073, 0.1015, -0.4079)), ((-3405.0, 632.4, 2776.0), (0.6169, -0.338, 0.7107), (0.781, 0.1511, -0.606)), ((-1891.2, 647.9, 5760.2), (-0.2735, -0.2035, -0.9401), (-0.9336, -0.1789, 0.3104)), ((-2748.3, 424.0, 6041.7), (-0.171, -0.2493, -0.9532), (-0.9306, -0.277, 0.2394)), ((-3597.3, 384.4, 6181.8), (-0.1242, -0.2419, -0.9623), (-0.9919, 0.0045, 0.1269)), ((-4409.9, 386.2, 6276.2), (-0.1021, -0.2536, -0.9619), (-0.9944, 0.0002, 0.1055))]
# four M16 for the oil cooler, square to the upper face of the bulkhead
COOLER = [(-1266.4, 735., 3908.), (-1266.4, 1165., 3908.), (-652.8, 735., 4677.3), (-652.8, 1165., 4677.3)]; COOLER_N, COOLER_X = (-.7818, 0., .6235), (.6235, 0., .7818)
STAND_AT = [frame3([q(c) for c in p], x, n) for p, n, x in STANDS]; COOLER_AT = [frame3([q(c) for c in p], COOLER_X, COOLER_N) for p in COOLER]
def stand_pad(e, m):
    # a boss 30 mm proud of the skin, sides with a wide foot; the thread is 26 deep and stays above the wall
    a, b = q(80) - e, q(64) - e; r = lambda x, y, z, c: [(sx * (x - (c if j else 0)), sy * (y - (0 if j else c)), z) for sx in (1, -1) for sy in (1, -1) for j in (0, 1)]; at_ = lambda g_, z: r(a + q(g_), b + q(g_), q(z) - e, q(14 + g_ / 2)); return [mv(hull(at_(g0, z0) + at_(g1, z1) + r(a + q(g1), b + q(g1), -q(90), q(14 + g1 / 2))), m) for (g0, z0), (g1, z1) in (((0, 7), (8, -16)), ((8, -16), (22, -28)), ((22, -26), (46, -36)))]
def lug_place(t, ph): p = skin(t, ph, q(190))[:3, 3]; n = skin(t, ph)[:3, 2]; return frame3(p, (1, 0, 0) if t < .5 else (1, 0, .1), n)

def hatch_ribs(e=0.):
    """low ribs that run out from door and top hatch on the inside and fade into the wall within half a metre: they lead the pull round the hole (a), not in our stress sum"""
    o = []; sT = float(np.interp(T_TOP, _t, _s))
    def rib(st):
        q8 = lambda m, h, w: [(m @ np.array([0, y * w / 2, z, 1]))[:3] for y, z in ((1, -q(70)), (-1, -q(70)))] + [(m @ np.array([0, y * (w / 2 - q(12)), h, 1]))[:3] for y in (1, -1)] + [(m @ np.array([0, y * w / 2, h - q(16), 1]))[:3] for y in (1, -1)]
        p = [q8(m, h - e, w - 2 * e) for m, h, w in st]; return [hull(a + b) for a, b in zip(p, p[1:])]
    def at(s_, ph, d): t = float(np.interp(s_, _s, _t)); m = skin(t, ph, 0, True); x = d - (d @ m[:3, 2]) * m[:3, 2]; return frame3(m[:3, 3], x, m[:3, 2])
    hs = lambda u: q(74) * (1 - u) ** 1.3 + q(3)
    for k in range(12):                                                 # top hatch
        a = math.radians(30 * k + 15); st = []
        for u in np.linspace(0, 1, 6): r = TO['d'] / 2 + q(12) + u * q(430); s_ = sT + r * math.cos(a); ri = elbow_r(T_TOP, wall(T_TOP)); st.append((s_, math.degrees(r * math.sin(a) / ri), u))
        pts = [skin(float(np.interp(x, _s, _t)), p_, 0, True)[:3, 3] for x, p_, _ in st]
        if min(abs(x - float(np.interp(WEB_AT, _t, _s))) for x, _, _ in st) < q(260): st = st[:3]; pts = pts[:3]
        o += rib([(at(x, p_, pts[-1] - pts[0]), hs(u), q(58)) for x, p_, u in st])
    zc = AO['centre'][2]; r0 = AO['w'] / 2 + q(12); hh = AO['h'] / 2 - AO['w'] / 2
    for y0, z0, a in [(s * 0, hh, x) for s in (1,) for x in (35, 62, 90, 118, 145)] + [(0, z, a) for z in (-hh * .9, -hh * .1, hh * .7) for a in (0, 180)]:       # door
        d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]); st = []
        for u in np.linspace(0, 1, 6):
            y, z = d * (r0 + u * q(400)); z += zc + z0; az = 0.; R_ = elbow_r(.12, wall(.12)); 
            lo, hi = 0., .5
            for _ in range(26):
                m_ = (lo + hi) / 2; ph = math.degrees(math.asin(max(-1, min(1, y / elbow_r(m_, wall(m_)))))); lo, hi = (m_, hi) if surf(m_, ph, True)[2] < z else (lo, m_)
            st.append((float(np.interp(lo, _t, _s)), ph, u))
        pts = [skin(float(np.interp(x, _s, _t)), p_, 0, True)[:3, 3] for x, p_, _ in st]; o += rib([(at(x, p_, pts[-1] - pts[0]), hs(u), q(58)) for x, p_, u in st])
    return o
def door_shell(off, deep):
    """solid between a surface that runs `off` outside the skin round the door and the same surface `deep` further in"""
    ts = np.linspace(0, .36, 28); c = np.array([elbow(t)[0] for t in ts]); g = np.array([elbow(t)[1] for t in ts]); ang = np.radians(np.arange(-25.2, 25.3, 2.4) + .37)
    v = np.concatenate([np.array([c[i] + (elbow_r(ts[i]) + off) * (math.cos(a) * np.array([g[i, 2], 0, -g[i, 0]]) + math.sin(a) * np.array([0, 1., 0])) for i in range(len(ts))]) for a in ang]); n0, n1 = len(ang), len(ts); w = v - np.array([deep, 0, 0]); V = np.r_[v, w]; N_ = n0 * n1; id_ = lambda a, i: a * n1 + i; F_ = []; q4 = lambda a, b, c_, d: F_.extend([(a, b, c_), (a, c_, d)]); [(q4(id_(a, i), id_(a + 1, i), id_(a + 1, i + 1), id_(a, i + 1)), q4(N_ + id_(a, i), N_ + id_(a, i + 1), N_ + id_(a + 1, i + 1), N_ + id_(a + 1, i))) for a in range(n0 - 1) for i in range(n1 - 1)]; [(q4(id_(0, i), id_(0, i + 1), N_ + id_(0, i + 1), N_ + id_(0, i)), q4(id_(n0 - 1, i + 1), id_(n0 - 1, i), N_ + id_(n0 - 1, i), N_ + id_(n0 - 1, i + 1))) for i in range(n1 - 1)]; [(q4(id_(a + 1, 0), id_(a, 0), N_ + id_(a, 0), N_ + id_(a + 1, 0)), q4(id_(a, n1 - 1), id_(a + 1, n1 - 1), N_ + id_(a + 1, n1 - 1), N_ + id_(a, n1 - 1))) for a in range(n0 - 1)]; return from_mesh(V, F_)
def door_bar(g): return mv(extrude(slot(AO['h'] + 2 * g, AO['w'] + 2 * g, 36), q(3000)), frame3((q(900), 0, AO['centre'][2]), (0, 0, 1), (1, 0, 0)))
def cast_solids():
    """(iron 4 mm under the skin, everything inside the skin). The net is kept in the temporary folder under a key of every number it depends on"""
    src = pathlib.Path(__file__).read_text(); a, b = src.index('# ------------------------------------------------------------------ the casting'), src.index('def crisp'); key = hashlib.sha1((src[a:b] + repr([PAINT, S, B, G.stator_bcd, DRV, WEB_T, WEB_R, WEB_AT, T_TOP, LUGS, PADS, R_FF, R_BO, XB, Z_BOSS])).encode()).hexdigest()[:14]; f = pathlib.Path(tempfile.gettempdir()) / f'bedplate_{os.getuid()}_{key}.npz'
    if not f.exists(): v, t, g = _net(); tmp = f.with_suffix(f'.{os.getpid()}.npz'); np.savez(tmp, v=v, w=v - PAINT * g, f=t); tmp.rename(f)      # the iron is the same net 4 mm deeper, so the coat is even
    d = np.load(f); ho = lambda e: [door_bar(e), mv(tube_(0, TO['d'] / 2 + e, -q(700), q(200), 90), skin(T_TOP, 0))]; return cut(join(from_mesh(d['w'], d['f']), *crisp(PAINT)), *ho(PAINT)), cut(join(from_mesh(d['v'], d['f']), *crisp()), *ho(0))

def tools(g=0.):
    """what the machine shop takes off. g = how far the paint stays back from every faced edge"""
    o = []; big = q(9000); n0 = 180
    def tube(r0, r1, a, b): return Manifold.extrude(CrossSection.circle(r1, n0) - (CrossSection.circle(r0, n0) if r0 else CrossSection()), b - a).translate((0, 0, a))
    o += [tube(R_II - .1 - g, q(4200), Z0 - q(200), Z0 + g), tube(0, R_II + g, Z0 - q(200), ZL + g), tube(0, R_LIP + g, Z0 - q(200), Z1 + q(60)), tube(0, R_II + g, ZL + LIP - g, Z1 + q(8))]                                  # foot face, spigot, bore, step of the lip
    N = [tube(MB.nose_flange_od / 2 + q(2.5), q(4200), XS - q(1500), XS + g), tube(0, MB.nose_flange_od / 2 + q(2.5) + g, XS - q(1500), XF + g), tube(0, R_NB + g, XF - q(5), XB + q(90)), tube(R_SF - g, q(2600), XS - q(100), XB + q(3))]; o += [mv(x, NOSE) for x in N]
    for a in DRV: o += [mv(tube_(0, R_BOSS + g, -q(400), q(200)), rz(a, Y.drive_r, Z_BOSS)), mv(tube_(0, R_BO - q(6) + g, 0 if not g else -g, q(60)), rz(a, Y.drive_r, Z_BOSS))]
    for s, x in PADS: o.append(box(q(470), q(60), q(470), 0).translate((x, s * (q(3030) - g), q(900))))
    for s_ in (1, -1): o.append(mv(box(TL['z'][1] - TL['z'][0] + 2 * g, TL['w'] + 2 * g, q(200), 0).translate(((TL['z'][0] + TL['z'][1]) / 2, 0, q(100) - g)), tail_frame(s_)))
    o += [mv(box(q(132) + 2 * g, q(102) + 2 * g, q(40), 0).translate((0, 0, q(20) - g)), m) for m in STAND_AT] + [mv(tube_(0, q(46) + g, -g, q(30)), m) for m in COOLER_AT]     # feet of the oil pipes and of the cooler
    for a in SEATS: o.append(mv(box(q(700), q(280) + 2 * g, q(160), 0).translate((q(3070) - g + q(350), 0, Z1 + q(8) - g + q(80))), RZ(a)))
    for p, d in ROUND: o.append(mv(tube_(0, d / 2 + g, -g, q(60)), p))
    return o
def tube_(r0, r1, a, b, n=48): return Manifold.extrude(CrossSection.circle(r1, n) - (CrossSection.circle(r0, n) if r0 else CrossSection()), b - a).translate((0, 0, a))
def drill(d, l, n=12): return Manifold.extrude(CrossSection.circle(d / 2, n), l)
SEAT_UP = [rz(360 * (i + .5) / Y.up_n, Y.up_bcd / 2, Z1) for i in range(Y.up_n)]
SEAT_NOSE = [(MB.nose_n_in, MB.nose_pcd_in, MB.nose_d), (MB.nose_n_out, MB.nose_pcd_out, MB.nose_d), (G.stator_n, G.stator_bcd, G.stator_d)]
CAL = [360 * (i + .5) / Y.calipers for i in range(Y.calipers)]; RC = (Y.caliper_r[0] + Y.caliper_r[1]) / 2
CSCREW = [(x, y * q(100)) for x in (-q(118), -q(48)) for y in (-2, -1, 0, 1, 2)]                                       # ten M36 through yoke, block and lip
TAIL_STUDS = [(x, y * q(90)) for x in TL['row'] for y in (-3, -1, 1, 3)]
GREASED = [15 * i for i in range(24) if i % 6 != 3]                                                                       # between the calipers, where the grease lines go down through the lip
ROUND = []                                                                                                             # small faced spots (place, diameter)
def holes():
    o = [mv(drill(Y.up_d + q(6), Z1 - Z0 + q(80)).translate((0, 0, -(Z1 - Z0) - q(40))), m) for m in SEAT_UP] + [mv(drill(q(128), q(60), 20).translate((0, 0, -2)), m) for m in SEAT_UP]
    for n, pcd, d in SEAT_NOSE: o += [mv(join(drill(d + q(6), q(420)).translate((0, 0, XB - q(340))), drill(_B(d)[3] + q(8), q(60), 18).translate((0, 0, XB - 2))), NOSE @ m) for m in polar(n, pcd / 2)]
    o += [mv(drill(q(39), LIP + q(60)).translate((x, y, ZL - q(30))), rz(a, RC, 0)) for a in CAL for x, y in CSCREW]
    o += [mv(drill(q(36.2), q(80)).translate((0, 0, -q(80) + 1)), frame3((x + (i - 1.5) * q(105), s * q(3000), q(900) + (j - 1.5) * q(105)), (1, 0, 0), (0, s, 0))) for s, x in PADS for i in range(4) for j in range(4)]
    o += [mv(drill(q(22), q(60)).translate((0, 0, -q(58))), rz(a, Y.drive_r, Z_BOSS) @ m) for a in DRV for m in polar(20, q(300))]
    o += [mv(tube_(0, q(65), -q(200), q(200), 32).rotate((90, 0, 0)), lug_place(*l)) for l in LUGS]
    o += [mv(drill(q(12.2), q(40)).translate((x * q(44), 0, -q(26))), m) for m in STAND_AT for x in (1, -1)] + [mv(drill(q(16.2), q(50)).translate((0, 0, -q(30))), m) for m in COOLER_AT]
    for a_, u_, d_ in ((205, 230., 34),) + LINES: p, g = DRAIN(a_, u_); o.append(mv(drill(q(d_), q(700), 24).translate((0, 0, -q(350))), aim(p, g)))
    o += [mv(drill(q(14), LIP + q(40)).translate((q(2532), 0, ZL - q(20))), RZ(g)) for g in GREASED]
    for s_ in (1, -1): o += [mv(drill(q(56.2), q(116)).translate((x, y, -q(115))), tail_frame(s_)) for x, y in TAIL_STUDS] + [mv(box(q(80), q(640), q(92), 0).translate((TL['key'], 0, 0)), tail_frame(s_))]
    p, n, d, e = HYD(); o += [mv(drill(dm + q(5), q(900), 20).translate((0, 0, -q(450))), aim(p + e * (k - .5) * q(90), d)) for k, dm in enumerate((q(30), q(38)))]
    return o
def casting(A):
    iron, skin_ = cast_solids(); hl = holes(); body = cut(iron, *tools(), *hl); body = max(body.decompose(), key=lambda s: s.volume()); coat = cut(skin_, iron, *tools(q(5)), *hl); mouth = mv(cyl(2 * R_NB - 9, q(3400), 0).translate((0, 0, XF - q(3400))), NOSE); assert all((x ^ mouth).volume() < 100 for x in (body, coat)), 'something closes the open end of the nose'; global MASS; MASS = body.volume() * 7.1e-9
    A.add('bedplate_casting', body, 'machined', why=f'carries rotor, generator and nacelle down into the tower: {MASS:.0f} t of iron as drawn; bulkhead of {WEB_T:.0f} mm at half length keeps the round tube round. The oil unit does nothing to it that counts (by hand): its cooler, 250 kg (estimated), bends the bulkhead by 1 MPa at most, where the worst gust makes 176; the unit itself, 3.1 t with its oil (estimated), stands on the floor and so on the lip of the foot, 0.3 per cent of the 1,087 t that go through there. What did count are the holes: the feet of its pipes stand on bosses 30 mm proud, because an M12 tapped into the wall near the nose would eat up to 0.9 of its 25 years, the foot of a boss 0.001 (hole_spots.json, notches assumed)', how='EN-GJS-400-18-LT, resin sand mould in two halves, one core that leaves through the foot, 3 weeks in the mould, faced and drilled on a floor borer')
    cs = [c for c in coat.decompose() if c.volume() > 2e4]; up = sorted(cs, key=lambda c: -c.volume())
    for c in up: A.add('bedplate_topcoat', c, 'cast_paint_grey', why='salt air inside the nacelle; stops 5 mm short of every faced surface', how='blasted, zinc epoxy, two coats of epoxy, sprayed')


def tail_lugs(A):
    """two lugs for the one lift of the whole head, 1,087 t: 487 t hang here, 600 on the hub"""
    a, b = TL['z']; w = TL['w'] / 2 - q(20); t = TL['t']; ol = CrossSection.hull_points([(a + q(20), -w), (a, -w + q(20)), (a, w - q(20)), (a + q(20), w), (b, w), (b, -w)] + [(TL['eye'] + TL['R'] * math.cos(x), TL['R'] * math.sin(x)) for x in np.linspace(-1.9, 1.9, 40)]); pl = cut(extrude(ol, t, q(8)), drill(TL['pin'] + q(6), t + 20, 64).translate((TL['eye'], 0, -10)), box(q(82), q(642), q(92), 0).translate((TL['key'], 0, 0)), *[drill(q(62), t + 20, 20).translate((x, y, -10)) for x, y in TAIL_STUDS]); at_ = [tail_frame(s_) for s_ in (1, -1)]
    A.add('tail_lug', pl, 'paint_yellow', at_, why='calculated: 244 t each, times 1.3 for the swing, 3.11 MN. Pin 200 mm: 111 MPa of bearing, 76 across the eye, 76 of shear above the pin, 2.2 times under the yield of 295 MPa. The rope pulls 70 mm outside the milled pad, which adds 0.08 MN to each stud of the bottom row. Wall behind it, shells: 47 to 51 MPa with the swing, 4.3 times under yield (analysis/nacelle/bedplate/lift.py); the pad itself is not in that sum', how='forged plate S355, 140 thick, 1.0 t'); A.add('tail_lug_key', box(q(79), q(638), q(88), 2).translate((TL['key'], 0, 0)), 'machined', at_, why='takes the whole 3.11 MN if the studs should slip: 111 MPa on the iron, half its yield')
    A.add('tail_lug_stud', stud_(56, t + q(110), q(61)), 'bolt_zinc', [m @ T(x, y, t) for m in at_ for x, y in TAIL_STUDS], why='16 M56 10.9 pulled to 1.28 MN each: friction alone holds 4.9 MN (friction 0.3 and factor 1.25 assumed)', how='hydraulic tensioner, once more after the lift; 114 mm stand over the plate, the tool asks for 110 (F50)'); A.add('tail_lug_stud_mark', stripe(56), 'marking_red', [m @ T(x, y, t) @ RZ(41 * i % 60 - 30) for m in at_ for i, (x, y) in enumerate(TAIL_STUDS)]); A.add('tail_lug_text', text('LIFT  244 t', q(62), 1.2), 'plastic_black', [m @ T(q(2068), 0, t) @ RZ(-90) for m in at_])
# ------------------------------------------------------------------ slewing ring, disc, studs
def yaw_ring(A):
    zo, h = Y.disc_z[1], Y.ring_z[1] - Y.ring_z[0]; (ro0, ro1), (ri0, ri1) = Y.outer_ring_r, Y.inner_ring_r; rows = Y.ball_rows_z; pr = Y.gear_od / 2; top = zo + h; zg = top - q(62); br = Y.ball_d / 2; R = Y.ball_circle / 2; W = math.pi * 2 * R
    gv = [torus(2 * R, Y.ball_d * 1.05, 180).translate((0, 0, z)) for z in rows]
    g = gear(Y.gear_m, Y.gear_z, zg - zo, bore=2 * ro0).translate((0, 0, zo)); land = lathe([(ro0, zg - 1), (ro1 - q(20), zg - 1), (ro1 - q(20), top - q(6)), (ro1 - q(26), top), (ro0 + q(4), top), (ro0, top - q(4))], 180)
    low = polar(Y.low_n, Y.low_bcd / 2)
    A.add('yaw_outer_ring', cut(join(g, land), *gv, at_all(drill(Y.low_d * .92, q(103)).translate((0, 0, zo - 1)), low)), 'ground', why=f'stands still on the tower; {Y.gear_z} teeth of module {Y.gear_m:.0f} that the ten pinions walk round', how='42CrMo4 rolled ring, hobbed, races and flanks induction hardened')
    inn = lathe([(ri0 + q(4), Y.ring_z[0]), (ri1 - q(4), Y.ring_z[0]), (ri1, Y.ring_z[0] + q(4)), (ri1, Y.ring_z[1] - q(4)), (ri1 - q(4), Y.ring_z[1]), (ri0 + q(4), Y.ring_z[1]), (ri0, Y.ring_z[1] - q(4)), (ri0, Y.ring_z[0] + q(4))], 180)
    A.add('yaw_inner_ring', cut(inn, *gv, at_all(drill(Y.up_d * .92, q(92)).translate((0, 0, Y.ring_z[1] - q(90))), polar(Y.up_n, Y.up_bcd / 2, start=180 / Y.up_n))), 'ground', why='turns with the nacelle', how='42CrMo4 rolled ring, races induction hardened and ground')
    nb = int(W / (Y.ball_d * 1.12)); A.add('yaw_ball', sphere(Y.ball_d, 24), 'ground', [m for k, z in enumerate(rows) for m in polar(nb, R, z, start=k * 180 / nb)], why='two rows, 276 together (c): static safety 1.21 in the worst gust, analysis/nacelle/bearings', how='100Cr6, bought in one size class')
    A.add('ball_spacer', cut(cyl(q(74), q(34), q(3), n=20).translate((0, 0, -q(17))), sphere(Y.ball_d, 24).translate((0, 0, Y.ball_d * .56)), sphere(Y.ball_d, 24).translate((0, 0, -Y.ball_d * .56))), 'plastic_yellow', [m @ RX(90) for k, z in enumerate(rows) for m in polar(nb, R, z, start=(k + 1) * 180 / nb)], why='keeps the balls from rubbing on one another')
    lip = lambda r0, r1, z, u: lathe([(r0, z), (r1, z), (r1, z + q(5)), (r1 - q(8), z + q(9)), (r0 + q(12), z + q(9)), (r0 + q(7), z + q(5)), (r0, z + q(5))], 180) if u else lathe([(r0, z), (r1, z), (r1, z + q(9)), (r1 - q(6), z + q(9)), (r1 - q(12), z + q(4)), (r0, z + q(4))], 180)
    A.add('yaw_seal_upper', lip(ri1 + .6, ro0 + q(26), top + .3, True), 'rubber', why='lip seal between ring and casting: grease in, dust out'); A.add('yaw_seal_lower', lip(ri1 - q(26), ro0 - .6, zo + .4, False), 'rubber', why='the same below, on the disc')
    A.add('race_grease', join(*[torus(2 * R, q(34), 120).translate((0, 0, z - q(44))) for z in rows]), 'grease')
    A.add('yaw_brake_disc', cut(ring(2 * pr, 2 * q(2416), Y.disc_z[1], q(3), 180), at_all(drill(Y.low_d + q(6), q(60)).translate((0, 0, -5)), low)), 'steel_worn', why='held between tower and slewing ring; the calipers grip its inner edge', how='six sectors of 40 mm S355, butt welded, both faces ground')
    A.add('disc_weld', box(pr - q(2424), q(16), 1.6, 0).translate(((pr + q(2424)) / 2, 0, -.2)), 'weld', [rz(60 * i + 1.6, 0, Y.disc_z[1]) for i in range(6)])
    # studs down into the tower flange, studs up through the foot
    A.add('tower_stud', stud_(Y.low_d, Y.low_flange_t + Y.disc_z[1] + q(100), q(74)), 'bolt_zinc', [m @ T(0, 0, -Y.low_flange_t) @ RX(180) for m in low], why='tower flange, disc and slewing ring in one grip', how='10.9, hydraulic tensioner from the yaw deck'); capped = {i for c in (3, 29, 58, 90) for i in range(c, c + 9)}; A.add('tower_stud_mark', stripe(72), 'marking_red', [m @ T(0, 0, -Y.low_flange_t) @ RX(180) @ RZ(17 * i % 60 - 30) for i, m in enumerate(low) if i not in capped])
    A.add('stud_cap', lathe([(q(63), 0), (q(68), 0), (q(68), q(110)), (q(52), q(150)), (0, q(158)), (0, q(152)), (q(49), q(145)), (q(63), q(107))], 28), 'plastic_white', [low[i] @ T(0, 0, -Y.low_flange_t - q(12)) @ RX(180) for i in sorted(capped)], why='grease cap over nut and thread; the fitters have done four stretches so far')
    A.add('stud_sleeve', cut(cyl(q(109), q(100), 2, n=28), drill(q(68), q(110), 20).translate((0, 0, -5))), 'machined', SEAT_UP, why='100 mm more stud length, so that the stud stays springy and does not tire'); up = [m @ T(0, 0, q(100)) for m in SEAT_UP]
    A.add('yaw_ring_stud', stud_(Y.up_d, q(100) + Z1 - Z0 + q(88), q(66.5)), 'bolt_zinc', up, why='bedplate to slewing ring, working at 0.85 of what it can take in the worst gust (c)', how='10.9, hydraulic tensioner from inside the elbow'); A.add('yaw_ring_stud_mark', stripe(64), 'marking_red', [m @ RZ(23 * i % 60 - 30) for i, m in enumerate(up)])


# ------------------------------------------------------------------ yaw drives
def TURN(d): return 90 if abs(d % 360 - 270) < 1 else 0
def drives(A):
    at = [rz(a, Y.drive_r, Z_ECC) for a in DRV]; zt = Z_ECC; m = Y.gear_m; bot, top = Y.disc_z[1] + q(15), Y.ring_z[1] - q(80)
    A.add('yaw_pinion', join(gear(m, Y.pinion_z, top - bot).translate((0, 0, bot - zt)), cyl(q(300), q(230) + zt - top, q(6), n=48).translate((0, 0, top - zt - 1)).trim_by_plane((0, 0, -1), q(20))), 'ground', at, why='17 teeth, one forging with the output shaft', how='18CrNiMo7-6, hobbed, case hardened, ground')
    A.add('tooth_grease', join(*[box(q(9), q(30), q(200), q(3)).translate((Y.gear_m * 17 / 2 * .93, 0, (bot + top) / 2 - zt)).rotate((0, 0, 180 + 21.2 * k + 10)) for k in (-1, 0, 1)]), 'grease', at)
    A.add('drive_eccentric_ring', lathe([(q(186), -q(130)), (R_BOSS - .5, -q(130)), (R_BOSS - .5, -q(30)), (q(332), -q(30)), (q(332), -q(2)), (q(330), 0), (q(186), 0)], 72), 'machined', at, why='bored 3 mm out of centre: turning it sets the play between pinion and ring', how='turned')
    # housing, from below: flange, four planetary stages one above the other, each a ring gear flange of its own
    A.add('drive_flange', cut(lathe([(q(151), -q(125)), (q(185), -q(125)), (q(185), 0), (q(328), 0), (q(330), 2), (q(330), q(42)), (q(324), q(48)), (q(252), q(52)), (q(226), q(82)), (q(151), q(82))], 72), at_all(drill(q(25), q(70)).translate((0, 0, -5)), polar(20, q(300)))), 'paint_blue', at, how='ductile iron, turned')
    A.add('drive_flange_screw', hx(24, 60), 'bolt_zinc', [a @ b @ T(0, 0, q(48)) for a in at for b in polar(20, q(300))])
    z = q(82); st = [(q(218), q(150)), (q(204), q(120)), (q(188), q(100)), (q(172), q(86))]; joints = []
    for k, (r, h) in enumerate(st):
        n = 12; rb = [box(q(26), q(12), h - q(40), q(2)).translate((r + q(5), 0, z + h / 2)).rotate((0, 0, 360 * i / n + 15)) for i in range(n)] if k < 2 else []
        A.add(f'drive_stage_{k + 1}', join(lathe([(r - q(34), z), (r + q(24), z), (r + q(26), z + 2), (r + q(26), z + q(16)), (r + q(22), z + q(20)), (r, z + q(26)), (r, z + h - q(26)), (r + q(22), z + h - q(20)), (r + q(26), z + h - q(16)), (r + q(26), z + h - 2), (r + q(24), z + h), (r - q(34), z + h)], 64), *rb), 'paint_blue', at, why='planetary stage with its ring gear as the housing' if k == 0 else '', how='nitrided ring, flanges turned'); joints.append((r + q(12), z + h)); z += h
        A.add('drive_joint_ring', ring(2 * (r + q(27)), 2 * (r - q(30)), 1.6, 0, 64).translate((0, 0, z - .8)), 'plastic_black', at)
    A.add('drive_stage_screw', hx(14, 30), 'bolt_zinc', [a @ b @ T(0, 0, q(0) - q(16) + q(16)) for a in at for r, zz in joints[:3] for b in polar(16, r + q(3), zz - q(20) + q(20) * 0 + q(0) - 0, start=11.25)] if False else [a @ b for a in at for r, zz in joints[:3] for b in polar(16, r + q(3), zz + q(20) - q(4), start=11.25)])
    zc = z; A.add('drive_brake_housing', lathe([(q(60), zc), (q(196), zc), (q(198), zc + 2), (q(198), zc + q(18)), (q(150), zc + q(26)), (q(142), zc + q(90)), (q(170), zc + q(100)), (q(170), zc + q(116)), (q(60), zc + q(116))], 56), 'paint_blue', at, why='spring brake: holds 140 kN m a drive at the ring and slips above it (c), so a gust turns the nacelle by 2 to 9 degrees and breaks no tooth')
    A.add('drive_brake_lever', join(pipe([(q(140), 0, zc + q(60)), (q(230), 0, zc + q(66)), (q(262), 0, zc + q(180))], q(14)), sphere(q(34), 12).translate((q(262), 0, zc + q(190)))), 'paint_red', [a @ RZ(60) for a in at], why='lets a fitter turn the drive by hand')
    zm = zc + q(116); hm = q(318); rm = q(118); nf = 40; fin = CrossSection.batch_boolean([CrossSection.circle(rm, 60)] + [rect(q(34), q(4)).translate((rm + q(14), 0)).rotate(360 * i / nf) for i in range(nf)], OpType.Add)
    A.add('drive_motor', join(Manifold.extrude(fin, hm - q(98)).translate((0, 0, zm + q(35))), cyl(q(300), q(36), 3, n=48).translate((0, 0, zm)), cyl(q(290), q(66), 3, n=48).translate((0, 0, zm + hm - q(66))), cyl(q(28), q(64), 1, n=16).translate((0, 0, zm + hm - q(8)))), 'paint_blue', at, why='brake motor of about 15 kW (a)', how='bought'); zf = zm + hm
    slots = [box(q(6), q(70), q(30), 0).translate((0, r_, 0)) for r_ in ()]; cw = lathe([(q(146), zf - q(60)), (q(150), zf - q(60)), (q(150), zf + q(70)), (q(138), zf + q(86)), (0, zf + q(86)), (0, zf + q(82)), (q(136), zf + q(82)), (q(146), zf + q(68))], 48); cw = cut(cw, *[ring(2 * r, 2 * r - q(16), q(20), 0, 40).translate((0, 0, zf + q(75))) - box(q(500), q(14), q(50), 0).translate((0, 0, zf + q(80))) - box(q(14), q(500), q(50), 0).translate((0, 0, zf + q(80))) for r in (q(110), q(86), q(62))])
    A.add('drive_fan_cowl', cw, 'paint_blue', at); A.add('drive_fan', join(cyl(q(70), q(30), 2, n=20).translate((0, 0, zf + q(16))), *[box(q(90), q(4), q(34), 0).rotate((25, 0, 0)).translate((q(74), 0, zf + q(34))).rotate((0, 0, 360 * i / 7)) for i in range(7)]), 'plastic_black', at)
    A.add('drive_cowl_screw', hx(6, 8), 'bolt_zinc', [a @ RZ(90 * k + 45) @ T(q(150), 0, zf - q(45)) @ RY(90) for a in at for k in range(4)])
    # terminal box, sight glass, plugs, eyes, plates. They look away from the elbow, where a person stands; at 270 degrees the stair passes, so that box is turned a quarter
    side = [a @ RZ(TURN(d)) for a, d in zip(at, DRV)]
    tb = join(box(q(96), q(170), q(150), 4), box(q(8), q(178), q(158), 2).translate((q(48), 0, 0)), box(q(40), q(120), q(110), 2).translate((-q(60), 0, 0))); A.add('drive_terminal_box', tb.translate((q(208), 0, zm + q(170))), 'paint_blue', side); A.add('terminal_box_screw', hx(6, 8), 'bolt_zinc', [a @ T(q(260), y * q(76), zm + q(170) + s * q(66)) @ RY(90) for a in side for y in (1, -1) for s in (1, -1)])
    A.add('drive_gland', gland(q(26)), 'plastic_black', [a @ T(q(205), y * q(40), zm + q(95)) @ RX(180) for a in side for y in (1, -1)])
    A.add('oil_sight_glass', join(ring(q(52), q(34), q(14), 2, 24), ring(q(36), q(30), q(9), 0, 24)), 'brass', [a @ T(st[0][0] + 0, 0, q(82) + q(75)) @ RY(90) for a in at]); A.add('oil_sight_lens', cyl(q(33), q(6), 0, n=20), 'oil', [a @ T(st[0][0] + 0, 0, q(82) + q(75)) @ RY(90) for a in at])
    A.add('oil_drain_valve', join(_hexbar(q(30), q(24)), pipe([(0, 0, q(20)), (0, 0, q(70)), (q(46), 0, q(70))], q(20), r=q(22)), box(q(12), q(46), q(6), 1).translate((q(10), 0, q(86)))), 'brass', [a @ RZ(38) @ T(st[0][0], 0, q(118)) @ RY(90) for a in at]); A.add('oil_fill_plug', join(_hexbar(q(27), q(16)), cyl(q(40), q(5), 1, n=20)), 'brass', [a @ RZ(-46) @ T(st[1][0], 0, q(82) + q(150) + q(66)) @ RY(90) for a in at])
    A.add('oil_level_tube', pipe([(q(6), 0, 0), (q(50), 0, 0), (q(50), 0, q(300)), (-q(20), 0, q(300))], q(12), r=q(16)), 'polycarbonate', [a @ RZ(-62) @ T(st[1][0], 0, q(110)) for a in at])
    A.add('drive_lifting_eye', eyebolt(16), 'bolt_zinc', [a @ RZ(s) @ T(st[2][0] + q(10), 0, joints[2][1] + q(18)) for a in at for s in (90, 270)])
    pl = data_plate(['YAW DRIVE', 'i = 1 : 1100', 'M 140 kNm', 'OIL 38 l'], q(130), q(80))
    for n, s, mt in pl: A.add('drive_' + n, s, mt, [a @ RZ(-20) @ T(st[1][0] + 1, 0, q(82) + q(150) + q(60)) @ RY(90) @ RZ(90) for a in at])
    A.add('drive_index_mark', box(q(3), q(26), q(58), 0).translate((q(333.4), 0, q(2))), 'marking_white', at, why='white mark: where the eccentric ring was set')
    for i, a in enumerate(DRV): A.add('drive_number', bent(text(str(i + 1), q(74), 1.6), st[0][0]), 'marking_white', rz(a, Y.drive_r, zt) @ RZ(-24) @ T(st[0][0], 0, q(157)) @ RY(90) @ RZ(90))
def bent(m, r):
    """a flat sign bent round an upright drum of radius r (x runs round it)"""
    def w(p): a = p[:, 0] / r; z = p[:, 2]; return np.c_[(r + z) * np.sin(a), p[:, 1], (r + z) * np.cos(a) - r]
    return m.refine_to_length(q(16)).warp_batch(w)
def wrap(m, t, ph, inside=False, rot=0., at=(0., 0.)):
    """letters laid on the skin so that every point follows it: x along the elbow, y round it, like skin()"""
    m = m.refine_to_length(q(28)); M = skin(t, ph, 0, inside); s0 = float(np.interp(t, _t, _s)); r = elbow_r(t, wall(t)) if inside else elbow_r(t); sg = np.sign(M[:3, 1] @ (surf(t, ph + .2, inside) - surf(t, ph - .2, inside))); c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot)); e = q(40.); k = float(np.linalg.norm(surf(float(np.interp(s0 + e, _s, _t)), ph, inside) - surf(float(np.interp(s0 - e, _s, _t)), ph, inside))) / 2 / e
    from scipy.interpolate import RectBivariateSpline as Sp; xy = lambda p: (c * p[:, 0] - s * p[:, 1] + at[0], s * p[:, 0] + c * p[:, 1] + at[1]); b = np.array(m.bounding_box()); X, Y_ = xy(np.array([[b[i], b[j], 0] for i in (0, 3) for j in (1, 4)])); gx, gy = np.linspace(X.min() - 1, X.max() + 1, 7), np.linspace(Y_.min() - 1, Y_.max() + 1, 7)
    F_ = np.array([[(lambda f: np.r_[f[:3, 3], f[:3, 2]])(skin(float(np.interp(s0 + x / k, _s, _t)), ph + math.degrees(sg * y / r), 0, inside)) for y in gy] for x in gx]); sp = [Sp(gx, gy, F_[..., i]) for i in range(6)]
    def w(p): x, y = xy(p); v = np.stack([q_.ev(x, y) for q_ in sp], 1); return v[:, :3] + v[:, 3:] * p[:, 2:]
    return m.warp_batch(w)
def strip(frames, y, z0, z1, t=2.):
    """flat bar on edge that follows the frames: at y, from z0 to z1 off the wall"""
    c = np.array([[y - t / 2, z0], [y + t / 2, z0], [y + t / 2, z1], [y - t / 2, z1]]); V = np.array([[(m @ np.array([0, a, b, 1.]))[:3] for a, b in c] for m in frames]).reshape(-1, 3); n = len(frames); F_ = [(0, 2, 1), (0, 3, 2), (4 * n - 4, 4 * n - 3, 4 * n - 2), (4 * n - 4, 4 * n - 2, 4 * n - 1)]
    for i in range(n - 1):
        for k in range(4): a, b = 4 * i + k, 4 * i + (k + 1) % 4; F_ += [(a, b, b + 4), (a, b + 4, a + 4)]
    F_ = np.array(F_); a, b, c = V[F_[:, 0]], V[F_[:, 1]], V[F_[:, 2]]; return from_mesh(V, F_ if (a * np.cross(b, c)).sum() > 0 else F_[:, ::-1])
def _hexbar(af, h): return Manifold.extrude(CrossSection.circle(af / math.sqrt(3), 6), h)


# ------------------------------------------------------------------ yaw brake
def brakes(A):
    at = [rz(a, RC, 0) for a in CAL]; mid = Y.disc_z[1] / 2; zb, zt = Y.caliper_z; d_, w_ = Y.caliper_r[1] - Y.caliper_r[0], q(500); xp = q(76); rp = q(135)
    ol = lambda x0, x1, : CrossSection.hull_points([(x0 + a, s * b) for s in (1, -1) for a, b in ((0, w_ / 2 - q(46)), (q(40), w_ / 2), (x1 - x0 - q(44), w_ / 2), (x1 - x0, w_ / 2 - q(60)))])
    pock = lambda z0, h: Manifold.extrude(rect(q(156), q(378), q(5)).translate((xp + q(5), 0)), h).translate((0, 0, z0))
    top = extrude(ol(-d_ / 2, d_ / 2), zt - mid, 5).translate((0, 0, mid)); yk = q(2396) - RC
    tj = cut(top, box(q(400), w_ + 9, q(27), 0).translate((yk + q(200), 0, mid + q(13.5))), pock(mid, q(38) + Y.disc_z[1] / 2), *[drill(q(39), q(300)).translate((x, y, 0)) for x, y in CSCREW], *[box(q(26), q(300), q(20), 3).translate((-d_ / 2, 0, zt - q(50)))], *[join(drill(q(120.6), q(66), 36).translate((0, 0, mid + q(33))), drill(q(125.6), q(8), 36).translate((0, 0, mid + q(59.5)))).translate((xp, y * rp, 0)) for y in (-1, 0, 1)])
    bt = tj.mirror((0, 0, 1)).translate((0, 0, 2 * mid)); caps = [cyl(q(122), q(24), 3, n=36).translate((xp, y * rp, zb - q(23.5))) for y in (-1, 0, 1)]
    A.add('caliper_upper_half', tj, 'paint_yellow', at, why='24 of them hold 39 to 58 MN m by how good the friction is (c)', how='ductile iron, bought'); A.add('caliper_lower_half', join(bt, *caps), 'paint_yellow', at)
    A.add('caliper_cap_screw', hx(10, 12), 'bolt_zinc', [a @ T(xp, y * rp, zb - q(23.5)) @ m @ RX(180) for a in at for y in (-1, 0, 1) for m in polar(6, q(48))])
    A.add('caliper_piston', cut(cyl(q(120), q(56), 3, n=36), cyl(q(84), q(30), 0, n=28).translate((0, 0, -1))), 'ground', [a @ T(xp, y * rp, mid + q(20 + 14 + 6)) for a in at for y in (-1, 0, 1)] + [a @ T(xp, y * rp, mid - q(20 + 14 + 6)) @ RX(180) for a in at for y in (-1, 0, 1)], why='three of 120 mm on each side')
    A.add('caliper_piston_seal', ring(q(125), q(113), q(7), 1, 24), 'rubber', [a @ T(xp, y * rp, mid + s * q(60)) for a in at for y in (-1, 0, 1) for s in (1, -1)])
    pad = join(box(q(138), q(362), q(14), 2)); A.add('brake_pad', pad, 'plastic_black', [a @ T(xp, 0, mid + s * (Y.disc_z[1] / 2 + q(7))) for a in at for s in (1, -1)], why='organic lining, 7 mm to wear', how='bonded to steel'); A.add('brake_pad_back', box(q(142), q(368), q(6), 1), 'steel_plate', [a @ T(xp, 0, mid + s * (Y.disc_z[1] / 2 + q(17))) for a in at for s in (1, -1)])
    # hanger block, screws through everything
    zk0, zk1 = zt, ZL; bk = cut(extrude(ol(-d_ / 2, d_ / 2), zk1 - zk0, 4).translate((0, 0, zk0)), *[box(q(136), q(196), q(400), q(14)).translate((q(62), y * q(116), (zk0 + zk1) / 2)) for y in (1, -1)], *[box(q(60), q(110), q(120), q(20)).translate((-d_ / 2, y * q(160), (zk0 + zk1) / 2)) for y in (1, -1)], *[drill(q(39), q(400)).translate((x, y, zk0 - 20)) for x, y in CSCREW])
    A.add('caliper_hanger_block', bk, 'cast_paint_grey', at, why='brings the caliper down to the disc', how='ductile iron, both faces milled in one clamping')
    zn = ZL + LIP; A.add('caliper_screw', join(hx(36, 20), drill(q(36), zn - zb, 14).translate((0, 0, -(zn - zb)))), 'bolt_zinc', [a @ T(x, y, zn) for a in at for x, y in CSCREW], why='M36 10.9 through lip, block and both halves'); A.add('caliper_nut', tail(36, 6), 'bolt_zinc', [a @ T(x, y, zb) @ RX(180) for a in at for x, y in CSCREW]); A.add('caliper_nut_mark', stripe(36), 'marking_red', [a @ T(x, y, zb) @ RX(180) @ RZ(31 * i % 60) for a in at for i, (x, y) in enumerate(CSCREW)])
    A.add('caliper_bleed_screw', join(_hexbar(q(13), q(12)), cyl(q(9), q(26), 1, n=10), sphere(q(12), 10).translate((0, 0, q(28)))), 'brass', [a @ T(-d_ / 2, y, zt - q(24)) @ RY(-90) for a in at for y in (q(215), -q(150))])
    # crossover from upper to lower half, hose to the ring mains
    xo = -d_ / 2; A.add('caliper_crossover', join(pipe([(xo, 0, zt - q(50)), (xo - q(34), 0, zt - q(50)), (xo - q(34), 0, zb + q(50)), (xo, 0, zb + q(50))], q(12), r=q(16)), *[_hexbar(q(22), q(18)).rotate((0, -90, 0)).translate((xo, 0, z)) for z in (zt - q(50), zb + q(50))]), 'stainless', [a @ T(0, q(18), 0) for a in at])
    rp1, rp2 = q(2205), q(2205); zp, zr = q(262), q(212)
    for n, z, d in (('pressure', zp, q(25)), ('return', zr, q(30))): A.add(f'brake_ring_main_{n}', pipe(arc(rp1, 0, 360, z, 3)[:-1], d, r=0, closed=True), 'stainless', why='ring main: every caliper is fed from both sides'); A.add('ring_main_tee', cut(join(cyl(d * 1.5, q(70), 2, n=20).rotate((90, 0, 0)).translate((0, q(35), 0)), cyl(d * 1.2, q(40), 1, n=16).rotate((0, 90, 0)), _hexbar(d * 1.5, q(16)).rotate((0, 90, 0)).translate((q(30), 0, 0))), drill(d + 1, q(90), 20).rotate((90, 0, 0)).translate((0, q(45), 0))), 'stainless', [rz(a + (1.2 if n == 'pressure' else -1.2), rp1, z) for a in CAL])
    A.add('brake_pressure_hose', cable([(q(2243) - RC, q(47), zp), (q(2241) - RC, q(66), zp - q(26)), (xo - q(20), q(78), (zp + zt) / 2), (xo - q(26), q(92), zt - q(8)), (xo + q(2), q(100), zt - q(28))], q(18), 14), 'hose_black', at); A.add('brake_return_hose', cable([(q(2243) - RC, -q(47), zr), (q(2224) - RC, -q(62), zr - q(20)), (xo - q(42), -q(74), (zr + zt) / 2 - q(6)), (xo - q(34), -q(86), zt - q(24)), (xo + q(2), -q(90), zt - q(44))], q(16), 14), 'hose_black', at)
    A.add('hose_ferrule', join(cyl(q(26), q(34), 2, n=16), _hexbar(q(30), q(10)).translate((0, 0, -q(8)))), 'stainless', [a @ T(xo, y, z) @ RY(-90) for a in at for y, z in ((q(100), zt - q(28)), (-q(90), zt - q(44)))])
    A.add('ring_main_clamp', cut(join(box(q(64), q(40), q(116), 4).translate((q(10), 0, (zp + zr) / 2)), box(q(10), q(56), q(190), 1).translate((q(42), 0, (zp + zr) / 2 + q(30))), box(q(80), q(56), q(8), 1).translate((q(80), 0, ZL - q(4)))), *[drill(d + 1, q(90), 20).rotate((90, 0, 0)).translate((0, q(45), z)) for z, d in ((zp, q(25)), (zr, q(30)))]), 'galvanised', [rz(a + 7.5, rp1, 0) for a in CAL], why='holds both ring mains under the lip')
    gx = d_ / 2 + q(2); g_ = sweep([(0, -q(62)), (0, q(62)), (q(46), q(62)), (q(46), q(60)), (q(2), q(60)), (q(2), -q(60)), (q(46), -q(60)), (q(46), -q(62))], [(gx, -w_ / 2 + q(10), zb - q(66)), (gx, w_ / 2 - q(10), zb - q(66))], up=(0, 0, 1)); A.add('caliper_dust_gutter', g_, 'galvanised', at, why='catches the lining dust before it falls on the yaw deck'); A.add('dust_gutter_strap', join(box(q(120), q(30), q(4), 0).translate((d_ / 2 - q(30), 0, zb - q(66))), box(q(30), q(30), q(66), 2).translate((d_ / 2 - q(76), 0, zb - q(33)))), 'galvanised', [a @ T(0, y * q(222), 0) for a in at for y in (1, -1)])
    # brushes that carry lightning from the turning side to the disc
    for a in (30, 120, 210, 300):
        M = rz(a, q(2440), 0); zz = Y.disc_z[1]; A.add('earth_brush_holder', cut(join(box(q(46), q(60), q(150), 3).translate((0, 0, zz + q(105))), box(q(14), q(40), ZL - zz - q(170), 1).translate((-q(28), 0, (ZL + zz + q(170)) / 2)), box(q(90), q(60), q(10), 1).translate((-q(10), 0, ZL - q(5)))), box(q(26), q(42), q(140), 0).translate((0, 0, zz + q(90)))), 'brass', M, why='four brushes a circle keep lightning out of the balls'); A.add('earth_brush', box(q(25), q(41), q(78), 1).translate((0, 0, zz + q(39))), 'plastic_black', M); A.add('earth_brush_strap', cable([(q(24), 0, zz + q(120)), (q(60), 0, zz + q(150)), (q(66), 0, zz + q(250)), (q(30), 0, ZL - q(12))], q(14), 16), 'copper_tinned', M)

# ------------------------------------------------------------------ grease, sensors
def grease(A):
    gaps = [15 * i for i in range(24)]; use = GREASED; spare = [g for k, g in enumerate(gaps) if k % 6 == 3]; zl = ZL + LIP; box_at = {1: 97, -1: -97}
    for s in (1, -1):
        az = s * 97.5; p, n = wall_at(az, q(1500), True); M = upright(p, n); A.add('grease_distributor', join(box(q(130), q(60), q(70), 3), *[cyl(q(16), q(14), 1, n=10).rotate((0, y * -90, 0)).rotate((0, 0, 90)).translate((q(-50) + i * q(25), y * q(30), q(8))) for i in range(5) for y in (1, -1)], cyl(q(30), q(40), 2, n=16).rotate((0, 90, 0)).translate((q(60), 0, 0))), 'galvanised', M @ T(0, 0, q(75)), why='meters the same shot to ten points'); A.add('distributor_bracket', join(box(q(220), q(160), q(8), 1).translate((0, 0, q(36))), *[cyl(q(34), q(36), 1, n=16).translate((x * q(90), y * q(60), 0)) for x in (1, -1) for y in (1, -1)]), 'galvanised', M); A.add('distributor_screw', hx(12, 20), 'bolt_zinc', [M @ T(x * q(90), y * q(60), q(40)) for x in (1, -1) for y in (1, -1)])
        want = [(g if g <= 180 else g - 360) for g in GREASED]; want = [g for g in want if (g > 0 if s > 0 else g <= 0)]; zl0 = zl + q(8); rl = q(2559)
        for side in (1, -1):                                             # five lines go away on each side, each on its own level: the nearest customer lies lowest and is passed by nobody
            mine = sorted([g for g in want if (g - az) * side > 0], key=lambda g: abs(g - az))
            for j, g in enumerate(mine):
                a0 = az + side * (1.6 + .66 * j); z = zl0 + q(11.5) * j; pr = M @ np.array([q(-50) + j * q(25), side * q(44), q(83), 1]); zb = Y.ball_rows_z[(round(g / 15) % 24) % 2]; lane = arc(rl, a0, g, z, 2.5)
                pth = [pr[:3], (M @ np.array([q(-50) + j * q(25), side * (q(90) + q(14) * j), q(83), 1]))[:3], (*cp(q(2690), a0, 0)[:2], q(1000)), (*cp(rl, a0, 0)[:2], zl + q(250)), lane[0], lane[1]]; A.add('yaw_grease_line', pipe(np.r_[bends(pth, q(22))[:-1], lane[1:-1], bends([lane[-2], lane[-1], cp(q(2532), g, z), cp(q(2532), g, ZL - q(110)), cp(q(2545), g, zb + q(30)), cp(q(2568), g, zb)], q(14))[1:]], q(10), r=0), 'copper')
            far = max(abs(g - az) for g in mine); A.add('grease_line_comb', join(box(q(16), q(20), q(64), 1).translate((0, 0, q(32))), box(q(40), q(44), q(4), 0).translate((-q(16), 0, q(2)))), 'plastic_black', [rz(az + side * x, rl, zl) for x in np.arange(5.6, far, 7.5)], why='keeps five lines apart in the corner between lip and foot')
    A.add('race_grease_fitting', join(_hexbar(q(22), q(18)), cyl(q(14), q(30), 1, n=12)), 'brass', [rz(g, R_II, z) @ RY(-90) for i, g in enumerate(use) for z in (Y.ball_rows_z[i % 2],)])
    A.add('spent_grease_bottle', join(cyl(q(84), q(150), 6, n=28).translate((0, 0, -q(150))), cyl(q(50), q(26), 2, n=20), pipe([(0, 0, q(20)), (0, 0, q(60)), (q(48), 0, q(60))], q(16), r=q(20))), 'polycarbonate', [rz(g, q(2522), Y.ball_rows_z[1] - q(60)) for g in spare], why='old grease leaves the races here'); A.add('spent_grease', cyl(q(78), q(80), 3, n=24), 'grease', [rz(g, q(2522), Y.ball_rows_z[1] - q(207)) for g in spare])
    # two lubricating pinions that walk on the teeth, and the sensor that counts turns
    for (n, z_, mat), az in zip((('lubricating_pinion', 14, 'plastic_yellow'), ('lubricating_pinion', 14, 'plastic_yellow'), ('twist_pinion', 10, 'plastic_white')), SEATS):
        rp = Y.gear_m * z_ / 2; r = Y.gear_od / 2 + rp; zb = q(80); h = q(190) if z_ > 10 else q(70); M = rz(az, r, 0); half = RZ(180 / z_)
        A.add(n, join(gear(Y.gear_m, z_, h, bore=q(60)).translate((0, 0, zb))), mat, M @ half, why='wipes grease onto the flanks as the nacelle turns' if z_ > 10 else 'turns ten teeth for the 260 of the ring: counts how often the cables are twisted')
        A.add(n + '_shaft', join(cyl(q(60), Z1 + q(31) - zb, 3, n=28).translate((0, 0, zb - q(12))), cyl(q(120), q(30), 3, n=32).translate((0, 0, Z1 - q(10)))), 'machined', M); dx = r - q(3170)
        A.add(n + '_bracket', cut(join(box(dx + q(200), q(240), q(24), 3).translate((-dx / 2 + q(10), 0, Z1 + q(20))), box(q(190), q(12), q(60), 2).translate((-q(70), q(100), Z1 + q(58))), box(q(190), q(12), q(60), 2).translate((-q(70), -q(100), Z1 + q(58)))), drill(q(62), q(90), 24).translate((0, 0, Z1 - q(20)))), 'galvanised', M); A.add('bracket_screw', hx(16, 40), 'bolt_zinc', [M @ T(-dx + x * q(35), y * q(70), Z1 + q(32)) for x in (-1, 1) for y in (-1, 1)])
        if z_ > 10: A.add('lubricator_hose', cable([(M @ np.array([q(18), 0, Z1 + q(69), 1]))[:3], (M @ np.array([q(80), -q(40), Z1 + q(66), 1]))[:3], (M @ np.array([q(40), -q(170), Z1 + q(58), 1]))[:3], cp(q(3085), az - 3.6, q(566)), *[(lambda w: w[0] + w[1] * q(18))(wall_at(az - 5, z)) for z in (q(700), q(840), q(935))], (lambda w: w[0] + w[1] * q(82))(wall_at(az - 5, q(1010)))], q(11), 40), 'hose_black'); cartridge(A, az - 5); A.add('lubricator_swivel', join(_hexbar(q(36), q(20)), elbow_fitting(q(11)).translate((0, 0, q(18)))), 'brass', M @ T(0, 0, Z1 + q(32)))
        else:
            A.add('twist_sensor', join(box(q(150), q(130), q(44), 4).translate((0, 0, q(23))), cyl(q(90), q(12), 2, n=28).translate((0, 0, q(43)))), 'plastic_grey', M @ T(0, 0, Z1 + q(32)), why='stops the machine at three turns and lets it untwist'); A.add('twist_limit_switch', join(box(q(76), q(36), q(36), 3), pipe([(q(36), 0, 0), (q(56), 0, 0), (q(74), 0, q(12))], q(8)), cyl(q(20), q(8), 1, n=14).rotate((90, 0, 0)).translate((q(76), q(4), q(13)))), 'plastic_yellow', [M @ T(-q(170), y * q(40), Z1 + q(51)) for y in (-1, 1)]); A.add('twist_sensor_cable', cable([(M @ np.array([q(76), q(10), Z1 + q(56), 1]))[:3], (M @ np.array([q(104), q(40), Z1 + q(58), 1]))[:3], (M @ np.array([q(96), q(150), Z1 + q(60), 1]))[:3], (M @ np.array([-q(120), q(190), Z1 + q(56), 1]))[:3], cp(q(3076), 13, q(572)), *[(lambda w: w[0] + w[1] * q(10))(wall_at(a_, z)) for a_, z in ((18.4, q(720)), (18.8, q(960)), (21.6, q(1150)), (26, q(1194)), (32, q(1192)), (39, q(1192)), (43, q(1250)), (44.1, q(1420)), (44.2, q(1700)))], (lambda w: w[0] + w[1] * q(90))(wall_at(44.7, q(1850)))], q(12), 50), 'cable_grey')


def cartridge(A, az):
    """grease cartridge with its small pump on the outside of the elbow, feeds one lubricating pinion"""
    p, n = wall_at(az, q(1150)); M = upright(p, n); A.add('cartridge_bracket', join(plate(q(230), q(130), q(5), r=6).translate((0, 0, q(20))), *[cyl(q(24), q(24), 1, n=14).translate((x * q(95), y * q(48), -q(3))) for x in (1, -1) for y in (1, -1)], *[box(q(26), q(134), q(4), 0).translate((x, 0, q(25))) for x in (-q(20), q(80))]), 'galvanised', M, why='grease for one pinion, a year in one cartridge (a)'); C = M @ T(0, 0, q(82))
    A.add('cartridge_pump', join(box(q(76), q(110), q(100), 6).translate((-q(98), 0, 0)), cyl(q(24), q(20), 1, n=14).rotate((0, -90, 0)).translate((-q(130), 0, 0))), 'plastic_grey', C); A.add('grease_cartridge', cut(join(cyl(q(110), q(190), 5, n=36), cyl(q(60), q(16), 4, n=28).translate((0, 0, q(188)))).rotate((0, 90, 0)).translate((-q(60), 0, 0)), cyl(q(102), q(180), 3, n=36).rotate((0, 90, 0)).translate((-q(56), 0, 0))), 'polycarbonate', C); A.add('cartridge_grease', cyl(q(101), q(118), 2, n=36).rotate((0, 90, 0)).translate((-q(55), 0, 0)), 'grease', C); A.add('cartridge_strap', cut(cyl(q(118), q(20), 1, n=40), cyl(q(110.4), q(40), 0, n=40).translate((0, 0, -5))).rotate((0, 90, 0)), 'stainless', [C @ T(x, 0, 0) for x in (-q(30), q(70))]); A.add('bracket_foot_screw', hx(8, 14), 'bolt_zinc', [M @ T(x * q(95), y * q(48), q(22.5)) for x in (1, -1) for y in (1, -1)])


# ------------------------------------------------------------------ inside: floor, loom guide, door, steps, lamps, hub feed
def floor(A):
    hz = q(160); zb = FLOOR - q(8); R = q(2560); hatch = (-q(1350), -q(1050)); hw, hl = q(700), q(800); rh = q(470)
    hole = join(cyl(2 * rh, q(200), 0, n=64).translate((0, 0, zb - 90)), box(hw, hl, q(200), 0).translate((*hatch, zb)))
    hm = q(200)
    for y in (-q(620), q(620)): L_ = 2 * math.sqrt(q(2490) ** 2 - y * y); A.add('elbow_floor_beam', ibeam(L_, hm, q(120), q(12), q(7)).translate((0, y, zb - hm / 2)), 'galvanised', why='carries the floor and the oil unit, 3.1 t with its oil (estimated), from lip to lip, 4.8 m free. 200 deep: 101 MPa of 214 allowed and 11 mm of sag, with 1.5 times the weight for the shaking and people on the floor. 160 deep it was 153 MPa and 20 mm (by hand, analysis/nacelle/floor_beams.py)')
    for x in (-q(1750), -q(620), q(620), q(1650)):
        L_ = math.sqrt(q(2490) ** 2 - x * x) - q(682)
        for s in (1, -1): A.add('elbow_floor_cross_beam', ibeam(L_, hz, q(82), q(8), q(6)), 'galvanised', T(x, s * (q(682) + L_ / 2), zb - hz / 2) @ RZ(90))
        A.add('elbow_floor_middle_beam', ibeam(q(1170), q(120), q(64), q(7), q(5)), 'galvanised', T(x, 0, zb - q(60)) @ RZ(90)) if abs(x) > rh else None
    ends_ = [(sx * math.sqrt(q(2450) ** 2 - q(620) ** 2), sy * q(620)) for sx in (1, -1) for sy in (1, -1)]; feet = [(x, s * math.sqrt(q(2450) ** 2 - x * x)) for x in (-q(1750), -q(620), q(620), q(1650)) for s in (1, -1)]
    for hf, pts in ((zb - hm - (ZL + LIP), ends_), (zb - hz - (ZL + LIP), feet)): A.add('floor_foot', join(plate(q(150), q(150), q(12), r=8), box(q(100), q(100), hf - q(24), 2).translate((0, 0, hf / 2)), plate(q(150), q(150), q(12), r=8).translate((0, 0, hf - q(12)))), 'galvanised', [T(x, y, ZL + LIP) @ RZ(math.degrees(math.atan2(y, x))) for x, y in pts])
    n = 8
    for i in range(n): p = extrude(sector(q(470), R, i * 45 + .1, (i + 1) * 45 - .1, 12), q(8)).translate((0, 0, zb)); p = cut(p, hole); A.add('elbow_floor_panel', p, 'alu_tread', why='lifts out in eight pieces to reach the studs under it' if i == 0 else '')
    A.add('floor_panel_screw', hx(10, 14), 'bolt_zinc', [rz(i * 45 + d, r, FLOOR) for i in range(n) for d in (2.2, 42.8) for r in (q(700), q(1300), q(1900), q(2480)) if abs(cp(r, i * 45 + d, 0)[0] - hatch[0]) > hw / 2 + 30 or abs(cp(r, i * 45 + d, 0)[1] - hatch[1]) > hl / 2 + 30])
    tread = [T(r * math.cos(a) * 1, r * math.sin(a), FLOOR) for r, a in ()]
    # hatch to the yaw deck with its ladder; the ladder turns with the nacelle
    A.add('floor_hatch_frame', cut(box(hw + q(60), hl + q(60), q(12), 1), box(hw - q(20), hl - q(20), q(40), 0)), 'galvanised', T(*hatch, FLOOR + q(6))); lid = join(box(hw, hl, q(6), 1), *[box(hw - q(60), q(40), q(6), 0).translate((0, y, -q(6))) for y in (-hl / 4, hl / 4)], torus(q(110), q(12), 20).translate((-hw / 2 + q(110), 0, q(5)))); A.add('floor_hatch_lid', lid.translate((-hw / 2, 0, 0)), 'alu_tread', T(hatch[0] + hw / 2, hatch[1], FLOOR + q(18)) @ RY(103)); A.add('floor_hatch_hinge', cyl(q(16), q(120), 1, n=12), 'stainless', [T(hatch[0] + hw / 2 + q(4), hatch[1] + s * hl * .32 + q(60), FLOOR + q(16)) @ RX(90) for s in (1, -1)])
    A.add('yaw_deck_ladder', ladder(3100, 420), 'aluminium', T(hatch[0], hatch[1] - hl / 2 + q(120), FLOOR - 3100 + q(0)) @ RZ(90), why='turns with the nacelle, so it ends 290 above the yaw deck'); A.add('ladder_hook', join(box(q(8), q(34), q(96), 1).translate((0, -q(26), -q(30))), box(q(8), q(150), q(26), 1).translate((0, -q(84), q(5)))).trim_by_plane((0, 0, 1), -q(78)), 'galvanised', [T(hatch[0] + x * q(210 - 17), hatch[1] - hl / 2 + q(120), FLOOR + q(20)) for x in (1, -1)], why='two hooks over the edge of the hatch carry the ladder'); A.rail([(hatch[0] - hw / 2 - q(60), hatch[1] + hl / 2 + q(104), FLOOR), (hatch[0] + hw / 2 + q(60), hatch[1] + hl / 2 + q(104), FLOOR)], prefix='hatch_rail')
    # guide for the loom that hangs down the middle
    zg = q(690); A.add('loom_guide_ring', join(torus(q(992), q(44), 72).translate((0, 0, zg))), 'galvanised', why='centres the hanging loom on the yaw axis: three turns each way before it touches', how='bent tube')
    A.add('loom_guide_arm', join(box(q(130), q(60), q(10), 1).translate((q(562), 0, zg)), box(q(10), q(60), zb - zg, 1).translate((q(616), 0, (zb + zg) / 2)), box(q(60), q(60), q(10), 1).translate((q(590), 0, zb - q(5)))), 'galvanised', [RZ(a) for a in (45, 135, 225, 315)]); A.add('loom_guide_roller', join(cyl(q(70), q(170), 6, n=24).translate((0, 0, -q(85))), cyl(q(20), q(210), 1, n=12).translate((0, 0, -q(105)))), 'plastic_grey', [rz(a + 22.5, q(432), zg) @ RX(90) for a in range(0, 360, 45)], why='nylon rollers, so that the jackets do not chafe'); A.add('loom_roller_fork', join(*[box(q(74), q(10), q(60), 1).translate((q(462), y * q(96), zg)) for y in (1, -1)]), 'galvanised', [RZ(a + 22.5) for a in range(0, 360, 45)])
    A.add('loom_hole_toe', cut(cyl(2 * rh + q(12), q(110), 0, n=64), cyl(2 * rh, q(130), 0, n=64).translate((0, 0, -5)), box(q(700), q(800), q(400), 0).translate((rh, 0, 0))), 'paint_yellow', T(0, 0, FLOOR))
    # bridge over the loom in the door
def DOOR():
    """plane of the door: leans back with the casting and touches the rim at its highest points (c)"""
    zs = np.linspace(AO['centre'][2] - AO['h'] / 2 - q(60), AO['centre'][2] + AO['h'] / 2 + q(60), 9); P = []
    for z in zs: p, n = wall_at(0, z); P.append((p + n * q(85))[::2])
    P = np.array(P); d = (P[-1] - P[0]) / np.linalg.norm(P[-1] - P[0]); n = np.array([d[1], -d[0]]); k = ((P - P[0]) @ n).max(); o = P[0] + d * ((np.array([0, AO['centre'][2]]) - P[0])[1] / d[1]) + n * k; return frame3((o[0], 0, o[1]), (d[0], 0, d[1]), (n[0], 0, n[1]))
def door(A):
    w, h = AO['w'], AO['h']; ob = lambda g: slot(h + 2 * g, w + 2 * g, 36); pf = DOOR(); hing = q(560); dm = pf @ T(0, hing, q(30)) @ RX(-102) @ T(0, -hing, 0)          # x up along the door, y to the right, z out; the door opens outwards, past the drive beside it
    leaf = extrude(ob(q(28)), q(5))
    fr = extrude(ob(q(60)) - ob(-q(6)), q(14)); A.add('door_frame', fr, 'galvanised', pf, why='level seat for the door on the curved rim'); A.add('door_frame_stud', join(drill(q(16), q(100), 10).translate((0, 0, -q(90))), tail(16).translate((0, 0, q(14)))), 'bolt_zinc', [pf @ T(*p, 0) for p in _ob_pts(h + q(66), w + q(66), 22)]); A.add('door_frame_skirt', cut(mv(extrude(ob(q(54)) - ob(q(46)), q(170)).translate((0, 0, -q(170))), pf), door_shell(q(84.6), q(260))), 'galvanised', why='fills the gap between the flat frame and the round casting', how='6 mm sheet, trimmed to the rim, seam of sealant')
    A.add('door_seal', extrude(ob(q(20)) - ob(q(4)), q(10)).translate((0, 0, q(14))), 'rubber', pf); A.add('elbow_door', cut(join(leaf, extrude(ob(q(28)) - ob(q(10)), q(24)).translate((0, 0, -q(22))), *[box(q(40), w * .8, q(24), 1).translate((xx, 0, -q(12))) for xx in (-h * .28, 0, h * .28)]), *[box(q(16), q(420), q(30), 0).translate((q(420) + i * q(40), 0, 0)) for i in range(7)]), 'paint_grey', dm, why='keeps noise and dust in; stands open here')
    A.add('door_louvre', box(q(34), q(430), q(4), 0).rotate((0, 35, 0)), 'paint_grey', [dm @ T(q(420) + i * q(40), 0, q(12)) for i in range(7)]); hs = (1, 0, -1); kn = lambda x0, x1: cyl(q(24), x1 - x0, 1, n=20).rotate((0, 90, 0)).translate((x0, 0, 0)); A.add('door_hinge', join(kn(-q(66), -q(23)), kn(q(23), q(66)), *[box(q(43), q(42), q(6), 1).translate((x * q(44.5), -q(19), -q(13))) for x in (1, -1)]), 'stainless', [pf @ T(k * q(480), hing, q(30)) for k in hs], why='half that sits on the frame', how='bought, stainless')
    A.add('door_hinge_leaf', join(kn(-q(22), q(22)), box(q(42), q(118), q(6), 1).translate((0, -q(60), q(8)))), 'stainless', [dm @ T(k * q(480), hing, 0) for k in hs], why='half that swings with the door'); A.add('door_hinge_pin', join(cyl(q(12), q(146), 1, n=16).rotate((0, 90, 0)).translate((-q(73), 0, 0)), cyl(q(20), q(6), 1, n=16).rotate((0, 90, 0)).translate((q(67), 0, 0))), 'bolt_zinc', [pf @ T(k * q(480), hing, q(30)) for k in hs]); A.add('door_hinge_screw', hx(8, 14), 'bolt_zinc', [dm @ T(k * q(480), hing - y, q(11)) for k in hs for y in (q(48), q(76), q(104))])
    A.add('door_handle', join(box(q(160), q(34), q(10), 3).translate((0, 0, q(8))), pipe([(0, 0, q(8)), (0, 0, q(50)), (0, q(110), q(50))], q(18))), 'plastic_black', dm @ T(-q(60), -w / 2 + q(76), 0)); A.add('door_sign', extrude(poly([(0, q(90)), (q(78), -q(45)), (-q(78), -q(45))]), 2), 'label_yellow', dm @ T(q(210), 0, q(5)) @ RZ(-90))
    # sill step, and a bridge over the cable loom that comes in through the door
    A.add('door_step', join(grating(q(530), q(230), 30).translate((0, -q(16), 0)), *[box(q(8), q(230), q(56), 1).translate((s * q(260), -q(16), -q(30))) for s in (1, -1)]), 'galvanised', [T(q(3240), 0, AO['centre'][2] - h / 2 + q(18)) @ RZ(90)])
def _ob_pts(l, w, n):
    """n places evenly round an obround"""
    r = w / 2; e = l / 2 - r; a = np.linspace(-90, 90, 40); p = np.r_[np.c_[e + r * np.cos(np.radians(a)), r * np.sin(np.radians(a))], np.c_[-e - r * np.cos(np.radians(a)), -r * np.sin(np.radians(a))]]; p = np.r_[p, p[:1]]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; u = np.arange(n) * s[-1] / n; return np.c_[np.interp(u, s, p[:, 0]), np.interp(u, s, p[:, 1])]

def inside(A):
    # level treads on brackets up the inner bend, from the floor to the nose
    sw = float(np.interp(WEB_AT, _t, _s)); ss = [x for x in np.arange(q(620), LEN - q(330), q(262)) if abs(x - sw) > q(230) and surf(float(np.interp(x, _s, _t)), 180, True)[2] > FLOOR + q(130)]; W_ = q(540)
    for x in ss:
        t = float(np.interp(x, _s, _t)); M = skin(t, 180, 0, True); p, a = M[:3, 3], M[:3, 0]; th = math.atan2(a[2], -a[0]); D = max(q(210), q(262) * math.cos(th) + q(20)); zt = p[2] + q(46); back = min(q(300), .85 * D / max(math.cos(th), .3)); w = surf(float(np.interp(x - back, _s, _t)), 180, True)
        A.add('elbow_tread', grating(round(D), round(W_), 30, 30, 3), 'galvanised', T(p[0] + D / 2, 0, zt), why='level steps to the nose for a person with a tool bag' if x == ss[0] else '')
        ck = extrude(CrossSection.hull_points([(p[0] - 4, p[2] - 4), (p[0] - 4, zt), (p[0] + D, zt), (p[0] + D, zt - q(36)), (w[0] - a[0] * 4, w[2] - a[2] * 4)]), q(8)).translate((0, 0, -q(4))).rotate((90, 0, 0)); A.add('elbow_tread_cheek', ck, 'galvanised', [T(0, y * (W_ / 2 + q(5)), 0) for y in (1, -1)]); tm = float(np.interp(x - back / 2, _s, _t)); dp = math.degrees(math.asin((W_ / 2 + q(40)) / elbow_r(tm, wall(tm)))); A.add('elbow_tread_foot', join(plate(q(120), q(56), q(10), r=6), hx(16, 20).translate((0, 0, q(10)))), 'galvanised', [skin(tm, 180 + y * dp, 0, True) for y in (1, -1)])
    up = lambda t, ph, h: (lambda M: M[:3, 3] + h * (lambda v: v / np.linalg.norm(v))(M[:3, 2] + np.array([0, 0, 1.])))(skin(t, ph, 0, True))
    tg = float(np.interp(FLOOR + q(110), [surf(x, 166, True)[2] for x in np.linspace(.05, .25, 60)], np.linspace(.05, .25, 60)))
    for ph in (166, 194):
        for a, b in ((.24, .452), (.548, .945 if ph > 180 else .80)):              # left side one post shorter: the oil return of the main bearing comes in there
            A.add('elbow_handrail', pipe(np.array([up(t, ph, q(1000)) for t in np.linspace(a, b, 26)]), q(42), r=0), 'paint_yellow'); A.add('elbow_kneerail', pipe(np.array([up(t, ph, q(520)) for t in np.linspace(a, b, 26)]), q(34), r=0), 'paint_yellow')
            for t in np.linspace(a, b, 5 if a < .5 else 7): M = skin(t, ph, 0, True); A.add('elbow_handrail_post', pipe([M[:3, 3], up(t, ph, q(1000))], q(42)), 'paint_yellow'); A.add('elbow_handrail_foot', join(plate(q(110), q(110), q(10), r=8), *[hx(12, 8).translate((x * q(38), y * q(38), q(10))) for x in (1, -1) for y in (1, -1)]), 'galvanised', M)
        A.add('elbow_grab_stile', pipe(np.r_[[skin(tg, ph, 0, True)[:3, 3]], [skin(t, ph, q(150), True)[:3, 3] for t in np.linspace(tg + .006, .199, 10)], [skin(.205, ph, 0, True)[:3, 3]]], q(38), r=0), 'paint_yellow')
    # ladders on both faces of the bulkhead up to its hole
    s0 = float(np.interp(WEB_AT, _t, _s)); p0, g0 = elbow(WEB_AT); nrm = np.array([g0[2], 0, -g0[0]]); lh = elbow_r(WEB_AT, wall(WEB_AT)) - WEB_R + q(0)
    lad = join(ladder(lh - q(80), q(420)), *[box(q(146), q(20), q(40), 1).translate((q(100), y * q(210), z)) for y in (1, -1) for z in (q(330), lh - q(260))], *[plate(q(90), q(70), q(8), r=5).rotate((0, 90, 0)).translate((q(163), y * q(210), z)) for y in (1, -1) for z in (q(330), lh - q(260))])
    for sg in (1, -1): A.add('bulkhead_ladder', lad, 'galvanised', frame3(p0 - nrm * (WEB_R + lh - q(100)) + g0 * sg * (WEB_T / 2 + q(170)), g0 * -sg, nrm), why='the hole in the bulkhead sits in the middle, where the iron does least'); A.add('bulkhead_grab_rail', join(pipe([(-q(23), 0, 0), (q(90), 0, 0), (q(90), 0, q(500)), (-q(23), 0, q(500))], q(34), r=q(50)), *[cyl(q(84), q(9), 1, n=28).rotate((0, 90, 0)).translate((-q(20), 0, z)) for z in (0, q(500))]), 'paint_yellow', [frame3(p0 + nrm * (q(170) if y > 0 else -q(250)) + g0 * sg * (WEB_T / 2 + q(20)) + np.array([0, y * (WEB_R + q(170)), 0]), g0 * sg, nrm) for y in (1, -1)])
    # lamps on both sides, with their conduit
    LP = [(t, ph) for t in (.14, .27, .40, .60, .73, .86) for ph in (62, -62)]; body = join(box(q(900), q(110), q(40), 5).translate((0, 0, q(60))), *[box(q(40), q(60), q(42), 1).translate((s * q(330), 0, q(20))) for s in (1, -1)]); A.add('elbow_lamp_body', body, 'plastic_grey', [skin(t, ph, q(6), True) for t, ph in LP]); A.add('elbow_lamp', extrude(rect(q(860), q(92), q(20)), q(30), 6).translate((0, 0, q(80))), 'lamp', [skin(t, ph, q(6), True) for t, ph in LP]); A.add('elbow_lamp_clip', box(q(16), q(118), q(20), 1), 'stainless', [skin(t, ph, q(88), True) @ T(x * q(300), 0, 0) for t, ph in LP for x in (-1, 0, 1)])
    for ph in (57, -57):
        for a, b in ((.10, .46), (.54, .90)): A.run('lamp_conduit', [skin(t, ph, q(18), True)[:3, 3] for t in np.linspace(a, b, 30)], q(20), 'galvanised', r=0, clamp=q(420))
    # feed for the hub, 6 black cables of 40 and 2 orange of 20: in through the top hatch, along the roof, then in one wide bend down to the tube on the shaft line
    ph = -20; tt = np.linspace(T_TOP + .075, .80, 24); fr = [skin(t, ph, 0, True) for t in tt]; at = lambda m, y, z: (m @ np.array([0, y, z, 1]))[:3]
    for y in (1, -1): A.add('hub_feed_tray_side', strip(fr, y * q(170), q(65), q(125), 3.), 'galvanised')
    A.add('hub_feed_tray_rung', box(q(24), q(337), q(14), 1), 'galvanised', [m @ T(0, 0, q(72)) for m in fr]); A.add('hub_feed_tray_stay', join(box(q(40), q(40), q(68), 2).translate((0, 0, q(31))), box(q(60), q(120), q(8), 1).translate((0, 0, q(4)))), 'galvanised', [m @ T(0, y * q(120), 0) for m in fr[::4] for y in (1, -1)]); A.add('hub_feed_tie', box(q(12), q(340), q(3), 0), 'plastic_black', [m @ T(0, 0, q(123.5)) for m in fr[6::3]])
    H_, Bx = skin(T_TOP, 0), HF_BOX(); g = lambda m, *v: (m @ np.array([*v, 1.]))[:3]
    a = fr[-1][:3, 0]; q0 = at(fr[-1], 0, q(100)); E = (NOSE @ np.array([0, 0, XF + q(250), 1]))[:3]; ax = -NOSE[:3, 2]; u = np.linspace(0, 1, 60)[:, None]; C = np.r_[(1 - u) ** 3 * q0 + 3 * u * (1 - u) ** 2 * (q0 + a * q(800)) + 3 * u * u * (1 - u) * (E - ax * q(1100)) + u ** 3 * E, [E + ax * x for x in np.linspace(0, q(246), 6)[1:]]]
    Tn = np.gradient(C, axis=0); Tn /= np.linalg.norm(Tn, axis=1)[:, None]; e1 = np.array([0, 1., 0]) - Tn[:, 1:2] * Tn; e1 /= np.linalg.norm(e1, axis=1)[:, None]; e2 = np.cross(Tn, e1); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; w = np.clip(l / q(1500), 0, 1); w = (w * w * (3 - 2 * w))[:, None]; nx, ny = [np.array([NOSE[:3, k] @ e1[-1], NOSE[:3, k] @ e2[-1]]) for k in (0, 1)]
    for i, (x, xb, slot_) in enumerate(HF_ROW):                          # x in the row, x at the box, place in the tube: number on the ring of six, or -1 and 1 for the two in the middle
        d = q(20) if i in (3, 4) else q(40); k = 7 - i; an = 2 * pi * slot_ / 6 + pi / 2; f = (nx * math.sin(an) - ny * math.cos(an)) * q(74) if d > q(30) else nx * slot_ * q(20); r_ = (1 - w) * np.array([q(x), 0]) + w * f; r_ = r_ * (1 + 1.4 * w * (1 - w))
        pp = [g(Bx, q(xb), -q(190), 0), g(Bx, q(xb), -q(300), q(8)), g(H_, q(xb) * .72, q(640), q(150)), g(H_, q(xb) * .72, q(400), q(185)), g(H_, q(xb) * .72, q(300), q(30)), g(H_, q(xb) * .72, q(296), -q(120) - q(46) * k), at(fr[0], q(x), q(160) + q(46) * k), at(fr[2], q(x), q(104) + q(15) * k)] + [at(m, q(x), q(82) + d / 2) for m in fr[4:-1:4]]; nz = spline(pp + [at(fr[-1], q(x), q(82) + d / 2)], 90)
        tail_ = C + e1 * r_[:, :1] + e2 * r_[:, 1:]; tail_ = tail_ + (nz[-1] - tail_[0]) * (1 - np.clip(l / q(500), 0, 1))[:, None]; A.add('hub_feed_cable', pipe(np.r_[nz, tail_[1:]], d, r=0), 'cable_black' if d > q(30) else 'cable_orange')
    # drain at the lowest corner of the upper room, ahead of the bulkhead, with a hose down to the floor
    t = float(np.interp(sw + q(360), _s, _t)); M = skin(t, 205, 0, True); A.add('drain_boss', join(cyl(q(90), q(26), 3, n=28), _hexbar(q(46), q(44)), cyl(q(30), q(80), 2, n=18)), 'brass', M, why='rain and oil that come in at the nose must not stand before the bulkhead'); wp = [skin(x, 205, q(40), True)[:3, 3] for x in np.linspace(float(np.interp(sw - q(330), _s, _t)), .07, 14)]; A.add('drain_hose', cable([(M @ np.array([0, 0, q(78), 1]))[:3], (M @ np.array([0, 0, q(150), 1]))[:3], *[DRAIN()[0] + DRAIN()[1] * q(x) for x in (200, 100, 0, -100, -200)]] + wp[1:], q(25), 70), 'hose_black'); A.add('drain_hose_clip', join(torus(q(29), q(5), 20), box(q(8), q(24), q(30), 1).translate((q(24), 0, 0))), 'galvanised', [aim(a, b - a, up=skin(.2, 205, 0, True)[:3, 2]) @ RZ(180) for a, b in zip(wp[2::3], wp[3::3])])
    # small things on the walls
    for t, p_ in ((.12, 118), (.62, 100)):
        M = skin(t, p_, q(10), True); A.add('socket_panel', join(*[cyl(q(22), q(18), 1, n=14).translate((x * q(108), y * q(66), -q(15))) for x in (1, -1) for y in (1, -1)], box(q(260), q(180), q(80), 6).translate((0, 0, q(40))), *[cyl(q(52), q(26), 2, n=20).translate((x * q(70), -q(30), q(80))) for x in (-1, 0, 1)]), 'plastic_grey', M); A.add('socket_cap', cyl(q(56), q(14), 4, n=20), 'plastic_red', [M @ T(x * q(70), -q(30), q(106)) for x in (-1, 0, 1)]); A.add('emergency_lamp', join(box(q(320), q(120), q(60), 8).translate((0, 0, q(30))), *[cyl(q(22), q(18), 1, n=14).translate((x * q(130), 0, -q(15))) for x in (1, -1)]), 'plastic_white', M @ T(q(420), 0, 0)); A.add('emergency_lamp_lens', box(q(280), q(90), q(10), 3), 'lamp_green', M @ T(q(420), 0, q(62)))
HF_ROW = [(-134, -225, 1), (-90, -151, 2), (-46, -77, 0), (-12, -19, 1), (12, 19, -1), (46, 77, 3), (90, 151, 4), (134, 225, 5)]   # row in the tray, row at the box, place in the nose: found by trying all 720 orders, no two cables cross
def HF_BOX(): return skin(T_TOP, -34, q(190))

def outside(A):
    # junction box of the hub feed on the crown, beside the top hatch
    M = HF_BOX(); A.add('hub_feed_box', cut(box(q(560), q(360), q(240), 6), box(q(530), q(330), q(230), 0).translate((0, 0, q(20)))), 'paint_grey', M, why='joint between the supply in the nacelle and the cables to the hub: the trunk tray ends 1.5 m away'); A.add('hub_feed_box_lid', join(box(q(568), q(368), q(12), 3), box(q(60), q(26), q(16), 3).translate((q(200), 0, q(12)))), 'paint_grey', M @ T(0, 0, q(126))); A.add('hub_feed_gland', gland(q(40)), 'plastic_black', [M @ T(q(x[1]), -q(180), 0) @ RX(90) @ RZ(30) for i, x in enumerate(HF_ROW) if i not in (3, 4)]); A.add('hub_feed_gland', gland(q(20)), 'plastic_black', [M @ T(q(HF_ROW[i][1]), -q(180), 0) @ RX(90) @ RZ(30) for i in (3, 4)]); A.add('hub_feed_box_sign', extrude(poly([(0, q(70)), (q(61), -q(35)), (-q(61), -q(35))]), 1.5), 'label_yellow', M @ T(-q(120), 0, q(132)) @ RZ(180)); A.add('hub_feed_box_stay', box(q(50), q(50), q(80), 3), 'galvanised', [M @ T(x * q(220), y * q(130), -q(158)) for x in (1, -1) for y in (1, -1)])
    # wire tray round the elbow in straight facets, with a drop to every motor
    zt = q(2020); az = [52 + i * 256 / 18 for i in range(19)]; pt = []
    for a in az: p, n = wall_at(a, zt); pt.append(p + np.array([n[0], n[1], 0]) / np.hypot(n[0], n[1]) * q(150))
    pt = np.array(pt)
    for k in range(len(pt) - 1):
        a, b = pt[k], pt[k + 1]; d = (b - a) / np.linalg.norm(b - a); o = np.cross(d, [0, 0, 1]); L_ = np.linalg.norm(b - a); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = d, np.cross([0, 0, 1], d), [0, 0, 1], (a + b) / 2
        A.add('drive_tray_wire', join(*[pipe([(-L_ / 2 + 2 + abs(y) * .13, y, z), (L_ / 2 - 2 - abs(y) * .13, y, z)], q(6), n=6) for y, z in ((-q(75), q(50)), (-q(75), q(3)), (-q(25), q(3)), (q(25), q(3)), (q(75), q(3)), (q(75), q(50)))]), 'galvanised', M); A.add('drive_tray_loop', pipe([(0, -q(75), q(50)), (0, -q(75), 0), (0, q(75), 0), (0, q(75), q(50))], q(5), r=q(8), n=6), 'galvanised', [M @ T(x, 0, 0) for x in np.arange(-L_ / 2 + q(50), L_ / 2, q(100))]); A.add('drive_tray_bracket', join(box(q(30), q(260), q(6), 0).translate((0, 0, -q(6))), box(q(30), q(6), q(110), 0).translate((0, -q(130) * (1 if (np.cross([0, 0, 1], d) @ (np.r_[_c[300][:1], 0, zt] - (a + b) / 2)) < 0 else -1), -q(58)))), 'galvanised', M)
    for i in range(7): c = pt + [0, 0, q(14.4)]; e = np.array([0, 0, 0]); A.add('drive_supply_cable', pipe(np.array([p + np.array([math.cos(math.radians(a)), math.sin(math.radians(a)), 0]) * (i - 3) * q(18) for p, a in zip(c, az)]), q(17), r=q(120)), 'cable_black' if i % 3 else 'cable_grey')
    for k, a in ((0, az[0]), (-1, az[-1])): p, n = wall_at(a - 5 if k == 0 else a + 5, zt); M = upright(p, n); A.add('yaw_supply_box', join(box(q(420), q(320), q(170), 6).translate((q(30), 0, q(125))), box(q(424), q(324), q(10), 2).translate((q(30), 0, q(212))), *[box(q(30), q(30), q(50), 1).translate((x * q(150) + q(30), y * q(110), q(20))) for x in (1, -1) for y in (1, -1)]), 'paint_grey', M, why='five drives are fed from each side; stands clear of the rope of the tail lug'); A.add('yaw_supply_gland', gland(q(17)), 'plastic_black', [M @ T(-q(100) + i * q(38), (-1 if k == 0 else 1) * q(158) * -1, q(120)) @ RX(90 if k else -90) for i in range(7)])
    ztb = Z_ECC + q(82) + q(456) + q(116) + q(95) - q(42)
    for a in DRV:
        i = int(np.argmin([abs((x - a + 180) % 360 - 180) for x in az])); s = pt[i] + [0, 0, q(20)]
        B_ = rz(a, Y.drive_r, 0) @ RZ(TURN(a)); g = lambda *v: (B_ @ np.array([*v, 1.]))[:3]; tg_ = np.cross([0, 0, 1], (lambda v: v / np.linalg.norm(v))(np.r_[pt[i][:2], 0]))
        for y, d, mt in ((q(40), q(24), 'cable_black'), (-q(40), q(13), 'cable_grey')):
            e_ = 1 if y > 0 else -1; over = [g(q(196), e_ * q(124), ztb + q(30)), g(q(120), e_ * q(176), ztb + q(230)), g(0, e_ * q(172), zt - q(120))] if not TURN(a) else [g(q(196), e_ * q(124), ztb + q(30)), g(q(90), e_ * q(178), ztb + q(260)), g(-q(20), e_ * q(170), ztb + q(420))]
            if min(abs(a - 18), abs(a - 342)) < 1:                       # the two beside the door: their cables pass under the tail lug, held to the wall
                sg = 1 if a < 90 else -1; W_ = lambda az_, z_, l=q(26): (lambda v: v[0] + v[1] * l)(wall_at(sg * az_, z_)); dz = q(46) * (y > 0); pp = [W_(47 - (1.6 if y > 0 else 0), q(1860), q(80)), W_(46.5 - dz / q(40), q(1700)), W_(45.5 - dz / q(40), q(1330)), W_(43 - dz / q(60), q(1130) + dz), W_(36, q(1090) + dz), W_(28, q(1090) + dz), W_(23.4, q(1122) + dz, q(46))]; o_ = 0 if y * sg > 0 else q(34); hang = [g(-q(70), sg * (q(214) + o_), ztb + q(120) + o_ / 2), g(q(90), sg * (q(196) + o_), ztb + q(112) + o_ / 2), g(q(190), sg * (q(140) + o_), ztb + q(20)), g(q(214), sg * q(92) if o_ == 0 else sg * q(70), ztb - q(74) - o_ * 1.4), g(q(207), y * 1.02, ztb - q(76) - o_ * 1.2), g(q(205), y, ztb + q(26))]; A.add('drive_cable_drop', cable(pp + hang, d, 90), mt)
                A.add('wall_cable_clip', join(box(q(26), d * 2.4, q(26) + d / 2 + 3, 2).translate((0, 0, (q(26) + d / 2 + 3) / 2)), hx(8, 6).translate((0, d * .86, q(26) + d / 2 + 3))), 'galvanised', [(lambda v: upright(*v) @ RZ(90 if az_ > 44 else 0))(wall_at(sg * (az_ - (dz / q(40) if az_ > 44 else 0)), z_ + (dz if az_ < 44 else 0))) for az_, z_ in ((46.1, q(1560)), (45.6, q(1360)), (36, q(1090)), (32, q(1090)), (28, q(1090)))]); continue
            A.add('drive_cable_drop', cable([g(q(205), y, ztb + q(26)), g(q(205), y, ztb - q(60)), g(q(216), y * 1.7, ztb - q(104))] + over + [pt[i] + tg_ * (y * (1 if TURN(a) == 0 else -1)) + [0, 0, q(120)], pt[i] + tg_ * (y * (1 if TURN(a) == 0 else -1)) * 1.1 + [0, 0, q(24) + d / 2]], d, 60), mt)
    # earth straps across the slewing ring, plates, letters, plugs
    ub = [(a, 'earth_strap') for a in (45, 135, 225, 315)]; stp = cable([(0, 0, 0), (q(40), 0, q(40)), (q(36), 0, q(150)), (0, 0, q(190))], q(26), 16)
    A.add('casting_letters', wrap(text('15 MW  A01', q(150), q(12)).translate((0, 0, -q(3))), .60, 90, rot=0), 'cast_paint_grey'); A.add('casting_letters_small', wrap(text('EN-GJS-400-18-LT', q(80), q(10)).translate((0, -q(170), -q(3))), .60, 90, rot=0), 'cast_paint_grey')
    A.add('casting_letters', wrap(text('15 MW  A01', q(150), q(12)).translate((0, 0, -q(3))), .60, -90, rot=180), 'cast_paint_grey'); A.add('casting_letters_small', wrap(text('EN-GJS-400-18-LT', q(80), q(10)).translate((0, -q(170), -q(3))), .60, -90, rot=180), 'cast_paint_grey')
    for ph in (0, 180):
        a, b = ((.27, .545) if ph == 0 else (.12, .90)); A.add('parting_line', sweep([(-2, -q(9)), (3, -q(6)), (3, q(6)), (-2, q(9))], [skin(t, ph)[:3, 3] for t in np.linspace(a, b, 60)], up=None), 'cast_paint_grey', why='where the two halves of the mould met, ground nearly flush')
    A.add('riser_stub', cyl(q(210), q(9), 4, n=40).translate((0, 0, -q(3))), 'cast_paint_grey', [skin(t, ph) for t in (.36, .46) for ph in (24, -24)] + [skin(t, ph) for t in (.80,) for ph in (14, -14)], why='feeders were cut off here')
    # guard on the top opening
    M = skin(T_TOP, 0, q(70)); D = TO['d']; A.add('top_hatch_ring', flange(D + q(230), D - q(10), q(16), 24, D + q(150), q(18)), 'galvanised', M, why='seat for the grid over the top opening, where the warm air leaves'); A.add('top_hatch_screw', hx(16, 40), 'bolt_zinc', [M @ m @ T(0, 0, q(16)) for m in polar(24, D / 2 + q(75))]); nt = join(*[box(q(540), q(230), q(200), 0).translate((0, y * q(345), 0)) for y in (1, -1)]); A.add('top_hatch_grid', cut(grating(q(960), q(960), 30, 40, 4) ^ cyl(D + q(30), q(80), 0, n=72).translate((0, 0, -q(60))), nt).translate((0, 0, q(46))), 'galvanised', M); A.add('top_hatch_edge_trim', join(box(q(560), q(14), q(44), 2).translate((0, q(224), q(32))), *[box(q(14), q(200), q(44), 2).translate((x * q(277), q(322), q(32))) for x in (1, -1)]), 'rubber', [M, M @ RZ(180)], why='soft edge where the hub feed goes in, and on the other side the two water pipes of the oil cooler and two small tubes')
    # data plate beside the door
    p, n = wall_at(63, q(1500)); M = upright(p + n * 6, n) @ RZ(-90)
    for nm, s, mt in data_plate(['BEDPLATE A01', 'GJS-400-18-LT', f'{MASS:.0f} t', 'NO 0001'], q(380), q(220)): A.add('bedplate_' + nm, s, mt, M)
    A.add('data_plate_post', cyl(q(14), q(60), 0, n=16).translate((0, 0, -q(60))), 'stainless', [M @ T(x * q(172), y * q(92), 0) for x in (1, -1) for y in (1, -1)], why='stand-offs: the plate is flat and the wall is round')

def DRAIN(ph=205, up=230.):
    """small hole through the foot of the bulkhead: (point, direction)"""
    c, g = elbow(WEB_AT); d = surf(WEB_AT, ph, True) - c; r = np.linalg.norm(d); return c + d * (1 - q(up) / r), g
LINES = ((76, 250., 100), (-76, 230., 34))                               # sensor cables on the left wall, air line on the right one: azimuth on the wall, height of the hole over the wall, its diameter
def HYD(a=36):
    p, n = wall_at(a, q(760)); d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a)), 0]); o = np.array(PORT.hyd_yaw[0], float); return o - d * ((o - p) @ d), n, d, np.array([-d[1], d[0], 0])
def hydraulics(A):
    """pressure and return from the services' port through the wall to the ring main"""
    p, n, d, e = HYD()
    for k, (dm, zz) in enumerate(((q(30), q(262)), (q(38), q(212)))):
        o = e * (k - .5) * q(90); pp = [np.array(PORT.hyd_yaw[0], float) + o, p - d * q(400) + o, np.r_[(p - d * q(400) + o)[:2], Z1 + q(130)], np.r_[(d * q(2205) + o)[:2], Z1 + q(130)], np.r_[(d * q(2205) + o)[:2], zz]]; A.add('brake_supply_pipe', pipe(bends(pp, q(70)), dm, q(3), r=0), 'stainless', why='from the hydraulic unit through the wall to the ring main'); A.add('wall_gland', join(cyl(dm * 2.6, q(24), 3, n=32), _hexbar(dm * 1.9, q(46))) - drill(dm, q(60), 20).translate((0, 0, -5)), 'stainless', aim(p + o + n * 2, n))


def along(ph, up, t0, t1, n=30, dip=None):
    """points along the inside wall at azimuth ph, `up` off the iron; through the hole of the bulkhead if they pass it"""
    sw = float(np.interp(WEB_AT, _t, _s)); o = []
    for t in np.linspace(t0, t1, n):
        k = abs(float(np.interp(t, _t, _s)) - sw)
        if dip and k < q(420): continue
        o.append(skin(t, ph, up, True)[:3, 3])
    if dip and t0 < WEB_AT < t1: p, g = DRAIN(ph, dip); j = next(i for i, x in enumerate(o) if (x - p) @ g > 0); o[j:j] = [p - g * q(190), p, p + g * q(190)]
    return np.array(o)
def walls(A):
    """what a person sees on the plain walls inside: trays, air line, hoist, chaplets, marks"""
    # sensor tray from the door to the nose, both rooms
    ph, dip, dh = LINES[0]
    for a, b in ((.09, .405), (.595, .945)):
        for y in (1, -1): A.add('sensor_tray_side', strip([skin(t, ph, 0, True) for t in np.linspace(a, b, 40)], y * q(114), q(60), q(110)), 'galvanised')
        ts = np.linspace(a + .012, b - .02, 13); A.add('sensor_tray_rung', box(q(20), q(228), q(12), 1), 'galvanised', [skin(t, ph, q(66), True) for t in ts]); A.add('sensor_tray_stay', join(box(q(34), q(34), q(62), 2).translate((0, 0, q(31))), plate(q(60), q(90), q(6)), hx(10, 5).translate((0, q(32), q(6))), hx(10, 5).translate((0, -q(32), q(6)))), 'galvanised', [skin(t, ph, 0, True) @ T(0, y * q(86), 0) for t in ts[::3] for y in (1, -1)]); A.add('sensor_tray_tie', box(q(8), q(229), q(3), 0), 'plastic_black', [skin(t, ph, q(93.6), True) for t in ts[1::2]])
    for i, (d, m) in enumerate(((16, 'cable_blue'), (12, 'cable_grey'), (12, 'cable_grey'), (18, 'cable_black'), (10, 'cable_orange'), (14, 'cable_blue'), (12, 'cable_grey'))):
        y = (i - 3) * q(25); lat = lambda t, h: (skin(t, ph, 0, True) @ np.array([0, y, h, 1]))[:3]; sw = float(np.interp(WEB_AT, _t, _s)); p, g = DRAIN(ph, dip); e1 = skin(WEB_AT, ph, 0, True)[:3, 1]; e1 = e1 - (e1 @ g) * g; e1 /= np.linalg.norm(e1); e2 = np.cross(g, e1); off = e1 * q((-25, -25, 0, 0, 0, 25, 25)[i]) + e2 * q((-14.5, 14.5, -29, 0, 29, -14.5, 14.5)[i])
        A.add('sensor_cable', cable([lat(t, q(74) + q(d) / 2) for t in np.linspace(.085, .398, 10)] + [p + off - g * q(170), p + off, p + off + g * q(170)] + [lat(t, q(74) + q(d) / 2) for t in np.linspace(.603, .955, 11)], q(d), 130), m)
    p, g = DRAIN(ph, dip); A.add('bulkhead_sleeve', cut(cyl(q(98), WEB_T + q(70), 2, n=32), drill(q(84), q(400), 28).translate((0, 0, -9))).translate((0, 0, -WEB_T / 2 - q(35))), 'plastic_black', aim(p, g), why='sleeve, so that no jacket rubs on iron')
    # compressed air on the other wall, three taps, a hose on its hook
    ph, dip, dh = LINES[1]; path = along(ph, q(60), .085, .93, 34, dip); path = bends(path, q(60), 4); A.add('air_line', pipe(path, q(22), q(2), r=0), 'stainless', why='air for wrenches and for blowing out the brake dust'); sw = float(np.interp(WEB_AT, _t, _s)); A.add('air_line_clamp', pipe_clamp(q(22), None, q(60)), 'galvanised', [frame3(skin(t, ph, q(60), True)[:3, 3], skin(t, ph, 0, True)[:3, 2], skin(t, ph, 0, True)[:3, 0]) for t in np.linspace(.10, .91, 24) if abs(float(np.interp(t, _t, _s)) - sw) > q(520)])
    tap = join(cyl(q(34), q(30), 2, n=18).translate((0, 0, -q(15))), pipe([(0, 0, 0), (0, q(60), 0)], q(20)), _hexbar(q(27), q(24)).rotate((-90, 0, 0)).translate((0, q(56), 0)), cyl(q(20), q(26), 1, n=14).rotate((-90, 0, 0)).translate((0, q(80), 0)), box(q(8), q(12), q(60), 1).translate((q(16), q(40), 0))); A.add('air_tap', tap, 'brass', [skin(t, ph, q(60), True) @ RY(90) for t in (.1528, .3289, .7163)])
    M = skin(.235, -113, 0, True); A.add('air_hose_hook', join(plate(q(140), q(140), q(8), r=8), pipe([(0, 0, 0), (0, 0, q(120)), (q(50), 0, q(120))], q(16)), *[hx(10, 6).translate((x * q(48), y * q(48), q(8))) for x in (1, -1) for y in (1, -1)]), 'galvanised', M); a = np.linspace(0, 2 * pi * 7, 260); A.add('air_hose_coil', pipe(np.c_[-q(190) + (q(205) + 3 * np.sin(a * .37)) * np.cos(a), (q(205) + 4 * np.cos(a * .29)) * np.sin(a), q(28) + a / 2 / pi * q(14)], q(13), r=0), 'cable_orange', M)
    # hoist over the floor hatch, pad eyes
    eyes = [(.44, 8), (.40, -24), (.30, 30), (.80, 14), (.90, 14)]; pe = join(plate(q(180), q(130), q(16), r=10), lug(q(110), q(24), q(42)).translate((0, 0, q(15)))); A.add('pad_eye', pe, 'paint_yellow', [skin(t, p_, 0, True) for t, p_ in eyes], why='for a chain hoist: a caliper is 210 kg, a stretching tool 60'); A.add('pad_eye_screw', hx(16, 12), 'bolt_zinc', [skin(t, p_, q(16), True) @ T(x * q(68), y * q(46), 0) for t, p_ in eyes for x in (1, -1) for y in (1, -1)]); [A.add('pad_eye_text', wrap(text('WLL 0.5 t', q(34), 1.2), t, p_, True, 0, (0, -q(110))), 'marking_white') for t, p_ in eyes]
    p = (skin(.40, -24, 0, True) @ np.array([0, 0, q(82), 1]))[:3]; zb = p[2] - q(330); h_ = skin(.40, -24, 0, True)[:3, 1] * [1, 1, 0]; h_ /= np.linalg.norm(h_); A.add('chain_hoist_hook', pipe(bends([p + h_ * q(-30) + [0, 0, -q(14)], p + h_ * q(-30) + [0, 0, q(4)], p + h_ * q(30) + [0, 0, q(4)], p + h_ * q(30) + [0, 0, -q(60)], p + [0, 0, -q(120)], p + [0, 0, -q(236)]], q(12)), q(18), r=0), 'paint_red'); B0 = T(p[0], p[1], zb); A.add('chain_hoist_body', join(cyl(q(190), q(110), 8, n=40).rotate((90, 0, 0)).translate((0, q(55), 0)), box(q(90), q(150), q(200), 10), *[cyl(q(24), q(170), 2, n=14).rotate((90, 0, 0)).translate((q(70) * math.cos(a), q(85), q(70) * math.sin(a))) for a in (.6, 2.2, 3.9, 5.4)]), 'paint_red', B0, why='half a tonne, stays here for the brake work'); zh = FLOOR + q(620)
    link = lambda d: torus(q(24), q(7), 12).scale((1, 1, 1)); zz = np.arange(zh + q(40), zb - q(90), q(19)); A.add('hoist_chain', link(0).rotate((90, 0, 0)), 'galvanised', [T(p[0] + q(30), p[1], z) @ RZ(90 * (i % 2)) for i, z in enumerate(zz)]); hz = np.arange(zh - q(200), zb - q(60), q(19)); A.add('hoist_hand_chain', link(0).rotate((90, 0, 0)), 'galvanised', [T(p[0] - q(60) + s * q(80), p[1] + q(70), z) @ RZ(90 * (i % 2)) for s in (0, 1) for i, z in enumerate(hz)]); A.add('hoist_load_hook', join(cyl(q(50), q(70), 6, n=20).translate((0, 0, -q(20))), pipe(np.c_[q(26) * np.sin(np.linspace(0, 4.4, 14)), 0 * np.linspace(0, 1, 14), -q(46) + q(26) * np.cos(np.linspace(0, 4.4, 14))], q(16), r=0)), 'paint_orange', T(p[0] + q(30), p[1], zh))
    # what the foundry left: chaplets that held the core, ground flush, and vents of the core with their plugs
    ch = [(t, p_ + (8 if k % 2 else -8)) for k, t in enumerate((.13, .24, .36, .62, .74, .86)) for p_ in (45, 135, -45, -135)]; A.add('chaplet', cyl(q(46), q(5), 1.5, n=24).translate((0, 0, -q(2.4))), 'cast_paint_grey', [skin(t, p_, 0, i) for t, p_ in ch for i in (True, False)], why='steel pins that held the core in the mould; they stay in the wall and are ground nearly flush')
    vt = [(.30, 98), (.30, -98), (.66, 84), (.66, -112)]; A.add('core_vent_boss', cyl(q(150), q(32), 8, n=40, d2=q(128)).translate((0, 0, -q(8))), 'cast_paint_grey', [skin(t, p_) for t, p_ in vt]); A.add('core_vent_plug', cut(join(_hexbar(q(75), q(24)), cyl(q(92), q(5), 1, n=28)), _hexbar(q(30), q(40)).translate((0, 0, q(12)))), 'galvanised', [skin(t, p_, q(24)) for t, p_ in vt], why='gas of the core left here; closed with an M56 plug')
    # stencils
    for w, t, p_, sz, i, rot in (('MAX 4 PERSONS', .17, 28, 60, True, 90), ('TURN 45 t', .035, 22, 70, False, -90), ('TURN 45 t', .035, -22, 70, False, -90), ('TURN 45 t', .82, 40, 70, False, 90), ('TURN 45 t', .82, -40, 70, False, 90), ('NOSE  UP', .30, 112, 80, True, 180), ('AIR 7 bar', .19, -84, 46, True, 0), ('SENSORS', .19, 84, 46, True, 180), ('2', .60, 146, 260, True, 180), ('1', .20, 118, 260, True, 180), ('CORE 1 / A01', .72, 111, 70, True, 180)): A.add('stencil', wrap(text(w, q(sz), 1.2), t, p_, i, rot), 'marking_white', why='the four cast eyes turn the bare casting in the foundry and on the borer, 165 t on four of 45 t; the finished head never hangs on them' if w[:4] == 'TURN' else '')
    # the two things that watch the iron, where our sum says it works hardest
    for t, p_ in ((.545, 161), (.475, 199)): M = skin(t, p_, 0, True); A.add('strain_gauge_cover', join(box(q(120), q(90), q(26), 5).translate((0, 0, q(13))), cyl(q(16), q(24), 1, n=12).rotate((0, 90, 0)).translate((q(58), 0, q(13)))), 'plastic_white', M, why='strain gauges beside the foot of the bulkhead: here the sum reads 176 MPa in the worst gust')
    for t, p_ in ((.93, 60), (.05, 100)): M = skin(t, p_); A.add('accelerometer', join(_hexbar(q(38), q(16)), cyl(q(34), q(44), 3, n=20).translate((0, 0, q(14))), pipe([(0, 0, q(56)), (0, 0, q(90)), (-q(60), 0, q(110)), (-q(130), 0, q(70))], q(7), r=q(20))), 'stainless', M)
    for t, p_ in ((.36, 0), (.76, 28)): M = skin(t, p_, 0, True); A.add('smoke_detector', join(cyl(q(110), q(24), 3, n=32), cyl(q(90), q(26), 8, n=32).translate((0, 0, q(22)))), 'plastic_white', M); A.add('smoke_detector_lamp', cyl(q(7), q(5), 1, n=10), 'lamp_red', M @ T(q(28), 0, q(47)))

def dirt(A):
    """grease on the teeth where the pinions walk, lining dust on the disc"""
    P = 360 / Y.gear_z; rr = Y.gear_od / 2 - 1.2 * Y.gear_m; rng = np.random.default_rng(3); k = sorted({int(round(a / P - .5)) % Y.gear_z for a in DRV for a in (a + d * P for d in range(-7, 8))} | {int(x) for x in rng.integers(0, Y.gear_z, 60)})
    g = [hull([(rr - 1, y * q(12), z) for y in (1, -1) for z in (0, h)] + [(rr + w, y * q(9), z) for y in (1, -1) for z in (q(6), h - q(9))]) for h, w in ((q(238), q(9)), (q(170), q(14)), (q(96), q(7)))]
    for j, s_ in enumerate(g): A.add('root_grease', s_, 'grease', [RZ((i + .5) * P) @ T(0, 0, Y.disc_z[1] + q(8) + (j * q(23))) for i in k[j::3]], why='grease the pinions pushed down into the tooth roots')
    A.add('grease_collar', join(torus(2 * (Y.outer_ring_r[0] + q(29)), q(11), 180).translate((0, 0, Y.disc_z[1] + Y.ring_z[1] - Y.ring_z[0] + q(4)))), 'grease', why='fresh grease that came past the lip: a sign that there is enough in the races')
    for n, z0, z1 in (('upper', Y.disc_z[1], Y.disc_z[1] + .5), ('lower', -.5, 0)):
        A.add('disc_wear_band_' + n, lathe([(q(2418), z0), (q(2552), z0), (q(2552), z1), (q(2418), z1)], 180), 'ground', why='polished by the pads'); A.add('brake_dust_' + n, join(lathe([(q(2553), z0), (q(2566), z0), (q(2566), z1), (q(2553), z1)], 180), *[extrude(sector(q(2566), q(2566 + 40 + 60 * abs(math.sin(7 * i)))if True else 0, 15 * i + 7.5 - 4.4, 15 * i + 7.5 + 4.4, 8), .5).translate((0, 0, z0)) for i in range(24)]) if n == 'lower' else lathe([(q(2553), z0), (q(2568), z0), (q(2568), z1), (q(2553), z1)], 180), 'cast_raw', why='lining dust thrown outwards')
    A.add('gutter_dust', extrude(poly([(-q(200), -q(20)), (-q(120), q(22)), (-q(30), q(12)), (q(40), q(25)), (q(150), q(14)), (q(210), -q(16)), (q(60), -q(26)), (-q(90), -q(24))]), q(6), 2), 'cast_raw', [rz(a, RC + (Y.caliper_r[1] - Y.caliper_r[0]) / 2 + q(30), Y.caliper_z[0] - q(64)) @ RZ(90) for a in CAL[::2]])

CAST = 'bedplate_casting'
# who gives way to whom, in this order: the first is bored, coped or notched for the others, as the shop would do it
GIVES = [(l, w.split()) for l, w in (
    ('elbow_handrail_post', 'elbow_handrail elbow_kneerail bedplate_casting'), ('elbow_handrail_foot', 'elbow_handrail_post bedplate_casting elbow_tread_cheek elbow_tread_foot'), ('elbow_grab_stile', CAST), ('hatch_rail_post', 'hatch_rail_top hatch_rail_knee'), ('hatch_rail_toe', 'hatch_rail_post'), ('hatch_rail_foot', 'hatch_rail_post'),
    ('elbow_tread', 'bedplate_casting'), ('elbow_tread_cheek', 'bedplate_casting elbow_tread elbow_tread_cheek'), ('elbow_tread_foot', 'elbow_tread_cheek elbow_tread_foot'), ('strain_gauge_cover', CAST), ('stencil', 'chaplet'), ('bulkhead_ladder', 'bedplate_casting elbow_tread elbow_tread_cheek'), ('bulkhead_grab_rail', CAST),
    ('elbow_lamp_body', CAST), ('elbow_lamp_clip', 'elbow_lamp elbow_lamp_body'), ('lamp_conduit_clamp', CAST), ('emergency_lamp', 'emergency_lamp_lens bedplate_casting'), ('socket_panel', CAST), ('smoke_detector', CAST), ('air_hose_coil', 'air_hose_hook'), ('air_tap', 'air_line'), ('air_line_clamp', 'bedplate_casting'), ('accelerometer', CAST),
    ('sensor_tray_stay', CAST), ('sensor_tray_rung', 'sensor_tray_stay sensor_tray_side sensor_cable'), ('bulkhead_sleeve', 'sensor_cable'), ('pad_eye', 'pad_eye_screw bedplate_casting'), ('chain_hoist_body', 'hoist_chain hoist_hand_chain chain_hoist_hook'), ('hoist_load_hook', 'hoist_chain'),
    ('hub_feed_tray_stay', CAST), ('hub_feed_tray_rung', 'hub_feed_tray_side hub_feed_tray_stay hub_feed_cable'), ('hub_feed_tie', 'hub_feed_tray_side hub_feed_cable'), ('hub_feed_gland', 'hub_feed_cable'), ('hub_feed_box_stay', CAST), ('hub_feed_box', 'hub_feed_gland hub_feed_box_stay'), ('top_hatch_edge_trim', 'top_hatch_ring'), ('top_hatch_grid', 'top_hatch_edge_trim top_hatch_ring top_hatch_screw'),
    ('door_hinge', 'door_frame_stud door_hinge_pin'), ('door_hinge_leaf', 'door_hinge_pin door_hinge_screw'), ('door_frame', 'door_frame_stud'), ('door_frame_skirt', 'bedplate_casting door_step'), ('elbow_door', 'door_louvre door_hinge_screw door_handle'), ('door_seal', 'door_hinge'), ('door_step', 'door_frame door_seal bedplate_casting door_frame_stud'),
    ('elbow_floor_middle_beam', 'elbow_floor_beam'), ('elbow_floor_cross_beam', 'elbow_floor_beam floor_panel_screw'), ('elbow_floor_beam', 'floor_panel_screw'), ('elbow_floor_panel', 'floor_panel_screw elbow_grab_stile floor_hatch_hinge'), ('floor_hatch_frame', 'floor_hatch_hinge ladder_hook'), ('floor_hatch_lid', 'floor_hatch_hinge'), ('floor_foot', 'grease_line_comb yaw_grease_line caliper_screw'),
    ('loom_roller_fork', 'loom_guide_roller loom_guide_ring'), ('loom_guide_arm', 'loom_guide_ring'),
    ('twist_pinion_bracket', 'twist_pinion_shaft bracket_screw twist_sensor_cable'), ('lubricating_pinion_bracket', 'lubricating_pinion_shaft bracket_screw lubricator_hose'), ('lubricator_swivel', 'lubricator_hose'), ('twist_sensor', 'twist_sensor_cable'), ('grease_line_comb', 'yaw_grease_line'), ('race_grease_fitting', 'yaw_grease_line'), ('grease_distributor', 'yaw_grease_line'), ('distributor_bracket', 'distributor_screw bedplate_casting'), ('cartridge_bracket', 'bedplate_casting bracket_foot_screw cartridge_strap grease_cartridge'), ('cartridge_pump', 'lubricator_hose'),
    ('drive_eccentric_ring', 'drive_flange_screw'), ('drive_flange', 'drive_flange_screw'), ('drive_stage_*', 'drive_stage_screw drive_lifting_eye oil_level_tube oil_drain_valve oil_fill_plug drive_data_plate drive_joint_ring oil_sight_glass'), ('drive_joint_ring', 'drive_stage_screw drive_lifting_eye oil_level_tube'), ('drive_fan', 'drive_motor'), ('drive_terminal_box', 'drive_motor terminal_box_screw'), ('drive_gland', 'drive_cable_drop'), ('drive_motor', 'drive_cowl_screw'), ('drive_fan_cowl', 'drive_cowl_screw'), ('drive_brake_housing', 'drive_brake_lever'), ('drive_index_mark', 'drive_eccentric_ring drive_flange'),
    ('drive_tray_loop', 'drive_tray_wire'), ('drive_tray_bracket', 'bedplate_casting drive_tray_wire'), ('yaw_supply_gland', 'drive_supply_cable'), ('yaw_supply_box', 'yaw_supply_gland bedplate_casting twist_sensor_cable drive_cable_drop'),
    ('hose_ferrule', 'brake_pressure_hose brake_return_hose'), ('ring_main_tee', 'brake_pressure_hose brake_return_hose brake_supply_pipe'), ('brake_ring_main_*', 'brake_supply_pipe'), ('caliper_piston', 'caliper_piston_seal'), ('caliper_*_half', 'caliper_piston_seal hose_ferrule brake_pressure_hose brake_return_hose caliper_cap_screw'), ('caliper_dust_gutter', 'caliper_lower_half caliper_cap_screw'), ('dust_gutter_strap', 'caliper_dust_gutter caliper_lower_half'), ('caliper_hanger_block', 'brake_pressure_hose brake_return_hose'),
    ('wall_cable_clip', 'drive_cable_drop bedplate_casting'), ('riser_stub', CAST), ('data_plate_post', CAST), ('drain_boss', 'drain_hose'), ('drain_hose_clip', 'bedplate_casting drain_hose'), ('wall_gland', 'brake_supply_pipe'),
    (CAST, 'top_hatch_screw bracket_screw door_frame_stud drain_boss core_vent_boss casting_letters casting_letters_small wall_gland pad_eye_screw chaplet elbow_tread_foot'),
    ('bedplate_topcoat', '*'))]
class Crop:
    """a big solid that hands out only the piece round a box; pieces are cut in halves that overlap and are kept"""
    def __init__(s, m): s.m, s.kept, s.box = m.as_original(), {}, np.array(m.bounding_box())
    def get(s, b):
        lo, hi, m, key = s.box[:3].copy(), s.box[3:].copy(), s.m, ''
        while True:
            z = hi - lo; k = int(np.argmax(z)); h = z[k] * .6
            if z[k] < 700 or m.num_tri() < 300: return m
            if b[k + 3] <= lo[k] + h - 5: hi[k] = lo[k] + h; key += '0'; n, o = -1., -hi[k]
            elif b[k] >= hi[k] - h + 5: lo[k] = hi[k] - h; key += '1'; n, o = 1., lo[k]
            else: return m
            if key not in s.kept: s.kept[key] = m.trim_by_plane(tuple(n * np.eye(3)[k]), o)
            m = s.kept[key]
class Cells:
    """which cells of 60 mm the skin of a big solid runs through: tells in no time whether a box can touch it"""
    def __init__(s, m, d=60.):
        x = m.refine_to_length(d * .9).to_mesh(); v = np.asarray(x.vert_properties)[:, :3]; s.o, s.d = v.min(0) - 2 * d, d; k = np.floor((v - s.o) / d).astype(int); s.n = k.max(0) + 3; g = np.zeros(s.n + 1, np.int32); g[tuple((k + 1).T)] = 1; s.g = g.cumsum(0).cumsum(1).cumsum(2)
    def near(s, b):
        a, c = [np.clip(np.floor((x - s.o) / s.d).astype(int) + e, 0, s.n - 1) for x, e in ((b[:3], -1), (b[3:], 2))]; g = s.g; i, j, k = a; l, m, n = np.maximum(c, a); return g[l, m, n] - g[i, m, n] - g[l, j, n] - g[l, m, k] + g[i, j, n] + g[i, m, k] + g[l, j, k] - g[i, j, k] > 0
def fitted(A):
    """every part is bored, notched or cut to the parts it meets (GIVES), once for each place where it meets them differently"""
    import fnmatch
    def corners(p): b = np.array(p['solid'].bounding_box()).reshape(2, 3); return np.array([[b[i, 0], b[j, 1], b[k, 2], 1] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
    def boxes(p): q_ = np.einsum('ij,akj->aik', corners(p), np.array(p['at']))[..., :3]; return np.concatenate([q_.min(1), q_.max(1)], 1)
    hit = lambda n, w: any(fnmatch.fnmatch(n, x) for x in w)
    whole = {}
    for lose, win in GIVES:
        if lose == 'bedplate_topcoat': W = [p for p in A.parts if p['name'] not in (lose, CAST) and p['mat'] not in ('grease', 'oil', 'weld')]
        else: W = [p for p in A.parts if hit(p['name'], win)]
        if not W: continue
        Wb = [boxes(p) for p in W]; own = {id(p): i for i, p in enumerate(W)}; out = []
        for p in A.parts:
            if not fnmatch.fnmatch(p['name'], lose) or (lose == 'drive_stage_*' and p['name'] == 'drive_stage_screw'): out.append(p); continue
            big = p['solid'].num_tri() > 50000; same = {}; mine = Cells(p['solid']) if big else None
            for a, bx in zip(p['at'], boxes(p)):
                near = []
                for i, (o, b) in enumerate(zip(W, Wb)):
                    if o is p or (o['name'] == p['name'] and own.get(id(p), 1e9) <= i): continue
                    for k in np.flatnonzero((b[:, :3] < bx[3:] - .2).all(1) & (b[:, 3:] > bx[:3] + .2).all(1)):
                        body = o['solid']
                        if big and not mine.near(b[k]): continue
                        if body.num_tri() > 50000:
                            if id(body) not in whole: whole[id(body)] = Crop(body)
                            body = whole[id(body)].get(bx)
                        near.append((o, np.linalg.inv(a) @ o['at'][k], body))
                key = tuple(sorted((id(o), m.round(1).tobytes()) for o, m, _ in near)); same.setdefault(key, (near, []))[1].append(a)
            keep = []
            for near, at in same.values():
                n = cut(p['solid'], *[mv(o, m) for _, m, o in near]) if near else p['solid']
                if big and __import__('os').environ.get('SAY'): print(lose, len(near), 'cutters')
                if near and p['solid'].volume() - n.volume() > 15: d = n.decompose(); v = max([x.volume() for x in d] + [0]); d = [x for x in d if x.volume() > .02 * v]; out.append({**p, 'solid': join(d).as_original(), 'at': at}) if d else None
                else: keep += at
            if keep: out.append({**p, 'at': keep})
        A.parts = out
    return A

def build():
    A = Asm('bedplate', F.NAC); casting(A); tail_lugs(A); yaw_ring(A); drives(A); brakes(A); grease(A); floor(A); door(A); inside(A); walls(A); outside(A); hydraulics(A); fitted(A); dirt(A); return A
