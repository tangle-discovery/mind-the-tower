"""Rear frame, floors, gratings, stairs, ladders, rails, crane, hatches, lamps. NAC frame: origin on the yaw axis at the tower top face, x downwind, y left, z up.
Places and main levels come from layout.py (N, B, Y, ROOM). Section sizes, bolt patterns, plate thicknesses and lamp positions in this file are assumed by the builder unless a comment says calculated."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from kit import *
from layout import *

ZF, ZD, ZB = N.floor, N.deck, N.beam_top                       # floor, upper deck, top of the frame's beams
YG, YS = N.side_beam_y                                         # main girders, side beams
FR = 'paint_grey'                                              # the frame's paint
GIR, CRO, OUT, SID, OCT, STR = (700, 320, 32, 16), (480, 220, 20, 12), (340, 200, 16, 10), (240, 120, 9.8, 6.2), (300, 150, 10.7, 7.1), (133, 140, 8.5, 5.5)   # h, b, flange, web (a): welded girder, HEA 480 like, welded, IPE 240, IPE 300, HEA 140
DECKB = (160, 160, 13, 8)                                      # HEB 160: the deck beams have to stay over the transformer room (z 4000)
RING_R, DR_R = q(3240), q(395)                                 # floor edge round the casting; round hole for each yaw drive (cad/nacelle/house.py)
OCT_A = q(3990)                                                # flat to centre of the eight-sided ring beam round the yaw drives (a)
PADS = (q(1500), -q(1070))                                     # bracket stations: x=0 of layout sits behind the drive at 90 degrees, so the front one moved to the gap at 108 degrees
XC = [q(4000), q(5400), q(6790), q(9110)]                      # cross beams between the girders (centres)
XO = [q(1500), q(2050), q(3050), q(4000), q(5400), q(6790), q(7750), q(8700)]   # outriggers girder to side beam
COL_Y = q(4650) + 80                                           # column centre: inner flange flush with the rooms' outer wall
YI = {'front': q(2400), 'rear': q(1350)}                       # inner edge of the upper decks: past the casting's nose; past the transformer
XDECK, XSPLIT = (-q(4250), q(9250)), q(2950)
HX, HY = N.hatch['x'], N.hatch['y']
BMIN = 40000


# ------------------------------------------------------------------ small things of our own
def hw(z, x):
    """half width of the cover's inside at station x and height z, less the ribs (130) and the skin: calculated from cover_section"""
    p = cover_section(x, 360); m = p[:, 0] > 0; p = p[m]; o = np.argsort(p[:, 1]); return float(np.interp(z, p[o, 1], p[o, 0])) - 145
@functools.lru_cache(None)
def hexb(d, l=0, n=1):
    """plain hexagon screw with chamfer and washer, for the hundreds of small ones; l is the shank below"""
    af, h, w = _B(d)[1], _B(d)[2], max(1, .16 * d); s = [cyl(_B(d)[3], w, 0, n=16), Manifold.extrude(CrossSection.circle(af / math.sqrt(3), 6), h * .8).translate((0, 0, w - .2)), Manifold.extrude(CrossSection.circle(af / math.sqrt(3), 6), h * .2, 0, 0, (.86, .86)).translate((0, 0, w - .3 + h * .8))]
    return join(s + ([cyl(d, l + .5, 0, n=8).translate((0, 0, -l))] if l else []))
def _B(d): return BOLT[d] if d in BOLT else BOLT[min(BOLT, key=lambda k: abs(k - d))]
@functools.lru_cache(None)
def stripe(d):
    """torque mark: over the head, down its side and on to the plate"""
    af, h, w = _B(d)[1], _B(d)[2], .16 * d; b = d * .16; return join(box(af * .62, b, 1.2, 0).translate((af * .22, 0, w + h + .4)), box(1.2, b, h + w, 0).translate((af * .53, 0, (h + w) / 2 + .6)), box(af * .5, b, 1, 0).translate((af * .77, 0, .5)))
def bead(p, leg, closed=False): """weld bead, coarser than the kit's"""; return weld(p, leg, closed, step=leg * 2.6)
def bolts(A, name, d, l, ats, mark=True, nut_l=None, mat='bolt_zinc', small=False):
    """structure bolts with torque marks; nut_l: grip length, puts washer and nut on the far side"""
    A.add(name, hexb(d, l) if small else bolt(d, l), mat, ats)
    if mark: A.add(name + '_torque_mark', stripe(d), 'marking_red', ats)
    if nut_l is not None: A.add(name + '_nut', join(hexnut(d), cyl(_B(d)[3], .16 * d, 0, n=16)), mat, each(ats, T(0, 0, -nut_l) @ RX(180)))
@functools.lru_cache(None)
def hexnut(d): return Manifold.extrude(CrossSection.circle(_B(d)[1] / math.sqrt(3), 6) - circle(d * .98, 16), .8 * d).translate((0, 0, .16 * d))
def ongrid(nu, nv, du, dv, n=0): """places on a plate: u along local x, v along local y, centred"""; return [T((i - (nu - 1) / 2) * du, (j - (nv - 1) / 2) * dv, n) for i in range(nu) for j in range(nv)]
def fr(p, x, z): """frame at p with z along `z` and x along `x`"""; m = np.eye(4); x, z = np.array(x, float), np.array(z, float); x, z = x / np.linalg.norm(x), z / np.linalg.norm(z); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, np.cross(z, x), z, p; return m


def _near(A, words, bad=()):
    """every place of the parts whose name matches: part, place, box"""
    import fnmatch; o = []
    for p in A.parts:
        if any(fnmatch.fnmatch(p['name'], w) for w in words) and not any(fnmatch.fnmatch(p['name'], w) for w in bad):
            b = np.array(p['solid'].bounding_box()).reshape(2, 3); c = np.array([[b[i, 0], b[j, 1], b[k, 2], 1] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
            for a in p['at']: q = (c @ a.T)[:, :3]; o.append((p, a, np.r_[q.min(0), q.max(0)]))
    return o, np.array([x[2] for x in o]) if o else np.zeros((0, 6))
def _hits(A, p, a, C, Bx):
    b = np.array(p['solid'].bounding_box()).reshape(2, 3); q = (np.array([[b[i, 0], b[j, 1], b[k, 2], 1] for i in (0, 1) for j in (0, 1) for k in (0, 1)]) @ a.T)[:, :3]; lo, hi = q.min(0), q.max(0)
    return [C[i] for i in np.flatnonzero((Bx[:, :3] < hi - .3).all(1) & (Bx[:, 3:] > lo + .3).all(1)) if C[i][0] is not p]
def fit(A, names, cutters, bad=()):
    """drill and cope: takes the cutters' bodies out of every place of the named parts, as the shop does before welding; crumbs fall away"""
    C, Bx = _near(A, cutters, bad); T_, _ = _near(A, names); done = {}
    for p in [q for i, q in enumerate(A.parts) if any(q is t[0] for t in T_)]:
        keep, new = [], []
        for a in p['at']:
            h = _hits(A, p, a, C, Bx); inv = np.linalg.inv(a); n = cut(p['solid'], *[mv(c['solid'], inv @ m) for c, m, _ in h]) if h else p['solid']
            if h and p['solid'].volume() - n.volume() > 20:
                d = n.decompose(); v = max(x.volume() for x in d); d = [x for x in d if x.volume() > .03 * v]; new.append(({**p, 'solid': join(d), 'at': [a]}))
            else: keep.append(a)
        done[id(p)] = ([{**p, 'at': keep}] if keep else []) + new
    A.parts = [y for p in A.parts for y in (done[id(p)] if id(p) in done else [p])]
def drop(A, name, against, also=(), bad=()):
    """leave out the places of a small repeated part where something else already stands"""
    C, Bx = _near(A, against, bad); gone = set()
    for p in A.parts:
        if p['name'] != name: continue
        ok = []
        for a in p['at']:
            inv = np.linalg.inv(a)
            if any((p['solid'] ^ mv(c['solid'], inv @ m)).volume() > 60 for c, m, _ in _hits(A, p, a, C, Bx)): gone.add(np.round(a, 1).tobytes())
            else: ok.append(a)
        p['at'] = ok
    for p in A.parts:
        if p['name'] in also: p['at'] = [a for a in p['at'] if np.round(a, 1).tobytes() not in gone]
    A.parts = [p for p in A.parts if p['at']]
def dplate(x, y, t, holes, n=12): """drilled plate without chamfer, for the many joints"""; return Manifold.extrude(rect(x, y) - CrossSection.batch_boolean([circle(d, n).translate((a, b)) for a, b, d in holes], OpType.Add), t)
@functools.lru_cache(None)
def grate(x, y): """deck grating 41 x 100, bars 30 x 3 along x: lighter than the kit's 34 mm mesh"""; return grating(x, y, 30, 41)
@functools.lru_cache(None)
def conduit_clip(d): return join(cut(box(d + 14, 24, d / 2 + 8, 1).translate((0, 0, -d / 4 + 4)), cyl(d, 60, 0, n=12).translate((0, 0, -30)).rotate((90, 0, 0))), box(d + 44, 24, 3, .5).translate((0, 0, d / 2 + 1.5)))
def rail(A, path, prefix='rail', step=1200, toe=True, mat='paint_yellow'):
    """the kit's handrail with a lighter foot"""
    o = handrail(path, step=step, toe=toe); A.add(prefix + '_post', cyl(42.4, 1100 - 18, 0, n=16), mat, o['post'][1], how='tube 42.4 x 2.6, hot dip galvanised and painted'); A.add(prefix + '_top', o['rail'], mat, why='1100 high: stops a leaning person'); A.add(prefix + '_knee', o['knee'], mat)
    A.add(prefix + '_foot', dplate(110, 110, 10, [(a, b, 14) for a in (-38, 38) for b in (-38, 38)]) - cyl(42.4, 30, 0, n=16).translate((0, 0, -5)), mat, o['foot'][1]); A.add(prefix + '_foot_screw', hexb(12, 9), 'bolt_zinc', [m @ T(a, b, 10) for m in o['foot'][1] for a in (-38, 38) for b in (-38, 38)])
    A.add(prefix + '_foot_weld', bead([(21.2 * math.cos(t), 21.2 * math.sin(t), 11) for t in np.linspace(0, 2 * pi, 17)][:-1], 5, True), 'weld', o['foot'][1])
    if toe: A.add(prefix + '_toe', sweep([(0, 21.3), (100, 21.3), (100, 26.3), (0, 26.3)], np.asarray(path, float) + [0, 0, 11], up=(0, 0, 1)), mat)


# ------------------------------------------------------------------ beams
JOINTS, STIFF = {}, {}
def beam(A, name, a, b, sec, stiff=0, ends='EE', mat=FR, seam=False, cuts=(), why='', how='', twin=True):
    """an I beam whose TOP centre line runs from a to b. ends: E end plate bolted to a connection plate of the neighbour, W welded all round, - free with a cap. stiff: pitch of web stiffeners"""
    h, bb, tf, tw = sec; a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.linalg.norm(b - a); tp = 25 if h > 450 else 20 if h > 280 else 14
    a2, b2 = a + d * (tp * 2 if ends[0] == 'E' and twin else tp if ends[0] in 'E-' else 0), b - d * (tp * 2 if ends[1] == 'E' and twin else tp if ends[1] in 'EF-' else 0); down = np.array([0, 0, -h / 2]) if abs(d[2]) < .9 else np.zeros(3)
    s, m = beam_between(a2 + down, b2 + down, lambda l: ibeam(l, h, bb, tf, tw)); L_ = np.linalg.norm(b2 - a2)
    if cuts: s = cut(s, *[mv(c, np.linalg.inv(m)) for c in cuts])
    A.add(name, s, mat, m, why=why, how=how or 'rolled section, sawn, drilled, blasted and painted')
    yax = m[:3, 1]; zax = m[:3, 2]
    for k, p, o in ((0, a2, -d), (1, b2, d)):
        e = ends[k]
        if e == 'W': 
            A.add('end_weld', bead([p + down + yax * u + zax * v for u, v in ((-bb / 2, h / 2 - tf), (bb / 2, h / 2 - tf))], tf * .5), 'weld'); A.add('end_weld', bead([p + down + yax * tw / 2 + zax * v for v in (-h / 2 + tf, h / 2 - tf)], tw * .6), 'weld'); A.add('end_weld', bead([p + down - yax * tw / 2 + zax * v for v in (-h / 2 + tf, h / 2 - tf)], tw * .6), 'weld'); continue
        F_ = A._m @ fr(p + down, yax, o); JOINTS.setdefault((h, bb, tp, 'E' if e == 'F' else e, twin and e != 'F'), []).append(F_)
    if stiff:
        n = max(1, int(L_ / stiff)); STIFF.setdefault(sec, []).extend([A._m @ m @ T((i + .5) * L_ / n - L_ / 2, 0, 0) for i in range(n)])
    if seam:
        for su in (1, -1):
            for sv in (1, -1): A.add('girder_seam_weld', bead([m[:3, :3] @ np.array([u, su * (tw / 2 + 3), sv * (h / 2 - tf - 3)]) + m[:3, 3] for u in (-L_ / 2 + 10, L_ / 2 - 10)], 9), 'weld', how='submerged arc, both sides')
    return m, L_
def finish_beams(A):
    for (h, bb, tp, e, twin), ats in JOINTS.items():
        r = max(2, min(5, int((h - 60) / (95 if h > 450 else 80)) + 1)); d = 24 if h > 450 else 20 if h > 280 else 16; w = max(bb, 4.6 * d + 20); g = w - 2.6 * d; dv = (h - 5.2 * d) / (r - 1); pat = ongrid(2, r, g if g > 90 else 90, dv)
        pl = dplate(max(w, 90 + 2.6 * d), h, tp, [(p[0, 3], p[1, 3], d + 2) for p in pat])
        if e == '-': A.add('beam_cap_plate', box(bb, h, tp, 1.5, True), FR, ats); continue
        A.add('end_plate', pl, FR, ats, why='shop welded to the beam, so that the site joint is only bolts', how='plasma cut, drilled, welded all round')
        A.add('end_plate_weld', bead([(-bb / 2, h / 2 - 22, -4), (bb / 2, h / 2 - 22, -4)], 8), 'weld', ats); A.add('end_plate_weld', bead([(8, -h / 2 + 24, -4), (8, h / 2 - 24, -4)], 7), 'weld', ats); A.add('end_plate_weld', bead([(-8, -h / 2 + 24, -4), (-8, h / 2 - 24, -4)], 7), 'weld', ats)
        if twin: A.add('connection_plate', pl, FR, each(ats, T(0, 0, tp)), why='the neighbour\'s half of the joint, welded between its flanges')
        b_ = [a @ p @ RX(180) for a in ats for p in pat]; bolts(A, f'joint_bolt_m{d}', d, tp + (tp if twin else 13) + 2, b_, nut_l=tp + (tp if twin else 13), small=True)
    for (h, bb, tf, tw), ats in STIFF.items():
        w = (bb - tw) / 2 - 3; hh = h - 2 * tf; c = min(28, w * .35); s = extrude([(0, -hh / 2 + c), (c, -hh / 2), (w, -hh / 2), (w, hh / 2), (c, hh / 2), (0, hh / 2 - c)], 10, .8).rotate((90, 0, 90)).translate((-5, tw / 2, 0)); wd = bead([(6, tw / 2 + 2, -hh / 2 + c), (6, tw / 2 + 2, hh / 2 - c)], 6)
        two = [a @ k for a in ats for k in (np.eye(4), RZ(180))]; A.add('web_stiffener', s, FR, two, why='stops the thin web from buckling where a load comes in', how='cut plate with clipped corners, fillet welded'); A.add('web_stiffener_weld', wd, 'weld', two)


def brackets(A):
    """four welded knees that hang the frame on the bedplate: 16 M36 each into the casting's pads, base plate bolted on the beam below"""
    y0, z0, z1 = q(3000), q(700), q(1100); zc = (z0 + z1) / 2; w = q(400); WB = (-105, 0, 105)
    pat = ongrid(4, 4, 105, 105); wall = plate(w, z1 + 40 - ZB - 30, 40, [(p[0, 3], p[1, 3] + zc - (z1 + 40 + ZB + 30) / 2, 39) for p in pat], c=3)
    zm = (z1 + 40 + ZB + 30) / 2; hi = z1 + 40 - ZB - 30; dp = q(430)
    web = extrude(poly([(0, 0), (dp, 0), (dp, 60), (60, hi - 10), (0, hi - 10)]) - circle(90).translate((dp * .36, hi * .3)), 25, 2).rotate((90, 0, 90)).translate((-12.5, 40, 0)); yb = y0 + 20 + dp / 2
    hol = {0: [(u, v - yb) for u in (-157.5, -52.5, 52.5, 157.5) for v in (YG - 100, YG + 100)], 1: [(u, v - yb) for u in (-52.5, 52.5) for v in (y0 + 215, y0 + 305, y0 + 395)]}
    for k, x in enumerate(PADS):
        base = plate(w, dp + 40, 30, [(u, v, 33) for u, v in hol[k]], c=2)
        for s in (1, -1):
            with A.inside(T(x, 0, 0) @ (np.eye(4) if s > 0 else RZ(180))):      # local y points outwards
                A.add('bedplate_bracket_wall', wall, FR, fr((0, y0, zm), (-1, 0, 0), (0, 1, 0)), why='carries the whole rear frame, floor and transformer: 16 M36 in friction', how='S355 40 mm, face milled after welding')
                A.add('bedplate_bracket_web', web, FR, [T(u, y0, ZB + 30) for u in WB]); A.add('bedplate_bracket_base', base, FR, T(0, yb, ZB))
                bolts(A, 'bedplate_bolt_m36', 36, 90, [fr((0, y0 + 40, zc), (-1, 0, 0), (0, 1, 0)) @ p for p in pat]); g = 30 + (GIR if k == 0 else OUT)[2]
                bolts(A, 'bracket_base_bolt_m30', 30, g + 28, [T(u, yb + v, ZB + 30) for u, v in hol[k]], nut_l=g)
                for u in WB: A.add('bracket_weld', [bead([(u + e * 15, y0 + 44, ZB + 40), (u + e * 15, y0 + 44, z1 + 10)], 10) for e in (1, -1)] + [bead([(u + e * 15, y0 + 50, ZB + 34), (u + e * 15, y0 + dp + 30, ZB + 34)], 10) for e in (1, -1)], 'weld')
                A.add('bracket_lifting_eye', lug(70, 16, 28), FR, T(0, y0 + 20, z1 + 40))
def frame(A):
    JOINTS.clear(); STIFF.clear(); z = ZB; g, o = GIR[1] / 2, OUT[1] / 2; xe = q(9250)
    drv = [cyl(2 * DR_R + 20, 900, 0).translate((Y.drive_r * math.cos(a), Y.drive_r * math.sin(a), -100)) for a in np.radians(Y.drive_start + 36 * np.arange(10))]
    hol = [mv(cyl(140, 60, 0), T(x, s * YG, z - 400) @ RX(90) @ T(0, 0, -30)) for x in (q(4700), q(6100), q(7300), q(8300)) for s in (1, -1)]
    for s in (1, -1):
        beam(A, 'main_girder', (PADS[0] - q(200), s * YG, z), (xe, s * YG, z), GIR, stiff=700, ends='--', seam=True, cuts=drv + hol, why='carries converter, transformer, pumps and crane columns back to the bedplate; notched where the yaw drive stands', how='welded from three plates, holes for cables cut before welding')
        for x in XO: beam(A, 'outrigger', (x, s * (YG + g), z), (x, s * (YS - 60), z), OUT, stiff=600)
        beam(A, 'side_beam', (-q(2560), s * YS, z), (q(8900), s * YS, z), SID, stiff=1100, ends='--')
        beam(A, 'corner_beam', (q(8905), s * YS, z), (q(9230), s * (YG + g + 40), z), SID, ends='WW')
        beam(A, 'front_outrigger', (PADS[1], s * q(3130), z), (PADS[1], s * (YS - 60), z), OUT, stiff=420, ends='-E')
        beam(A, 'front_outrigger', (-q(2300), s * (OCT_A * math.sqrt(2) - q(2300) + 20), z), (-q(2300), s * (YS - 60), z), OUT, stiff=600, ends='WE')
        beam(A, 'front_skew_beam', (-q(2600), s * YS, z), (-q(4160), s * q(3060), z), SID, stiff=700, ends='WW')
    for x in XC: beam(A, 'cross_beam', (x, -YG + g, z), (x, YG - g, z), CRO, stiff=750, why='spans between the girders under transformer and converter')
    beam(A, 'front_cross_beam', (-q(4190), -q(3060), z), (-q(4190), q(3060), z), OCT, stiff=700, ends='--')
    # eight-sided ring beam round the ten yaw drives
    h8 = OCT_A * math.tan(pi / 8); j = OCT[1] / 2 + 6
    ring_why = 'closes the frame round the tower top and carries the floor between the drives'
    for a in (135, 180, 225): m = RZ(a); P = lambda u: (m @ np.array([OCT_A, u, z, 1.]))[:3]; beam(A, 'ring_beam', P(-h8 + 35), P(h8 - 35), OCT, stiff=700, ends='WW', why=ring_why)
    for s in (1, -1):
        xs = [-h8 + 35, PADS[1] - o, PADS[1] + o, PADS[0] - o, PADS[0] + o, q(2050) - o]
        for x0, x1 in zip(xs[::2], xs[1::2]): beam(A, 'ring_beam', (x0, s * OCT_A, z), (x1, s * OCT_A, z), OCT, stiff=700 if x1 - x0 > 900 else 0, ends='WW', why=ring_why)
    for s in (1, -1):
        beam(A, 'ring_beam', (q(3870), s * (OCT_A * math.sqrt(2) - q(3870)), z), (OCT_A * math.sqrt(2) - (YG - g), s * (YG - g), z), OCT, stiff=700, ends='WW')
        A.add('ring_corner_gusset', extrude([(-190, -190), (190, -190), (190, 60), (60, 190), (-190, 190)], 12, 1), FR, [T(-h8 * .985, s * OCT_A * .985, z - OCT[0] - 12)] + [T(-OCT_A * .985, s * h8 * .985, z - OCT[0] - 12)])
    # floor cantilevers between the drives: from the ring beam in to the casting
    for a in range(0, 360, 36):
        if a in (108, 252): continue                              # the front brackets stand here
        L0 = XC[0] - CRO[1] / 2 - 2 if a == 0 else OCT_A - 75 if a % 90 == 0 else OCT_A / math.cos(math.radians(min(abs(a % 45), 45 - a % 45))) - 90
        if a in (36, 324): L0 -= 60
        n_ = L0 - RING_R - 20; A.add('floor_cantilever', join(extrude([(0, 0), (n_, 0), (n_, -190), (n_ - 40, -190), (0, -50)], 12, 1).rotate((90, 0, 0)).translate((0, 6, -10)), box(n_, 90, 10, 1).translate((n_ / 2, 0, -5))), FR, RZ(a) @ T(RING_R + 20, 0, z), why='the floor ends at the casting without touching it: the frame moves, the casting does not')
    # floor joists between the cross beams, trimmers at the hatch
    c = CRO[1] / 2
    for (x0, x1) in zip(XC[:-1], XC[1:]):
        hatch = x0 > q(6000)
        for y in ((q(1350), q(2250), q(2950)) if hatch else (q(450), q(1350), q(2250))):
            for s in (1, -1): low = 0 if hatch or (s > 0 and y > q(1400)) else 20; beam(A, 'hatch_trimmer' if hatch and y < q(1400) else 'floor_joist', (x0 + c, s * y, z - low), (x1 - c, s * y, z - low), OUT if hatch and y < q(1400) else STR, stiff=580 if hatch and y < q(1400) else 0)
    ox = [PADS[1], *XO[:1]] and XO
    for x0, x1 in zip(ox[:-1], ox[1:]):
        if x0 < q(2000): continue
        for s in (1, -1): beam(A, 'floor_joist', (x0 + o, s * q(4030), z), (x1 - o, s * q(4030), z), STR)
    # bracing in the plane of the bottom flanges
    zb = z - CRO[0] - 12; gus = dplate(300, 300, 12, [(u, v, 22) for u in (-60, 60) for v in (-60, 60)])
    for (x0, x1) in ((XC[0], XC[1]), (XC[1], XC[2])):
        a, b, a2, b2 = [np.array(p + (zb,)) for p in ((x0 + 60, q(2900)), (x1 - 60, -q(2900)), (x0 + 60, -q(2900)), (x1 - 60, q(2900)))]; c0 = (a + b) / 2; e = (b2 - a2) / np.linalg.norm(b2 - a2)
        for p, k in ((a, b), (a2, c0 - e * 75), (c0 + e * 75, b2)): so, m = beam_between(p, k, lambda l: angle(l, 80, 8).translate((0, -40, 0))); A.add('bottom_bracing', so, FR, m @ RX(180), why='keeps the frame square when the nacelle yaws')
        A.add('bracing_gusset', gus, FR, [T(*p) for p in (a, b, a2, b2, c0)]); u = (b - a) / np.linalg.norm(b - a)
        bolts(A, 'bracing_bolt_m20', 20, 24, [T(*(p + d * t + [0, 0, 12])) for p, d in ((a, u), (b, -u), (a2, e), (b2, -e)) for t in (75, 135)] + [T(*(c0 + e * t + [0, 0, 12])) for t in (-115, 115)], nut_l=20)


# ------------------------------------------------------------------ lower floor
def drive_holes(r=DR_R): return [circle(2 * r, 72).translate((Y.drive_r * math.cos(a), Y.drive_r * math.sin(a))) for a in np.radians(Y.drive_start + 36 * np.arange(10))]
def floor_outline():
    xs = np.r_[np.linspace(XDECK[0], -q(1500), 9), np.linspace(0, q(8200), 3), np.linspace(q(8400), q(9280), 4)]; e = [min(hw(ZF - 20, x), q(4860)) for x in xs]
    o = poly([(x, -y) for x, y in zip(xs, e)] + [(x, y) for x, y in zip(xs[::-1], e[::-1])]); kn = [rect(q(400) + 20, dp).translate((x, s * (q(3000) + dp / 2 - 10))) for x in PADS for s in (1, -1) for dp in (q(490),)]
    return o - CrossSection.batch_boolean([circle(2 * RING_R, 180), *drive_holes(), rect(HX[1] - HX[0] + 48, 2 * HY + 48).translate((sum(HX) / 2, 0)), *kn, *[rect(376, 260).translate((x, s * (COL_Y + 8))) for x in N.columns_x for s in (1, -1)]], OpType.Add)
def cells(xs, ys, gap=6):
    for x0, x1 in zip(xs[:-1], xs[1:]):
        for y0, y1 in zip(ys[:-1], ys[1:]): yield (x0, x1, y0, y1), rect(x1 - x0 - gap, y1 - y0 - gap).translate(((x0 + x1) / 2, (y0 + y1) / 2))
def lower_floor(A):
    out = floor_outline(); t = 10
    xs = [XDECK[0], -q(3300), -q(2300), PADS[1], 0, PADS[0] - 200, q(2050), q(3050), XC[0], q(4700), XC[1], q(6100), XC[2], q(7750), q(8700), q(9285)]; ys = [-q(4900), -q(4030), -YG, -q(2250), -q(1350), -q(450), q(450), q(1350), q(2250), YG, q(4030), q(4900)]
    n = 0; scr = []
    for (x0, x1, y0, y1), c in cells(xs, ys):
        if x0 >= XC[0] - 1 and x1 <= XC[2] + 1 and y0 >= -q(2260) and y1 <= q(1360): continue      # gratings here
        c = c ^ out
        for c in c.decompose():
            if c.area() < BMIN: continue
            n += 1; bx = c.bounds(); hs = []
            for u, v in ((bx[0] + 40, bx[1] + 40), (bx[0] + 40, bx[3] - 40), (bx[2] - 40, bx[1] + 40), (bx[2] - 40, bx[3] - 40), ((bx[0] + bx[2]) / 2, bx[1] + 40), ((bx[0] + bx[2]) / 2, bx[3] - 40)):
                if (circle(50, 12).translate((u, v)) - c).area() < 1: hs.append((u, v))
            lift = [slot(90, 24).translate(((bx[0] + bx[2]) / 2 + k * 60, (bx[1] + bx[3]) / 2)) for k in (0,)] if (circle(100, 12).translate(((bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2)) - c).area() < 1 else []
            cc = c - CrossSection.batch_boolean([circle(14, 12).translate(h) for h in hs] + lift, OpType.Add) if hs or lift else c
            A.add('floor_plate', Manifold.extrude(cc, t).translate((0, 0, ZF - t)), 'alu_tread', why='lifts out by its two slots, 40 kg at most (calculated 27 kg a square metre)', how='5 bar aluminium tread plate, water jet cut'); scr += [T(u, v, ZF) for u, v in hs]
    A.add('floor_screw', cyl(24, 3, 1.4, n=10) - Manifold.extrude(CrossSection.circle(5, 6), 4).translate((0, 0, 1)), 'stainless', scr)
    # gratings in the aisle behind the bedplate, over the joists
    for x0, x1 in ((XC[0], XC[1]), (XC[1], XC[2])):
        gx = x1 - x0 - CRO[1] - 12; ny = 4; dy = q(3600) / ny
        A.add('floor_grating', grate(round(dy - 8), round(gx)), 'galvanised', [T((x0 + x1) / 2, -q(2250) + (i + .5) * dy, ZF) @ RZ(90) for i in range(ny)], why='lets one see leaks and lets warm air rise', how='pressure welded bars 30 x 3, hot dip galvanised')
        A.add('grating_clip', grating_clip(), 'galvanised', [T((x0 + x1) / 2 + s * (gx / 2 - 60), -q(2250) + i * dy + e * 26, ZF) for i in range(ny + 1) for s in (1, -1) for e in (1, -1) if abs(i * 2 - ny + e) <= ny])
    A.add('beam_cover_strip', Manifold.cube((CRO[1] + 6, q(3600), 10), True), 'alu_tread', [T(XC[1], -q(450), ZF - 5)]); A.add('beam_cover_strip', Manifold.cube((CRO[1] / 2, q(3600), 10), True), 'alu_tread', [T(XC[0] + CRO[1] / 4, -q(450), ZF - 5), T(XC[2] - CRO[1] / 4, -q(450), ZF - 5)])
    A.add('grating_filler_bar', box(XC[1] - XC[0] - CRO[1] - 10, 60, 20, 1), 'galvanised', [T((x0 + x1) / 2, y, ZB - 10) for x0, x1 in ((XC[0], XC[1]), (XC[1], XC[2])) for y in (q(1350) + 38, -q(2250) - 38)], why='lifts the plate edge level with the gratings')
    # toe boards: round every drive, along the casting, along both walls
    tb = ring(2 * DR_R + 12, 2 * DR_R, 110, 1, n=72); gap = [box(400, 1200, 300, 0).translate((-Y.drive_r + RING_R - 210, 0, 0))]; tb = cut(tb, *gap)
    dr = [RZ(Y.drive_start + 36 * i) for i in range(10)]; A.add('drive_toe_board', tb, 'paint_yellow', [m @ T(Y.drive_r, 0, ZF) for m in dr], why='nothing rolls off the floor into the yaw gear', how='rolled strip 110 x 6, welded to a foot ring')
    A.add('toe_board_foot', box(40, 34, 6, .8, True) + box(5, 34, 50, .8, True).translate((-18, 0, 0)), 'paint_yellow', [m @ T(Y.drive_r, 0, ZF) @ RZ(a) @ T(DR_R + 28, 0, 0) for m in dr for a in (-100, -50, 0, 50, 100)]); A.add('toe_board_screw', hexb(8), 'bolt_zinc', [m @ T(Y.drive_r, 0, ZF) @ RZ(a) @ T(DR_R + 34, 0, 6) for m in dr for a in (-100, -50, 0, 50, 100)])
    half = math.degrees(math.asin(min(1, DR_R / RING_R))) * .93
    for i in range(10):
        a0, a1 = Y.drive_start + 36 * i + half, Y.drive_start + 36 * (i + 1) - half; an = np.radians(np.linspace(a0, a1, 14)); arc = np.c_[np.cos(an), np.sin(an), 0 * an]
        A.add('casting_toe_board', sweep([(0, -3), (110, -3), (110, 3), (0, 3)], arc * (RING_R + 6) + [0, 0, ZF], up=(0, 0, 1)), 'paint_yellow'); A.add('floor_edge_seal', sweep([(0, 0), (14, 0), (6, -60), (0, -60)], arc * RING_R + [0, 0, ZF - 12], up=(0, 0, 1)), 'rubber', why='a lip of rubber that bridges the moving gap to the casting')
    for s in (1, -1):
        for x0, x1 in zip([x + 200 for x in N.columns_x[:-1]], [x - 200 for x in N.columns_x[1:]]): A.add('wall_toe_board', box(x1 - x0, 6, 100, 1, True), 'paint_yellow', T((x0 + x1) / 2, s * q(4780), ZF))
@functools.lru_cache(None)
def grating_clip(): return join(box(60, 26, 4, .6).translate((0, 0, 2)), box(4, 26, 24, .5).translate((-22, 0, -10)), box(4, 26, 24, .5).translate((22, 0, -10)), hexb(8, 18).translate((0, 0, 4)))
def hatch(A):
    """two-leaf hatch over the crane drop, 2.1 x 2.5 m clear"""
    x0, x1 = HX; w, l = HY, x1 - x0; xm = (x0 + x1) / 2
    A.add('hatch_coaming', join([box(l + 46, 10, 29, 1).translate((0, s * (HY + 18), 0)) for s in (1, -1)] + [box(10, 2 * HY + 46, 29, 1).translate((s * (l / 2 + 18), 0, 0)) for s in (1, -1)]), 'paint_yellow', T(xm, 0, ZB + 14.5), why='keeps water, tools and feet out of the hole')
    leaf = join(plate(l - 12, w - 8, 8, [(sx * (l / 2 - 160), sy * (w / 2 - 90), 40) for sx in (1, -1) for sy in (1, -1)], c=.8).translate((0, 0, -8)), *[box(l - 60, 8, 60, .8).translate((0, y, -37)) for y in np.linspace(-w / 2 + 30, w / 2 - 30, 5)], *[box(8, w - 60, 60, .8).translate((x, 0, -37)) for x in (-l / 2 + 40, -l / 6, l / 6, l / 2 - 40)])
    A.add('hatch_leaf', leaf, 'alu_tread', [T(xm, s * w / 2, ZF + 18) @ (RZ(180) if s < 0 else np.eye(4)) for s in (1, -1)], why='opens for the crane: the way every spare part comes up', how='tread plate on a welded grid of flats')
    hp = [T(x, s * (HY - 6), ZF + 20) @ (RZ(180) if s < 0 else np.eye(4)) for s in (1, -1) for x in np.linspace(x0 + 260, x1 - 260, 4)]
    A.add('hatch_hinge', join(cyl(26, 120, 1.5).rotate((0, 90, 0)).translate((-60, 0, 10)), box(110, 90, 7, .8).translate((0, -48, 3)), box(110, 60, 7, .8).translate((0, 34, 3))), 'galvanised', hp); A.add('hatch_hinge_screw', hexb(12), 'bolt_zinc', [m @ T(u, v, 6) for m in hp for u in (-35, 35) for v in (-65, 45)])
    A.add('hatch_handle', join(pipe([(-70, 0, 0), (-70, 0, 34), (70, 0, 34), (70, 0, 0)], 14, r=12), *[plate(44, 34, 4, c=.5).translate((u, 0, 0)) for u in (-70, 70)]), 'stainless', [T(xm + u, s * 130, ZF + 18) for s in (1, -1) for u in (-q(500), q(500))])
    A.add('hatch_bolt', join(box(120, 50, 6, .8, True), cyl(20, 170, 2).rotate((0, 90, 0)).translate((-60, 0, 18)), box(30, 40, 30, 2, True).translate((-30, 0, 4)), box(30, 40, 30, 2, True).translate((30, 0, 4)), cyl(10, 46, 1).translate((10, 0, 18))), 'galvanised', [T(xm + e * (l / 2 - 90), s * 60, ZF + 18) @ RZ(0 if e > 0 else 180) for s in (1, -1) for e in (1, -1)])
    st = join(cyl(34, 620, 2).translate((0, 0, 0)), cyl(18, 520, 1.5).translate((0, 0, 600)), sphere(34).translate((0, 0, -6)), sphere(28).translate((0, 0, 1120)))
    A.add('hatch_gas_strut', st, 'paint_dark', [fr((xm + e * (l / 2 - 190), s * (HY - 30), ZF - 90), (0, 1, 0), (0, -s, .06)) for e in (1, -1) for s in (1, -1)], why='a leaf weighs 60 kg (calculated); the strut lets one person lift it')
    # removable railing round the hatch, chains on the two short sides
    y = HY + 80
    for s in (1, -1): rail(A, [(x0 - 60, s * y, ZF), (x1 + 60, s * y, ZF)], prefix='hatch_rail', step=1100, toe=False)
    for e, x in ((1, x1 + 60), (-1, x0 - 60)):
        for h in (570, 1060): A.add('hatch_gate_chain', chain(sag((x, -y + 27, ZF + h), (x, y - 27, ZF + h), 110, 40), 7), 'galvanised')
        A.add('hatch_gate_sign', join(plate(260, 200, 2, r=12)), 'label_yellow', fr((x, 0, ZF + 826), (0, 1, 0), (e, 0, 0))); A.add('hatch_gate_sign_hook', pipe(np.c_[14 * np.cos(np.linspace(0, 2 * pi, 13)[:-1]), 0 * np.arange(12), 14 * np.sin(np.linspace(0, 2 * pi, 13)[:-1])], 4, r=0, closed=True), 'stainless', [T(x, v, ZF + 934) for v in (-60, 60)]); A.add('hatch_gate_sign_text', join(text('OPEN HATCH', 26, .6).translate((0, 40, 2)), text('HOOK ON', 34, .6).translate((0, -30, 2))), 'plastic_black', fr((x, 0, ZF + 826), (0, 1, 0), (e, 0, 0)))
def chain(path, d):
    """links of round bar along a path, as one solid"""
    st = stations(path, d * 3.1); a = np.arange(10) * 2 * pi / 10; lk = pipe(np.c_[0 * a, np.cos(a) * d * 1.25, np.sin(a) * d * 2.1], d, r=0, n=6, closed=True); return join([mv(lk, m @ RZ(90 * (i % 2))) for i, m in enumerate(st)])


# ------------------------------------------------------------------ upper deck
LAD_HOLE = (q(7815), q(8615), -q(2100), -q(1390))                # x, y of the opening for the rear ladder, between two deck beams
def stair_hole(): return (-q(2470), -q(300), -q(4640), -q(3640))
def upper_deck(A):
    t, h = 30, DECKB[0]; ztop = ZD - t; cols = N.columns_x; xf = q(3090); sh = stair_hole(); lh = LAD_HOLE; yb = YI['rear']; yo = COL_Y - 80
    main = [XDECK[0] + 80, *cols, xf, XC[2], XDECK[1] - 80]; mid = [-q(3250), -q(1130), -q(80), q(1000), XC[0], q(7730)]
    for s in (1, -1):
        for x in sorted(main + mid):
            yi = YI['front'] if x < XSPLIT else yb
            if s < 0 and sh[0] < x < sh[1]: beam(A, 'deck_beam', (x, -yi - 45, ztop), (x, sh[3] + 60, ztop), DECKB); continue
            beam(A, 'deck_beam', (x, s * (yi + 45), ztop), (x, s * yo, ztop), DECKB, stiff=900 if x in main else 0, ends='EF' if x in cols else 'EE')
        for x0, x1, yi in ((XDECK[0], XSPLIT, YI['front']), (XSPLIT, XDECK[1], yb)): A.add('deck_edge_channel', channel(x1 - x0 - 10, h, 70, 9), FR, T((x0 + x1) / 2, s * (yi + 10), ztop - h / 2) @ RZ(0 if s > 0 else 180)); A.add('channel_weld', bead([(x0 + 30, s * (yi + 44), ztop - 4), (x1 - 30, s * (yi + 44), ztop - 4)], 6), 'weld')
        A.add('deck_edge_channel', channel(YI['front'] - yb - 74, h, 70, 9), FR, T(XSPLIT + 5, s * (YI['front'] + yb + 20) / 2, ztop - h / 2) @ RZ(-90))
        for x0, x1 in zip([XDECK[0], *[c + 82 for c in cols]], [*[c - 82 for c in cols], XDECK[1]]): A.add('deck_wall_channel', channel(x1 - x0, h, 70, 9), FR, T((x0 + x1) / 2, s * (yo + 35), ztop - h / 2) @ RZ(180 if s > 0 else 0), why='runs from column to column and carries the outer end of the deck beams'); A.add('channel_weld', bead([(x0 + 20, s * yo, ztop - 4), (x1 - 20, s * yo, ztop - 4)], 6), 'weld')
    # frame of the stair well
    A.add('stair_well_trimmer', channel(sh[1] - sh[0] - 40 + 180, h, 70, 9), FR, T((sh[0] - 40 + sh[1] + 140) / 2, sh[3] + 25, ztop - h / 2)); beam(A, 'stair_well_header', (sh[0] - 120, sh[3] - 12, ztop), (sh[0] - 120, -yo, ztop), DECKB, stiff=400)
    # posts under the inner edge
    post = [(x, s * (yb + 110)) for x in (XC[2], q(8700)) for s in (1, -1)] + [(XC[0], -(yb + 110))] + [(xf, s * (yb + 300)) for s in (1, -1)] + [(q(2050), s * (YI['front'] + 100)) for s in (1, -1)]
    ph = ztop - h - ZF; A.add('deck_post', rhs(ph - 24, 100, 100, 6).rotate((0, 90, 0)).translate((0, 0, ph / 2)), FR, [T(x, y, ZF) for x, y in post], why='carries the inner edge of the upper deck', how='square tube 100 x 6 with welded plates')
    pp = dplate(200, 150, 12, [(a, b, 18) for a in (-75, 75) for b in (-50, 50)]); A.add('deck_post_plate', pp, FR, [T(x, y, ZF + z) for x, y in post for z in (0, ph - 12)]); bolts(A, 'deck_post_bolt_m16', 16, 30, [T(x + a, y + b, ZF + 12) for x, y in post for a in (-75, 75) for b in (-50, 50)] + [T(x + a, y + b, ztop - h - 12) @ RX(180) for x, y in post for a in (-75, 75) for b in (-50, 50)], small=True); A.add('deck_post_weld', bead(np.array([(50, 50, 0), (-50, 50, 0), (-50, -50, 0), (50, -50, 0), (50, 50, 0)], float), 6), 'weld', [T(x, y, ZF + 14) for x, y in post])
    # gratings; openings for the stair and the rear ladder
    n = {}; op = [(sh[0] - 40, sh[1], sh[2] - 300, sh[3]), lh]
    def put(x0, x1, y0, y1): n.setdefault((round(x1 - x0 - 8), round(y1 - y0 - 8)), []).append(T((x0 + x1) / 2, (y0 + y1) / 2, ZD))
    def lay(x0, x1, y0, y1):
        for a0, a1, b0, b1 in op:
            if x0 < a1 - 5 and x1 > a0 + 5 and y0 < b1 - 5 and y1 > b0 + 5:
                for c in ((x0, a0, y0, y1), (a1, x1, y0, y1), (max(x0, a0), min(x1, a1), y0, b0), (max(x0, a0), min(x1, a1), b1, y1)):
                    if c[1] - c[0] > 60 and c[3] - c[2] > 60: lay(*c)
                return
        put(x0, x1, y0, y1)
    for s in (1, -1):
        for x0, x1, yi in ((XDECK[0], XSPLIT, YI['front']), (XSPLIT, XDECK[1], yb)):
            nx = round((x1 - x0) / 1030); dx = (x1 - x0) / nx; ny = 2 if yi > q(2000) else 3; dy = (q(4860) - yi) / ny
            for i in range(nx):
                for j in range(ny):
                    a, b, y0 = x0 + i * dx, x0 + (i + 1) * dx, yi + j * dy; y1 = min(y0 + dy, hw(ZD, a), hw(ZD, b)); y1 = min(y1, yo - 5) if j == ny - 1 and any(a - 90 < x < b + 90 for x in cols) else y1; lay(a, b, *sorted((s * y0, s * y1)))
    for (gx, gy), ats in n.items(): A.add('deck_grating', grate(gx, gy), 'galvanised', ats, how='pressure welded bars 30 x 3, banded, hot dip galvanised'); A.add('grating_clip', grating_clip(), 'galvanised', [a @ T(sx * (gx / 2 - 70), sy * (gy / 2 - 70), 0) for a in ats for sx in (1, -1) for sy in (1, -1)])
    A.add('ladder_hole_trimmer', channel(lh[3] - lh[2] + 60, h, 65, 8), FR, []) if False else None
    A.add('ladder_hole_trimmer', channel(q(8700) - q(7730) - 164, h, 65, 8), FR, T((q(8700) + q(7730)) / 2, lh[2] - 35, ztop - h / 2), why='frames the opening of the rear ladder')
    # bridge from left to right behind the bedplate
    bx0, bx1 = q(3010), q(3910); lb = 2 * (yb - 26)
    A.add('bridge_beam', channel(lb, 160, 65, 8), FR, [T(bx0, 0, ztop - 80) @ RZ(-90), T(bx1, 0, ztop - 80) @ RZ(90)], why='crosses from one upper deck to the other without going down'); A.add('bridge_grating', grate(900 - 10, round((2 * yb - 6) / 3 - 8)), 'galvanised', [T((bx0 + bx1) / 2, (i - 1) * (2 * yb - 6) / 3, ZD) for i in range(3)])
    A.add('bridge_tie', rhs(bx1 - bx0 + 48, 80, 50, 4), FR, [T((bx0 + bx1) / 2, y, ztop - 60) for y in (-q(900), -q(300), q(300), q(900))])
    # rails; at the ladders a gate that closes itself
    gx, g0, g1 = XSPLIT + 10, -q(2270), -q(1530); fx = XDECK[0] + 60; yf = YI['front'] + 10
    rail(A, [(fx, yf, ZD), (gx, yf, ZD), (gx, yb + 90, ZD)], prefix='deck_rail'); rail(A, [(fx, -yf, ZD), (gx, -yf, ZD), (gx, g0, ZD)], prefix='deck_rail'); rail(A, [(gx, g1, ZD), (gx, -yb - 90, ZD)], prefix='deck_rail', step=300)
    for s in (1, -1): rail(A, [(bx1 + 110, s * (yb + 10), ZD), (XDECK[1] - 60, s * (yb + 10), ZD)], prefix='deck_rail')
    for x in (bx0, bx1): rail(A, [(x, -yb + 30, ZD), (x, yb - 30, ZD)], prefix='bridge_rail', step=950)
    rail(A, [(sh[0] + 60, sh[3] + 45, ZD), (sh[1] + 45, sh[3] + 45, ZD), (sh[1] + 45, sh[2] + 60, ZD)], prefix='stair_well_rail', step=900)
    rail(A, [(lh[1] - 40, lh[2] - 45, ZD), (lh[0] - 45, lh[2] - 45, ZD), (lh[0] - 45, lh[3] - 160, ZD)], prefix='ladder_hole_rail', step=900)
    L_ = g1 - g0 - 60; gate = join(pipe([(0, 30, 0), (0, L_, 0), (0, L_, 520), (0, 30, 520)], 33.7, r=60), *[cyl(33.7, 520 + 34, 0, n=16).translate((0, 30 + k * (L_ - 30) / 2, -17)) for k in (0, 1)]); A.add('self_closing_gate', gate, 'paint_yellow', T(gx, g0 + 10, ZD + 540), why='opens only towards the deck and falls shut behind you'); A.add('gate_hinge', join(cyl(30, 60, 2, n=16), box(20, 26, 40, 2).translate((0, -20, 30))), 'galvanised', [T(gx, g0 + 40, ZD + z) for z in (580, 960)]); A.add('gate_spring', helix(26, 4, 9, 9, 10), 'stainless', T(gx, g0 + 40, ZD + 700))
def stairs(A):
    n = 17; rise = (ZD - ZF) / n; run = q(178); y0, y1 = -q(4480), -q(3720); xa = q(520); w = y1 - y0 - 70; ym = (y0 + y1) / 2; xb = xa - n * run     # 17 risers of 210 mm (calculated from floor and deck), 50 degrees: a ship's stair
    slope = np.array([-run, 0, rise]); at_ = lambda k: np.array([xa, 0, ZF]) + slope * k
    for y, s in ((y0, -1), (y1, 1)):
        so, m = beam_between((xa + 40, y, ZF + 13), (xb + 20, y, ZD - 84), lambda l: channel(l, 220, 70, 8)); m = m @ (RZ(180) if s > 0 else np.eye(4)); inv = np.linalg.inv(m); so = cut(so, mv(box(4000, 1000, 1000, 0), inv @ T(xa, y, ZF - 500 + 12)), mv(box(1000, 1000, 2000, 0), inv @ T(xb - 500 + 6, y, ZD))); so = cut(so, *[mv(cyl(14, 60, 0, n=12), inv @ T(xa - (i + .5) * run + u, y - s * 60, ZF + (i + 1) * rise - 36) @ RX(-90 * s)) for i in range(n - 1) for u in (-70, 70)])
        A.add('stair_stringer', so, FR, m, how='channel 220 x 70, cut to the pitch, drilled for the treads')
        yo = y + s * 64.5; ks = np.linspace(1.2, n - 1.2, 5); top = 1010; P = [at_(k) + [0, yo, -60] for k in ks]
        A.add('stair_rail_post', cyl(42.4, top + 60 - 18, 0, n=16), 'paint_yellow', [T(*p) for p in P]); A.add('stair_rail_bracket', box(90, 8, 170, 1.5), 'paint_yellow', [T(p[0], y + s * 39, p[2] + 60) for p in P]); A.add('stair_rail_bolt', hexb(12, 8), 'bolt_zinc', [T(p[0] + u, y + s * 43, p[2] + 60 + v) @ RX(-90 * s) for p in P for u, v in ((-33, 40), (33, 40), (-33, -40), (33, -40))])
        e0, e1 = at_(.4) + [0, yo, 0], at_(n - .4) + [0, yo, 0]
        for z, d in ((top, 42.4), (top * .52, 33.7)): A.add('stair_rail_top' if d > 40 else 'stair_rail_knee', pipe([e0 + [0, 0, z], e1 + [0, 0, z]], d, r=0), 'paint_yellow')
        A.add('stair_foot_plate', dplate(280, 110, 12, [(-105, 0, 18), (105, 0, 18)]), FR, T(xa - 40, y, ZF)); bolts(A, 'stair_bolt_m16', 16, 30, [T(xa - 40 + u, y, ZF + 12) for u in (-105, 105)], small=True)
        A.add('stair_head_cleat', box(12, 60, 120, 1), FR, T(xb, y, ZD - 110)); A.add('stair_head_weld', bead([(xb + 8, y - s * 38, ZD - 160), (xb + 8, y - s * 38, ZD - 60)], 6), 'weld')
    hd = lambda s: [cyl(13, 30, 0, n=10).rotate((90, 0, 0)).translate((u, 15 + s * w / 2, -36)) for u in (-70, 70)]
    tr = join(grate(round(w - 14), 226).rotate((0, 0, 90)), box(8, w - 14, 44, 1).translate((117, 0, -21)), box(34, w - 14, 3, .5).translate((104, 0, 1)), *[cut(box(235, 6, 66, .8).translate((0, s * (w / 2 - 4), -34)), *hd(s)) for s in (1, -1)]); ats = [T(xa - (i + .5) * run, ym, ZF + (i + 1) * rise) for i in range(n - 1)]
    A.add('stair_tread', tr, 'galvanised', ats, why='open treads: water, dirt and light fall through', how='welded grating with a ribbed nosing'); A.add('stair_tread_nosing', box(30, w - 60, 3, .6), 'paint_yellow', each(ats, T(104, 0, 4.1)))
    A.add('stair_tread_bolt', hexb(12, 13), 'bolt_zinc', [a @ T(u, s * (w / 2 - 7.2), -36) @ RX(90 * s) for a in ats for u in (-70, 70) for s in (1, -1)])
def ladders(A):
    def lad(x, y, z0, z1, face, cage=True, gate=True):
        """face: direction the climber looks, in degrees round z"""
        h = z1 - z0 + 1100; m = T(x, y, z0) @ RZ(face)
        A.add('ladder', ladder(round(h)), 'aluminium', m, why='rungs every 280 mm'); zz = np.arange(500, h - 100, 1400)
        A.add('ladder_bracket', join(box(150, 40, 6, .6).translate((75, 0, 0)), box(6, 60, 80, .6).translate((148, 0, 0)), hexb(12, 20).translate((10, 0, 3))), 'galvanised', [m @ T(12, s * 210, z) for z in zz for s in (1, -1)]); A.add('fall_arrest_rail', channel(h, 40, 26, 4).rotate((0, 90, 0)).rotate((0, 0, 90)).translate((-40, 0, h / 2)), 'stainless', m, why='the harness slider runs in it over the whole height'); A.add('fall_arrest_clamp', join(box(12, 90, 26, 1).translate((-20.5, 0, 0)), hexb(10, 14).rotate((0, -90, 0)).translate((-26, 32, 0))), 'stainless', [m @ T(0, 0, z) for z in np.arange(280 * 1.5, h, 840)])
        if cage:
            a = np.radians(np.linspace(-100, 100, 19)); hoop = sweep([(-25, -3), (25, -3), (25, 3), (-25, 3)], np.c_[-20 - 330 - 330 * np.cos(a), 340 * np.sin(a), 0 * a], up=(0, 0, 1)); zc = np.arange(2250, h, 700); A.add('ladder_cage_hoop', hoop, 'galvanised', [m @ T(0, 0, z) for z in zc]); A.add('ladder_cage_bar', box(5, 40, zc[-1] - zc[0] + 60, .6, True), 'galvanised', [m @ T(-20 - 330 - 324 * math.cos(b), 334 * math.sin(b), zc[0] - 30) @ RZ(math.degrees(-b)) for b in np.radians((-75, -38, 0, 38, 75))])
    lad(q(2850), -q(1900), ZF, ZD, 0); lad(LAD_HOLE[1] - 40, -q(1745), ZF, ZD, 0); lad(q(9190), -q(2900), ZD, q(8600) - 1100, 0); lad(-q(4180), q(3500), ZD, q(8300) - 1100, 180)


# ------------------------------------------------------------------ columns, runway, crane
RW = (360, 180, 16, 10); RAILH = 45
def runway(A):
    """columns, corbels, runway beams with rail, bracing"""
    zr = N.crane_rail_z; zt = zr - RAILH; h = RW[0]; x0, x1 = ROOM.crane[0]; yr = N.crane_rail_y; zc = q(8950); cz = ZB
    for s in (1, -1):
        for x in N.columns_x:
            hc = zc - cz - 24; A.add('column', ibeam(hc, 160, 160, 13, 8).rotate((0, 90, 0)).rotate((0, 0, 90)).translate((0, 0, hc / 2)), FR, T(x, s * COL_Y, cz + 24), why='carries the crane runway, the upper deck and the cover', how='HEB 160 with welded foot plate')
            A.add('column_foot_plate', plate(370, 200, 24, [(a, s * (YS - COL_Y + 12) + b, 26) for a in (-150, 150) for b in (-34, 34)], 4, 1.5), FR, T(x, s * (COL_Y - 12), cz)); bolts(A, 'column_bolt_m24', 24, 45, [T(x + a, s * YS + b, cz + 24) for a in (-150, 150) for b in (-34, 34)], nut_l=24 + SID[2])
            A.add('column_foot_gusset', extrude([(0, 0), (44, 0), (44, 25), (14, 150), (0, 150)], 12, 1).rotate((90, 0, 0)).translate((0, 6, 0)), FR, [T(x + e * 80, s * COL_Y, cz + 24) @ RZ(0 if e > 0 else 180) for e in (1, -1)]); A.add('column_foot_weld', bead([(-80, 86, 0), (80, 86, 0)], 9), 'weld', [T(x, s * COL_Y, cz + 26), T(x, s * COL_Y, cz + 26) @ RZ(180)])
            with A.inside(T(x, 0, 0) @ (np.eye(4) if s > 0 else RZ(180))):
                beam(A, 'crane_corbel', (0, yr - 150, zt - h), (0, COL_Y - 80, zt - h), (240, 160, 16, 10), ends='-F', stiff=380); so, m = beam_between((0, yr + 60, zt - h - 240), (0, COL_Y - 86, zt - h - 1050), lambda l: rhs(l - 20, 90, 90, 6)); A.add('corbel_knee_brace', so, FR, m); A.add('corbel_gusset', extrude([(0, 0), (260, 0), (260, 60), (60, 220), (0, 220)], 12, 1).rotate((90, 0, 90)).translate((-6, 0, 0)), FR, [T(0, COL_Y - 84, zt - h - 1200) @ RZ(180), T(0, yr - 60, zt - h - 240) @ RX(180)])
                bolts(A, 'runway_bolt_m20', 20, 45, [T(a, yr + b, zt - h + 16) for a in (-55, 55) for b in (-55, 55)], nut_l=32)
        m, L_ = beam(A, 'crane_runway_beam', (x0, s * yr, zt), (x1, s * yr, zt), RW, stiff=950, ends='--', why='10 t crane runs on it over the whole length of the room'); A.add('crane_rail', extrude([(-25, 0), (25, 0), (25, RAILH - 6), (19, RAILH), (-19, RAILH), (-25, RAILH - 6)], x1 - x0 - 150).rotate((90, 0, 90)), 'steel_worn', T(x0 + 75, s * yr, zt), how='flat bar 50 x 45, hard surfaced, clamped'); xs = np.arange(x0 + 250, x1, 500)
        A.add('rail_clip', join(box(60, 42, 10, 1).translate((0, 14, 13)), box(60, 26, 9, 1).translate((0, 24, 4.5)), hexb(16, 18).translate((0, 18, 18))), 'galvanised', [T(x, s * yr + e * 33, zt) @ RZ(0 if e > 0 else 180) for x in xs for e in (1, -1)])
        for x, e in ((x0 + 60, 1), (x1 - 60, -1)): A.add('runway_end_stop', join(box(20, 160, 260, 2, True), extrude([(0, 0), (-110, 0), (-20, 240), (0, 240)], 16, 1).rotate((90, 0, 0)).translate((-8, 8, 0))), 'paint_yellow', T(x, s * yr, zt) @ RZ(0 if e > 0 else 180)); A.add('crane_buffer', lathe([(0, 0), (38, 0), (38, 14), (26, 18), (32, 30), (26, 42), (32, 54), (26, 66), (24, 78), (0, 80)]), 'rubber', T(x, s * yr, zt + 170) @ RZ(0 if e > 0 else 180) @ T(10, 0, 0) @ RY(90))
        # eaves beam and wall bracing between the columns
        for xa, xb in zip(N.columns_x[:-1], N.columns_x[1:]):
            beam(A, 'eaves_beam', (xa + 4, s * COL_Y, zc - 40), (xb - 4, s * COL_Y, zc - 40), (140, 130, 12, 7), ends='WW'); beam(A, 'wall_rail', (xa + 4, s * COL_Y, q(6300)), (xb - 4, s * COL_Y, q(6300)), (120, 120, 11, 6.5), ends='WW')
        for xa, xb in ((N.columns_x[0], N.columns_x[1]), (N.columns_x[2], N.columns_x[3])):
            for k, (za, zb) in enumerate(((q(6350), zc - 200), (zc - 200, q(6350)))):
                yy = s * (COL_Y + 80 + 12 + 12.5 + 26 * k); a, b = np.array([xa + 60, yy, za]), np.array([xb - 60, yy, zb]); A.add('wall_brace_rod', pipe([a, b], 24, r=0), 'galvanised', why='takes the crane\'s braking force into the frame'); c = (a + b) / 2 + (b - a) * .18; A.add('brace_turnbuckle', cut(join(cyl(44, 200, 6, n=16), _hx(46, 24).translate((0, 0, -24)), _hx(46, 24).translate((0, 0, 200))), cyl(24.4, 300, 0, n=20).translate((0, 0, -40))), 'galvanised', aim(c, b - a))
                for e in (a, b): A.add('brace_gusset', plate(190, 190, 12, r=20, c=1), FR, fr((e[0], s * (COL_Y + 80), e[2]), (1, 0, 0), (0, s, 0))); A.add('brace_gusset_washer', cyl(60, 25, 3), 'galvanised', fr((e[0], s * (COL_Y + 92), e[2]), (1, 0, 0), (0, s, 0))) if k else None
def _hx(af, h): return Manifold.extrude(CrossSection.circle(af / math.sqrt(3), 6), h)


def crane(A):
    xg = q(6000); zr = N.crane_rail_z; yr = N.crane_rail_y; O = 'paint_yellow'; hs = q(560); yc = -q(500)
    with A.inside(T(xg, 0, zr)):
        # end trucks with wheels
        for s in (1, -1):
            A.add('crane_end_truck', cut(rhs(1900, 184, 150, 10), *[box(250, 90, 150, 0).translate((u, 0, -80)) for u in (-720, 720)]), O, T(0, s * yr, 157)); A.add('crane_truck_cap', box(12, 150, 184, 1), O, [T(u, s * yr, 157) for u in (-956, 956)])
            wh = lathe([(28, -38), (118, -38), (118, -28), (100, -26), (100, 26), (118, 28), (118, 38), (28, 38), (28, 30), (60, 22), (60, -22), (28, -30)]); wp = [T(u, s * yr, 100) @ RX(90) for u in (-720, 720)]; ca = [T(u, s * yr + e * 75, 100) @ RX(-90 * e) for u in (-720, 720) for e in (1, -1)]
            A.add('crane_wheel', wh, 'steel_worn', wp, how='forged, tread hardened'); A.add('crane_axle', cyl(56, 184, 3).translate((0, 0, -92)), 'turned', wp); A.add('crane_bearing_housing', cut(ring(120, 57, 18, 2), at_all(cyl(9, 30, 0, n=10), polar(4, 45))), O, ca); A.add('crane_bearing_cap', cyl(72, 8, 1.5).translate((0, 0, 18)), O, ca); A.add('crane_cap_screw', hexb(8), 'bolt_zinc', [m @ p @ T(0, 0, 18) for m in ca for p in polar(4, 45)])
            A.add('crane_buffer', lathe([(0, 0), (34, 0), (34, 14), (24, 18), (30, 30), (24, 42), (30, 54), (24, 66), (20, 78), (0, 80)]), 'rubber', [T(u, s * yr, 170) @ RY(90 if u > 0 else -90) for u in (-962, 962)]); A.add('rail_sweeper', box(8, 90, 58, 1), O, [T(u, s * yr, 36) for u in (-900, 900)]); A.add('crane_uplift_claw', join(box(60, 12, 150, 1.5).translate((0, 56, -20)), box(60, 34, 12, 1.5).translate((0, 45, -89))), O, [T(u, s * yr, 60) @ RZ(a) for u in (-450, 450) for a in (0, 180)], why='grips under the rail head clips: the nacelle shakes')
            mo = T(720, s * (yr - 101), 150) @ RX(90 * s); A.add('crane_travel_gearbox', join(box(130, 260, 90, 10).translate((0, 20, 45)), cyl(120, 30).translate((0, 70, 88))), O, mo); motor(A, 'crane_travel_motor', 150, 260, mo @ T(0, 70, 118), O)
            A.add('crane_limit_switch', join(box(60, 50, 100, 4), pipe([(0, 0, 50), (0, 0, 80), (0, 60, 130)], 8, r=10), cyl(26, 10).rotate((0, 90, 0)).translate((-5, 60, 130))), 'plastic_yellow', T(300, s * (yr - 100), 180))
        # box girders with rails for the crab
        L_ = 2 * yr - 80
        for u in (-hs, hs):
            A.add('crane_girder', rhs(L_, 340, 180, 10).rotate((0, 0, 90)), O, T(u, 0, 435), why='two girders, so that the drum hangs between them and the hook goes high', how='welded box, 1:750 camber'); A.add('crane_girder_end_plate', box(180, 340, 10, 1), O, [fr((u, s * (L_ / 2 + 5), 435), (1, 0, 0), (0, s, 0)) for s in (1, -1)])
            A.add('crane_girder_shoe', dplate(300, 150, 16, [(a, b, 22) for a in (-125, 125) for b in (-45, 45)]), O, [T(u, s * yr, 249) for s in (1, -1)]); bolts(A, 'crane_bolt_m20', 20, 28, [T(u + a, s * yr + b, 265) for s in (1, -1) for a in (-125, 125) for b in (-45, 45)], nut_l=26); A.add('crane_shoe_gusset', extrude([(0, 0), (56, 0), (56, 12), (10, 90), (0, 90)], 10, 1).rotate((90, 0, 0)).translate((0, 5, 0)), O, [T(u + e * 90, s * yr - s * 60, 265) @ RZ(0 if e > 0 else 180) for e in (1, -1) for s in (1, -1)])
            A.add('crane_girder_rib', box(8, 8, 300, 1), O, [T(u + e * 94, y, 435) for e in (1, -1) for y in np.arange(-3000, 3001, 750)]); A.add('crane_girder_seam', bead([(0, -L_ / 2 + 20, 0), (0, L_ / 2 - 20, 0)], 6), 'weld', [T(u + e * 90, 0, 435 + f * 162) for e in (1, -1) for f in (1, -1)]); A.add('crab_rail', box(40, L_ - 300, 30, 2, True), 'steel_worn', T(u, 0, 605)); A.add('crab_stop', box(120, 30, 110, 3, True), 'paint_red', [T(u, s * (L_ / 2 - 130), 605) for s in (1, -1)])
            A.add('girder_inspection_cover', join(box(4, 170, 170, 1), *[hexb(8).rotate((0, 90, 0)).translate((2, y, z)) for y in (-68, 68) for z in (-68, 68)]), O, [T(u + math.copysign(92, u), y, 435) @ (np.eye(4) if u > 0 else RZ(180)) for y in (-q(2700), q(2620))])
        # crab
        with A.inside(T(0, yc, 0)):
            A.add('crab_side_frame', cut(box(60, 1250, 150, 3), *[box(80, 180, 60, 2).translate((0, y, 0)) for y in (-250, 250)], *[box(80, 176, 160, 0).translate((0, y, -72)) for y in (-450, 450)]), O, [T(e * hs, 0, 765) for e in (1, -1)]); A.add('crab_cross_frame', rhs(2 * (hs - 30), 120, 80, 6), O, [T(0, y, 750) for y in (-540, 540)]); wp = [T(e * hs, y, 710) @ RY(90) for e in (1, -1) for y in (-450, 450)]
            A.add('crab_wheel', lathe([(18, -30), (75, -30), (75, -24), (65, -22), (65, 22), (75, 24), (75, 30), (18, 30)]), 'steel_worn', wp); A.add('crab_axle', cyl(36, 100, 2).translate((0, 0, -50)), 'turned', wp); A.add('crab_axle_plate', cut(box(8, 170, 100, 1), cyl(36.4, 30, 0, n=20).rotate((0, 90, 0)).translate((-15, 0, -24))), O, [T(e * hs + f * 34, y, 734) for e in (1, -1) for f in (1, -1) for y in (-450, 450)]); A.add('crab_axle_plate_screw', hexb(12), 'bolt_zinc', [T(e * hs + f * 38, y + v, 768) @ RY(90 * f) for e in (1, -1) for f in (1, -1) for y in (-450, 450) for v in (-68, 68)])
            D = 320; ln = 500; p = 15; k = int((ln - 90) / p); prof = [(0, 0), (D / 2 + 20, 0), (D / 2 + 20, 14), (D / 2, 16)] + [v for i in range(k) for v in ((D / 2, 40 + i * p), (D / 2 - 5, 40 + (i + .5) * p))] + [(D / 2, 40 + k * p), (D / 2, ln - 16), (D / 2 + 20, ln - 14), (D / 2 + 20, ln), (0, ln)]
            A.add('hoist_drum', lathe(prof, 60), 'steel_worn', T(-ln / 2, 0, 520) @ RY(90), why='rope lies in turned grooves, one layer', how='turned from a thick tube'); A.add('hoist_rope_on_drum', join([torus(D + 9, 11, 40).translate((0, 0, 47.5 + i * p)) for i in range(3, 20)]), 'steel_worn', T(-ln / 2, 0, 520) @ RY(90))
            A.add('hoist_carrier_beam', rhs(1000, 120, 40, 6).rotate((0, 0, 90)), O, [T(e * (ln / 2 + 20), 0, 750) for e in (1, -1)]); A.add('hoist_drum_bearing', box(40, 220, 280, 4), O, [T(e * (ln / 2 + 20), 0, 550) for e in (1, -1)]); A.add('hoist_bearing_cover', cut(cyl(150, 16, 3), at_all(cyl(9, 40, 0, n=10).translate((0, 0, -10)), polar(6, 60))), O, T(-ln / 2 - 40, 0, 520) @ RY(-90)); A.add('hoist_cover_screw', hexb(8), 'bolt_zinc', each([T(-ln / 2 - 40, 0, 520) @ RY(-90) @ p_ for p_ in polar(6, 60)], T(0, 0, 16)))
            A.add('hoist_gearbox', join(box(120, 420, 470, 14), *[box(130, 14, 480, 2).translate((0, y, 0)) for y in (-140, 0, 140)]), O, T(ln / 2 + 40 + 65 + 6, 90, 600)); A.add('hoist_gearbox_screw', hexb(10), 'bolt_zinc', [T(ln / 2 + 40 + 131, 90 + y, 600 + z) @ RY(90) for y in (-185, -70, 70, 185) for z in (-205, 0, 205)]); motor(A, 'hoist_motor', 210, 380, T(ln / 2 + 51, 330, 560) @ RY(-90), O)
            A.add('hoist_brake', join(cyl(190, 50, 4), cyl(140, 30, 6).translate((0, 0, 48)), box(60, 30, 60, 3).translate((-90, 0, 26))), 'paint_red', T(ln / 2 + 176, 200, 740) @ RY(90)); motor(A, 'crab_travel_motor', 120, 200, T(hs - 105, -440, 815) @ RX(-90) @ RZ(180), O); A.add('crab_travel_gearbox', box(150, 110, 130, 8), O, T(hs - 105, -495, 815))
            A.add('overload_switch', box(60, 90, 110, 5), 'plastic_yellow', T(-ln / 2 - 70, 60, 640)); A.add('overload_switch_plate', box(6, 130, 150, 1), O, T(-ln / 2 - 43, 60, 640)) if False else None
            A.add('hoist_control_box', join(box(340, 200, 300, 4), box(300, 6, 260, 2).translate((0, -102, 0)), *[cyl(14, 10).rotate((90, 0, 0)).translate((x, -104, z)) for x in (-130, 130) for z in (-100, 100)]), 'paint_grey', T(-200, -681, 700)); A.add('hoist_box_gland', gland(16), 'plastic_black', [T(-300 + i * 45, -681, 550) @ RX(180) for i in range(5)]); A.add('hoist_motor_cable', cable([(-300, -681, 520), (-300, -640, 440), (-120, -420, 400), (100, 180, 330), (112, 330 + 126, 400), (112, 456, 540)], 14, 30), 'cable_black')
            # ropes and hook block: four falls
            zh = -q(1500); yf = D / 2 + 4.5
            A.add('hoist_rope', pipe([(0, 0, 0), (0, 0, 520 - zh)], 11, r=0), 'steel_worn', [T(x, y, zh) for x in (-105, 105) for y in (-yf, yf)], how='rotation resistant rope 11 mm, four falls')
            with A.inside(T(0, 0, zh)):
                sv = lathe([(24, -18), (174, -18), (174, -12), (159, -1), (159, 1), (174, 12), (174, 18), (24, 18), (24, 10), (110, 6), (110, -6), (24, -10)]); A.add('hook_block_sheave', sv, 'steel_worn', [T(x, 0, 0) @ RY(90) for x in (-105, 105)]); ck = lambda lo: extrude(CrossSection.hull_points([(200 * math.cos(a), 200 * math.sin(a)) for a in np.linspace(0, pi, 20)] + [(150, lo), (-150, lo)]) - circle(48.4), 14, 2).rotate((90, 0, 90)).translate((-7, 0, 0))
                A.add('hook_block_cheek', ck(-262), 'paint_yellow', [T(x, 0, 0) for x in (-150, 150)]); A.add('hook_block_inner_cheek', ck(-168), 'paint_yellow', [T(x, 0, 0) for x in (-60, 60)]); A.add('hook_block_axle', cyl(48, 314, 3).translate((0, 0, -157)), 'turned', RY(90)); A.add('hook_block_crosshead', cut(box(286, 110, 90, 6), cyl(64, 200, 0).translate((0, 0, -100))), 'paint_dark', T(0, 0, -215)); A.add('hook_block_bolt', hexb(20), 'bolt_zinc', [T(e * 157, y, z) @ RY(90 * e) for e in (1, -1) for y, z in ((0, 0), (-60, -215), (60, -215))]); A.add('hook_nut', cyl(110, 40, 3, n=24), 'turned', T(0, 0, -170))
                a = np.radians(np.r_[np.linspace(90, -150, 22)]); hk = np.c_[0 * a, 78 * np.cos(a), 78 * np.sin(a)]; A.add('crane_hook', pipe(np.r_[[(0, 0, 350)], hk], 62, r=0, n=16), 'paint_orange', T(0, 0, -520), how='forged, crack tested, 10 t stamped'); A.add('hook_bearing', ring(120, 63, 26, 2), 'steel_worn', T(0, 0, -286)); A.add('hook_latch', box(10, 26, 130, 2), 'galvanised', T(0, -45, -470) @ RX(-28)); A.add('hook_load_text', text('10 t', 60, 1.2), 'plastic_black', [fr((e * 157, 0, 95), (0, e, 0), (e, 0, 0)) for e in (1, -1)])
        A.add('crane_name_board', text('10 t', 170, 2), 'plastic_black', [fr((e * (hs + 90), y, 435), (0, e, 0), (e, 0, 0)) for e in (1, -1) for y in (-q(1900), q(1870))])
        # festoon cable on its track along the girder, pendant with buttons
        xt = -hs - 190; yy = np.linspace(-3000, yc - 760, 7); sec = CrossSection.square((40, 40), True) - CrossSection.square((34, 34), True) - CrossSection.square((24, 10), True).translate((0, -18)); A.add('festoon_track', Manifold.extrude(sec, 5600).rotate((90, 0, 0)).translate((0, 2800, 0)), 'galvanised', T(xt, -300, 560)); A.add('festoon_track_bracket', box(120, 40, 8, .8), 'galvanised', [T(-hs - 150, y, 584) for y in np.arange(-2900, 2400, 1000)])
        A.add('festoon_trolley', join(box(8, 70, 60, 1).translate((0, 0, 14)), *[cyl(18, 12, 1, n=16).rotate((0, 90, 0)).translate((x, y, 40)) for x in (-14, 2) for y in (-24, 24)], box(44, 90, 14, 2).translate((0, 0, -14)), cut(cyl(60, 50, 3).rotate((0, 90, 0)).translate((-25, 0, -36)), box(80, 80, 40, 0).translate((0, 0, -64)))), 'galvanised', [T(xt, y, 512) for y in yy])
        for a, b in zip(yy[:-1], yy[1:]): A.add('festoon_cable', sweep([(-22, -4), (22, -4), (22, 4), (-22, 4)], spline([(xt, a + 8, 467), (xt, a + (b - a) * .22, 210), (xt, (a + b) / 2, 90), (xt, b - (b - a) * .22, 210), (xt, b - 8, 467)], 24), up=(1, 0, 0)), 'cable_black')
        pz = ZD + 1100 - zr; px, py = xt, -q(1700); A.add('pendant_cable', cable([(px, py, 539), (px, py, 0), (px, py, pz + 262)], 18, 24), 'cable_black'); A.add('pendant_strain_wire', pipe([(px + 13, py, 539), (px + 13, py, pz + 250)], 3, r=0), 'stainless'); A.add('pendant_switch', join(box(80, 70, 330, 12), lathe([(0, 160), (22, 160), (12, 262), (0, 262)])), 'plastic_yellow', T(px, py, pz)); A.add('pendant_button', cyl(24, 12, 2, n=16), 'plastic_black', [T(px - 40, py, pz + z) @ RY(-90) for z in (-125, -85, -45, -5, 35, 75)]); A.add('pendant_stop_button', cyl(38, 20, 5), 'plastic_red', T(px - 40, py, pz + 125) @ RY(-90))
        A.add('crane_warning_beacon', join(cyl(68, 20), cyl(56, 70, 10).translate((0, 0, 20))), 'plastic_yellow', T(-hs - 55, q(2700), 605)); A.add('crane_data_plate', data_plate(['TRAVELLING CRANE', 'SWL 10 t', 'SPAN 7.2 m'], 260, 150)[0][1], 'data_plate', fr((hs + 90, 0, 435), (0, 1, 0), (1, 0, 0))); A.add('crane_data_plate_text', data_plate(['TRAVELLING CRANE', 'SWL 10 t', 'SPAN 7.2 m'], 260, 150)[1][1], 'plastic_black', fr((hs + 90, 0, 435), (0, 1, 0), (1, 0, 0)))
def motor(A, name, d, l, m, mat):
    """small three phase motor along z: finned body, terminal box, fan cowl with slots"""
    fins = [box(d * .10, 3, l * .62, .5).translate((d * .5, 0, l * .43)).rotate((0, 0, a)) for a in range(0, 360, 15) if abs((a - 90 + 180) % 360 - 180) > 30]; A.add(name, join(cyl(d * .94, l * .74, 4), cyl(d * 1.15, l * .06, 2), *fins, box(d * .5, d * .34, l * .3, 4).translate((0, d * .6, l * .4))), mat, m); A.add(name + '_fan_cowl', cut(cyl(d * 1.06, l * .24, 8), at_all(box(d * .34, d * .05, 30, 0).translate((d * .28, 0, l * .24)), [RZ(a) for a in range(0, 360, 30)])), 'paint_dark', m @ T(0, 0, l * .74)); A.add(name + '_cable_gland', gland(14), 'plastic_black', m @ T(0, d * .6, l * .55))
# ------------------------------------------------------------------ light, signs, safety, drip trays
def lamps(A):
    body = join(extrude(poly([(-50, 0), (50, 0), (56, 40), (30, 78), (-30, 78), (-56, 40)]), 1180, 2).rotate((90, 0, 90)).translate((-590, 0, 0)), *[box(24, 120, 84, 3).translate((s * 590, 0, 42)) for s in (1, -1)]); dif = box(1150, 88, 26, 8); br = join(box(40, 130, 5, .8).translate((0, 0, 84)), *[box(40, 5, 60, .8).translate((0, s * 63, 56)) for s in (1, -1)]); cl = box(30, 8, 26, 1.5)
    zd = ZD - 30 - DECKB[0]; zr = N.crane_rail_z - RAILH - RW[0] - 240     # undersides that carry the lamp channels: deck beams, crane corbels
    runs = [(q(3560), zd, 1, (-3700, -1900, -100, 1700)), (-q(3000), zd, 1, (-3700, -1900, -100, 1700)), (-q(2650), zd, 1, (3450, 5080, 6710, 8340)), (q(2300), zd, 1, (3080,)), (q(2300), zd, 1, (7450,)), (q(3600), zd, 1, (7450,))] + [(s * (N.crane_rail_y + 230), zr, s, (-2900, -900, 900, 3300, 5000, 6700)) for s in (1, -1)]
    P = []; strut = CrossSection.square((41, 41), True) - CrossSection.square((35, 38), True).translate((0, -3)) + CrossSection.square((7, 3), True).translate((14, -19)) + CrossSection.square((7, 3), True).translate((-14, -19))
    for y, z0, sd, xs in runs:
        xs = [q(x) for x in xs]; z = z0 - 41 - 87; a, b = xs[0] - 700, xs[-1] + 830; yy = y + sd * 88; zz = z + 78; P += [T(x, y, z) for x in xs]
        A.add('lamp_strut', Manifold.extrude(strut, b - a).rotate((90, 0, 90)), 'galvanised', T(a, y, z0 - 20.5), why='slotted channel that carries lamps and conduit'); A.add('lamp_conduit', pipe([(a, yy, zz), (b, yy, zz)], 20, r=0), 'plastic_grey'); A.add('conduit_clip', conduit_clip(20), 'galvanised', [T(x, yy, zz) @ RZ(90) for x in np.arange(a + 200, b, 700) if all(abs(x - k - 760) > 80 for k in xs)]); A.add('conduit_arm', box(24, 128, 4, .5), 'galvanised', [T(x, y + sd * 44, zz + 15) for x in np.arange(a + 200, b, 700) if all(abs(x - k - 760) > 80 for k in xs) and all(abs(abs(x - k) - 430) > 40 for k in xs)])
        for x in xs: A.add('lamp_junction_box', cut(join(box(90, 90, 50, 4), *[cyl(9, 4, 1, n=10).translate((u, v, -29)) for u in (-34, 34) for v in (-34, 34)]), cyl(20.2, 200, 0, n=16).rotate((0, 90, 0)).translate((-100, 0, 8))), 'plastic_grey', T(x + 760, yy, zz - 8)); A.add('lamp_lead', cable([(x + 622, y, z + 40), (x + 660, y + sd * 20, z + 26), (x + 713, yy, z + 62)], 10, 14), 'cable_grey')
    A.add('lamp_housing', body, 'aluminium', P, how='extruded aluminium, sealed LED light 1.2 m'); A.add('lamp_diffuser', dif, 'lamp', each(P, T(0, 0, -13))); A.add('lamp_bracket', br, 'galvanised', [p @ T(u, 0, 0) for p in P for u in (-430, 430)]); A.add('lamp_diffuser_latch', cl, 'stainless', [p @ T(u, s * 59, 12) for p in P for u in (-300, 0, 300) for s in (1, -1)]); A.add('lamp_cable_gland', gland(12), 'plastic_black', [p @ T(602, 0, 40) @ RY(90) for p in P])
    em = [(fr((x, s * (COL_Y - 80), ZF + 2500), (-s, 0, 0), (0, -s, 0)), s) for x in N.columns_x for s in (1, -1)] + [(fr((x, s * (COL_Y - 80), ZD + 2300), (-s, 0, 0), (0, -s, 0)), s) for x in N.columns_x for s in (1, -1)]; em = [m for m, s in em]
    A.add('emergency_lamp', join(box(260, 100, 60, 8).translate((0, 0, 30)), box(200, 20, 10, 1).translate((0, 56, 6))), 'plastic_white', em, why='three hours on its own battery'); A.add('emergency_lamp_lens', box(230, 76, 16, 6), 'lamp', each(em, T(0, 0, 68))); A.add('emergency_lamp_led', cyl(8, 4, 1, n=10), 'lamp_green', each(em, T(122, -42, 60))); A.add('exit_sign', box(300, 150, 6, 1), 'paint_green', each(em, T(0, -126, 3))); A.add('exit_sign_symbol', join(text('EXIT', 60, .8).translate((-40, 0, 7)), extrude([(70, 12), (100, 12), (100, 34), (135, 0), (100, -34), (100, -12), (70, -12)], .8).translate((0, 0, 7))), 'marking_white', each(em, T(0, -126, -1)))
def safety(A):
    ap = [T(x, s * (COL_Y - 80), z) @ RX(90 * s) for x in N.columns_x for s in (1, -1) for z in (ZF + 1500, ZD + 1500)]; A.add('anchor_point', join(plate(120, 120, 12, [(u, v, 14) for u in (-42, 42) for v in (-42, 42)], 10, 1), pipe([(-34, 0, 8), (-34, 0, 46), (34, 0, 46), (34, 0, 8)], 16, r=20)), 'paint_yellow', ap, why='every harness point holds 22 kN'); A.add('anchor_point_screw', hexb(12), 'bolt_zinc', [a @ T(u, v, 12) for a in ap for u in (-42, 42) for v in (-42, 42)]); A.add('anchor_point_label', plate(90, 40, 1, r=5), 'label_yellow', each(ap, T(0, 95, 0)))
    for s in (1, -1):
        y, z = s * (YI['rear'] + 260), ZD + 1960
    zz = ZF + 2150; xs = N.columns_x
    for s in (1, -1):
        ln = [(x, s * (COL_Y - 130), ZD + 1750) for x in xs]; A.add('safety_line', pipe(ln, 8, r=0), 'stainless', why='one can walk the whole deck without unhooking'); A.add('safety_line_bracket', join(box(50, 40, 8, 1).translate((0, 0, 4)), box(8, 40, 60, 1).translate((0, 0, 34)), cyl(22, 46, 2, n=16).rotate((0, 90, 0)).translate((-23, 0, 50))), 'stainless', [T(x, s * (COL_Y - 80), ZD + 1750) @ RX(90 * s) for x in xs]); A.add('safety_line_absorber', cyl(46, 260, 6), 'stainless', T(xs[0] + 300, s * (COL_Y - 130), ZD + 1750) @ RY(90)); A.add('safety_line_tensioner', join(cyl(30, 180, 3, n=16), _hx(34, 18).translate((0, 0, -18)), _hx(34, 18).translate((0, 0, 180))), 'stainless', T(xs[-1] - 500, s * (COL_Y - 130), ZD + 1750) @ RY(90))
def markings(A):
    S_ = lambda l, w=80: box(l, w, 1.2, 0); xm = sum(HX) / 2; yl = HY + 332
    for s in (1, -1): A.add('floor_marking_line', S_(HX[1] - XC[2] + 260), 'paint_yellow', T((HX[1] + 180 + XC[2] - 80) / 2, s * yl, ZF + .6))
    A.add('floor_marking_line', S_(2 * yl - 80).rotate((0, 0, 90)), 'paint_yellow', [T(XC[2] - 60, 0, ZF + .6), T(HX[1] + 140, 0, ZF + .6)])
    A.add('floor_marking_text', text('KEEP CLEAR', 130, 1.2), 'paint_yellow', [T(q(7650), s * (yl + 130), ZF) @ RZ(0 if s < 0 else 180) for s in (1, -1)]); A.add('floor_marking_arrow', extrude([(-250, -45), (60, -45), (60, -110), (250, 0), (60, 110), (60, 45), (-250, 45)], 1.2), 'marking_white', [T(x, -q(2900), ZF) @ RZ(180) for x in (q(3500), q(5000), q(7000))])
    ps = [fr((x, -s * (YI['rear'] + dy - 50), ZF + 1600), (s, 0, 0), (0, s, 0)) for x, dy in ((q(3090), 300), (XC[2], 110)) for s in (1, -1)]; A.add('floor_load_sign', plate(300, 200, 2, r=10), 'label_white', ps); A.add('floor_load_sign_text', join(text('MAX LOAD', 32, .6).translate((0, 50, 2)), text('5 kN/m2', 42, .6).translate((0, -15, 2)), text('HATCH 100 kN', 22, .6).translate((0, -70, 2))), 'plastic_black', ps)
def drip_trays(A):
    zt = ZB - 330; h = 70
    def tray(x0, x1, y0, y1, name, under):
        """under: height of the joists' undersides that carry the hanger rods"""
        l, w = x1 - x0, y1 - y0; s = cut(box(l, w, h, 3, True), box(l - 6, w - 6, h, 0, True).translate((0, 0, 3)), cyl(40, 20, 0).translate((l / 2 - 120, w / 2 - 120, -5))); c = T((x0 + x1) / 2, (y0 + y1) / 2, zt); A.add(name, s, 'stainless', c, why='catches what drips: oil must not reach the sea', how='folded 3 mm sheet, welded corners'); A.add('drip_tray_lip', cut(join([box(l + 50, 30, 3, .4).translate((0, e * (w / 2 + 15), h - 3)) for e in (1, -1)]), at_all(cyl(11, 30, 0, n=12), [T(u, e * (w / 2 + 15), h - 15) for u in (-l / 2 + 120, 0, l / 2 - 120) for e in (1, -1)])), 'stainless', c)
        r = under - zt - h + 30; A.add('drip_tray_hanger', join(cyl(10, r, 1, n=10), hexnut(10).translate((0, 0, 18)), hexnut(10).rotate((180, 0, 0)).translate((0, 0, 15)), hexnut(10).rotate((180, 0, 0)).translate((0, 0, r - 18))), 'galvanised', [c @ T(u, e * (w / 2 + 15), h - 18) for u in (-l / 2 + 120, 0, l / 2 - 120) for e in (1, -1)]); return c @ T(l / 2 - 120, w / 2 - 120, 0)
    lo, hi = ZB - 20 - STR[0], ZB - STR[0]; d = [tray(x0 + 160, x1 - 160, s * q(1800) - q(430), s * q(1800) + q(430), 'transformer_drip_tray' if s > 0 else 'converter_drip_tray', lo) for s in (1, -1) for x0, x1 in ((XC[0], XC[1]), (XC[1], XC[2]))] + [tray(XC[2] + 200, XC[3] - 200, s * q(2600) - q(330), s * q(2600) + q(330), 'pump_drip_tray' if s > 0 else 'converter_drip_tray', hi) for s in (1, -1)]
    A.add('drip_tray_outlet', join(cyl(60, 6, 1).translate((0, 0, -6)), cyl(42, 60, 1).translate((0, 0, -60)), _hx(56, 16).translate((0, 0, -76))), 'stainless', d); zz = ZB - 640; f = -76
    run_ = lambda pts: (A.add('drain_pipe', pipe(pts, 42, r=80), 'stainless', why='all trays drain to the waste oil drum'))
    for i in (0, 2, 4, 5): p = d[i][:3, 3]; run_([p + [0, 0, f], (p[0], p[1], zz), (p[0] + 500, p[1], zz)])
    for i in (1, 3): p = d[i][:3, 3]; run_([p + [0, 0, f], (p[0], p[1], zz), (p[0] - 500, p[1], zz)])


def build():
    A = Asm('access', F.NAC)
    for f in (brackets, frame, lower_floor, hatch, upper_deck, stairs, ladders, runway, crane, lamps, safety, markings, drip_trays): f(A)
    finish_beams(A)
    # what the shop does before anything is painted: drilling, coping, notching; then clips and stiffeners move out of one another's way
    pad = [box(q(430), 900, 900, 0)]; B_ = Asm('cutter'); [B_.add('pad_clearance', c, 'weld', [T(x, s * q(3050), ZF) for x in PADS for s in (1, -1)]) for c in pad]; A.parts += B_.parts
    fit(A, ['drive_toe_board', 'casting_toe_board', 'floor_edge_seal'], ['pad_clearance']); drop(A, 'toe_board_foot', ['pad_clearance', 'deck_post*', 'stair*']); drop(A, 'toe_board_screw', ['pad_clearance', 'deck_post*', 'stair*']); A.parts = [p for p in A.parts if p['name'] != 'pad_clearance']
    fit(A, ['ring_beam', 'front_outrigger', 'corner_beam', 'front_skew_beam', 'floor_cantilever'], ['main_girder', 'side_beam', 'cross_beam', 'front_cross_beam', 'beam_cap_plate']); fit(A, ['front_outrigger', 'floor_cantilever'], ['ring_beam'])
    fit(A, ['corbel_knee_brace'], ['crane_corbel', 'column']); fit(A, ['corbel_gusset'], ['corbel_knee_brace', 'crane_corbel']); fit(A, ['safety_line_bracket', 'safety_line_absorber', 'safety_line_tensioner'], ['safety_line']); fit(A, ['hook_latch'], ['crane_hook'])
    drop(A, 'web_stiffener', ['joint_bolt*', 'runway_bolt*', 'column_bolt*', 'bracket_base*', 'floor_cantilever', 'deck_edge_channel', '*connection_plate', 'crane_bolt*'], also=['web_stiffener_weld'], bad=['*mark'])
    fit(A, ['main_girder', 'cross_beam', 'outrigger', 'front_outrigger', 'side_beam', 'corner_beam', 'ring_beam', 'hatch_trimmer', 'floor_joist', 'crane_corbel', 'crane_runway_beam', 'deck_beam', 'column', 'floor_plate', 'crane_end_truck', 'bottom_bracing', 'stair_stringer', 'deck_wall_channel'], ['*_bolt_m*', 'crane_axle', 'stair_rail_bolt', 'drip_tray_hanger'], bad=['*nut', '*mark'])
    fit(A, ['*_post'], ['*_knee', '*_top']); drop(A, 'floor_screw', ['deck_post*', 'column*', '*rail_foot', 'stair*', 'ladder*', '*toe_board*', 'hatch*', 'floor_marking*'], bad=['*weld']); drop(A, 'grating_clip', ['deck_post*', '*rail_foot*', 'ladder*', '*toe', 'stair*', 'floor_marking*', '*_joist', 'deck_beam', '*channel'])
    return A


if __name__ == '__main__':
    import time; t = time.time(); A = build(); tri = {}
    for p in A.parts: tri[p['name']] = tri.get(p['name'], 0) + p['solid'].num_tri() * len(p['at'])
    print(f"{A.pieces()} pieces, {A.kinds()} kinds, {sum(tri.values()) / 1e6:.2f} M triangles, biggest solid {max(p['solid'].num_tri() for p in A.parts)}, {time.time() - t:.1f} s"); print(', '.join(f'{k} {v // 1000}k' for k, v in sorted(tri.items(), key=lambda x: -x[1])[:14]))
