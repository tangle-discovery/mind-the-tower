"""Spinner: glass sandwich shell in six panels and a nose cap, on a frame of welded tube bolted to the hub. Rotor frame.
Shell, seams and hoops lie where machine/parts/hub.py has them. The struts do not: there they stand nearly parallel and bend. analysis/rotor/spinner_frame.py works out what the frame carries."""
from hub import *
t_ = 2 * spin_skin + spin_core                                                 # the whole wall
R_open = root_od / 2 + 90 * s                                                 # blade opening
x_nose = -4700 * s; lid_r, hatch_r = 430 * s, 380 * s                         # the nose cap starts in front of x_nose; hatch lid and its opening
seam_h, seam_t = 96 * s, 9 * max(s, .6)                                       # flange along each seam, height and thickness
tube_d, tube_t, strut_d, strut_t = 168.3 * s, 5 * max(s, .6), 76.1 * s, 6.3 * max(s, .6)
x_hoop = (-3500 * s, 2950 * s); foot_x = (-2850 * s, 2350 * s); foot_y = (300 * s, 300 * s); node_deg = (12, 36); strut_pinned = True; mounts = (24, 36)      # two struts from each foot, spread like a V, a pin in a rubber bush at each end. Parallel struts bend with every turn
foot_d, foot_t, foot_bolt, foot_c, pin_h = 230 * s, 20 * s, 20, 176 * s, 75 * s            # pin_h: middle of the strut pins above the casting
def inner_r(x): return (spin_R - t_) * math.sqrt(max(0, 1 - (x / (spin_front - t_)) ** 2)) if x < 0 else (spin_R - t_) * (1 - .015 * x / spin_back)
def lean(x): return math.atan((inner_r(x + 5) - inner_r(x - 5)) / 10)              # how the shell's inside slopes towards the shaft at x
stand = 40 * s                                                                # clear gap between tube and shell, square to the shell: 24 of pad and shoe, 16 for the clamps
def frame_r(x): return inner_r(x) - (tube_d / 2 + stand) / math.cos(lean(x))
hoop_r = (frame_r(x_hoop[0]), frame_r(x_hoop[1]))
def rib_line(n=21): xf, xb = x_hoop; return [(x, frame_r(x) - 20 * s * math.sin(math.pi * (x - xf) / (xb - xf))) for x in np.linspace(xf, xb, n)]
def struts():
    """End points of the struts: (foot on the casting, node on the hoop, which hoop)."""
    o = []
    for k in range(3):
        Q = rot('x', math.radians(60 + 120 * k))
        for h in (0, 1):
            for sg, dg in ((-1, node_deg[1]), (-1, node_deg[0]), (1, node_deg[0]), (1, node_deg[1])): y, yf = hoop_r[h] * math.sin(sg * math.radians(dg)), sg * foot_y[h]; o.append((Q @ np.array([foot_x[h], yf, math.sqrt(ball_R ** 2 - foot_x[h] ** 2 - yf ** 2)]), Q @ np.array([x_hoop[h], y, math.sqrt(hoop_r[h] ** 2 - y * y)]), h))
    return o
def prof(dr, n=22):
    """Half profile (x, r): blunt nose ellipse in front, straight barrel behind the blade axis."""
    a = np.linspace(0, math.pi / 2, n); f = [(-(spin_front - dr) * math.cos(t), (spin_R - dr) * math.sin(t)) for t in a]
    return f + [(spin_back, (spin_R - dr) * 0.985)]
def band(d0, d1):
    """The shell between two depths under the outer face, turned about the shaft."""
    o, i = prof(d0), prof(d1)
    e = lambda q, k: bd.Edge.make_spline([bd.Vector(x, 0, r) for x, r in q[:-1]], tangents=[bd.Vector(0, 0, 1), bd.Vector(1, 0, 0)]) if k == 0 else bd.Edge.make_line(bd.Vector(q[-2][0], 0, q[-2][1]), bd.Vector(q[-1][0], 0, q[-1][1]))
    w = bd.Wire([e(o, 0), e(o, 1), bd.Edge.make_line(bd.Vector(o[-1][0], 0, o[-1][1]), bd.Vector(i[-1][0], 0, i[-1][1])), e(i, 1), e(i, 0), bd.Edge.make_line(bd.Vector(i[0][0], 0, i[0][1]), bd.Vector(o[0][0], 0, o[0][1]))])
    return bd.Solid.revolve(bd.Face(w), 360, bd.Axis.X)
def slab(x0, x1, y0, y1, z0, z1): return bd.Solid.make_box(x1 - x0, y1 - y0, z1 - z0, bd.Plane((x0, y0, z0)))
def bore(k, r=None): return place(cyl(r or R_open, 1500 * s, spin_R + 900 * s), k)
def shell_spin():
    """The whole shell as one skin, blade openings and hatch cut: for the page and for printing."""
    b = band(0, t_)
    for k in range(3): b = b - bore(k)
    return one(b - turned([(0, -2 * spin_front), (hatch_r, -2 * spin_front), (hatch_r, 0), (0, 0)], 'x'))
def wedge(a0, a1):
    q = np.radians([a0, (a0 + a1) / 2, a1]); return bd.Solid.extrude(bd.Face(bd.Wire.make_polygon([bd.Vector(-3 * spin_R, 0, 0)] + [bd.Vector(-3 * spin_R, -3 * spin_R * math.sin(a), 3 * spin_R * math.cos(a)) for a in q], close=True)), bd.Vector(6 * spin_R, 0, 0))
def turn(sol, a): return bd.Rot(a, 0, 0) * sol
def panel(j=0):
    """One of six: from the middle of a blade opening to the middle of the gap, with a bolting flange along each seam and round the nose. j = 1 is its mirror image."""
    skin = band(0, t_) & slab(x_nose + 2, 2 * spin_R, -2 * spin_R, 2 * spin_R, -2 * spin_R, 2 * spin_R); rim_ = band(t_ - 1, t_ + seam_h) & slab(x_nose + 2, 2 * spin_R, -2 * spin_R, 2 * spin_R, -2 * spin_R, 2 * spin_R)
    w = wedge(0, 60); g = 1.5                                                  # 1.5 mm of seal on each side of a seam
    cutw = lambda q: one(one(q & w) - slab(-3 * spin_R, 3 * spin_R, -g, 3 * spin_R, -3 * spin_R, 3 * spin_R) - turn(slab(-3 * spin_R, 3 * spin_R, -3 * spin_R, g, -3 * spin_R, 3 * spin_R), 60))
    f0 = one(rim_ & slab(-3 * spin_R, 3 * spin_R, -g - seam_t, -g, 0, 3 * spin_R)); f1 = one(rim_ & turn(slab(-3 * spin_R, 3 * spin_R, g, g + seam_t, 0, 3 * spin_R), 60)); nose = one(cutw(rim_) & slab(x_nose + 2, x_nose + 2 + seam_t, -3 * spin_R, 3 * spin_R, -3 * spin_R, 3 * spin_R))
    b = one(cutw(skin).fuse(f0, f1, nose)); b = one(b - bore(0) - bore(1))
    if b.volume < 1 or not b.is_valid: raise RuntimeError('spinner: the panel came out broken')
    return b if j == 0 else b.mirror(bd.Plane.XZ)
def nose_cap():
    r_ = inner_r(x_nose); b = band(0, t_) & slab(-2 * spin_R, x_nose - 2, -2 * spin_R, 2 * spin_R, -2 * spin_R, 2 * spin_R); b = one(b).fuse(turned([(r_ - seam_h, x_nose - 2 - seam_t), (r_ + t_ * .4, x_nose - 2 - seam_t), (r_ + t_ * .4, x_nose - 2), (r_ - seam_h, x_nose - 2)], 'x'))
    x1 = -(spin_front - t_) * math.sqrt(1 - (lid_r / (spin_R - t_)) ** 2); rim_ = turned([(hatch_r, x1 - t_ * .5), (hatch_r + 12 * s, x1 - t_ * .5), (hatch_r + 12 * s, x1 + 30 * s), (hatch_r, x1 + 30 * s)], 'x')
    return one(one(b).fuse(rim_) - turned([(0, -2 * spin_front), (hatch_r, -2 * spin_front), (hatch_r, 0), (0, 0)], 'x'))
def hatch():
    """The lid: a dished laminate disc that lies on the shell round the opening, held by twelve screws M10 that turn from inside and outside."""
    a = np.linspace(0, lid_r, 7); f = lambda r, d: -(spin_front + d) * math.sqrt(1 - (r / (spin_R + d)) ** 2)
    return turned([(r, f(r, 14 * s)) for r in a] + [(r, f(r, 3 * s)) for r in a[::-1]], 'x')
def seam_places():
    """Every M12 that holds the panels together: one each 290 mm along six seams, less the blade openings, and 72 round the nose. A 4 by 4 matrix each, screw along z."""
    q = np.array(prof(t_ + seam_h * .55, 400)); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; at = np.arange(0, l[-1], 290 * s); pts = [(np.interp(v, l, q[:, 0]), np.interp(v, l, q[:, 1])) for v in at]; o = []
    for az in (0, 60):
        ok = [(x, r) for x, r in pts if x_nose + 60 * s < x < spin_back - 40 * s and (az or abs(x + math.tan(cone) * r) > R_open + 50 * s)]
        for k in range(3): Q = rot('x', math.radians(az + 120 * k)); o += [M4(Q @ rot('x', math.pi / 2), Q @ np.array([x, 0, r])) for x, r in ok]
    r_ = inner_r(x_nose) - 60 * s; return o + [M4(rot('x', a) @ rot('y', math.pi / 2), (x_nose, -r_ * math.sin(a), r_ * math.cos(a))) for a in np.arange(72) * math.pi / 36]
def seam_screws(): return len(seam_places())
def mount_places():
    """Where the sixty mounts sit: z out through the shell, zero under the pad's shoe."""
    o = []
    for h, m in enumerate(mounts):
        x = x_hoop[h]; th = lean(x); n = np.array([-math.sin(th), 0, math.cos(th)]); t = np.array([math.cos(th), 0, math.sin(th)]); R = np.array([t, np.cross(n, t), n]).T; gap = tube_d / 2 + stand - 24 * s
        for i in range(m): Q = rot('x', 2 * math.pi * (i + .5) / m); o.append(M4(Q @ R, Q @ (np.array([x, 0, hoop_r[h]]) + n * gap)))
    return o
def page_frame():
    """The same frame with few triangles."""
    o = []
    for h in (0, 1): a = np.linspace(0, 2 * math.pi, 49); o.append(pipe(np.c_[np.full(49, x_hoop[h]), -hoop_r[h] * np.sin(a), hoop_r[h] * np.cos(a)], tube_d / 2, 8))
    r0 = np.array([(x, 0, r) for x, r in rib_line(9)]); o += [moved(pipe(r0, tube_d / 2, 8), M4(rot('x', math.radians(60 + 120 * k)))) for k in range(3)]
    def rod_(q0, q1, r, n=8, ends=(True, True)): z = (q1 - q0) / np.linalg.norm(q1 - q0); x = np.cross(z, [.31, .87, .39]); x /= np.linalg.norm(x); return moved(rod(r, 0, np.linalg.norm(q1 - q0), n, ends), M4(np.array([x, np.cross(z, x), z]).T, q0))
    for i, (a, b, h) in enumerate(struts()):
        n = a / np.linalg.norm(a); p = a + n * pin_h; e = (b - p) / np.linalg.norm(b - p); ax = np.cross(n, e); ax /= np.linalg.norm(ax); up = np.cross(b - np.array([b[0], 0, 0]), [1., 0, 0]); up /= np.linalg.norm(up)
        if i % 2 == 0: o.append(rod_(a - n * 6 * s, a + n * foot_t, foot_d / 2, 16, (False, True)))
        o += [rod_(p, b - e * tube_d / 2, strut_d / 2, 8, (False, False)), rod_(p - ax * 48 * s, p + ax * 48 * s, 38 * s, 8), rod_(b - up * 60 * s, b + up * 60 * s, tube_d / 2 + 14 * s, 10)]
    return cat(*o)
def page_mount(): g = 24 * s; return cat(box(-45 * s, 45 * s, -35 * s, 35 * s, -30 * s, 8 * s), box(-60 * s, 60 * s, -55 * s, 55 * s, 8 * s, g))
def page_mount_head(): g = 24 * s + t_; return cat(rod(20, g - 1, g + 3, 10, (False, True)), rod(10, g + 3, g + 11, 6, (False, True), False))
def page_seam(): return cat(rod(6, -26, 22, 6, (True, False)), rod(10.5, seam_t + 1, seam_t + 9, 6, (False, True), False), rod(10.5, -seam_t - 12, -seam_t - 1, 6, (True, False), False))
def tube_along(pts, d):
    v = [bd.Vector(*map(float, q)) for q in pts]; e = bd.Edge.make_line(*v) if len(v) == 2 else bd.Edge.make_spline(v); return bd.Solid.sweep(bd.Face(bd.Wire(bd.Edge.make_circle(d / 2, bd.Plane(v[0], z_dir=e.tangent_at(0))))), bd.Wire(e))
def frame():
    """Two hoops, three ribs, 24 struts on twelve feet. Tubes are hollow, clamps are drawn as one ring."""
    tor = lambda h, r: bd.Solid.make_torus(hoop_r[h], r, bd.Plane((x_hoop[h], 0, 0), z_dir=(1, 0, 0))); o = [one(tor(h, tube_d / 2) - tor(h, tube_d / 2 - tube_t)) for h in (0, 1)]
    r0 = [(x, 0, r) for x, r in rib_line(9)]; rib = one(tube_along(r0, tube_d) - tube_along(r0, tube_d - 2 * tube_t)); o += [turn(rib, 60 + 120 * k) for k in range(3)]
    for i, (a, b, h) in enumerate(struts()):
        n = a / np.linalg.norm(a); p = a + n * pin_h; e = (b - p) / np.linalg.norm(b - p); ax = np.cross(n, e); ax /= np.linalg.norm(ax); up = np.cross(b - np.array([b[0], 0, 0]), [1., 0, 0]); up /= np.linalg.norm(up); u = b - e * (tube_d / 2 + 60 * s)
        rod_ = lambda q0, q1, r: bd.Solid.make_cylinder(r, float(np.linalg.norm(q1 - q0)), bd.Plane(tuple(q0), z_dir=tuple((q1 - q0) / np.linalg.norm(q1 - q0))))
        if i % 2 == 0: o.append(rod_(a, a + n * foot_t, foot_d / 2))                                                     # one foot for two struts
        o += [one(rod_(p + e * 38 * s, u - e * 38 * s, strut_d / 2) - rod_(p, u, strut_d / 2 - strut_t)), rod_(p - ax * 25 * s, p + ax * 25 * s, 40 * s), rod_(p - ax * 48 * s, p + ax * 48 * s, 15 * s), rod_(u - up * 25 * s, u + up * 25 * s, 40 * s), one(rod_(b - up * 60 * s, b + up * 60 * s, tube_d / 2 + 14 * s) - rod_(b - up * 61 * s, b + up * 61 * s, tube_d / 2 + .8 * s))]      # tube, eye and pin at the foot, eye at the hoop, split clamp
    return bd.Compound(o)
def frame_mass():
    a = lambda d, t: math.pi * (d - t) * t; hoops = sum(2 * math.pi * r for r in hoop_r); q = np.array(rib_line(60)); ribs = 3 * np.linalg.norm(np.diff(q, axis=0), axis=1).sum(); st = sum(np.linalg.norm(b - a_) for a_, b, _ in struts()) - len(struts()) * (pin_h + tube_d / 2)
    return ((hoops + ribs) * a(tube_d, tube_t) + st * a(strut_d, strut_t) + len(struts()) / 2 * math.pi / 4 * foot_d ** 2 * foot_t + len(struts()) * 2 * math.pi * (40 * s) ** 2 * 50 * s + len(struts()) * math.pi * (tube_d + 14 * s) * 14 * s * 120 * s * 1.4) * 7.85e-6
def mount():
    """One of sixty: steel shoe on the hoop, rubber pad, and a screw M12 through the shell with a broad washer outside. Local frame: z out through the shell, zero under the pad's shoe."""
    g = 24 * s; r = tube_d / 2; zc = -(stand - g) - r; ty = lambda q, w: bd.Solid.make_cylinder(q, w, bd.Plane((0, -w / 2, zc), z_dir=(0, 1, 0)))
    saddle = one(slab(-45 * s, 45 * s, -35 * s, 35 * s, -30 * s, 8 * s) - ty(r, 90 * s)); strap = one(one(ty(r + 4 * s, 40 * s) - ty(r, 50 * s)) - slab(-45 * s, 45 * s, -35 * s, 35 * s, -30 * s, 8 * s))
    return bd.Compound([one(saddle - cyl(7, -40 * s, 9 * s)), strap, one(slab(-60 * s, 60 * s, -55 * s, 55 * s, 8 * s, g) - cyl(7, 0, g + 1)), cyl(6, -12 * s, g + t_ + 8), cyl(20, g + t_, g + t_ + 3) - cyl(6, g, g + 60 * s)])
def shell_mass():
    """Glass skins, foam and seam flanges, kg."""
    v = shell_spin().volume; f = 6 * panel().volume + nose_cap().volume - v; return (v * (2 * spin_skin * 1940 + spin_core * 80) / t_ + f * 1940) * 1e-9
def mount_mass(): q = [v.volume for v in mount().solids()]; return (sum(q) - q[2]) * 7.85e-6 + q[2] * 1.2e-6
def collar():
    """Rolled edge round the blade opening that carries the brush seal, blade frame."""
    r = root_od / 2 + 90 * s; h = math.sqrt(max(1, spin_R ** 2 - r ** 2)) - root_R
    return tube(r + 6 * s, r - 6 * s, h - 60 * s, spin_R - root_R + 70 * s)
