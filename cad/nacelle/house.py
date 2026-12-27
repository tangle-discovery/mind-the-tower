"""Rear frame, floor, converter, transformer, cooling, crane, stairs, cover, roof deck, lightning rods. Nacelle frame."""
from layout import *
from gen import fm_add, xfm, prism_mesh


def ibeam(p, q_, h, b, tf, tw, fin='paint_marine', m=None):
    """I section between two points along x or y (mesh) and its mass per metre in steel"""
    m = m or Mesh(); p, q_ = np.array(p, float), np.array(q_, float); d = q_ - p; Lb = np.linalg.norm(d); ex = d / Lb
    ez = np.array([0, 0, 1.]) if abs(ex[2]) < .9 else np.array([1., 0, 0]); ey = np.cross(ez, ex)
    s = Mesh(); box_mesh(0, Lb, -b / 2, b / 2, h / 2 - tf, h / 2, fin, s); box_mesh(0, Lb, -b / 2, b / 2, -h / 2, -h / 2 + tf, fin, s); box_mesh(0, Lb, -tw / 2, tw / 2, -h / 2 + tf, h / 2 - tf, fin, s)
    A = np.stack([ex, ey, ez], 1)
    for f, LL in s.g.items(): m.g.setdefault(f, []).extend([(V @ A.T + p, N @ A.T, I) for V, N, I in LL])
    return m, (2 * b * tf + (h - 2 * tf) * tw) * Lb * 7.85e-6


def boxes(lst, fin, m=None):
    m = m or Mesh()
    for b in lst: box_mesh(*b[:6], b[6] if len(b) > 6 else fin, m)
    return m


def bshape(lst):
    return Compound(children=[Pos((a + b) / 2, (c + d) / 2, (e + f) / 2) * Box(b - a, d - c, f - e) for a, b, c, d, e, f, *_ in lst])


def section(x, k=48):
    """outline of the cover at station x: a circle round the generator that turns into a rounded box"""
    f = min(max((x - H.x0) / q(3200), 0), 1); f = f * f * (3 - 2 * f); r = H.r_front; zc0 = L.zs - x * math.tan(math.radians(L.tilt)) * (1 - f); 
    e = 2 + 5 * f; a = 2 * math.pi * np.arange(k) / k; c, s = np.cos(a), np.sin(a)
    hw = r * (1 - f) + H.w / 2 * f; hz = r * (1 - f) + (H.z1 - H.z0) / 2 * f; zc = zc0 * (1 - f) + (H.z1 + H.z0) / 2 * f
    tail = min(max((x - q(8200)) / (H.x1 - q(8200)), 0), 1); sh = 1 - .10 * tail ** 2
    return np.stack([hw * sh * np.sign(c) * np.abs(c) ** (2 / e), zc + hz * sh * np.sign(s) * np.abs(s) ** (2 / e)], 1)


def bend(pts, r, k=6):
    """pipe run with bends of radius r at the corners"""
    P_ = [np.array(p, float) for p in pts]; o = [P_[0]]
    for a, b, c in zip(P_, P_[1:], P_[2:]):
        u, w = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b); an = math.acos(max(-1, min(1, u @ w))); l_ = min(r / math.tan(an / 2), .45 * np.linalg.norm(a - b), .45 * np.linalg.norm(c - b)) if an < 3.1 else 0
        o += [b] if l_ == 0 else [(1 - s) ** 2 * (b + u * l_) + 2 * s * (1 - s) * b + s * s * (b + w * l_) for s in np.linspace(0, 1, k)]
    return [tuple(x) for x in o + [P_[-1]]]


def cover_mesh(xs, off, fin, k=48, flip=False, skip=None):
    m = Mesh(); V = []
    for x in xs:
        p = section(x, k); c = p.mean(0); d = p - c; d /= np.linalg.norm(d, axis=1, keepdims=True); p = p + d * off; V += [(x, *w) for w in p]
    I = []
    for i in range(len(xs) - 1):
        for j in range(k):
            a, b = i * k + j, i * k + (j + 1) % k
            if skip and skip((xs[i] + xs[i + 1]) / 2, j): continue
            t = [(a, b, a + k), (b, b + k, a + k)]; I += [(x, z, y) for x, y, z in t] if not flip else t
    m.add(V, I, fin); return m


def build(R_):
    ref = D['masses']['reference_items']; zf = H.z_floor; z1 = Y.z_top + P.t_base
    # ------------------------------------------------ rear frame
    m = Mesh(); w = 0; bm = []; hb = q(700)
    def beam(a, b, h, bb, tf, tw):
        nonlocal w; _, k = ibeam(a, b, h, bb, tf, tw, 'paint_marine', m); w += k; bm.append((a, b, h, bb, tf, tw))
    zb = z1 - hb / 2 + q(100)
    for s in (1, -1):
        beam((q(1500), s * q(3300), zb), (q(9200), s * q(3300), zb), hb, q(320), q(32), q(16))
        beam((q(-4300), s * q(4700), zb + q(180)), (q(9200), s * q(4700), zb + q(180)), q(340), q(260), q(18), q(11))
    for x in (4300, 5700, 7100, 9000): beam((q(x), -q(4700), zb + q(100)), (q(x), q(4700), zb + q(100)), q(480), q(220), q(20), q(12))
    for x in (-3900, -2200, 0, 1900):
        for s in (1, -1): beam((q(x), s * q(3000 if x < -1000 else 3750), zb + q(180)), (q(x), s * q(4700), zb + q(180)), q(340), q(200), q(18), q(11))
    def solid_beam(a, b, h, bb, tf, tw):
        a, b = np.array(a), np.array(b); Lb = np.linalg.norm(b - a); c = (a + b) / 2; al = abs((b - a)[0]) > 1
        s = Box(Lb, bb, h) - Pos(0, (bb + tw) / 4, 0) * Box(Lb, (bb - tw) / 2, h - 2 * tf) - Pos(0, -(bb + tw) / 4, 0) * Box(Lb, (bb - tw) / 2, h - 2 * tf)
        return Pos(*c) * (s if al else Rot(0, 0, 90) * s)
    RF = Compound(children=[solid_beam(*b) for b in bm])
    R_.part('rear_frame', 'Rear and side frame', RF, m, material='S355J2+N welded and rolled sections', process='welded', finish='paint_marine', located='two brackets on the bedplate skirt', held='32 bolts M36', access='from below through the floor hatch', ref=None, mass=w, note='reference puts frame, floor and small equipment in one platform item of 48.7 t')
    # floor: 5 mm chequer plate on stringers, open round the bedplate, hatch behind the tower
    t5 = q(6); hx0, hx1, hy = q(6900), q(9000), q(1250); fx0, fx1, fy = q(-4300), q(9300), q(4850); r_in = P.r0 + q(240)      # plates run up to the casting; each drive stands in its own round hole, so nobody steps into the gear
    FL = Pos((fx0 + fx1) / 2, 0, zf - t5 / 2) * Box(fx1 - fx0, 2 * fy, t5) - Pos(0, 0, zf) * Cylinder(r_in, q(60)) - Pos((fx0 - q(1490)) / 2, 0, zf) * Box(-q(1490) - fx0 + 2, 2 * math.sqrt(r_in ** 2 - q(1490) ** 2), q(60)) - Pos((hx0 + hx1) / 2, 0, zf) * Box(hx1 - hx0, 2 * hy, q(60))
    FL -= [Rot(0, 0, 360 * (i + .5) / Y.n) * Pos(Y.r_dr, 0, zf) * Cylinder(q(395), q(60)) for i in range(Y.n)]
    FL -= [Pos(x, 0, zf) * Box(q(5), 2 * fy - q(120), q(60)) - Pos(x, s_ * q(1900), zf) * Box(q(20), q(60), q(80)) for x in (q(4200), q(5700), q(7500)) for s_ in (1,)]
    fk = [x for x in FL.solids() if x.volume > 1e5]; FL = Compound(children=fk) if len(fk) > 1 else fk[0]; area = FL.volume / t5 * 1e-6
    R_.part('floor', 'Floor plates with drip edge', FL, mesh_of(FL, 'galvanised', 4, .15), material='S235 tear plate 6 mm on angle stringers', process='cut, galvanised', finish='galvanised', located='frame', held='clips', access='each panel lifts, 60 kg at most', mass=area * (6 * 7.85 * S + 14), kind='computed')
    R_.part('floor_hatch', 'Lifting hatch, two leaves', mesh=boxes([(hx0, hx1, -hy, -q(5), zf - q(30), zf + q(10)), (hx0, hx1, q(5), hy, zf - q(30), zf + q(10))], 'galvanised'), material='aluminium', dens='aluminium', process='welded', finish='galvanised', located='hinges', held='pins', access='crane above, 2.1 x 2.5 m clear', mass=190 * S ** 2, step=False, kind='assumed')
    # ------------------------------------------------ transformer
    tx, tw_, th, td = q(5550), q(3300), q(3000), q(1750); x0 = tx - td / 2
    tb = Mesh(); y0 = q(1150); boxl = [(x0, x0 + td, y0, y0 + tw_, zf + q(140), zf + q(2500))]; boxes(boxl, 'cast_paint', tb)
    finl = []
    for i in range(26):
        y = y0 + q(90) + i * (tw_ - q(180)) / 25
        for sd in (0, 1): a = x0 - q(230) if sd == 0 else x0 + td; finl.append((a, a + q(230), y - q(9), y + q(9), zf + q(350), zf + q(2250)))
    boxes(finl, 'cast_paint', tb); bush = [(tx - q(500) + i * q(500), y0 + q(700)) for i in range(3)]
    for bx, by in bush: fm_add(tb, xfm(zl([(0, 0), (q(110), 0), (q(110), q(40)), (q(60), q(60)), (q(95), q(110)), (q(55), q(130)), (q(90), q(190)), (q(50), q(215)), (q(80), q(270)), (q(35), q(300)), (q(35), q(420)), (0, q(420))], 'rubber', 16), T(bx * 1e-3, by * 1e-3, (zf + q(2500)) * 1e-3)))
    boxes([(x0 - q(60), x0 + td + q(60), y0 + q(200), y0 + q(400), zf, zf + q(140)), (x0 - q(60), x0 + td + q(60), y0 + tw_ - q(400), y0 + tw_ - q(200), zf, zf + q(140))], 'galvanised', tb)
    fm_add(tb, xfm(xl([(0, 0), (q(1500), 0), (q(1500), q(210)), (0, q(210))], 'cast_paint', 24), T((tx - q(750)) * 1e-3, (y0 + tw_ - q(700)) * 1e-3, (zf + q(3050)) * 1e-3)))
    R_.part('transformer', 'Step up transformer 17.5 MVA, 3.3 kV to 66 kV, ester filled', bshape(boxl + finl), tb, material='steel tank, copper windings, synthetic ester', process='bought', finish='cast_paint', located='frame rails', held='4 seismic clamps', access='rolls to the hatch on rails; goes down in one lift by a jack-up crane', ref=ref['transformer'], mass=ref['transformer'], kind='assumed', note='mass kept at the reference: 1.75 kg per kVA; settled by a maker\'s sheet for a 66 kV nacelle unit')
    # ------------------------------------------------ converter
    cab = Mesh(); cbs = []; n_c = 9; cwid, cdep, chei = q(800), q(1100), q(2300)
    for i in range(n_c):
        a = q(700) * 0 + q(3950) + i * q(0); 
    base = [(q(3950) + 0, 0)]
    cl = [(q(3300) + i * cwid, q(3300) + (i + 1) * cwid - q(8), -q(4520), -q(4520) + cdep, zf + q(100), zf + q(100) + chei) for i in range(7)]
    boxes(cl, 'cast_paint', cab)
    det = [(q(3250), q(3300) + 7 * cwid, -q(4520), -q(4520) + cdep, zf, zf + q(100), 'rubber')]
    for a, b, c, d, e, f in cl:
        det += [(b - q(90), b - q(60), d, d + q(35), e + q(1000), e + q(1250), 'machined'), (a + q(80), b - q(160), d, d + q(6), e + q(1750), f - q(150), 'rubber'), (a + q(60), b - q(60), d, d + q(12), e + q(60), e + q(300), 'galvanised'), (a + q(25), a + q(40), d, d + q(16), e + q(100), f - q(100), 'galvanised')]
    boxes(det, '', cab)
    R_.part('converter', 'Converter, two 3.3 kV lines of 8 MVA in seven cabinets', bshape(cl), cab, material='steel cabinets, IGCT or IGBT stacks, water cooled', process='bought', finish='cast_paint', located='frame', held='anti vibration mounts', access='900 mm free in front of the doors', ref=ref['converter'], mass=ref['converter'], kind='assumed', note='mass kept at the reference; settled by a maker\'s sheet')
    # control and low voltage cabinets
    ctl = [(q(-900) + i * q(700), q(-900) + (i + 1) * q(700) - q(8), q(4000), q(4600), zf + q(60), zf + q(2060)) for i in range(4)]
    R_.part('control_cabinets', 'Control, pitch supply and low voltage cabinets', bshape(ctl), boxes(ctl + [(a, b, c - q(8), c, zf + q(1500), zf + q(1900), 'rubber') for a, b, c, d, e, f in ctl], 'cast_paint'), material='steel cabinets', process='bought', finish='cast_paint', located='frame', held='bolts', access='700 mm in front', mass=1500 * S ** 2, kind='assumed')
    hyd = [(q(1000) + q(1300), q(3500), q(4000) - 0, q(4700), zf + q(50), zf + q(900))]
    hm = boxes(hyd, 'cast_paint'); fm_add(hm, xfm(zl([(0, 0), (q(120), 0), (q(120), q(500)), (0, q(560))], 'cast_paint', 16), T(q(2600) * 1e-3, q(4350) * 1e-3, (zf + q(900)) * 1e-3))); fm_add(hm, xfm(zl([(0, 0), (q(90), 0), (q(90), q(420)), (0, q(480))], 'machined', 16), T(q(3000) * 1e-3, q(4350) * 1e-3, (zf + q(900)) * 1e-3)))
    R_.part('hydraulic_unit', 'Hydraulic power unit for brakes and rotor lock', bshape(hyd), hm, material='steel tank 400 l', process='bought', finish='cast_paint', located='drip tray', held='bolts', access='700 mm in front', mass=900 * S ** 2, kind='assumed')
    # ------------------------------------------------ cooling
    cool = Mesh(); xr0, xr1 = q(8500), q(8900); zr0 = H.z1 + q(250); hr, wr, nmod = q(2300), q(1500), 5; mods = []
    for i in range(nmod):
        y = (i - nmod / 2) * wr; mods.append((xr0, xr1, y + q(40), y + wr - q(40), zr0 + q(300), zr0 + q(300) + hr)); boxes([mods[-1]], 'rubber', cool)
        for j in range(24): z = zr0 + q(330) + j * (hr - q(60)) / 23; boxes([(xr0 - q(14), xr0, y + q(60), y + wr - q(60), z - q(9), z + q(9))], 'galvanised', cool)
        boxes([(xr0 - q(30), xr1 + q(30), y + q(0), y + q(80), zr0, zr0 + hr + q(400))], 'paint_marine', cool)
    boxes([(xr0 - q(30), xr1 + q(30), nmod / 2 * wr - q(40), nmod / 2 * wr + q(40), zr0, zr0 + hr + q(400)), (xr0 - q(60), xr1 + q(60), -nmod / 2 * wr, nmod / 2 * wr + q(40), zr0 + hr + q(400), zr0 + hr + q(480)), (xr0 - q(60), xr1 + q(60), -nmod / 2 * wr, nmod / 2 * wr + q(40), zr0 + q(180), zr0 + q(260))], 'paint_marine', cool)
    R_.part('roof_cooler', f'Roof cooler, {nmod} water to air modules standing in the wind', bshape(mods), cool, material='aluminium cores, epoxy coated; S355 frame', dens='aluminium', process='brazed cores, bought; welded frame', finish='galvanised', located='roof frame', held='24 bolts M30', access='from the helihoist deck', ref=ref['hvac'], mass=5200 * S ** 2.5, kind='assumed', note='core size computed in analysis/nacelle/cooling.py')
    pm = Mesh(); zc_ = H.z1 - q(1100)
    for dy in (0, q(260)):
        tube_mesh(bend([(q(-3900), q(3300) + dy, zf + q(3500)), (q(1500), q(4120) + dy, zf + q(3500)), (q(8150) - dy, q(4120) + dy, zf + q(3500)), (q(8150) - dy, q(4120) + dy, zc_ - q(200)), (q(8150) - dy, q(3000) + dy, zc_ + q(300)), (q(8150) - dy, q(3000) + dy, H.z1 + q(300))], q(330)), q(84), 'galvanised', 10, pm)
    for sx in (0, 1): fm_add(pm, xfm(xl([(0, 0), (q(420), 0), (q(420), q(150)), (q(250), q(190)), (q(250), q(260)), (0, q(260))], 'cast_paint', 20), T((q(6900) + sx * q(700)) * 1e-3, q(4150) * 1e-3, (zf + q(420)) * 1e-3)))
    boxes([(q(6700), q(8200), q(3850), q(4500), zf + q(40), zf + q(140))], 'galvanised', pm)
    R_.part('coolant_loop', 'Coolant pipes and twin pump skid', mesh=pm, material='1.4404 pipe DN150, water glycol', process='welded spools', finish='galvanised', located='brackets', held='clamps', access='walkway', mass=2600 * S ** 2.5, kind='assumed', step=False)
    # ------------------------------------------------ crane
    cr = Mesh(); w2 = 0; zc = H.z1 - q(1100)
    for s in (1, -1): _, k = ibeam((q(-3600), s * q(3600), zc), (q(8900), s * q(3600), zc), q(400), q(200), q(20), q(12), 'paint_marine', cr); w2 += k
    for x in (-2200, 2050, 5400, 8700):
        for s in (1, -1): _, k = ibeam((q(x), s * q(4640), zf), (q(x), s * q(4640), zc + q(200)), q(240), q(220), q(16), q(10), 'paint_marine', cr); w2 += k; _, k = ibeam((q(x), s * q(3550), zc + q(280)), (q(x), s * q(4720), zc + q(280)), q(160), q(160), q(13), q(8), 'paint_marine', cr); w2 += k
    R_.part('crane_rails', 'Crane rails and columns, also the cover frame', mesh=cr, material='S355 rolled sections', process='bolted', finish='paint_marine', located='frame', held='bolts', access='from the crane bridge and from the top of the transformer platform, harness points on every column', mass=w2, step=False)
    cg = Mesh(); xg = q(5600)
    for dx in (-1, 1): ibeam((xg + dx * q(300), -q(3700), zc + q(330)), (xg + dx * q(300), q(3700), zc + q(330)), q(360), q(170), q(16), q(10), 'cast_paint', cg)
    boxes([(xg - q(420), xg + q(420), -q(1300), -q(400), zc + q(130), zc + q(640))], 'cast_paint', cg); fm_add(cg, xfm(yl([(0, 0), (q(700), 0), (q(700), q(200)), (0, q(200))], 'machined', 20), T(xg * 1e-3, -q(1200) * 1e-3, (zc + q(60)) * 1e-3)))
    for dy in (-60, 60): tube_mesh([(xg, -q(850) + q(dy), zc), (xg, -q(850) + q(dy), zf + q(2900))], q(9), 'cable', 6, cg)
    boxes([(xg - q(70), xg + q(70), -q(950), -q(750), zf + q(2600), zf + q(2920))], 'cast_paint', cg)
    R_.part('service_crane', 'Travelling service crane, 10 t', mesh=cg, material='S355', process='bought', finish='cast_paint', located='rails', held='wheels with uplift hooks', access='from the end of the rail over the rear hatch; hoist and wheels come down to the floor', mass=4200 * S ** 2.5, kind='assumed', step=False, extras=dict(moves='along local x'))
    # ------------------------------------------------ stairs, walkways, rails
    st = Mesh(); n = 14; xa, za = q(500), zf; run, rise = q(210), q(255)
    for i in range(n): boxes([(xa - i * run - q(130), xa - i * run + q(130), -q(4480), -q(3740), za + (i + 1) * rise - q(20), za + (i + 1) * rise)], 'galvanised', st)
    for yy in (-4490, -3730): fm_add(st, slab((xa + q(150), q(yy), za), (xa - n * run, q(yy), za + n * rise), q(220), q(10)))
    for yy in (-4490, -3730): tube_mesh([(xa + q(100), q(yy), za + q(1000)), (xa - n * run, q(yy), za + n * rise + q(1000))], q(21), 'paint_marine', 8, st)
    zw = za + n * rise; xw0 = q(-4200); xw1 = xa - n * run + q(130)
    
    boxes([(xw0, xw1, -q(4490), -q(2350), zw - q(40), zw), (xw0, xw1, q(2350), q(4490), zw - q(40), zw), (xw0, xw0 + q(900), -q(2350), q(2350), zw + q(2650), zw + q(2690))], 'galvanised', st)
    for s in (1, -1):
        for zz in (550, 1100): tube_mesh([(xw1, s * q(2350), zw + q(zz)), (xw0 + q(100), s * q(2350), zw + q(zz))], q(21), 'paint_marine', 8, st)
        for k in range(4): x = xw1 + (xw0 + q(100) - xw1) * k / 3; tube_mesh([(x, s * q(2350), zw), (x, s * q(2350), zw + q(1100))], q(21), 'paint_marine', 8, st)
    R_.part('stairs', 'Stairs and walkway behind the generator', mesh=st, material='S235 grating, galvanised', process='bolted', finish='galvanised', located='frame', held='bolts', access='walked on; every bolt from above', mass=2900 * S ** 2, kind='assumed', step=False)
    # ------------------------------------------------ cover
    xs = [H.x0 + (H.x1 - H.x0) * i / 14 for i in range(15)]; k = 48; t = q(9)
    cm = cover_mesh(xs, 0, 'laminate_gelcoat', k); fm_add(cm, cover_mesh(xs, -t, 'laminate_bare', k, True))
    a_ = 0; per = [np.linalg.norm(np.diff(np.vstack([section(x, 192), section(x, 192)[:1]]), axis=0), axis=1).sum() for x in xs]
    a_ = np.trapezoid(per, xs) * 1e-6
    sec = section(H.x1, k); cc = sec.mean(0); cap = [(H.x1, *w_) for w_ in sec] + [(H.x1 + q(260), *cc)]; capi = [(H.x1, *w_) for w_ in off_(sec, -t)] + [(H.x1 + q(260) - t, *cc)]
    I = np.array([(k, j, (j + 1) % k) for j in range(k)]); cm.add(cap, I, 'laminate_gelcoat'); cm.add(capi, I[:, [0, 2, 1]], 'laminate_bare')
    s0 = section(xs[0], k); s0i = off_(s0, -t); cm.add([(xs[0], *w_) for w_ in s0] + [(xs[0], *w_) for w_ in s0i], [tr for j in range(k) for tr in ((j, k + j, (j + 1) % k), ((j + 1) % k, k + j, k + (j + 1) % k))], 'laminate_bare')
    a_ += .5 * abs(sum(sec[i][0] * sec[(i + 1) % k][1] - sec[(i + 1) % k][0] * sec[i][1] for i in range(k))) * 1e-6
    pts = lambda x, off: [Vector(x, *w_) for w_ in off_(section(x, 32), off)]
    CV = None
    try:
        f_ = lambda off: loft([Face(Wire(Edge.make_spline(pts(x, off), periodic=True))) for x in xs[::2]])
        CV = f_(0) - f_(-t)
    except Exception as e: print('cover loft skipped:', e)
    R_.part('cover', 'Nacelle cover, ribbed glass laminate panels', CV, cm, material='E glass polyester 9 mm with gelcoat, copper mesh for lightning', dens='grp', process='vacuum infused panels, bolted at inside flanges', finish='laminate_gelcoat', located='crane columns', held='bolts M16 at 250 mm with rubber', access='panels come off by the service crane', ref=ref['cover'], mass=a_ * t / S * 1.85 * S if True else 0, extras=dict(area_m2=round(float(a_), 1), hide_for_view=True))
    rb_ = Mesh(); wr_ = 0
    for x in xs[1:]:
        p = section(x, k); c = p.mean(0); d = (p - c) / np.linalg.norm(p - c, axis=1, keepdims=True); o_, i_ = p - d * (t + 1), p - d * (t + q(130))
        ring = [[(x - q(35), *w_) for w_ in o_], [(x + q(35), *w_) for w_ in o_], [(x + q(28), *w_) for w_ in i_], [(x - q(28), *w_) for w_ in i_]]
        for a4 in range(4):
            V = ring[a4] + ring[(a4 + 1) % 4]; rb_.add(V, [tr for j in range(k) for tr in ((j, (j + 1) % k, k + j), ((j + 1) % k, k + (j + 1) % k, k + j))], 'laminate_bare')
        wr_ += np.linalg.norm(np.diff(np.vstack([p, p[:1]]), axis=0), axis=1).sum() * 1e-3 * (.13 * 2 + .06) * S * 6 * S * 1.85
    R_.part('cover_ribs', 'Cover ribs, hat section over foam', mesh=rb_, material='E glass polyester over PVC foam', process='laid up with the panels', finish='laminate_bare', located='panels', held='laminated in', access='from inside with a ladder, clear of the floor units', mass=wr_, step=False, extras=dict(hide_for_view=True))
    # ------------------------------------------------ roof: helihoist deck, rails, lightning rods, instruments
    rd = Mesh(); a, b, c = q(1200), q(7400), q(3300); zd = H.z1 + q(330)
    boxes([(a, b, -c, c, zd - q(45), zd)], 'galvanised', rd); dk = [(a, b, -c, c, zd - q(45), zd)]
    for x in np.linspace(a + q(200), b - q(200), 5): ibeam((x, -c, zd - q(145)), (x, c, zd - q(145)), q(200), q(120), q(12), q(8), 'paint_marine', rd)
    R_.part('helihoist_deck', 'Helihoist deck 6.2 x 6.6 m', bshape(dk), rd, material='aluminium grating on S355 beams', process='bolted', finish='galvanised', located='roof frame', held='bolts', access='roof hatch', mass=3900 * S ** 2, kind='assumed')
    hr_ = Mesh(); per_ = [(a, -c), (b, -c), (b, c), (a, c), (a, -c)]
    for zz in (120, 550, 1000, 1500): tube_mesh([(x, y, zd + q(zz)) for x, y in per_], q(24), 'paint_marine', 6, hr_)
    for (p0, p1) in zip(per_[:-1], per_[1:]):
        for i in range(5): x, y = p0[0] + (p1[0] - p0[0]) * i / 5, p0[1] + (p1[1] - p0[1]) * i / 5; tube_mesh([(x, y, zd), (x, y, zd + q(1500))], q(24), 'paint_marine', 6, hr_)
    R_.part('helihoist_rails', 'Guard rails 1.5 m high', mesh=hr_, material='S235 pipe 48.3 x 3.2, painted', process='welded', finish='paint_marine', located='deck', held='bolts', access='from the deck, harness on the lifeline', mass=720 * S ** 2, step=False)
    lr = Mesh(); zt = zr0 + hr + q(480)
    for y in (-3600, 0, 3600): tube_mesh([(xr1, q(y), zt), (xr1, q(y), zt + q(2200))], q(12), 'galvanised', 6, lr)
    for y in (-2400, 2400): tube_mesh([(xr1, q(y), zt), (xr1, q(y), zt + q(900))], q(30), 'galvanised', 8, lr); boxes([(xr1 - q(90), xr1 + q(90), q(y) - q(90), q(y) + q(90), zt + q(900), zt + q(1150))], 'paint_marine', lr)
    tube_mesh([(xr1, -q(3600), zt), (xr1, -q(3750), zr0), (q(8840), -q(4775), q(9000)), (q(8840), -q(4775), zb)], q(8), 'brass', 6, lr)
    R_.part('lightning_rods', 'Air termination rods, down conductor, obstruction lights and wind sensors', mesh=lr, material='1.4404 rod, copper 70 mm2 conductor', process='bought', finish='galvanised', located='cooler frame', held='clamps', access='roof', mass=160 * S, kind='assumed', step=False)
    cb = Mesh()
    for i in range(9):
        a_ = 2 * math.pi * i / 9; r_ = q(330); tube_mesh([(q(3000), -q(3500) + i * q(60), zf + q(250)), (q(1700), q(300) * math.cos(a_), zf + q(900)), (r_ * math.cos(a_), r_ * math.sin(a_), zf + q(500)), (r_ * math.cos(a_), r_ * math.sin(a_), -q(400)), (r_ * .8 * math.cos(a_), r_ * .8 * math.sin(a_), -q(4500))], q(34), 'cable', 8, cb)
    R_.part('drop_cables', 'Power and signal cables with twist loop into the tower', mesh=cb, material='66 kV EPR cable, control cable', process='bought', finish='cable', located='saddle', held='stockings', access='yaw deck', mass=620 * S ** 2, kind='assumed', step=False)


def off_(p, off):
    c = p.mean(0); d = p - c; return p + d / np.linalg.norm(d, axis=1, keepdims=True) * off
def _rot(m, A):
    o = Mesh()
    for f, LL in m.g.items(): o.g[f] = [(V @ A.T, N @ A.T, I) for V, N, I in LL]
    return o
def xl(pts, fin, n=24): return lathe(pts, None, fin, n)
def zl(pts, fin, n=24):
    from bed import zlathe
    return zlathe(pts, fin, n)
def yl(pts, fin, n=24): return _rot(lathe(pts, None, fin, n), np.array([[0, -1., 0], [1., 0, 0], [0, 0, 1.]]))
def slab(p, q_, h, t):
    p, q_ = np.array(p, float), np.array(q_, float); m = Mesh(); y = t / 2; lo = np.array([0, 0, -h * .5]); V = [p + lo, q_ + lo, q_ - lo, p - lo]
    a = [v + [0, y, 0] for v in V]; b = [v - [0, y, 0] for v in V]
    m.add(a, [(0, 2, 1), (0, 3, 2)], 'galvanised'); m.add(b, [(0, 1, 2), (0, 2, 3)], 'galvanised')
    for i in range(4): j = (i + 1) % 4; m.add([b[i], a[i], a[j], b[j]], [(0, 1, 2), (0, 2, 3)], 'galvanised')
    return m
