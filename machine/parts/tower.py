"""Tower: four steel sections from the transition piece at 15 m to the nacelle at 144.4 m, their joints, and everything a fitter meets on the way up.
Frame WORLD: z up from still water, the door looks to azimuth -90, the ladder stands at +90.
(a) = size assumed here, (c) = calculated here, (s) = from the support engineer's cad/support/structure.json; anything else is read from layout.py.
Split: the foundation has the lower ring of the joint at 15 m, the landing and the stairs outside. The bedplate has the studs of the joint at the top.

Who has the tower's axis: from the yaw deck down to 135 m the power cables, which need free length to twist. Below that the sway damper.
So the damper hangs 9.2 m lower than in the support engineer's sum (142.8 m there). It then moves less with the tower and does about a fifth less for the same weight (c: height above the seabed squared, (163.6/172.8)^4).
"""
import itertools, sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent)); from kit import *; from layout import *

# ------------------------------------------------------------------ the shell
REF = abs(S - 1) < 1e-3; Z0, ZT = W.flanges['F1_tower_base']['z'], TOWER_TOP
def up(z): return z + (0 if REF else ZT - 144386)                                         # a height tied to the nacelle: cables, damper and lift head keep their distance from the top
def mid(z): return z if REF else 15000 + (z - 15000) * (ZT - 15000) / 129386              # a height tied to the length of the tower
_z = np.array([s[0] for s in W.sections], float) + np.arange(len(W.sections)) * 1e-6; _od = np.array([s[1] for s in W.sections], float); _t = np.array([s[2] for s in W.sections], float)
def od(z): return float(np.interp(z, _z, _od))
def wall_t(z): return float(np.interp(z, _z, _t))
def ri(z): return od(z) / 2 - wall_t(z)
def slope(z): return (od(z - 500) - od(z + 500)) / 2000
JOINTS = ['F1_tower_base', 'F2', 'F3', 'F4']
def joint_table():
    """the joints at this size: at the reference as layout.py has them; else bolts and number from the support engineer's sum at that size, heights in proportion, and the ring as many bolt diameters wide as at the reference"""
    t = {j: dict(W.flanges[j]) for j in JOINTS + ['F5_top']}
    if REF: return t
    c = json.loads((ROOT / 'cad/support/structure.json').read_text())['corrected']['joints'][1:]; ref_od = dict(zip(t, (10000, 9926, 8833, 7657, 6500)))
    for (j, f), b in zip(t.items(), c):
        k = b['d'] / f['d']; z = ZT if j == 'F5_top' else mid(f['z']); o = od(z); f.update(z=z, d=b['d'], n=b['result']['n'], t=round(f['t'] / S * k), bcd=o - (ref_od[j] - f['bcd'] / S) * k, id=o - (ref_od[j] - f['id'] / S) * k)
        if 'od' in f: f['od'] = o
    return t
JF = joint_table(); RD = 0 if REF else ri(17000) - 4943; ri_tp, NECK = 4250 + RD, 190                                # inside radius where the foundation's cable tubes come up (its JT.ri); weld neck on every flange ring (a)
LADDER, DOOR, LIFT, TRAY = W.ladder_azimuth, W.door['azimuth'], 35, 131                 # azimuths; lift and cable tray are chosen here (a)
PIVOT, COLLAR, PEND = up(133600), up(135100), 9770 * S ** 2                               # hinge line of the damper, collar of the cable loom (a); a pendulum beats as the tower does when its length goes with the square of the size
DOOR_DECK, DAMPER_DECK, YAW_DECK = W.door['sill'] - 100, PIVOT - PEND - 4830, W.yaw_deck_z
DECKS = {'door': DOOR_DECK, 'F2': JF['F2']['z'] - 1280, 'F3': JF['F3']['z'] - 1280, 'F4': JF['F4']['z'] - 1280, 'damper': DAMPER_DECK, 'yaw': YAW_DECK}   # each stands 1.28 m under its joint: bolting height (s)
LIFT_R, CAGE = 2450 if REF else min(2450, ri(DAMPER_DECK) - 1150), (1000, 760, 2150)                                                  # lift axis from the tower axis; cage: along the wall, depth, height (a)
def P(az, r, z): return RZ(az) @ T(r, 0, z)                                             # x outwards, y round
def on_wall(az, z, d=0):
    """a place on the inside of the shell: x towards the middle, z up along the wall (which leans in), y round the tower"""
    return RZ(az) @ T(ri(z) - d, 0, z) @ RZ(180) @ RY(math.degrees(math.atan(slope(z))))
def sag(w, z): return w * w / 8 / ri(z) + 1.8                                             # a flat plate of width w touches a hollow wall with its edges: this far off in the middle; 1.8 is the paint
def side(y, z): return math.degrees(y / ri(z))                                          # azimuth step for a distance y along the wall
def clear(z, d0, d1=375):
    """distance from the wall for whatever runs up it: d0 on the plain shell, d1 past a joint, where the ring stands 270 to 350 mm out. The change takes 1150 mm: bend radius 1.6 m for a 95 mm cable (c)"""
    u = np.clip((1400 - min(abs(z - JF[j]['z']) for j in JOINTS)) / 1050, 0, 1); return d0 + max(0, d1 - d0) * u * u * (3 - 2 * u)
def near(z, d): return min(abs(z - JF[j]['z']) for j in JOINTS) < d
@functools.lru_cache(None)
def hx(d, l=10):
    """light hex bolt for the many small places: head up, washer on z=0"""
    af, h = BOLT[d][1], BOLT[d][2]; return join(Manifold.extrude(CrossSection.circle(af / math.sqrt(3), 6), h).translate((0, 0, 1.4)), cyl(BOLT[d][3], 1.8, 0, n=14), cyl(d, l + 1, 0, n=8).translate((0, 0, -l)))
@functools.lru_cache(None)
def strap(d): return join(ring(d + 5, d - .6, 18, 0, n=14).translate((0, 0, -9)), box(2.6, d + 44, 18, 0).translate((-d / 2 - .5, 0, 0)), *[mv(hx(5, 1), T(-d / 2 + .8, y, 0) @ RY(90)) for y in (-d / 2 - 13, d / 2 + 13)])   # pipe clip, pipe along z, foot at -x

def ringp(pts, n=180): return lathe(pts, n)
def shell(A):
    borders, flat = [z for z in sorted({round(s[0]) for s in W.sections}) if Z0 <= z < ZT] + [ZT], []
    trim = {JF[j]['z']: JF[j]['t'] + NECK for j in JOINTS}; trim[ZT] = JF['F5_top']['t'] + NECK; cans = []
    for a, b in zip(borders, borders[1:]):
        lo = a + trim.get(a, 0); hi = b - trim.get(b, 0); n = max(1, math.ceil((hi - lo) / 2990)); e = np.linspace(lo, hi, n + 1); cans += list(zip(e[:-1], e[1:]))
    gap = cut_door()
    for k, (a, b) in enumerate(cans):
        t = wall_t((a + b) / 2); r0, r1 = od(a) / 2, od(b) / 2; hole = gap if a < W.door['sill'] + W.door['h'] + 300 and b > W.door['sill'] - 300 else None
        body = ringp([(r0 - t, a), (r0, a), (r1, b), (r1 - t, b)]); outer = ringp([(r0, a + 14), (r0 + 1.4, a + 14), (r1 + 1.4, b - 14), (r1, b - 14)]); inner = ringp([(r0 - t - 1.2, a + 14), (r0 - t, a + 14), (r1 - t, b - 14), (r1 - t - 1.2, b - 14)])
        if hole is not None: body, outer, inner = body - hole, outer - hole, inner - hole
        A.add('tower_can', body, 'steel_plate', why='carries thrust and weight down; thicker where the bending is larger', how='plate rolled to a ring and closed with one long weld')
        az = (k * 137.5 + 20) % 360                                                      # long welds never line up from can to can
        if abs((az - DOOR + 180) % 360 - 180) < 14 and hole is not None: az += 40
        lw = (b - a) - 40; ang = math.degrees(math.atan((r0 - r1) / (b - a))); m = len(np.arange(0, lw, 60)); y = np.linspace(-lw / 2, lw / 2, max(4, m)); w = 13 * (1 + .12 * np.where(np.arange(len(y)) % 2, 1, -1)); prof = lambda s: Manifold.extrude(poly(np.r_[np.c_[w, y], np.c_[-w[::-1], y[::-1]]]), s)
        for r, s in (((r0 + r1) / 2, 1), ((r0 + r1) / 2 - t, -1)):
            bead = mv(prof(4), RZ(az) @ T(r + (-.5 if s > 0 else -3.5), 0, (a + b) / 2) @ RY(-ang) @ RZ(90) @ RX(90)); A.add('long_weld', bead - body, 'paint_tower' if s > 0 else 'paint_white')
            if s > 0: outer = outer - bead
            else: inner = inner - bead
        A.add('outside_coat', outer, 'paint_tower', why='20 years of salt', how='zinc spray, two coats of epoxy, one of polyurethane, drawn 1.4 mm thick'); A.add('inside_coat', inner, 'paint_white', how='epoxy, rolled on')
        if k and abs(cans[k - 1][1] - a) < 1:
            tp = wall_t((cans[k - 1][0] + a) / 2)
            for r, s, m in ((r0, 1, 'paint_tower'), (r0 - t, -1, 'paint_white')): b_ = ringp([(r - .4, a - 13.4), (r + 5, a - 13.4), (r + 8.2, a - 6), (r + 8.2, a + 6), (r + 5, a + 13.4), (r - .4, a + 13.4)] if s > 0 else [(r0 - tp + .4, a - 13.4), (r0 - tp - 1.5, a - 13.4), (r0 - max(t, tp) - 4.5, a - 6), (r0 - max(t, tp) - 4.5, a + 6), (r - 1.5, a + 13.4), (r + .4, a + 13.4), (r + .4, a + .2), (r0 - tp + .4, a - .2)]); A.add('ring_weld', b_ - gap if hole is not None else b_, m, why='the weld that sets the tower\'s life', how='submerged arc from both sides, 100 % ultrasonic tested')
    return cans

def oval(w, h, n=48): a = np.linspace(0, 2 * pi, n, endpoint=False); e = 2.6; c, s = np.cos(a), np.sin(a); return poly(np.c_[w / 2 * np.sign(c) * np.abs(c) ** (2 / e), h / 2 * np.sign(s) * np.abs(s) ** (2 / e)])
def door_at(): zc = W.door['sill'] + W.door['h'] / 2; return RZ(DOOR) @ T(od(zc) / 2, 0, zc) @ RY(90) @ RZ(90)   # z out of the tower, y up, x to the right for somebody outside
def cut_door(): return mv(Manifold.extrude(oval(W.door['w'] + 2 * 88, W.door['h'] + 2 * 88), 1400).translate((0, 0, -900)), door_at())

# ------------------------------------------------------------------ joints
@functools.lru_cache(None)
def joint_stud(d, grip):
    """one bolt of a ring joint: thread end, nut, washer, shank, washer, nut, thread end; middle at z=0. Plain threads: there are 692 of them"""
    af, w, h = BOLT[d][1], .16 * d, .8 * d; g = grip / 2; n = Manifold.extrude(CrossSection.circle(af / math.sqrt(3), 6), h) ^ lathe([(0, 0), (af * .5, 0), (af * .577, h * .12), (af * .577, h * .88), (af * .5, h), (0, h)], 18); o = [cyl(d * .96, grip + 2 * (w + h + d * .55), d * .08, n=14).translate((0, 0, -(g + w + h + d * .55)))]
    for s in (1, -1): o += [mv(join(ring(BOLT[d][3], d * .9, w, 1, n=20), n.translate((0, 0, w))), T(0, 0, s * g) @ (np.eye(4) if s > 0 else RX(180)))]
    return join(o)
def flange_ring(f, up, z_shell_t, r_out, r_end):
    """L-flange: flat ring with drilled holes and a weld neck. up=True: the ring above the joint face"""
    s = 1 if up else -1; t, ri_, ro = f['t'], f['id'] / 2, r_out; p = [(ri_ + 4, 0), (ro, 0), (r_end, t + NECK), (r_end - z_shell_t, t + NECK), (ro - z_shell_t - 6, t + 40), (ro - z_shell_t - 34, t), (ri_ + 6, t), (ri_, t - 6), (ri_, 4)]
    b = lathe(p, 180); h = f['d'] + (6 if f['d'] < 80 else 6); b = cut(b, at_all(cyl(h, t + 4, 0, n=14).translate((0, 0, -2)), polar(f['n'], f['bcd'] / 2))); return b if up else b.mirror((0, 0, 1))
def joints(A):
    for j in JOINTS:
        f = JF[j]; z = f['z']; r = od(z) / 2
        A.add('flange_upper', flange_ring(f, True, wall_t(z + 400), r, od(z + f['t'] + NECK) / 2), 'paint_white', T(0, 0, z + .4), why='hands the bending of one section to the next through its studs', how='forged and rolled ring, faced after welding to 0.5 mm flat'); 
        if j != 'F1_tower_base': A.add('flange_lower', flange_ring(f, False, wall_t(z - 400), r, od(z - f['t'] - NECK) / 2), 'paint_white', T(0, 0, z - .4))
        at = polar(f['n'], f['bcd'] / 2, z); d, w, h = f['d'], .16 * f['d'], .8 * f['d']; g = f['t'] + .4
        A.add('joint_stud', joint_stud(d, 2 * g), 'bolt_black', at, why=f'M{d}, stretched to 70 % of its strength so that the joint never opens', how='rolled thread, zinc flake, stretched by a hydraulic tensioner twice')
        A.add('torque_stripe', join(box(BOLT[d][1] * .62, 7, 1.6, 0).translate((BOLT[d][1] * .3, 0, w + h + .5)), box(1.6, 7, h * .9, 0).translate((BOLT[d][1] * .5 + .6, 0, w + h / 2)), box(BOLT[d][3] * .3, 7, 1.4, 0).translate((BOLT[d][3] * .6, 0, .6))), 'marking_red', [m @ RZ(180) @ T(0, 0, g) for m in at], why='shows at a glance that a nut has turned')
        for m, a in ((RZ(a) @ T(f['id'] / 2 + 12, 0, z), a) for a in (20, 110, 200, 290)): A.add('earth_strap', sweep([(-1.5, -15), (1.5, -15), (1.5, 15), (-1.5, 15)], bends([(0, 0, -f['t'] * .7), (-34, 0, -f['t'] * .7), (-34, 0, f['t'] * .7), (0, 0, f['t'] * .7)], 16, 5), up=(0, 1, 0)), 'copper_tinned', m, why='carries lightning over the painted joint'); A.add('earth_strap_bolt', mv(hx(12, 8), RY(-90)), 'stainless', [m @ T(-8, 0, s * f['t'] * .7) for s in (1, -1)])
        rw = f['bcd'] / 2 - BOLT[d][3] / 2 - 34
        if j in ('F3', 'F4'):                                                              # the fitters' numbers, read from the middle of the tower
            for k, m in enumerate(polar(f['n'], rw, z + g)): A.add('stud_number', text(str(k + 1), 40, .8), 'plastic_black', m @ RZ(90), why='the tightening order is written in numbers')
        else: A.add('stud_cap', cut(lathe([(0, 0), (BOLT[d][1] * .66, 0), (BOLT[d][1] * .62, h + d * .62), (BOLT[d][1] * .5, h + d * .72), (0, h + d * .72)], 14), cyl(BOLT[d][1] * 1.17, h + d * .6, 0, n=14).translate((0, 0, -1))), 'plastic_yellow', [m @ T(0, 0, g + w) for i, m in enumerate(at) if i % 9 != 4], why='grease under a cap keeps salt off the thread; every ninth is off for the yearly check')
    f = JF['F5_top']; ring_ = flange_ring(f, False, wall_t(ZT - 500), f['od'] / 2, od(ZT - f['t'] - NECK) / 2); A.add('tower_top_flange', ring_, 'paint_white', T(0, 0, ZT), why='the yaw ring and the brake disc are bolted down on this face', how='forged ring, face milled flat to 0.3 mm')

# ------------------------------------------------------------------ decks
def sector_rect(az, r0, r1, w): return mv2(rect(r1 - r0, w, 40), az, (r0 + r1) / 2)
def mv2(c, az, r): return c.translate((r, 0)).rotate(az)
def openings(z, lift=True, tray=True):
    R = ri(z); o = {'ladder': sector_rect(LADDER, R - 1310, R - 350, 800)}
    if tray: o['tray'] = sector_rect(TRAY, R - 620, R + 200, 1000)
    if lift: o['lift'] = mv2(rect(CAGE[1] + 170, CAGE[0] + 190, 60), LIFT, LIFT_R)
    return o
def deck(A, name, z, lift=True, tray=True, more=None, shut=True, fence=True):
    R = ri(z) - 60; o = openings(z, lift, tray); o.update(more or {}); holes = CrossSection.batch_boolean(list(o.values()) + ([sector_rect(DOOR, R - 100, R + 300, W.door['w'] + 200)] + [circle(104, 20).translate(tuple(bay_entry(i, k))) for i in range(3) for k in range(3)] if name == 'door' else []), OpType.Add); disc = circle(2 * R, 180) - holes; w = 1180; k = math.ceil(2 * R / w); w = 2 * R / k
    with A.inside(T(0, 0, z)):
        for i in range(k):
            y = -R + (i + .5) * w; s = disc ^ rect(2 * R + 10, w - 6).translate((0, y))
            for q in s.decompose():
                if q.area() > 2e4: A.add('deck_plate', Manifold.extrude(q, 8).translate((0, 0, -8)), 'alu_tread', why='floor a fitter stands on at bolting height', how='chequer plate, laser cut')
        xs = np.linspace(-R * .8, R * .8, 6); cx, cy = LIFT_R * math.cos(math.radians(LIFT)), LIFT_R * math.sin(math.radians(LIFT)); hx_, hy_ = [v / 2 for v in (o['lift'].bounds()[2] - o['lift'].bounds()[0], o['lift'].bounds()[3] - o['lift'].bounds()[1])] if lift else (0, 0); head = [cy - hy_ - 120, cy + hy_ + 120]; ib = lambda l: ibeam(l, 190, 160, 9, 6); frames = CrossSection.batch_boolean([(c.offset(22 if n == 'loom' else 66, JoinType.Miter) - c.offset(2, JoinType.Miter)) ^ circle(2 * R - 28, 90) for n, c in o.items()], OpType.Add); clear_of = Manifold.extrude(frames, 112).translate((0, 0, -112))
        for x in xs:
            l = math.sqrt(R * R - x * x) - 20; runs = [(-l, l)]
            if lift and abs(x - cx) < hx_ + 90: runs = [(-l, head[0] - 81), (head[1] + 81, l)]
            for a, b in runs:
                if b - a > 250: [A.add('deck_beam', q, 'galvanised') for q in (mv(ib(b - a), T(x, (a + b) / 2, -8 - 95) @ RZ(90)) - clear_of).decompose() if q.volume() > 3e5]
            ys = [v for v in np.arange(-l + 90, l, 420) if (circle(40, 8).translate((x, v)) ^ holes).area() < 1]; A.add('deck_screw', cyl(20, .9, 0, n=8), 'stainless', [T(x + e, v, 0) for v in ys for e in (-45, 45)])
        if lift:
            c = [x for x in xs if abs(x - cx) < hx_ + 90]; lo_, hi_ = max(x for x in xs if x < min(c)), min([x for x in xs if x > max(c)] + [9e9])
            for y in head: b = min(hi_ - 81, math.sqrt(R * R - (abs(y) + 80) ** 2) - 20); A.add('deck_header', mv(ib(b - lo_ - 81), T((b + lo_ + 81) / 2, y, -8 - 95)) - clear_of, 'galvanised', why='takes over from the beam that the lift opening cuts'); A.add('header_cleat', join(box(8, 90, 120, 1).translate((4, 0, 0)), box(80, 8, 120, 1).translate((44, 7, 0))), 'galvanised', T(lo_ + 3, y, -103)); A.add('header_bolt', hx(16, 6), 'bolt_zinc', [T(lo_ + x_, y + 11, -103 + v) @ RX(-90) for x_ in (30, 66) for v in (-35, 35)])
        for n, c in o.items(): t_ = (c.offset(20 if n == 'loom' else 64, JoinType.Miter) - c.offset(4, JoinType.Miter)) ^ circle(2 * R - 30, 90); t_ = [q for q in t_.decompose() if q.area() > 4e3]; A.add('opening_trimmer', [Manifold.extrude(q, 100).translate((0, 0, -108)) for q in t_], 'galvanised', why='stiffens the cut edge of the floor')
        for x in xs:
            for s in (1, -1):
                az = math.degrees(math.atan2(s * math.sqrt(R * R - x * x), x)); h = 330; m = on_wall(az, z, sag(220, z))
                A.add('deck_bracket', join(box(16, 220, h, 2).translate((8, 0, 0)), extrude([(0, -h / 2 + 20), (0, h / 2 - 60), (230, h / 2 - 60)], 14).rotate((90, 0, 0)).translate((10, 7, 0)), box(240, 170, 14, 2).translate((125, 0, h / 2 - 53))), 'galvanised', T(0, 0, -z) @ m @ T(0, 0, -205 - (h / 2 - 53)), why='holds the deck off the shell without welding on the shell', how='bolted to welded studs')
                A.add('bracket_nut', hx(20, 12), 'bolt_zinc', [T(0, 0, -z) @ m @ T(16, y, -205 - (h / 2 - 53) + v) @ RY(90) for y in (-80, 80) for v in (-120, 60)])
        A.add('edge_rubber', ring(2 * (ri(z) - 6), 2 * R + 4, 14, 2, 180) - Manifold.extrude(holes, 60).translate((0, 0, -20)), 'rubber', T(0, 0, -7), why='nothing falls through the gap at the wall'); A.add('edge_clip', box(70, 34, 5, 1), 'galvanised', [m for m in polar(36, R - 14, 2.6, start=5) if (circle(90, 8).translate((m[0, 3], m[1, 3])) ^ holes).area() < 1])
        for n, c in o.items():
            up = c.offset(9, JoinType.Round) - c.offset(1, JoinType.Round); up = up ^ circle(2 * R, 180); A.add('toe_board', Manifold.extrude(up, 100) if n != 'ladder' else Manifold.extrude(up, 2), 'paint_yellow', why='stops a dropped nut at the edge')
        # hatch over the ladder
        L = P(LADDER, ri(z) - 60 - 900, 0); hw, hd = 800, 800; a = 0 if shut else 78; lid = join(plate(hd - 14, hw - 14, 6, r=30), *[box(hd - 60, 40, 24, 2).translate((0, y, -12)) for y in (-250, 0, 250)]) - mv(box(130, 60, 80, 0), T(-300, 0, 0))
        A.add('hatch_lid', lid.translate((hd / 2 - 7, 0, 0)), 'paint_yellow', L @ T(-hd / 2 + 7, 0, 3) @ RY(-a), why='shut when nobody climbs: it catches people and tools'); A.add('hatch_handle', pipe([(0, -60, 0), (0, -60, 34), (0, 60, 34), (0, 60, 0)], 12, r=14), 'stainless', L @ T(-hd / 2 + 7, 0, 3) @ RY(-a) @ T(hd - 90, 0, 6)); A.add('hatch_hinge', join(cyl(16, 90, 1, n=16).rotate((90, 0, 0)).translate((0, 45, 9)), box(60, 86, 5, 1).translate((-30, 0, 6))), 'stainless', [L @ T(-hd / 2 - 2, y, 3) for y in (-250, 250)])
        if lift and fence: landing(A, name)
def landing(A, name):
    """fence with a gate round the lift opening, on the deck"""
    c = P(LIFT, LIFT_R, 0); x, y = CAGE[1] / 2 + 120, CAGE[0] / 2 + 130; F_ = under(c, [T(-x, -y), T(-x, y), T(x, y), T(x, -y), T(-x, -y + 180), T(-x, y - 180)]); POST = cyl(42, 1140, 0, n=14); A.add('fence_post', cyl(42, 1117, 1, n=14), 'paint_yellow', F_); A.add('fence_foot', plate(84, 84, 8, [(a, b, 13) for a in (-30, 30) for b in (-30, 30)], 8) - POST, 'paint_yellow', F_, why='bolted through the deck, so the fence can come off')
    for a, b in (((-x, -y), (x, -y)), ((x, -y), (x, y)), ((x, y), (-x, y)), ((-x, y), (-x, y - 180)), ((-x, -y), (-x, -y + 180))):
        for h in (1100, 720, 380): A.add('fence_rail', pipe([(*a, h), (*b, h)], 34, n=10) - POST.translate((*a, 0)) - POST.translate((*b, 0)), 'paint_yellow', c)
    g = 2 * y - 360 - 90; A.add('landing_gate', join(*[pipe([(0, -g / 2, h), (0, g / 2, h)], 30, n=10) for h in (1080, 760, 440, 140)], *[pipe([(0, s * g / 2, 120), (0, s * g / 2, 1095)], 30, n=10) for s in (1, -1)], box(4, g, 260, 0).translate((0, 0, 280))), 'paint_red', c @ T(-x, 0, 0), why='opens only when the lift stands behind it'); A.add('gate_lock', box(46, 60, 130, 6), 'plastic_yellow', c @ T(-x - 38.5, -g / 2 + 10, 900)); A.add('gate_hinge', box(24, 11, 70, 1), 'galvanised', [c @ T(-x, y - 205.5, v) for v in (260, 960)]); A.add('call_box', join(box(70, 120, 200, 8), *[cyl(24, 12, 2, n=16).rotate((0, -90, 0)).translate((-34, 0, v)) for v in (-50, 0, 50)]).translate((0, 0, 0)), 'plastic_grey', c @ T(-x - 40, y - 180, 1217))

# ------------------------------------------------------------------ way up
def ladder_run(A):
    top = YAW_DECK - 260; z = DOOR_DECK + 40; m, off = 2800, 400; mod = ladder(m - 6, 420, 280); S = [z + i * m for i in range(int((top - z) // m) + 1)]; at = [on_wall(LADDER, s + m / 2) @ T(off, 0, -m / 2) for s in S]; A.add('ladder_module', mod, 'aluminium', at, why='the way up when the lift is out', how='extruded stiles, rungs flanged in')
    A.add('ladder_standoff', join(sweep([(-3, -20), (3, -20), (3, 20), (-3, 20)], bends([(5, 330, 0), (5, 250, 0), (off - 40, 225.5, 0), (off + 30, 225.5, 0)], 30, 2), up=(0, 0, 1)), sweep([(-3, -20), (3, -20), (3, 20), (-3, 20)], bends([(5, -330, 0), (5, -250, 0), (off - 40, -225.5, 0), (off + 30, -225.5, 0)], 30, 2), up=(0, 0, 1)), *[mv(hx(12, 6), T(8, y, 0) @ RY(90)) for y in (-300, 300)]), 'galvanised', [on_wall(LADDER, s + h, sag(660, s)) for s in S for h in (500, 1900) if not near(s + h, 380)], why='bent flat bar on welded studs: no bracket is welded to the shell')
    A.add('fall_arrest_rail', extrude(rect(44, 22, 3) - rect(24, 10).translate((0, 6)), m - 8), 'aluminium', [a @ T(34, 0, 4) @ RZ(90) for a in at], why='the climber\'s harness runs on it and locks in a fall'); A.add('rail_joint', box(8, 60, 220, 1), 'stainless', [a @ T(19, 0, 0) for a in at[1:]]); A.add('rail_clamp', box(9, 60, 26, 1), 'stainless', [a @ T(18.6, 0, 140 + 280 * i) for a in at for i in (1, 5, 9)], why='ties the rail to the rungs, so that a fall is held by the ladder'); A.add('stile_joint', box(46, 5, 260, 1), 'aluminium', [a @ T(0, s * 225.2, 0) for a in at[1:] for s in (1, -1)]); A.add('stile_joint_screw', hx(10, 4), 'stainless', [a @ T(0, s * 227.8, v) @ RX(-90 * s) for a in at[1:] for s in (1, -1) for v in (-90, 90)])
    seat = [s for i, s in enumerate(S) if i % 3 == 2 and all(abs(s - d) > 2200 for d in DECKS.values())]; A.add('rest_seat', join(plate(330, 300, 6, r=30), box(20, 300, 60, 2).translate((-160, 0, -25)), *[extrude([(-150, 0), (130, 0), (-150, -170)], 6).rotate((90, 0, 0)).translate((0, y, 0)) for y in (-120, 126)]), 'paint_yellow', [on_wall(LADDER, s + 1200) @ T(off, 373, 0) for s in seat], why='folds down every 8.4 m: 125 m of ladder is a long climb')
    A.add('metre_plate', plate(150, 90, 2, r=8), 'label_yellow', [on_wall(LADDER - side(-520, s), s + 1500, sag(150, s)) @ RY(90) @ RZ(90) for s in S[::2] if not near(s + 1500, 450)])
    for s in [s for s in S[::2] if not near(s + 1500, 450)]: A.add('metre_number', text(f'{(s + 1500) / 1000:.0f} m', 46, 1.2), 'plastic_black', on_wall(LADDER - side(-520, s), s + 1500, sag(150, s) + 2) @ RY(90) @ RZ(90))
def lift(A):
    w, d, h = CAGE; z = DAMPER_DECK + 30; c = P(LIFT, LIFT_R, z); X, Y = d / 2, w / 2
    with A.inside(c):
        WIRE = cyl(11, 6000, 0, n=8).translate((0, 0, -1500)); WIRES = WIRE + WIRE.translate((195, -260, 0)); A.add('lift_floor', plate(d, w, 40, r=20, c=2) - WIRES, 'alu_tread', why='two people or 240 kg'); A.add('lift_corner_post', rhs(h, 50, 50, 4).rotate((0, -90, 0)).translate((0, 0, h / 2 + 40)), 'aluminium', [T(a * (X - 25), b * (Y - 25)) for a in (1, -1) for b in (1, -1)]); A.add('lift_roof', join(plate(d, w, 30, r=20), box(d * .8, 60, 50, 2).translate((0, 0, 50))) - WIRES, 'aluminium', T(0, 0, h + 40))
        for s in (1, -1): A.add('lift_side_mesh', wire_mesh(d - 100, h - 60), 'galvanised', T(0, s * (Y - 25), h / 2 + 40) @ RX(90))
        A.add('lift_back_mesh', wire_mesh(w - 100, h - 60), 'galvanised', T(X - 25, 0, h / 2 + 40) @ RY(90) @ RZ(90)); A.add('lift_kick_plate', box(4, w - 100, 300, 0), 'paint_yellow', T(X - 48, 0, 190)); A.add('lift_door', join(wire_mesh(w * .8, h - 100), *[box(w * .8, 30, 26, 2).translate((0, y, 0)) for y in (-(h - 130) / 2, 0, (h - 130) / 2)]), 'paint_orange', T(-X - 13, 0, h / 2 + 30) @ RY(90) @ RZ(90), why='the hoist stops when it opens'); A.add('lift_door_track', box(20, w - 20, 40, 2), 'stainless', [T(-X - 10, 0, 60), T(-X - 10, 0, h)])
        A.add('traction_hoist', join(box(250, 330, 240, 24).translate((0, 0, 120)), cyl(190, 300, 10).rotate((90, 0, 0)).translate((0, 150 + 200, 130)), *[ring(205, 186, 8, 1, 40).rotate((90, 0, 0)).translate((0, 200 + 16 * i, 130)) for i in range(9)], cyl(250, 60, 8).rotate((90, 0, 0)).translate((0, -160, 120))) - WIRES, 'paint_orange', T(0, 0, h + 115), why='climbs its own wire at 18 m a minute'); A.add('overspeed_catcher', cut(box(120, 150, 210, 14), cyl(9.2, 400, 0, n=8).translate((0, 0, -200))), 'paint_red', T(195, -260, h + 175), why='grips the second wire in a fall'); A.add('lift_control', join(box(80, 200, 300, 10), *[cyl(30, 14, 3, n=18).rotate((0, -90, 0)).translate((-40, y, v)) for y in (-45, 45) for v in (-70, 10)], cyl(44, 24, 6, n=20).rotate((0, -90, 0)).translate((-40, 0, 95))), 'plastic_yellow', T(X - 66, Y - 170, 1250)); A.add('lift_lamp', box(60, 400, 40, 8) - WIRES, 'lamp', T(0, 0, h - 10)); A.add('trailing_cable_basket', ring(420, 412, 380, 1, 40), 'galvanised', T(80, 200, -400) ); A.add('lift_foot_buffer', cyl(70, 40, 8, d2=50), 'rubber', [T(a * (X - 60), b * (Y - 60), -39.5) for a in (1, -1) for b in (1, -1)])
    base = DOOR_DECK - 900; top = DAMPER_DECK + 3000
    for n, y, x, dia, mat in (('lift_wire', 0, 0, 9, 'steel_worn'), ('safety_wire', -260, 195, 9, 'steel_worn'), ('guide_wire', Y + 70, 0, 12, 'steel_worn'), ('guide_wire', -Y - 70, 0, 12, 'steel_worn')): A.add(n, cyl(dia, top - base - 55, 0, n=8), mat, P(LIFT, LIFT_R, base) @ T(x, y, 0))
    for s in (1, -1): so, at = beam_between((math.sqrt(ri(top) ** 2 - 460 ** 2) - 24, s * 330, 0), (LIFT_R - 420, s * 330, 0), lambda l: ibeam(l, 200, 120, 10, 7)); A.add('lift_top_beam', so, 'paint_yellow', P(LIFT, 0, top + 100) @ at, why='the lift hangs here, under the damper'); A.add('lift_beam_plate', plate(300, 260, 20, [(a, b, 26) for a in (-110, 110) for b in (-90, 90)], 10), 'paint_yellow', P(LIFT, 0, 0) @ T(math.sqrt(ri(top) ** 2 - 460 ** 2) - 24, s * 330, top + 100) @ RY(90)); A.add('lift_beam_bolt', hx(24, 14), 'bolt_zinc', [P(LIFT, 0, 0) @ T(math.sqrt(ri(top) ** 2 - 460 ** 2) - 24, s * 330 + b, top + 100 + a) @ RY(-90) for a in (-110, 110) for b in (-90, 90)])
    A.add('lift_top_cross', ibeam(900, 160, 100, 9, 6).rotate((0, 0, 90)) - cyl(11, 400, 0, n=8).translate((0, 0, -200)) - cyl(11, 400, 0, n=8).translate((0, -260, -200)), 'paint_yellow', [P(LIFT, LIFT_R + x, top + 100 - 180) for x in (0, 195)]); A.add('wire_shackle', join(torus(60, 14, 24).rotate((90, 0, 0)), cyl(18, 90, 1, n=12).rotate((90, 0, 0)).translate((0, 45, 26))), 'galvanised', [P(LIFT, LIFT_R, top - 18) @ T(x, y, 0) for x, y in ((0, 0), (195, -260), (0, Y + 70), (0, -Y - 70))])
    A.add('wire_guide', join(box(90, 60, 14, 2), torus(40, 10, 20).translate((-50, 0, 0))), 'plastic_black', [P(LIFT, LIFT_R, d) @ T(50, s * (Y + 70), -30) for k, d in DECKS.items() if k not in ('yaw', 'damper') for s in (1, -1)])
@functools.lru_cache(None)
def wire_mesh(x, y, p=50, d=4):
    """welded mesh panel with an edge bar, flat in x y"""
    return join([Manifold.cube((d, y, d), True).translate((v, 0, 0)) for v in np.arange(-x / 2 + p / 2, x / 2, p)] + [Manifold.cube((x, d, d), True).translate((0, v, d * .8)) for v in np.arange(-y / 2 + p, y / 2, 2 * p)] + [Manifold.cube((x, 20, 12), True).translate((0, s * (y / 2 - 10), 0)) for s in (1, -1)] + [Manifold.cube((20, y, 12), True).translate((s * (x / 2 - 10), 0, 0)) for s in (1, -1)])

# ------------------------------------------------------------------ cables
RUN = 16180                                                                            # level of the cables under the door deck (a)
def bay_entry(i, k): return (RZ(187) @ T(ri(DOOR_DECK) - 755 + 118 * k, (i - 1) * 864, 0))[:2, 3]
def under_deck(p, r, i, k, up_=0):
    """from point p along a circle of radius r under the door deck and up into phase k of bay i. Every cable keeps its own radius, so none crosses another"""
    e = bay_entry(i, k); a0, a1, r0, r1 = math.degrees(math.atan2(p[1], p[0])), math.degrees(math.atan2(e[1], e[0])) % 360, math.hypot(*p[:2]), math.hypot(*e); up = p[2] < RUN; o = [(r0, a0, p[2]), (r0 + (r - r0) * .25, a0, p[2] + (220 if up else -350)), (r, a0, RUN - 380 if up else RUN + 420), (r, a0 + 1.6, RUN + up_ - (110 if up else -120)), (r, a0 + 5.5, RUN + up_)]
    ae = a1 - 8; n = max(2, int((ae - a0 - 5.5) / 4)); o += [(r + (r1 - r) * np.clip((a - ae + 14) / 14, 0, 1) ** 2, a, RUN + up_) for a in np.linspace(a0 + 5.5, ae, n + 1)[1:]]; o += [(r1, a1 - 1.8, RUN + 110), (r1, a1, RUN + 380), (r1, a1, DOOR_DECK - .5)]
    return np.array(spline([(q * math.cos(math.radians(a)), q * math.sin(math.radians(a)), z) for q, a, z in o], 90))
def sea_cables(A):
    """the cores that the foundation brings to 14.9 m: carried on under the deck into the two bays of the neighbours"""
    for i, (az, r) in enumerate(((125, 3860), (100, 3560))):
        for k in range(3): q = (RZ(az) @ T(ri_tp - 300, 220 * (k - 1), 0))[:3, 3]; A.add('sea_cable_core', pipe(under_deck((q[0], q[1], W.tp_platform_z - 100), r + RD + 80 * k, i, k), 62, r=0, n=12), 'cable_red', why='66 kV of the neighbour, one phase a cable')
    for a in range(136, 184, 8): so, at = beam_between((ri(16000) - 26, 0, 0), (RD + (3480 if a < 172 else 3700), 0, 0), lambda l: channel(l, 60, 80, 6)); A.add('cable_arm', so, 'galvanised', P(a, 0, RUN - 30 - 31 - 2) @ at, why='the cables lie on arms, not on each other'); A.add('cable_arm_plate', join(plate(160, 200, 20, r=8), *[mv(hx(16, 4), T(x, y, 20)) for x in (-50, 50) for y in (-70, 70)]), 'galvanised', on_wall(a, RUN - 63, sag(200, 16000)) @ RY(90))
def cables(A):
    top = (F.NAC @ T(*PORT.hv_down[0]))[2, 3]; tw = 100; hv = [(200, a, 95, 'cable_red', 'hv_cable') for a in (90, 210, 330)]; small = [(330, 360 / 7 * i + 12, 40 if i == 0 else 30, 'cable_earth' if i == 0 else 'cable_grey', 'earth_lead' if i == 0 else 'control_cable') for i in range(7)]; C = hv + small
    lat = [r * math.sin(math.radians(a + tw - TRAY - 180)) for r, a, *_ in C]; order = np.argsort(lat); w = [125 if C[i][2] > 90 else 50 for i in order]; e = np.cumsum([0] + w) - sum(w) / 2; lane = {int(i): (e[k] + e[k + 1]) / 2 for k, i in enumerate(order)}       # lanes on the tray in the order in which the loom delivers them: nothing crosses
    low = sorted(range(3), key=lambda i: lane[i])
    zs = sorted({up(132400), up(129000), *range(20000, int(up(129000)), 6000), *[int(JF[j]['z'] + d) for j in JOINTS[1:] for d in (-1400, -1130, -870, -610, -350, 0, 350, 610, 870, 1130, 1400)], 17900}, reverse=True)
    for i, (r, a, d, mat, n) in enumerate(C):
        p = [(r * math.cos(math.radians(a + tw * t)), r * math.sin(math.radians(a + tw * t)), top + (COLLAR - top) * t) for t in np.linspace(0, 1, 26)]; q = RZ(-TRAY)[:3, :3] @ np.array(p[-1]); x0 = q[0]; y = -lane[i]                                        # q: x towards the tray
        x1 = ri(up(132400)) - 124 - d / 2; way = [(x0, q[1], COLLAR), (x0, q[1], COLLAR - 200), (x0 + 330, q[1] * .4 + y * .6, up(134640) - .45 * x0), (x1 * .52 + .15 * x0, y, up(134430) - .22 * x0), (x1 - 420, y, up(134130) - .1 * x0), (x1 - 60, y, up(133420)), (x1, y, up(132400))]
        curve = np.array(spline(way, 34)) @ RZ(TRAY)[:3, :3].T; down = [tuple((on_wall(TRAY, z) @ T(clear(z, 118) + 6 + (30 if d < 90 else 0) + d / 2, lane[i], 0))[:3, 3]) for z in zs]; path = np.r_[np.array(p)[:-1], curve, np.array(down)[1:]]
        if i > 2: path[-1] = (on_wall(TRAY, 18310) @ T(clear(18310, 118) + 36 + d / 2, lane[i], 0))[:3, 3]
        if i < 3: k = 2 - low.index(i); path = np.r_[path[:-1], under_deck(path[-1], 4600 + RD + 114 * k, 2, k, 16)]
        A.add(n, pipe(path, d, r=0, n=14 if d > 60 else 8), mat, why='66 kV from the transformer in the nacelle to the sea' if d > 90 else 'light, control and earth')
    A.add('loom_collar', cut(join(ring(840, 790, 160, 6, 60), *[box(330, 26, 150, 3).translate((230, 0, 75)).rotate((0, 0, a)) for a in range(0, 360, 60)], ring(720, 30, 120, 6, 48).translate((0, 0, 20))), at_all(cyl(99, 400, 0, n=20).translate((0, 0, -100)), [RZ(a + tw) @ T(200, 0, 0) for a in (90, 210, 330)]), at_all(cyl(44, 400, 0, n=12).translate((0, 0, -100)), [RZ(360 / 7 * i + 12 + tw) @ T(330, 0, 0) for i in range(7)])), 'paint_green', T(0, 0, COLLAR), why='above it the cables may twist, below it they stand still')
    for a in (0, 120, 240): R = ri(COLLAR); so, at = beam_between((415, 0, 0), (R - 24, 0, 0), lambda l: rhs(l, 100, 60, 5)); A.add('collar_arm', so, 'galvanised', P(a, 0, COLLAR + 80) @ at, why='carries the hanging weight of the cables to the shell'); A.add('collar_arm_plate', join(plate(240, 160, 20, r=10), *[mv(hx(16, 4), T(x, y, 20)) for x in (-90, 90) for y in (-55, 55)]), 'galvanised', on_wall(a, COLLAR + 80, sag(160, COLLAR)) @ RY(90))
    for z in map(up, (143300, 140300, 138200, 136500)): t = (top - z) / (top - COLLAR); A.add('loom_spacer', cut(cyl(740, 24, 3, n=48), at_all(cyl(96, 60, 0, n=18).translate((0, 0, -20)), [RZ(a + tw * t) @ T(200, 0, 0) for a in (90, 210, 330)]), at_all(cyl(41, 60, 0, n=10).translate((0, 0, -20)), [RZ(360 / 7 * i + 12 + tw * t) @ T(330, 0, 0) for i in range(7)]), cyl(150, 60, 0, n=24).translate((0, 0, -20))), 'plastic_black', T(0, 0, z), why='keeps the cables from rubbing when the nacelle turns')
    for ks in [[k for k, _ in g] for small_, g in itertools.groupby(enumerate(order), key=lambda x: x[1] > 2) if small_]: ys = [(e[k] + e[k + 1]) / 2 for k in ks]; A.add('control_splice_box', join(box(118, 50 * len(ys) + 14, 380, 8).translate((0, 0, 0)), *[gland(30).translate((0, y - sum(ys) / len(ys), 190)) for y in ys]), 'plastic_grey', on_wall(TRAY, 18080) @ T(169, sum(ys) / len(ys), 0), why='the small cables change here from hanging to laid')
    A.add('splice_box_rail', box(12, 800, 40, 1), 'galvanised', [on_wall(TRAY, z) @ T(103, 0, 0) for z in (17960, 18180)])
    # ladders for the cables, left out over the joints; the cables swing clear of the ring there on two cleats with long legs
    edge = [18600] + [JF[j]['z'] + s * 1450 for j in JOINTS[1:] for s in (-1, 1)] + [up(132450)]; mods = [(z0, z1) for a, b in zip(edge[::2], edge[1::2]) for z0, z1 in zip(np.linspace(a, b, math.ceil((b - a) / 3000) + 1)[:-1], np.linspace(a, b, math.ceil((b - a) / 3000) + 1)[1:])]
    for z0, z1 in mods:
        m = z1 - z0; at = on_wall(TRAY, (z0 + z1) / 2) @ T(118, 0, 0); A.add('cable_ladder', join(*[box(6, 24, m - 8, 0).translate((-6, s * 430, 0)) for s in (1, -1)], *[box(20, 860, 30, 0).translate((-10, 0, v)) for v in np.arange(-m / 2 + 150, m / 2, 300)]), 'galvanised', at)
        l_ = 116 - 480 ** 2 / 2 / ri(z0); A.add('cable_ladder_foot', join(box(l_, 6, 40, 0).translate((-l_ / 2 - 2, 0, 0)), box(6, 90, 60, 0).translate((1 - l_, 40, 0)), mv(hx(12, 4), T(4 - l_, 55, 0) @ RY(90))), 'galvanised', [at @ T(0, s * 445, v) @ (np.eye(4) if s > 0 else RX(180)) for s in (1, -1) for v in (-1000, 900)])
    H = sorted(lane[i] for i in range(3)); cl = join(box(6, H[2] - H[0] + 210, 60, 0).translate((3, (H[0] + H[2]) / 2, 0)), *[join(ring(116, 101, 56, 0, n=20), *[box(14, 26, 56, 0).translate((0, s * 66, 28)) for s in (1, -1)], box(20, 60, 56, 0).translate((-51, 0, 28)) - cyl(100, 90, 0, n=20).translate((0, 0, -9)), *[cyl(9, 110, 0, n=6).rotate((0, 90, 0)).translate((-52, s * 66, 28)) for s in (1, -1)]).translate((6 + 95 / 2, y, -28)) for y in H])
    zc = [z for z in np.arange(19400, up(132300), 1500) if not near(z, 1500)]; ext = [JF[j]['z'] + s * 640 for j in JOINTS[1:] for s in (1, -1)]; A.add('hv_cleat', cl, 'aluminium', [on_wall(TRAY, z) @ T(clear(z, 118) + 4, 0, 0) for z in zc + ext], why='holds three cables that push each other apart when a fault passes')
    for z in ext: g = clear(z, 118); A.add('cleat_leg', join(box(g - 14, 50, 60, 2).translate((g / 2 - 7, 0, 0)), box(10, 120, 120, 1).translate((5, 0, 0))), 'galvanised', [on_wall(TRAY, z) @ T(14, y, 0) for y in (H[0] - 80, H[2] + 80)], why='reaches past the flange so that the cable never touches a stud')
    A.add('control_cleat', join(ring(42, 30.6, 24, 0, n=12), box(10, 30, 24, 0).translate((-19, 0, 12)) - cyl(32, 60, 0, n=12).translate((0, 0, -10)), box(30, 12, 24, 0).translate((-34, 0, 12))), 'plastic_black', [on_wall(TRAY, z) @ T(clear(z, 118) + 36 + 15, lane[i], 0) for z in np.arange(20150, up(132300), 1500) if not near(z, 1500) for i in range(3, 10) if C[i][2] < 35])
    # lamps, their conduit and sockets
    zl = np.arange(20500, up(141000), 8000); at = [on_wall(LADDER + 17, z) for z in zl]; A.add('lamp_body', join(box(70, 130, 700, 14).translate((62, 0, 0)), *[box(30, 60, 12, 1).translate((15, 0, v)) for v in (-260, 260)]), 'plastic_grey', at); A.add('lamp_diffuser', box(30, 110, 660, 12).translate((112, 0, 0)), 'lamp', at, why='every 8 m: enough to see the next rung'); A.add('emergency_lamp', join(box(60, 110, 260, 10).translate((32, 0, 0)), box(20, 90, 200, 6).translate((66, 0, 0))), 'plastic_white', [on_wall(LADDER + 17, z + 4000) for z in zl[:-1] if not near(z + 4000, 600)])
    pts = [tuple((on_wall(LADDER + 13, z) @ T(clear(z, 17), 0, 0))[:3, 3]) for z in sorted({17200, 19000, 24000, up(141200), *range(26000, int(up(141000)), 4000), *[int(JF[j]['z'] + d) for j in JOINTS[1:] for d in (-1400, -1130, -870, -610, -350, 0, 350, 610, 870, 1130, 1400)]})]; A.add('conduit', pipe(pts, 25, r=0, n=10), 'galvanised'); A.add('conduit_clip', strap(25), 'galvanised', [on_wall(LADDER + 13, z) @ T(clear(z, 17), 0, 0) for z in np.arange(17500, 141000, 1400) if not near(z, 1450)]); A.add('junction_box', join(box(70, 130, 130, 8).translate((37, 0, 0)), gland(16).translate((37, 0, 65)), gland(16).rotate((180, 0, 0)).translate((37, 0, -65))), 'plastic_grey', [on_wall(LADDER + 13 + side(130, z), z + 420) for z in zl])

# ------------------------------------------------------------------ sway damper
def damper(A):
    r, n = q(780), 8; m = 35300 * S ** 3; h = m / 7.85e-6 / pi / r ** 2; t = h / n; L_ = PEND; zc = PIVOT - L_; c = .6 * r * .7071; rods = [(x * c, y * c) for x in (1, -1) for y in (1, -1)]; hole = [(x, y, 56) for x, y in rods]   # 35.3 t, 9.77 m, 780 (s)
    pl = extrude(circle(2 * r, 96) - CrossSection.batch_boolean([circle(d, 24).translate((x, y)) for x, y, d in hole] + [circle(50, 20).translate((0, s * r * .75)) for s in (1, -1)], OpType.Add), t - .6, 6)
    A.add('damper_plate', pl, 'paint_yellow', [T(0, 0, zc - h / 2 + i * t) for i in range(n)], why='35 t that swing against the tower and take the wave motion out of it', how='flame cut, faced, stacked and clamped by the rods')
    A.add('damper_rod', cyl(50, L_ + h / 2 + 21, 4, n=20), 'machined', [T(x, y, zc - h / 2 - 170) for x, y in rods], why='its length sets the beat: 9.8 m swings in 6.3 s, as the tower does'); A.add('damper_rod_nut', join(nut(48), nut(48).translate((0, 0, 40)), ring(130, 52, 16, 2, 30).translate((0, 0, -16))) - cyl(50, 200, 0, n=20).translate((0, 0, -60)), 'bolt_zinc', [T(x, y, zc + h / 2 + 16) for x, y in rods] + [T(x, y, zc - h / 2 - 16) @ RX(180) for x, y in rods])
    A.add('rod_eye', join(ring(150, 70, 80, 6, 36).rotate((90, 0, 0)).translate((0, 40, 0)), cyl(86, 90, 4, n=24).translate((0, 0, -150))), 'machined', [T(x, y, PIVOT) for x, y in rods]); A.add('rod_pin', cyl(70, 220, 5, n=24).rotate((90, 0, 0)).translate((0, 110, 0)), 'ground', [T(x, y, PIVOT) for x, y in rods]); A.add('rod_clevis', join(*[extrude(CrossSection.hull_points([(-110, 130), (110, 130)] + [(75 * math.cos(a), 75 * math.sin(a)) for a in np.linspace(pi, 2 * pi, 12)]) - circle(71, 24), 26).rotate((90, 0, 0)).translate((0, y, 0)) for y in (-48, 74)], box(260, 230, 24, 2).translate((0, 0, 142))), 'paint_yellow', [T(x, y, PIVOT) for x, y in rods])
    zb = PIVOT + 154 + 200; R = ri(zb)
    for s in (1, -1): l = 2 * math.sqrt(R * R - (c + 40) ** 2) - 84; A.add('damper_beam', ibeam(l, 400, 260, 24, 13), 'paint_yellow', T(0, s * c, zb), why='carries the whole weight to the shell', how='rolled section, end plates welded on'); A.add('damper_beam_stiffener', box(12, 120, 350, 1), 'paint_yellow', [T(x, s * c + v * 68, zb) for x in (-1800, -c, c, 1800) for v in (1, -1)])
    for s in (1, -1):
        for e in (1, -1): az = math.degrees(math.atan2(s * c, e * math.sqrt(R * R - c * c))); w = on_wall(az, zb, sag(420, zb)); A.add('damper_beam_seat', join(box(26, 420, 700, 3).translate((13, 0, -120)), box(330, 300, 26, 2).translate((180, 0, -214)), *[extrude([(0, -227), (320, -227), (0, -470)], 16).rotate((90, 0, 0)).translate((20, y, 0)) for y in (-100, 116)]), 'paint_yellow', w); A.add('damper_seat_bolt', hx(24, 20), 'bolt_zinc', [w @ T(26, y, v) @ RY(90) for y in (-182, 182) for v in (-420, -300, -60, 60, 180)])
    # oil dampers between block and wall frame
    az0 = [13, 103, 193, 283]; Rr = min(r + q(1850) + 250 + 97, ri(zc) - sag(330, zc) - 97 - 12 - 60)
    for a in az0:
        p0, p1 = np.array([(r - 40) * math.cos(math.radians(a)), (r - 40) * math.sin(math.radians(a)), zc + h / 2 + 60]), np.array([ri(zc + 3000) * .97 * math.cos(math.radians(a + 12)), ri(zc + 3000) * .97 * math.sin(math.radians(a + 12)), zc + 3000]); d = (p1 - p0) / np.linalg.norm(p1 - p0); l = np.linalg.norm(p1 - p0); A.add('oil_damper_body', cut(join(cyl(140, l * .56 - 72, 8, n=32), ring(170, 100, 40, 4, 32), ring(170, 100, 40, 4, 32).translate((0, 0, l * .56 - 112))), cyl(57, l * .2, 0, n=20).translate((0, 0, -5))), 'paint_blue', aim(p0 + d * l * .44, d), why='turns the swing into heat'); A.add('oil_damper_rod', cyl(56, l * .5 - 72, 3, n=20), 'ground', aim(p0 + d * 72, d)); A.add('oil_damper_eye', join(ring(120, 50, 60, 4, 28).rotate((90, 0, 0)).translate((0, 30, 0)), box(110, 90, 20, 2).translate((0, 0, 62))), 'machined', [aim(p0, d), aim(p1, -d)]); A.add('oil_damper_wall_plate', join(box(24, 260, 260, 3).translate((12, 0, 0)), box(24, 90, 90, 2).translate((33, 0, 0))), 'paint_yellow', on_wall(a + 12, zc + 3000, sag(260, zc)))
    # stop ring, open at the ladder
    gap = 15; ar = np.radians(np.linspace(LADDER + gap, LADDER + 360 - gap, 72)); A.add('stop_ring', pipe(np.c_[Rr * np.cos(ar), Rr * np.sin(ar), 0 * ar + zc], 194, 16, r=0, n=20), 'paint_yellow', why='catches the block in a storm; open at the ladder', how='tube 194 x 16, rolled and welded')
    bz = [a for a in np.arange(16) * 22.5 + LADDER + 11.25 if abs((a - LADDER + 180) % 360 - 180) > gap]; A.add('stop_buffer', join(cyl(250, 60, 10, n=36), cyl(210, 60, 14, n=36).translate((0, 0, 50)), cyl(170, 60, 16, d2=130, n=36).translate((0, 0, 98))), 'rubber', [P(a, Rr - 118.4, zc) @ RY(-90) for a in bz], why='cellular rubber, takes the hit of 53 t of force'); A.add('buffer_plate', plate(280, 280, 18, [(x, y, 18) for x in (-110, 110) for y in (-110, 110)], 20), 'galvanised', [P(a, Rr - 100.4, zc) @ RY(-90) for a in bz]); A.add('buffer_bolt', hx(16, 17), 'bolt_zinc', [P(a, Rr - 100.4, zc) @ RY(-90) @ T(x, y, 18) for a in bz for x in (-110, 110) for y in (-110, 110)])
    for k in range(8): a = LADDER + 22.5 + 45 * k; w = on_wall(a, zc, sag(330, zc)); g = ri(zc) - sag(330, zc) - Rr - 97 - 12; A.add('stop_ring_bracket', join(box(20, 330, 420, 3).translate((10, 0, 0)), *[box(g, 18, 300, 2).translate((g / 2 + 15, y, 0)) for y in (-90, 90)]), 'paint_yellow', w); A.add('stop_bracket_weld', weld([(20, -90, -150), (20, -90, 150)], 9), 'weld', [w @ T(0, 0, 0), w @ T(0, 180, 0)])

# ------------------------------------------------------------------ door and door deck
def door(A):
    m = door_at(); w, h = W.door['w'], W.door['h']; o = oval(w + 176, h + 176); i = oval(w, h)
    A.add('door_frame', extrude(o - i, 255, 6), 'paint_tower', m @ T(0, 0, -200), why='gives back the steel that the opening took out', how='forged oval, 88 thick, welded in before painting'); A.add('door_seal', Manifold.extrude(i.offset(14, JoinType.Round) - i.offset(-6, JoinType.Round), 16), 'rubber', m @ T(0, 0, 55))
    leaf = join(extrude(i.offset(24, JoinType.Round), 14, 2), *[box(w * .8, 40, 40, 2).translate((0, y, -20)) for y in (-800, -350, 200, 700)]) - at_all(slot(360, 14).extrude(60).translate((0, 0, -20)), [T(0, -640 + 30 * k, 0) for k in range(7)]); D = m @ T(-w / 2 - 40, 0, 73) @ RY(-72) @ T(w / 2 + 40, 0, 0)
    A.add('door_leaf', leaf, 'paint_tower', D, why='opens outwards, wind closes it'); A.add('door_louvre', box(380, 6, 26, 1), 'stainless', [D @ T(0, -652 + 30 * k, 22) @ RX(38) for k in range(8)]); A.add('door_handle', join(cyl(60, 10, 2, n=24), pipe([(0, 0, 8), (0, 0, 60), (150, 0, 60)], 20, r=20)), 'stainless', D @ T(w / 2 - 60, -60, 28)); A.add('door_lock', join(box(90, 200, 14, 4), cyl(26, 14, 2, n=18).translate((0, -60, 7))), 'stainless', D @ T(w / 2 - 60, -90, 21)); A.add('door_hinge', join(cyl(44, 170, 3, n=20).rotate((90, 0, 0)).translate((-4.5, 85, 0)), box(64, 150, 16, 2).translate((-2, 0, -10))), 'galvanised', [m @ T(-w / 2 - 50, y, 77.6) for y in (-700, 0, 700)]); A.add('door_stay', pipe([(-100, h / 2 + 35, 59), (-w / 2 + 103.2, h / 2 - 60, 498.5)], 16, r=0), 'stainless', m, why='holds the open leaf against the wind')
    A.add('door_lamp', join(box(500, 110, 90, 20), box(440, 90, 20, 8).translate((0, -10, 46))), 'lamp', m @ T(0, h / 2 + 330, 44)); A.add('door_sign', plate(300, 300, 3, r=20), 'label_yellow', m @ T(w / 2 + 330, 250, 34)); A.add('door_sign_text', join(text('66 kV', 60, 1.2), text('DANGER', 40, 1.2).translate((0, -80, 0))), 'plastic_black', m @ T(w / 2 + 330, 290, 37)); A.add('door_sign_leg', join(*[cyl(16, 35 + x * x / od(W.door['sill']) + 6, 0, n=12).translate((x, 250 + v, -x * x / od(W.door['sill']) - 6)) for x in (w / 2 + 210, w / 2 + 450) for v in (-120, 120)]), 'stainless', m, why='stands the flat plate off the round shell'); zr = W.door['sill'] + h + 130; A.add('rain_drip', ring(od(zr) + 90, od(zr) + 4, 24, 4, 180) ^ box(2400, w + 300, 80, 0).translate((od(zr) / 2, 0, 12)), 'paint_tower', P(DOOR, 0, zr))
def door_deck(A):
    z = DOOR_DECK; R = ri(z)
    for i in range(3):       # 66 kV switchgear, three bays in one line
        with A.inside(P(187, R - 790, z) @ T(0, (i - 1) * 864, 0)):
            A.add('hv_switchgear_bay', cabinet(860, 700, 2150), 'paint_grey', T(0, 0, 60), why='cuts this turbine off from the string of its neighbours'); A.add('hv_switchgear_plinth', box(700, 860, 60, 2, base=True), 'paint_dark'); A.add('gas_tank', cyl(420, 760, 30).rotate((90, 0, 0)), 'stainless', T(0, 380, 2450)); A.add('tank_saddle', box(300, 50, 90, 3).translate((0, 0, 45)) - cyl(420, 90, 0).rotate((90, 0, 0)).translate((0, 45, 240)), 'galvanised', [T(0, y, 2210) for y in (-250, 250)]); A.add('gas_gauge', join(cyl(90, 40, 4), cyl(76, 6, 1).translate((0, 0, 38))), 'label_white', T(-349.5, 0, 1750) @ RY(-90)); A.add('switch_handle', join(cyl(70, 20, 3), box(200, 30, 24, 6).translate((60, 0, 28))), 'paint_red', T(-349.5, 0, 1150) @ RY(-90)); A.add('bay_label', text(('SEA 1', 'SEA 2', 'TURBINE')[i], 60, 1.5), 'plastic_black', T(-349.8, 0, 2060) @ RY(-90) @ RZ(-90)); A.add('bay_lamp', cyl(28, 14, 4, n=16), ('lamp_green', 'lamp_green', 'lamp_red')[i], T(-349.5, 180, 1900) @ RY(-90))
    for i, (n, mat) in enumerate((('tower_controller', 'paint_white'), ('low_voltage_board', 'paint_white'), ('battery_cabinet', 'paint_white'), ('network_cabinet', 'paint_dark'))):
        with A.inside(P(228 if i < 2 else 312, R - 420, z) @ T(0, (i % 2 - .5) * 766, 0)): A.add(n, cabinet(760, 480, 1950), mat, T(0, 0, 100)); A.add('cabinet_plinth', box(480, 760, 100, 2, base=True), 'paint_dark'); A.add('cabinet_handle', join(box(24, 40, 190, 6), box(40, 26, 60, 6).translate((-20, 0, 40))), 'plastic_black', T(-251, 300, 1100)); A.add('cabinet_sign', plate(120, 120, 2, r=6), 'label_yellow', T(-239.5, 0, 1750) @ RY(-90))
    with A.inside(P(20, R - 420, z)): A.add('dehumidifier', join(box(420, 700, 900, 14, base=True), *[box(6, 520, 10, 0).translate((-212, 0, 300 + 26 * k)) for k in range(14)]), 'paint_blue', T(0, 0, 80), why='keeps the air under 60 % so that nothing rusts'); A.add('dry_air_duct', pipe([(60, 0, 980), (60, 0, 2300), (60, 600, 2600)], 200, 2, r=260), 'foil'); A.add('dehumidifier_foot', cyl(60, 80, 4, n=20), 'rubber', [T(x, y, 0) for x in (-150, 150) for y in (-280, 280)])
def cabinet(w, d, h, lines=True):
    """steel cabinet, its door towards the middle (-x), standing on z=0"""
    b = box(d, w, h, 4, base=True); c = [box(8, 3, h - 80, 0).translate((-d / 2, y, h / 2)) for y in (-w / 2 + 24, w / 2 - 24, 0)] + [box(8, w - 48, 3, 0).translate((-d / 2, 0, v)) for v in (40, h - 40)] + [box(14, w * .5, 7, 0).translate((-d / 2, 0, 160 + 18 * k)) for k in range(9)]; return cut(b, c)

# ------------------------------------------------------------------ small things on the decks
def loose(A):
    z = DECKS['F4']; R = ri(z); a = P(200, R - 520, z); f = JF['F4']; at = polar(f['n'], f['bcd'] / 2, f['z'])[79]
    A.add('tensioner', join(lathe([(36, 0), (92, 0), (94, 4), (94, 150), (80, 158), (80, 210), (36, 210)], 48), elbow_fitting(14).translate((70, 0, 208))), 'paint_red', at @ T(0, 0, f['t'] + 90), why=f'188 mm across: {pi * f["bcd"] / f["n"] - 94 - BOLT[f["d"]][3] / 2:.0f} mm clear of the next washer', how='stretches the stud, then the nut is run down by hand'); A.add('tensioner_bridge', cut(cyl(188, 89, 3, n=40), cyl(126, 200, 0, n=30).translate((0, 0, -10)), box(90, 300, 60, 0).translate((0, 0, 40)), box(80, 300, 300, 0).translate((40 + 68, 0, 0))), 'machined', at @ T(0, 0, f['t'] + .6), why='straddles the nut; the window lets a hand run the nut down, and the flat side is there because the wall stands 71 mm from the stud')
    with A.inside(a): A.add('pump_tank', box(520, 380, 260, 16, base=True), 'paint_red', T(0, 0, 60)); A.add('pump_motor', join(cyl(170, 260, 8), *[ring(186, 168, 6, 1, 36).translate((0, 0, 30 + 16 * k)) for k in range(12)]), 'paint_grey', T(-80, 0, 320)); A.add('pump_block', box(150, 150, 120, 6), 'machined', T(130, 0, 380)); A.add('pump_gauge', join(cyl(120, 45, 5), cyl(104, 4, 1).translate((0, 0, 44))), 'label_white', T(130, 0, 500) @ RY(-90)); A.add('pump_frame', join(*[pipe([(x, -210, 20), (x, -210, 640), (x, 210, 640), (x, 210, 20)], 30, r=60) for x in (-280, 280)]), 'paint_dark')
    hose = spline([(a @ T(130, 60, 470))[:3, 3], (a @ T(-200, 500, 900))[:3, 3], (a @ T(-500, 1100, 200))[:3, 3], (at @ T(-600, 0, -900))[:3, 3], (at @ T(-250, 0, f['t'] + 380))[:3, 3], (at @ T(94, 0, f['t'] + 322))[:3, 3]], 50); A.add('tensioner_hose', pipe(hose, 14, r=0, n=8), 'hose_black', floats=True)
    for k, z in DECKS.items():
        if k == 'yaw': continue
        for az in (LADDER - 24,): A.add('extinguisher', join(cyl(150, 480, 30, n=28), cyl(40, 60, 4, n=16).translate((0, 0, 478)), box(20, 120, 40, 6).translate((0, 30, 545))), 'paint_red', on_wall(az, z + 130) @ T(116, 0, 0)); A.add('extinguisher_bracket', join(box(8, 160, 300, 1).translate((4, 0, 240)), ring(162, 152, 30, 1, 32).translate((86 + 27, 0, 120)), ring(162, 152, 30, 1, 32).translate((86 + 27, 0, 380)), *[box(30, 20, 30, 1).translate((20, 0, v)) for v in (135, 395)]), 'galvanised', on_wall(az, z + 130, sag(160, z)))
        A.add('deck_sign', plate(420, 200, 3, r=14), 'label_white', on_wall(LADDER - 14, z + 1800, sag(420, z)) @ RY(90) @ RZ(90)); A.add('deck_sign_text', text(f'{z / 1000:.1f} m', 90, 1.4), 'plastic_black', on_wall(LADDER - 14, z + 1800, sag(420, z) + 3) @ RY(90) @ RZ(90)); A.add('anchor_point', lug(70, 14, 34), 'paint_yellow', [on_wall(az, z + 2000) @ RY(90) for az in (LADDER - 8, LADDER + 8, 0, 180)], why='tie yourself on before the hatch opens')

def crates(A):
    """what a crew leaves on a working floor, and the lamps outside"""
    for k, az in (('F2', 330), ('F3', 300), ('F4', 320), ('damper', 330)):
        z = DECKS[k]; R = ri(z)
        with A.inside(P(az, R - 520, z)): A.add('bolt_crate', cut(box(400, 600, 260, 8, base=True), box(370, 570, 300, 4, base=True).translate((0, 0, 14))), 'plastic_grey'); A.add('spare_bolt', join(cyl(60, 180, 3, n=14), Manifold.extrude(CrossSection.circle(48, 6), 50)).rotate((0, 90, 0)), 'bolt_black', [T(-110 + 5 * i, -200 + 100 * i, 58) for i in range(5)]); A.add('grease_tin', join(cyl(160, 180, 4, n=28), cyl(166, 14, 3, n=28).translate((0, 0, 172))), 'paint_blue', T(0, 420, 0)); A.add('torque_wrench', join(cyl(28, 620, 4, n=14), cyl(60, 60, 5, n=20).rotate((90, 0, 0)).translate((0, 30, 640)), cyl(38, 150, 6, n=16)).rotate((0, 90, 0)), 'machined', T(-330, -300, 31) @ RZ(90))
    z = DECKS['yaw']; R = ri(z)
    with A.inside(P(200, R - 420, z)): A.add('rescue_box', box(420, 760, 420, 20, base=True), 'paint_orange', why='rope and brake to lower a hurt person 127 m'); A.add('rescue_box_latch', box(12, 60, 90, 3), 'stainless', [T(-216.2, y, 330) for y in (-220, 220)])
    z = mid(82000); R = od(z) / 2                                                               # red lamps half way up, on four sides (a)
    A.add('tower_light', join(cyl(120, 40, 6, n=24), lathe([(0, 40), (52, 40), (52, 110), (36, 138), (0, 142)], 24)), 'lamp_red', [P(a, R + 170, z) for a in (0, 90, 180, 270)], why='an aircraft must see the tower below the nacelle too'); A.add('tower_light_bracket', join(box(180, 90, 12, 2).translate((90, 0, -6)), box(14, 160, 200, 3).translate((8, 0, -40)), extrude([(10, -12), (150, -12), (10, -110)], 10).rotate((90, 0, 0)).translate((0, 5, 0))), 'paint_tower', [P(a, R + 1, z) for a in (0, 90, 180, 270)])

def build():
    A = Asm('tower', F.WORLD); shell(A); joints(A)
    for k, z in DECKS.items():
        if k == 'yaw': deck(A, k, z, lift=False, tray=False, more={'loom': circle(790, 48)})
        else: deck(A, k, z, shut=k != 'F4')
    crates(A); ladder_run(A); lift(A); cables(A); sea_cables(A); damper(A); door(A); door_deck(A); loose(A); return A
