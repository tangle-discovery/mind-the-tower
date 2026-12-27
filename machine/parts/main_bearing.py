"""Main shaft, nose, two rows of tapered rollers, seals, clamp ring, rotor lock, and everything a fitter finds inside the nose.
Frame SHAFTZ: z = station along the shaft (downwind positive), x up, y to the right when you look downwind. Outer rings, shaft and covers turn; inner rings, nose and pipes stand still.
Sizes from layout.MB; the inside sizes of the rings from cad/nacelle/drive.py (calculated there); all others are assumed and marked (a)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from kit import *
from layout import *

rad = math.radians
def M_(d): return min(BOLT, key=lambda k: abs(k - d * S))                      # a bolt that follows the dial, in a size one can buy
ZF0, ZF1 = MB.shaft_flange_x; ZE = MB.shaft_end_x; RSO, RSI = MB.shaft_od / 2, MB.shaft_id / 2; RIM = RSI - q(45)     # shaft: flange faces, end, outside, seat, bore between the rows
RNI, RNO = MB.nose_id / 2, MB.bore / 2; ZN0, ZN1 = MB.nose_x; ZNF = ZN1 - MB.nose_flange_t; RSH = RNO + q(85); RNF = MB.nose_flange_od / 2
ZC0, ZC1 = MB.cone1_x[0] - MB.clamp_t, MB.cone1_x[0]                          # clamp ring
AL = MB.roller_angle; SG, CG = math.sin(rad(AL)), math.cos(rad(AL)); RP = MB.pitch_d / 2; DL, DS, RL = MB.roller_d_big, MB.roller_d_small, MB.roller_l; NR = MB.rollers
ROWS = ((1, MB.x1, -1, MB.cup1_x, MB.cone1_x), (2, MB.x2, 1, MB.cup2_x, MB.cone2_x))
RIN_F, RIN_R = q(1507), q(1520); ZCF, ZCR = -q(7992), -q(5425)                # seal lands, and the inner faces of the two covers (a)
Z_DISC = (-q(7735), -q(7665)); R_LOCK = q(2370); ZLOCK = G.spider_plates_x[0] - q(18)             # locking disc, its hole circle, face of the stator's front spider plate (a)


# ------------------------------------------------------------------ small tools
def fillet(p, r, k=5):
    """corners of a closed outline rounded: r = {corner number: radius}"""
    o, n = [], len(p); p = np.array(p, float)
    for i in range(n):
        R = r.get(i, r.get(i - n, 0)) if r else 0; b = p[i]; u, w = p[i - 1] - b, p[(i + 1) % n] - b; lu, lw = np.linalg.norm(u), np.linalg.norm(w); u, w = u / lu, w / lw; an = math.acos(max(-1, min(1, u @ w)))
        if R <= 0 or an > 3.1: o.append(b); continue
        l = min(R / math.tan(an / 2), .49 * lu, .49 * lw); R = l * math.tan(an / 2); c = b + (u + w) / np.linalg.norm(u + w) * R / math.sin(an / 2); s, e = b + u * l - c, b + w * l - c; th = pi - an
        for t in np.linspace(0, 1, k + 1): o.append(c + (math.sin((1 - t) * th) * s + math.sin(t * th) * e) / math.sin(th))
    return np.array(o)
def rev(p, r=None, n=None, deg=360, k=5): """turned part from (station, radius) corners"""; a = fillet(p, r, k); return lathe(np.c_[a[:, 1], a[:, 0]], n or (144 if a[:, 1].max() > q(900) else None), deg)
def tube(z0, z1, ri, ro, c=0, n=None): return rev([(z0, ri), (z1, ri), (z1, ro), (z0, ro)] if c <= 0 else [(z0 + c, ri), (z1 - c, ri), (z1, ri + c), (z1, ro - c), (z1 - c, ro), (z0 + c, ro), (z0, ro - c), (z0, ri + c)], None, n)
def sector(z0, z1, ri, ro, a0, a1, n=24):
    """piece of a flat ring between two angles"""
    a = np.radians(np.linspace(a0, a1, n)); return Manifold.extrude(poly(np.r_[np.c_[ro * np.cos(a), ro * np.sin(a)], np.c_[ri * np.cos(a[::-1]), ri * np.sin(a[::-1])]]), z1 - z0).translate((0, 0, z0))
def halves(s, gap=.6): """a ring sawn in two along the line x = 0"""; b = box(2 * q(3000), 2 * q(3000), q(20000), 0); return [s ^ b.translate((k * (q(3000) + gap / 2), 0, 0)) for k in (1, -1)]
UP = np.eye(4); DN = RX(180)                                                  # bolts from below or above a face: UP heads look downwind (+z), DN heads look upwind
def drill(s, n, r, z0, z1, d, start=0, k=16): return cut(s, at_all(cyl(d, z1 - z0, 0, n=k).translate((0, 0, z0)), polar(n, r, start=start)))
def bore(a, z, r=None):
    """a place on the inside wall of the nose: local z looks inwards, x along the shaft, y round it"""
    m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2] = (0, 0, 1), (0, 1, 0), (-1, 0, 0); return RZ(a) @ T(RNI if r is None else r, 0, z) @ m
def seat(w): """how far a flat foot of width w stands off the round wall"""; return w * w / 8 / RNI + .1
def skin(a, z, r):
    """the same on an outside wall: local z looks outwards"""
    m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2] = (0, 0, 1), (0, -1, 0), (1, 0, 0); return RZ(a) @ T(r, 0, z) @ m
def wrap(p, r, bend):
    """a pipe path on the inside of a cylinder: corners as (angle, station, height above the wall), with bends, then rolled up"""
    f = bends([(rad(a) * r, z, h) for a, z, h in p], bend, 5) if len(p) > 2 else np.array([(rad(a) * r, z, h) for a, z, h in p]); o = [f[0]]
    for a, b in zip(f, f[1:]): n = max(1, int(abs(b[0] - a[0]) / (r * .09)) + 1); o += [a + (b - a) * t for t in np.linspace(0, 1, n + 1)[1:]]
    o = np.array(o); a = o[:, 0] / r; return np.c_[(r - o[:, 2]) * np.cos(a), (r - o[:, 2]) * np.sin(a), o[:, 1]]
def clips(path, step, start=None, h=None):
    """places along such a pipe with x looking away from the wall"""
    o = []
    for m in stations(path, step, start):
        p, d = m[:3, 3], m[:3, 2]; x = np.array([-p[0], -p[1], 0]); x -= (x @ d) * d; l = np.linalg.norm(x)
        if l < 1 or (h is not None and abs(RNI - math.hypot(p[0], p[1]) - h) > 2.5): continue
        x /= l; k = np.eye(4); k[:3, 0], k[:3, 1], k[:3, 2], k[:3, 3] = x, np.cross(d, x), d, p; o.append(k)
    return o
@functools.lru_cache(None)
def pclip(d, h):
    """rubber lined P clip on a pipe along z, its foot on the wall at x = -h, one screw"""
    w = max(10, d * .6); t = 1.5; return join(ring(d + 5, d - .2, w, 0, n=16).translate((0, 0, -w / 2)), box(h - d * .3, t, w, 0).translate((-(h + d * .3) / 2, d / 2 + 1.6, 0)), box(t, w * 1.6, w, 0).translate((-h + t / 2, d / 2 + 1.6 + w * .8, 0)), mv(_hexhead(6), T(-h + t, d / 2 + 1.6 + w * .9, 0) @ RY(90)))
@functools.lru_cache(None)
def _hexhead(d): af, h = BOLT[d][1], BOLT[d][2]; return join(Manifold.extrude(CrossSection.circle(af / math.sqrt(3), 6), h), cyl(BOLT[d][3], max(1, .16 * d), 0, n=16))
@functools.lru_cache(None)
def screw(d, l):
    """light hex screw with washer: 150 triangles, for the long rows"""
    af, h, w = BOLT[d][1], BOLT[d][2], max(1, .16 * d); hx = Manifold.extrude(CrossSection.circle(af / math.sqrt(3), 6), h) ^ lathe([(0, 0), (af * .585, 0), (af * .585, h * .8), (af * .49, h), (0, h)], 12); return join(hx.translate((0, 0, w)), cyl(BOLT[d][3], w, 0, n=20), cyl(d, l + w, d * .08, n=12).translate((0, 0, -l)))
@functools.lru_cache(None)
def capscrew(d, l): return join(cyl(1.5 * d, d, d * .08, n=20) - _hexsock(d), cyl(d, l + 1, d * .08, n=12).translate((0, 0, -l)))
def _hexsock(d): return Manifold.extrude(CrossSection.circle(.8 * d / math.sqrt(3), 6), d).translate((0, 0, .45 * d))
@functools.lru_cache(None)
def studbar(d, below, above):
    """bare stud, thread shown on the free end"""
    p = max(3, BOLT[d][0]); z = above - 9 * p; o = [(0, -below), (d * .44, -below), (d * .46, -below + d * .1), (d * .46, z)]
    for i in range(8): o += [(d * .5, z + (i + .5) * p), (d * .44, z + (i + 1) * p)]
    return lathe(o + [(d * .40, above), (d * .1, above), (d * .06, above - d * .08), (0, above - d * .08)], 20)
@functools.lru_cache(None)
def stripe(d, h=None):
    """torque mark: a brush stroke over nut, washer and flange, along the part's own x"""
    af, dw = BOLT[d][1], BOLT[d][3]; w = max(1, .16 * d); h = w + (.8 * d if h is None else h); b = max(3, .13 * d); r = af / 2
    return join(box(r - d * .52 + 1, b, .8, 0).translate(((r + d * .52) / 2 + .5, 0, h + .4)), box(.9, b, h - w + .8, 0).translate((r + .75, 0, (h + w) / 2 + .4)), box(dw / 2 - r + .9, b, .8, 0).translate(((dw / 2 + r) / 2 + .45, 0, w + .4)), box(.9, b, w + .8, 0).translate((dw / 2 + .45, 0, w / 2 + .4)), box(d * .35, b * 1.1, .8, 0).translate((dw / 2 + d * .175, 0, .4)))
def nuts(A, name, d, ats, turn=0, mat='bolt_black'):
    """nut, washer and paint stripe at every place"""
    A.add(name + '_nut', nut(d).translate((0, 0, max(1, .16 * d))), mat, [m @ RZ(7 * (i * 5 % 9)) for i, m in enumerate(ats)]); A.add(name + '_washer', cyl(BOLT[d][3], max(1, .16 * d), 1, n=32) - cyl(d * 1.08, d, 0, n=20).translate((0, 0, -3)), 'bolt_zinc', ats); A.add(name + '_torque_mark', stripe(d).rotate((0, 0, turn)), 'marking_red', ats)
def lumpy(D, sec, z, amp=.25, seed=1, n=150, a0=0, a1=360):
    """a rim of pushed out grease: a small outline (axial, radial) carried round with an uneven size"""
    g = np.random.default_rng(seed); closed = a1 - a0 >= 360; a = np.radians(np.linspace(a0, a1, n, endpoint=not closed)); f = 1 + amp * sum(g.uniform(.3, 1) / k * np.sin(k * 7 * a + g.uniform(0, 6)) for k in (1, 2, 3, 5)) * .6
    if not closed: f *= np.sin(np.linspace(.08, pi - .08, n)) ** .35
    return sweep(sec, np.c_[D / 2 * np.cos(a), D / 2 * np.sin(a), 0 * a + z], up=(0, 0, 1), scale=np.clip(f, .3, 2), closed=closed)


def on_face(a, r, z, down=False): """a place on a flat face for writing: reads upright for a person who looks at the face, top outwards"""; return RZ(a) @ T(r, 0, z) @ (DN if down else UP) @ RZ(-90)
def numbers(n, r, size, z, down=False, start=0, t=.8): return join([mv(text(str(i + 1), size, t), on_face(start + 360 * i / n, r, z, down)) for i in range(n)])
def arc_text(w, r, size, z, a, down=False, t=.8):
    """words bent round the shaft line, letter by letter"""
    st = math.degrees(size * .92 / r) * (1 if down else -1); return join([mv(text(c, size, t), on_face(a + st * (i - (len(w) - 1) / 2), r, z, down)) for i, c in enumerate(w) if c != ' '])
def fillet_ring(d, leg, n=24): """fillet weld round a tube that stands on z=0"""; return lathe([(d / 2 - .3, 0), (d / 2 + leg, 0), (d / 2 + leg * .55, leg * .55), (d / 2 - .3, leg)], n)
def along(pts, sg): """a small outline given along and out from the roller axis, as (axial, radial)"""; return [(sg * (u * CG - v * SG), u * SG + v * CG) for u, v in pts]
LAND = q(.8)                                                                   # the tool stops at a crisp step: machined lands stand on the painted casting


# ------------------------------------------------------------------ shaft
def shaft(A):
    c1, c2 = MB.cup1_x, MB.cup2_x; zc = Z_DISC[0]; R2 = MB.shaft_flange_od / 2; g = q(4)
    p = [(ZF0 + LAND, RSI + q(6)), (c1[0] - q(90), RSI + q(6)), (c1[0] - q(80), RSI), (c1[1] - q(14), RSI), (c1[1] - q(11), RSI + g), (c1[1], RSI + g), (c1[1], RIM), (c2[0], RIM), (c2[0], RSI + g), (c2[0] + q(11), RSI + g), (c2[0] + q(14), RSI), (ZE - q(4), RSI), (ZE - LAND, RSI + q(4)),
         (ZE - LAND, RSO - q(5)), (ZE - q(5), RSO), *[(ZE - q(x), RSO - q(y)) for k in range(4) for x, y in ((128 + 9 * k, 0), (128.5 + 9 * k, 1.6), (131.5 + 9 * k, 1.6), (132 + 9 * k, 0))], (zc + q(6), RSO), (zc + q(6), RSO - g), (zc, RSO - g), (zc, q(2212)), (zc - q(50), q(2212)), (ZF1 + q(22), q(2256)), (ZF1 - LAND, q(2256)), (ZF1 - LAND, R2 - q(4)), (ZF1 - q(4), R2), (ZF0 + q(6), R2), (ZF0 + LAND, R2 - q(6))]
    s = rev(p, {6: q(10), 7: q(10), 34: q(6), 35: q(60), 36: q(30), 37: q(6)}); dh, dr = M_(H.shaft_d), M_(MB.rotor_d); b30 = M_(30)
    s = drill(s, H.shaft_n, H.shaft_bcd / 2, ZF0 - 1, ZF0 + q(168), dh, k=16); s = drill(s, MB.rotor_n, MB.rotor_bcd / 2, ZF0 - 1, ZF1 + 5, dr * 1.08, 180 / MB.rotor_n)
    s = drill(s, 60, q(2048), ZE - q(75), ZE + 1, b30, k=12); s = drill(s, 48, q(2166), zc - q(62), zc + 1, b30, k=12); s = drill(drill(s, 6, R2 - q(24), ZF0 - 1, ZF1 + 5, M_(24), 180 / 84 * 3, k=12), 6, R2 - q(24), ZF0 - 1, ZF0 + q(27), M_(24) * 1.6, 180 / 84 * 3, k=16)
    s = cut(s, at_all(cyl(M_(72), q(90), 0, n=20).translate((0, 0, -q(85))), [skin(a, z, RSO) for a in (0, 180) for z in (-q(7250), -q(5900))]))
    A.add('main_shaft', s, 'cast_paint_white', why='carries rotor and generator, turns on the outer rings', how='ductile iron EN-GJS-400-18-LT, cast upright with chills at the seats, stress relieved, turned and ground in one setting')
    land = lambda z0, z1, ri, ro: rev([(z0, ri), (z1, ri), (z1, ro), (z0, ro)]); fr = drill(land(ZF0, ZF0 + LAND, RSI + q(6), R2 - q(6)), H.shaft_n, H.shaft_bcd / 2, ZF0 - 1, ZF0 + 3, dh); fr = drill(fr, 6, R2 - q(24), ZF0 - 1, ZF0 + 3, M_(24) * 1.6, 180 / 84 * 3); A.add('shaft_land_hub_face', drill(fr, MB.rotor_n, MB.rotor_bcd / 2, ZF0 - 1, ZF0 + 3, dr * 1.08, 180 / MB.rotor_n), 'machined', why='the cut face under the hub, one piece with the casting', how='face turned in the same setting as the seats')
    A.add('shaft_land_rotor_face', drill(drill(land(ZF1 - LAND, ZF1, q(2262), R2 - q(4)), 6, R2 - q(24), ZF1 - 3, ZF1 + 1, M_(24), 180 / 84 * 3), MB.rotor_n, MB.rotor_bcd / 2, ZF1 - 3, ZF1 + 1, dr * 1.08, 180 / MB.rotor_n), 'machined'); A.add('shaft_land_end_face', drill(land(ZE - LAND, ZE, RSI + q(4), RSO - q(5)), 60, q(2048), ZE - 3, ZE + 1, b30, k=12), 'machined')
    A.add('shaft_land_end_track', land(ZE - q(120), ZE - q(5), RSO, RSO + LAND), 'turned', why='clean track; the tool stops at a crisp step'); A.add('shaft_land_disc_seat', land(Z_DISC[1] + q(1), Z_DISC[1] + q(46), RSO, RSO + LAND), 'turned')
    t = q(1.6); A.add('shaft_coat_inside', rev([(c1[1] + q(75), RIM - t), (c2[0] - q(75), RIM - t), (c2[0] - q(75), RIM), (c1[1] + q(75), RIM)]), 'primer_red', why='oil proof primer in the space between the rows', how='brushed')
    A.add('shaft_cast_letters', [mv(text('A01  SHAFT  EN-GJS-400-18-LT', q(64), q(4)), skin(a, -q(6600), RSO - q(.6))) for a in (62, 242)] + [mv(text('CAST 2  HEAT 117', q(60), q(4)), bore(a, -q(6700), RIM - t + .4)) for a in (75, 255)], 'cast_paint_white', why='foundry marks', how='raised letters from the pattern')
    A.add('shaft_lifting_hole_plug', join(cyl(M_(72) - 1, q(40), 1, n=24), cyl(q(100), q(8), 2, n=24).translate((0, 0, q(40)))) - Manifold.extrude(CrossSection.circle(q(16), 6), q(20)).translate((0, 0, q(34))), 'bolt_zinc', [skin(a, z, RSO) @ T(0, 0, -q(40)) for a in (0, 180) for z in (-q(7250), -q(5900))], why='closes the M72 threads of the lifting eyes')
    A.add('shaft_flange_jacking_screw', capscrew(M_(24), q(120)), 'bolt_black', [m @ DN @ T(0, 0, -q(26)) for m in polar(6, R2 - q(24), ZF0, 180 / 84 * 3)], why='pushes the hub off its spigot')


def lock_disc(A):
    z0, z1 = Z_DISC; b30 = M_(30); s = rev([(z0, RSO + q(1)), (z1, RSO + q(1)), (z1, q(2492)), (z0, q(2492))], {0: q(3), 1: q(3), 2: q(8), 3: q(8)})
    s = drill(s, 36, R_LOCK, z0 - 1, z1 + 1, q(164), k=32); s = drill(s, 48, q(2166), z0 - 1, z1 + 1, b30 * 1.1, k=12); s = drill(s, 36, q(2462), z0 - 1, z1 + 1, q(30), 5, k=12)
    A.add('locking_disc', s, 'paint_yellow', why='36 holes take the two lock pins every 10 degrees', how='flame cut from 80 mm S355 plate, turned to 70, holes bored in one setting')
    A.add('locking_disc_bush', ring(q(164), q(142), z1 - z0 + q(6), q(3), n=32).translate((0, 0, z0 - q(3))), 'ground', polar(36, R_LOCK), why='hard bush, so that the pin wears a part one can change', how='42CrMo4 hardened, pressed in')
    A.add('locking_disc_screw', bolt(b30, q(120)), 'bolt_black', polar(48, q(2166), z1), how='M30 10.9'); A.add('locking_disc_torque_mark', stripe(b30, BOLT[b30][2]), 'marking_red', polar(48, q(2166), z1))
    A.add('locking_disc_number', numbers(36, q(2420), q(30), z1 - .3, start=5), 'plastic_black', why='hole numbers for the service log')


def lock_pin(A):
    """two short hydraulic pins on the upwind face of the stator's front spider plate. The rod stands still, the hollow pin moves: that keeps it 205 short. Places agreed with the stator"""
    ho = q(205); m24 = M_(24); rb = q(136); hp = (-q(70), -q(150)); tp = G.spider_t
    body = rev([(0, 0), (0, q(160)), (-q(34), q(160)), (-q(34), q(110)), (-ho + q(30), q(104)), (-ho, q(104)), (-ho, q(76)), (-q(22), q(76)), (-q(22), 0)], {3: q(4), 2: q(4), 1: q(4), 5: q(5)}, 48); ats = {a: RZ(a) @ T(R_LOCK, 0, ZLOCK) for a in (90, 270)}
    for a, d in ((90, -1), (270, 1)):
        port = [cyl(q(52), q(26), q(2), n=24).rotate((-90 * d, 0, 0)).translate((0, d * q(98), z)) for z in hp]; b = cut(join(body, port), at_all(cyl(m24 * 1.08, q(60), 0, n=12).translate((0, 0, -q(50))), polar(8, rb, start=22.5)), [cyl(q(14), q(70), 0, n=12).rotate((-90 * d, 0, 0)).translate((0, d * q(70), z)) for z in hp]); A.add('rotor_lock_housing', b, 'cast_paint_grey', ats[a], why='guides the pin and takes its side load into the stator plate', how='forged S355, bored, four ribs')
        A.add('rotor_lock_hose_nipple', join(_hex_(q(32), q(16)), cyl(q(24), q(12), 1, n=16).translate((0, 0, q(16))), _hex_(q(30), q(18)).translate((0, 0, q(28))), cyl(q(17), q(14), 0, n=16).translate((0, 0, q(46)))), 'bolt_zinc', [ats[a] @ T(0, d * q(124), z) @ RX(-90 * d) for z in hp], how='straight screwed joint, 24 degree cone')
        pl = G.spider_plates_x[0]; e = lambda an, R_, Z: (R_ * math.cos(rad(an)), R_ * math.sin(rad(an)), Z); web = RZ(a + d * 18) @ T(q(2472), 0, pl)
        for k, (z, rr) in enumerate(((hp[0], q(2258)), (hp[1], q(2300)))):
            f = lambda y, r_, zz: (RZ(a) @ np.array([r_, d * y, zz, 1]))[:3]; w = [f(q(170), R_LOCK, ZLOCK + z), f(q(212), R_LOCK - q(6), ZLOCK + z + q(4)), e(a + d * (8.2 + 1.4 * k), rr + q(6), pl - q(30)), e(a + d * (10.4 + 1.2 * k), rr, pl - q(26)), e(a + d * 13.2, rr, pl - q(26)), e(a + d * 15.4, rr, pl - q(26))]; ye = d * q(25) * (1 if k == 0 else -1)
            en = [(web @ np.array([x, ye, -q(30), 1]))[:3] for x in (-q(120), -q(88))]; path = spline(w + en, 56); A.add('rotor_lock_hose', pipe(path, q(22), r=0), 'hose_black', why='pressure to push, pressure to pull back'); an = np.degrees(np.arctan2(path[:, 1], path[:, 0])) % 360
            for t in (11.8, 14.8): i = int(np.argmin(np.abs(an - (a + d * t)))); A.add('rotor_lock_hose_clip', pclip(round(q(22)), q(26)), 'galvanised', aim(path[i], path[min(i + 1, 55)] - path[i - 1], (0, 0, -1)) @ RZ(-90))
        A.add('rotor_lock_valve_block', join(box(q(136), q(110), q(60), 3).translate((0, 0, -q(30))), [cyl(q(26), q(34), 2, n=16).translate((x, y, -q(94))) for x in (-q(26), q(26)) for y in (-q(22), q(22))]) - at_all(cyl(q(14), q(30), 0, n=12), [T(q(45), y, -q(30)) @ RY(90) for y in (-q(25), q(25))]), 'aluminium', web, why='check valves hold the pin where it is when a hose fails'); A.add('rotor_lock_valve_block_nipple', join(_hex_(q(30), q(16)), cyl(q(17), q(20), 0, n=16)), 'bolt_zinc', [web @ T(-q(68), y, -q(30)) @ RY(-90) for y in (-q(25), q(25))], why='to the lock; the two inlets on the outer end are the stator\'s')
        A.add('rotor_lock_valve_block_screw', capscrew(12, 80), 'bolt_black', [web @ T(x, y, -q(60)) @ DN for x in (-q(55), q(55)) for y in (-q(44), q(44))])
    with_ = lambda n, s_, m, x=np.eye(4), **k: A.add(n, s_, m, [a @ y for a in ats.values() for y in (x if isinstance(x, list) else [x])], **k)
    pin = rev([(-q(200), 0), (-q(200), q(56)), (-q(176), q(70)), (-q(30), q(70)), (-q(30), q(52)), (-q(158), q(52)), (-q(158), 0)], {1: q(8), 2: q(6)}, 48)
    rib = box(q(46), q(16), q(130), 1).translate((q(128), 0, -q(99))) ^ rev([(-q(34), q(90)), (-q(34), q(152)), (-q(70), q(150)), (-q(164), q(112)), (-q(164), q(90))], None, 48); with_('rotor_lock_rib', rib, 'cast_paint_grey', [RZ(a) for a in (45, 135, 225, 315)], how='welded')
    with_('rotor_lock_guide_bush', tube(-ho + q(2), -q(120), q(70.4), q(76), q(1), 48), 'bronze', why='long bearing for the pin'); with_('rotor_lock_pin', pin, 'ground', why='drops into one of the 36 holes when people enter the hub', how='42CrMo4, hardened, chromed, nose tapered 24 mm'); with_('rotor_lock_rod', rev([(-q(22), 0), (-q(22), q(40)), (-q(30), q(40)), (-q(30), q(24)), (-q(118), q(24)), (-q(118), q(51.6)), (-q(146), q(51.6)), (-q(146), 0)], None, 32), 'machined', why='piston that stands still')
    with_('rotor_lock_piston_seal', torus(q(103), q(6), 40), 'rubber', [T(0, 0, -q(126)), T(0, 0, -q(138))]); with_('rotor_lock_wiper', rev([(-ho - q(6), q(70)), (-ho, q(70)), (-ho, q(96)), (-ho - q(6), q(90))], None, 40), 'rubber'); with_('rotor_lock_wiper_screw', screw(6, 14), 'bolt_zinc', [m @ DN for m in polar(8, q(88), -ho - q(3), 22.5)])
    lb = q(34) + q(18) + tp; with_('rotor_lock_screw', bolt(m24, round(lb + 1.25 * m24)), 'bolt_black', [m @ DN for m in polar(8, rb, -q(34), 22.5)], how='through the stator plate'); with_('rotor_lock_torque_mark', stripe(m24, BOLT[m24][2]), 'marking_red', [m @ DN @ RZ(90) for m in polar(8, rb, -q(34), 22.5)]); with_('rotor_lock_packing_plate', cut(cyl(q(320), q(18), 1, n=48), at_all(cyl(m24 * 1.08, q(30), 0, n=12).translate((0, 0, -2)), polar(8, rb, start=22.5))), 'steel_plate', why='ground on site so that pin and hole line up')
    with_('rotor_lock_nut', nut(m24).translate((0, 0, 4)), 'bolt_black', polar(8, rb, q(18) + tp, 22.5)); with_('rotor_lock_washer', washer(m24), 'bolt_zinc', polar(8, rb, q(18) + tp, 22.5))
    with_('rotor_lock_switch', join(box(q(34), q(30), q(66), 2), cyl(q(18), q(40), 1, n=16).translate((0, 0, -q(70))), gland(q(7)).translate((0, 0, q(33)))), 'plastic_yellow', [RZ(a) @ T(q(121.5), 0, -q(150)) for a in (0, 180)], why='one says in, one says out')


# ------------------------------------------------------------------ nose
def nose(A):
    zf = -q(5284); d48 = M_(48); ue = ZN0 + 2.2 * d48; k1, k2 = MB.cone1_x, MB.cone2_x; d56 = MB.nose_d if S == 1 else M_(MB.nose_d)
    p = [(ZN0, RNI), (ZNF + q(20), RNI), (ZN1 - q(50), q(1300)), (ZN1, q(1300)), (ZN1, RNF), (ZNF, RNF), (ZNF, q(1760)), (zf, RSH), (k2[1], RSH), (k2[1], RNO - q(6)), (k2[1] - q(24), RNO - q(6)), (k2[1] - q(34), RNO), (k2[0] - q(40), RNO), (k2[0] - q(60), RNO - q(4)), (k1[1] + q(60), RNO - q(4)), (k1[1] + q(40), RNO), (ue + q(6), RNO), (ue, RNO - q(1)), (ZN0 + q(8), RNO - q(1)), (ZN0, RNO - q(8))]
    s = rev(p, {1: q(120), 2: q(40), 4: q(6), 5: q(6), 6: q(40), 7: q(60), 9: q(6)})
    s = drill(s, MB.nose_n_in, MB.nose_pcd_in / 2, ZN1 - q(128), ZN1 + 1, d56, k=16); s = drill(s, MB.nose_n_out, MB.nose_pcd_out / 2, ZNF - 1, ZN1 + 1, d56 * 1.08, k=16); s = drill(s, 72, MB.clamp_pcd / 2, ZN0 - 1, ZN0 + 2.2 * d48, d48, k=12)
    holes = [mv(cyl(q(16), q(280), 0, n=12), skin(a, z, RNI - q(20))) for z in Z_FEED for a in FEED_A] + [mv(cyl(q(90), q(300), 0, n=32), skin(a, -q(6700), RNI - q(20))) for a in (90, 270)] + [mv(cyl(q(16), q(280), 0, n=12), skin(a, z, RNI - q(20))) for z, *_ in Z_TEMP for a in TEMP_A] + [mv(cyl(q(42), q(300), 0, n=20), skin(180, -q(6700), RNI - q(20)))] + [mv(cyl(q(12), q(560), 0, n=12), skin(a, -q(5195), RNI - q(20))) for a in SPEED_A]
    s = cut(s, holes); s = drill(s, 8, q(1910), ZNF - 1, ZN1 + 1, M_(30), 180 / 80, k=12)
    A.add('nose', s, 'cast_paint_white', why='stands still and carries the inner rings; hollow so that people can reach the hub', how='ductile iron EN-GJS-400-18-LT, sand cast, stress relieved, turned, seats ground')
    t = q(1.6); A.add('nose_land_flange_front', drill(drill(rev([(ZNF - LAND, q(1806)), (ZNF, q(1806)), (ZNF, RNF - q(6)), (ZNF - LAND, RNF - q(6))]), MB.nose_n_out, MB.nose_pcd_out / 2, ZNF - 2, ZNF + 1, d56 * 1.08), 8, q(1910), ZNF - 2, ZNF + 1, M_(30), 180 / 80, k=12), 'machined', why='seat of the nuts, one piece with the casting')
    A.add('nose_cast_letters', [mv(text('A01  NOSE  EN-GJS-400-18-LT', q(54), q(4)), bore(a, z, RNI + q(.6))) for a, z in ((97, -q(6700)), (263, -q(6700)))], 'cast_paint_white', how='raised letters from the pattern')
    tb = q(148); zi, zo = polar(MB.nose_n_in, MB.nose_pcd_in / 2, ZN1 + tb), polar(MB.nose_n_out, MB.nose_pcd_out / 2, ZN1 + tb); a_ = round(1.7 * d56)      # the bedplate flange is 150 thick in cad/nacelle/layout.py
    A.add('nose_stud_inner', studbar(d56, tb + q(118), a_), 'bolt_black', zi, why='64 studs inside the casting wall', how='42CrMo4 10.9, rolled thread, tensioned in three rounds'); A.add('nose_stud_outer', join(studbar(d56, tb + MB.nose_flange_t / 2, a_), mv(studbar(d56, MB.nose_flange_t / 2 + .5, a_), T(0, 0, -tb - MB.nose_flange_t) @ DN)), 'bolt_black', zo, why='80 studs outside the wall, so that the flange cannot roll')
    nuts(A, 'nose_stud_inner', d56, zi, 180); nuts(A, 'nose_stud_outer', d56, zo, 90); nuts(A, 'nose_stud_front', d56, [m @ DN for m in polar(MB.nose_n_out, MB.nose_pcd_out / 2, ZNF - LAND)], 90); A.add('nose_stud_numbers', numbers(MB.nose_n_out, RNF - q(22), q(15), ZNF - LAND, True), 'plastic_black', why='tightening list', how='paint pen')
    A.add('nose_flange_jacking_screw', bolt(M_(30), q(140)), 'bolt_zinc', [m @ T(0, 0, -q(26)) @ DN for m in polar(8, q(1910), ZNF, 180 / 80)], why='eight screws push the flanges apart when the nose comes off'); A.add('nose_flange_jacking_nut', nut(M_(30)), 'bolt_zinc', [m @ T(0, 0, -.8 * M_(30) - LAND) for m in polar(8, q(1910), ZNF, 180 / 80)])
    A.add('nose_spigot_ring', rev([(ZN1 - q(14), q(1300)), (ZN1 + q(24), q(1300)), (ZN1 + q(24), q(1284)), (ZN1 - q(14), q(1284))], {1: q(2), 2: q(3)}), 'machined', why='centres the nose in the bedplate')


SPEED_A = (51.75, 60.75, 231.75)                                              # between two studs of the nose flange
Z_FEED = (MB.cone1_x[1] - q(28), MB.cone2_x[0] + q(28)); FEED_A = [30 * i for i in range(12)]            # 0 and 180 lie in the plane of the half section, so that a cut shows the drilled way
Z_TEMP = ((-q(7800), 0), (-q(5610), 1)); TEMP_A = (45, 135, 225, 315)


def clamp(A):
    d = M_(48); r = MB.clamp_pcd / 2; rc = RNO + q(70); s = rev([(ZC0, RNI), (ZN0, RNI), (ZN0, q(1270)), (ZC1, q(1270)), (ZC1, rc), (ZC0, rc)], {0: q(8), 5: q(8), 1: q(3), 4: q(3)})
    s = drill(s, 72, r, ZC0 - 1, ZN0 + 1, d * 1.08, k=16); s = drill(s, 6, r - q(56), ZC0 - 1, ZN0 + 1, M_(30), 2.5, k=12); s = drill(s, 3, q(1460), ZC0 - 1, ZC1 - q(60), M_(36), 32.5, k=12)
    A.add('clamp_ring', s, 'turned', why='presses the inner rings and the spacers together: this sets the preload', how='rolled ring S355, turned; its foot ground to the measured gap'); at = [m @ DN for m in polar(72, r, ZC0)]
    A.add('clamp_ring_stud', studbar(d, ZN0 - ZC0 + round(2 * d), round(1.7 * d)), 'bolt_black', at, how='M48 10.9, tensioned in four rounds while the shaft turns'); nuts(A, 'clamp_ring_stud', d, at, 90)
    A.add('clamp_ring_locking_plate', plate(q(92), q(36), q(5), r=3), 'stainless', [RZ(5 * 4 * i + 2.5) @ T(q(1448), 0, ZC0) @ DN @ RZ(90) for i in range(18)], why='tab against the flat of two nuts'); A.add('clamp_ring_locking_plate_screw', screw(M_(12), q(20)), 'bolt_zinc', [RZ(20 * i + 2.5) @ T(q(1448), q(26) * k, ZC0 - q(5)) @ DN for i in range(18) for k in (1, -1)])
    A.add('clamp_ring_jacking_screw', bolt(M_(30), q(120)), 'bolt_zinc', [m @ DN @ T(0, 0, q(12)) for m in polar(6, r - q(56), ZC0, 2.5)], why='pull the ring off again'); A.add('clamp_ring_lifting_eye', eyebolt(M_(36)), 'paint_orange', [m @ DN for m in polar(3, q(1460), ZC0, 32.5)]); A.add('clamp_ring_stud_numbers', numbers(72, q(1276), q(26), ZC0, True), 'plastic_black', why='tightening order', how='paint pen')


# ------------------------------------------------------------------ bearing
def prof(u, sg, pts): return [(u + sg * a, r) for a, r in pts]
def loc(z, x): """a point given along the roller axis and out from it, as (axial, radius)"""; return (z * CG - x * SG, RP + z * SG + x * CG)
def bearing(A, i, u, sg, cx, kx):
    a_cup = sorted(((cx[0] - u) * sg, (cx[1] - u) * sg)); a_con = sorted(((kx[0] - u) * sg, (kx[1] - u) * sg)); h = RL / 2
    cS, cL = np.array(loc(-h, DS / 2)), np.array(loc(h, DL / 2)); kS, kL = np.array(loc(-h, -DS / 2)), np.array(loc(h, -DL / 2)); kc = (cL[1] - cS[1]) / (cL[0] - cS[0]); rc = lambda a: cS[1] + kc * (a - cS[0])
    # outer ring
    R = MB.od / 2; cup = [(a_cup[0] + q(2), rc(a_cup[0]) + q(6)), (a_cup[0] + q(5), rc(a_cup[0] + q(5))), (a_cup[1] - q(5), rc(a_cup[1] - q(5))), (a_cup[1] - q(1), rc(a_cup[1]) + q(4)), (a_cup[1], R - q(14)), (a_cup[1] - q(8), R - q(1)), (a_cup[1] - q(20), R), (q(-30), R), (q(-32), R - q(3)), (q(-48), R - q(3)), (q(-50), R), (a_cup[0] + q(20), R), (a_cup[0] + q(8), R - q(1)), (a_cup[0], R - q(14)), (a_cup[0], rc(a_cup[0]) + q(12))]
    s = rev(prof(u, sg, cup)); zt = u + sg * a_cup[0]; s = cut(s, at_all(cyl(M_(24), q(80), 0, n=12).translate((0, 0, -q(40))), polar(6, R - q(200), zt)))
    A.add(f'outer_ring_row{i}', s, 'ground', why='turns with the shaft; the rollers run on its inside cone', how='100CrMnSi6-4 ring, rolled, carburised, ground and honed'); A.add(f'outer_ring_thread_plug_row{i}', cyl(M_(24) - 1, q(18), 1, n=12), 'brass', [m @ T(0, 0, -q(19) if sg < 0 else q(1)) for m in polar(6, R - q(200), zt)], why='closes the lifting threads')
    # inner ring with guide rib, lip, undercuts, grease groove and holes
    d = np.array([CG, SG]); n = np.array([-SG, CG]); B0 = RNO; g = q(5); lip = q(9); rib = q(32); pt = lambda z, x: loc(z, x)
    kL2, kS2 = kL + d * q(.6), kS - d * q(.6); a0, a1 = a_con; top = kL2 + n * rib + d * q(3)
    con = [(a0, B0 + q(8)), (a0 + q(0), kS2[1] - d[1] * q(12) - q(2)), tuple(kS2 + n * lip - d * q(10)), tuple(kS2 + n * lip), tuple(kS2 - n * g), tuple(kS2 + d * q(8) - n * g), tuple(kS2 + d * q(12)), tuple(kL2 - d * q(12)), tuple(kL2 - d * q(8) - n * g), tuple(kL2 - n * g), tuple(kL2 + n * rib), tuple(top), (a1, top[1] + q(3)), (a1, B0 + q(24)), (a1 - q(8), B0 + q(6)), (a1 - q(24), B0), (a0 + q(44), B0), (a0 + q(42), B0 + q(5)), (a0 + q(14), B0 + q(5)), (a0 + q(12), B0), (a0 + q(6), B0)]
    s = rev(prof(u, sg, con), k=3); zg = u + sg * (a0 + q(28)); s = cut(s, [mv(cyl(q(10), q(70), 0, n=10), skin(a, zg, B0 - q(4))) for a in FEED_A], at_all(cyl(M_(20), q(60), 0, n=12).translate((0, 0, -q(30))), polar(24, q(1720), u + sg * a1)))
    A.add(f'inner_ring_row{i}', s, 'ground', why='stands still on the nose; its high rib guides the big ends of the rollers', how='carburised ring, raceway and rib ground in one setting')
    # rollers
    PL = [RZ(360 * j / NR + 0) @ T(RP, 0, u) @ (RY(AL) if sg > 0 else RY(180 - AL) @ RZ(180)) for j in range(NR)]
    r = lambda z: (DL + DS) / 4 + z / RL * (DL - DS) / 2; c = q(5); e = q(.35)
    ro = lathe([(0, -h + q(10)), (q(16), -h + q(10)), (q(20), -h), (r(-h) - c, -h), (r(-h) - q(1.6), -h + q(1.8)), (r(-h + c) - e, -h + c), (r(-.36 * RL), -.36 * RL), (r(.36 * RL), .36 * RL), (r(h - c) - e, h - c), (r(h) - q(1.6), h - q(1.8)), (r(h) - c, h), (q(52), h), (q(48), h - q(3)), (q(22), h - q(3)), (q(18), h - q(14)), (0, h - q(14))], 44)
    A.add(f'tapered_roller_row{i}', ro, 'ground', PL, why='carries the rotor; its big end slides on the rib', how='forged, carburised, ground with a logarithmic crown, ends turned hollow')
    # cage: two rings, a pillar between every pair of rollers, rivets through the rings
    zr = (h + q(8), h + q(38)); xr = (-q(26), q(36)); base = T(RP, 0, 0) @ RY(AL); half = 180 / NR; pp = [RZ(half) @ p for p in PL]; rh = at_all(cyl(q(12.4), 2 * zr[1] + q(20), 0, n=10).translate((q(20), 0, -zr[1] - q(10))), pp); m = prof(u, sg, [loc(*p) for p in ((zr[0], xr[0]), (zr[1], xr[0]), (zr[1], xr[1] - q(8)), (zr[1] - q(8), xr[1]), (zr[0], xr[1]))]); A.add(f'cage_ring_big_end_row{i}', rev(m, {0: q(2), 1: q(4), 2: q(3), 3: q(3), 4: q(2)}, k=3) - rh, 'bronze', why='keeps the rollers apart', how='centrifugally cast bronze, turned')
    m = prof(u, sg, [loc(*p) for p in ((-zr[1], xr[0]), (-zr[0], xr[0]), (-zr[0], xr[1]), (-zr[1], xr[1]))]); A.add(f'cage_ring_small_end_row{i}', rev(m, {0: q(4), 1: q(2), 2: q(2), 3: q(4)}, k=3) - rh, 'bronze')
    fat = lathe([(0, -zr[0] - 2), (r(-zr[0]) + q(2), -zr[0] - 2), (r(zr[0]) + q(2), zr[0] + 2), (0, zr[0] + 2)], 72); inv = np.linalg.inv(base); pil = Manifold.cube((q(58), q(70), 2 * zr[0]), True).translate((q(5), 0, 0))
    w = [inv @ RZ(k * half) @ base for k in (1, -1)]; pil = cut(pil, [mv(fat, x) for x in w], cyl(q(12.4), 2 * zr[1], 0, n=10).translate((q(20), 0, -zr[1]))); A.add(f'cage_pillar_row{i}', max(pil.decompose(), key=lambda x: x.volume()), 'bronze', pp, how='milled from the solid, hollow faces that follow the rollers')
    hd = join(lathe([(q(0), 0), (q(11), 0), (q(10), q(4)), (q(6), q(7)), (0, q(8))], 14), cyl(q(12), q(44), 0, n=10).translate((0, 0, -q(43)))); A.add(f'cage_rivet_row{i}', hd, 'steel_worn', [p @ T(q(20), 0, zr[1]) for p in pp] + [p @ T(q(20), 0, -zr[1]) @ RX(180) for p in pp], how='closed warm, turned flush')
    f1 = RY(AL) if sg > 0 else RY(180 - AL) @ RZ(180); A.add(f'roller_numbers_row{i}', join([mv(text(str(j + 1), q(15), .5), m @ T(-q(36), 0, h - .15) @ RZ(90)) for j, m in enumerate(PL)]), 'plastic_black', why='every roller goes back to its own place', how='etched on the big end')
    w_ = f'ROW {i}  A01-{i}  CUZN  61'; A.add(f'cage_marks_row{i}', join([mv(text(c_, q(17), .8), RZ(90 + 180 * t + (k - len(w_) / 2) * .62 * (1 if sg < 0 else -1)) @ T(RP, 0, u) @ f1 @ T(-q(8), 0, zr[1] - .3) @ RZ(-90)) for t in (0, 1) for k, c_ in enumerate(w_) if c_ != ' ']), 'plastic_black', how='stamped')
    A.add(f'inner_ring_marks_row{i}', arc_text(f'A01-{i}  2850 x 3980  100 % UT  MATCHED SET', q(1775), q(20), u + sg * a1, 40, sg < 0, .5), 'plastic_black', why='number of the set', how='etched'); A.add(f'outer_ring_marks_row{i}', arc_text(f'A01-{i}  OUTER  HIGH POINT', q(1880), q(20), zt, 30, sg > 0, .5), 'plastic_black', how='etched')
    # grease: rolled out by the rollers to the rims of the raceways, and lying on the cage between them
    a, rr = loc(-h - q(17), DS / 2); A.add(f'grease_rim_outer_ring_row{i}', lumpy(2 * rr, along([(-q(18), q(4)), (-q(20), -q(14)), (-q(6), -q(25)), (q(8), -q(20)), (q(14), -q(4))], sg), u + sg * a, .35, 3 + i, 220), 'grease', why='grease the rollers have pushed off their track')
    a, rr = loc(h + q(16), DL / 2 - q(2)); A.add(f'grease_rim_big_end_row{i}', lumpy(2 * rr, along([(-q(6), -q(20)), (q(5), -q(21)), (q(6), -q(30)), (q(0), -q(37)), (-q(7), -q(30))], sg), u + sg * a, .4, 23 + i, 220), 'grease')
    a, rr = loc(h + q(10), -DL / 2 + rib + q(9)); A.add(f'grease_rim_rib_row{i}', lumpy(2 * rr, along([(-q(6), -q(8)), (q(12), -q(8)), (q(14), q(3)), (q(2), q(10)), (-q(7), q(4))], sg), u + sg * a, .4, 13 + i, 220), 'grease')
    g = np.random.default_rng(i); fat1 = lathe([(0, -zr[0] - 2), (r(-zr[0]) + q(1), -zr[0] - 2), (r(zr[0]) + q(1), zr[0] + 2), (0, zr[0] + 2)], 60)
    for v in range(4):
        t = np.linspace(-zr[0] * .97, zr[0] * .97, 15); hgt = q(50) + q(13) * np.clip(np.sin(t / q(60) + v * 1.7) * .5 + g.uniform(-.5, .6, 15), -1, 1); hgt[[0, -1]] = q(38); o = Manifold.extrude(poly(np.r_[np.c_[hgt, t], [[q(34.3), t[-1]], [q(34.3), t[0]]]]), q(76)).rotate((90, 0, 0)).translate((0, q(38), 0)); o = cut(o, [mv(fat1, x) for x in w]); o = max(o.decompose(), key=lambda x: x.volume())
        A.add(f'grease_on_cage_row{i}', o, 'grease', [m for k, m in enumerate(pp) if k % 4 == v], why='the store the rollers feed from')


def spacers(A):
    z0, z1 = MB.cone1_x[1], MB.cone2_x[0]; zm = -q(6700); ro = RNO + q(38); ri = RNO + q(.4); hs = [mv(cyl(q(92), q(120), 0, n=32), skin(a, zm, RNO - q(40))) for a in (90, 270)] + [mv(cyl(q(42), q(120), 0, n=20), skin(180, zm, RNO - q(40)))]
    A.add('inner_spacer_upwind', cut(tube(z0, zm - q(80), ri, ro, q(3)), []), 'turned', why='holds the inner rings apart', how='rolled ring C45, faces ground'); A.add('inner_spacer_downwind', tube(zm + q(80), z1, ri, ro, q(3)), 'turned')
    for k, s in enumerate(halves(cut(tube(zm - q(80), zm + q(80), ri, ro + q(8), q(2)), hs))): A.add('preload_ring_half', s, 'ground', why='ground to the length measured on assembly: this sets the preload', how='in halves, so that it can be changed')
    A.add('preload_ring_joint_strap', cut(box(q(9), q(190), q(110), 2).translate((ro + q(14.5), 0, 0)), [cyl(q(13), q(40), 0, n=10).rotate((0, 90, 0)).translate((ro, y * q(68), z)) for y in (1, -1) for z in (-q(34), q(34))], cyl(q(42), q(40), 0, n=20).rotate((0, 90, 0)).translate((ro, 0, 0))), 'galvanised', [RZ(a) @ T(0, 0, zm) for a in (0, 180)], why='holds the two halves until the clamp ring is tight'); A.add('preload_ring_joint_screw', capscrew(M_(12), q(26)), 'bolt_black', [RZ(a) @ T(ro + q(19), y * q(68), zm + z) @ RY(90) for a in (0, 180) for y in (1, -1) for z in (-q(34), q(34))])
    A.add('preload_ring_measure', [mv(text(w_, q(24), 1), skin(a, zm - q(30), ro + q(8) - .3)) for w_, a in (('160.42', 24), ('160.38', 204))], 'plastic_black', why='the length it was ground to', how='etched')
    for a in (90, 270):
        A.add('inspection_tube', mv(join(ring(q(88), q(74), q(262), 1, n=32), ring(q(150), q(74), q(14), 2, n=32).translate((0, 0, -q(14)))), skin(a, zm, RNI - seat(q(150)))), 'stainless', why='borescope way to look between the rows'); A.add('inspection_tube_cover', mv(join(cyl(q(148), q(12), 2, n=32), box(q(70), q(12), q(20), 2).translate((0, 0, q(20)))), bore(a, zm, RNI - q(14) - seat(q(150)))), 'paint_blue'); A.add('inspection_tube_screw', screw(8, 24), 'bolt_zinc', [bore(a, zm, RNI - q(26) - seat(q(150))) @ m for m in polar(6, q(60))])
    # grease dams on the shaft, beside the small ends of the rollers
    for i, zc, sg in ((1, MB.cup1_x[1] + q(20), 1), (2, MB.cup2_x[0] - q(20), -1)):
        t = q(6); lo, hi = sorted((zc, zc + sg * t)); a, b = sorted((zc + sg * t, zc + sg * q(56)))
        A.add(f'grease_dam_angle_row{i}', drill(rev([(zc + sg * t, q(1890)), (zc + sg * t, RIM - q(.2)), (zc + sg * q(56), RIM - q(.2)), (zc + sg * q(56), RIM - q(8)), (zc + sg * q(16), RIM - q(8)), (zc + sg * q(16), q(1890))]), 48, q(1912), zc - q(70), zc + q(70), M_(10), 0, 10), 'steel_plate', why='carries the dam'); A.add(f'grease_dam_angle_screw_row{i}', screw(M_(10), 24), 'bolt_zinc', [RZ(10 * k + 3) @ T(RIM - q(8), 0, zc + sg * q(38)) @ RY(-90) for k in range(36)])
        seg = drill(sector(lo, hi, q(1492), RIM - q(4), .15, 59.85, 40), 48, q(1912), lo - 1, hi + 1, M_(10) + 1, 3.75, 10); A.add(f'grease_dam_sheet_row{i}', seg, 'galvanised', [RZ(60 * k + 26.25) for k in range(6)], why='keeps the grease beside the rollers instead of in the hollow', how='six laser cut sheets'); A.add(f'grease_dam_screw_row{i}', screw(M_(10), 26), 'bolt_zinc', [m @ (UP if sg < 0 else DN) @ T(0, 0, 0) for m in polar(48, q(1912), zc)])
        A.add(f'grease_dam_lip_row{i}', rev([(lo - q(3), ro + q(1)), (hi + q(3), ro + q(1)), (hi + q(5), q(1500)), (hi, q(1516)), (hi, q(1493)), (lo, q(1493)), (lo, q(1516)), (lo - q(5), q(1500))]), 'rubber', why='rubs on the spacer')
        A.add(f'grease_dam_stiffener_row{i}', box(q(330), q(5), q(34), 0).translate((q(1700), 0, zc + sg * (t + q(17)))), 'galvanised', [RZ(30 * k + 15) for k in range(12)]); A.add(f'grease_heap_row{i}', lumpy(2 * q(1860), [(-q(30), q(40)), (q(34), q(44)), (q(24), -q(26)), (-q(14), -q(40))], zc - sg * q(24), .35, 40 + i, 90, 118, 242), 'grease', why='old grease settles at the bottom')


# ------------------------------------------------------------------ seals and covers. s runs from the bearing outwards
def off_joint(ats): """places without the two on the joint of the halves"""; return [m for m in ats if abs(m[0, 3]) > q(20)]
def seal_pack(A, K, z0, sg, rin, zl):
    f = lambda s_, r: (z0 + sg * s_, r); P_ = lambda pts: [f(q(a), rin + q(b)) for a, b in pts]; face = UP if sg > 0 else DN; turn = lambda ats: [m @ face for m in off_joint(ats)]
    A.add(f'{K}_seal_sleeve', rev(P_([(-22 if sg < 0 else 0, -11.8 if sg < 0 else -9.8), (104, -11.8 if sg < 0 else -9.8), (104, -2), (102, 0), (-18 if sg < 0 else 2, 0), (-22 if sg < 0 else 0, -4)])), 'ground', why='hard running track for the lips, can be changed', how='42CrMo4 hardened, shrunk on, ground without twist')
    teeth = [(0, 37.8), (0, 24)]
    for k in range(4): teeth += [(1 + 8 * k, 14), (1.6 + 8 * k, 1.2), (3.2 + 8 * k, 1.2), (4 + 8 * k, 14), (4.6 + 8 * k, 20), (7.6 + 8 * k, 20)]
    A.add(f'{K}_labyrinth_ring', rev(P_(teeth[:-2] + [(30, 20), (30, 37.8)])), 'bronze', why='first barrier: four knives, 1.2 mm from the sleeve', how='turned from a bronze ring')
    body = rev(P_([(0, 38), (93, 38), (93, 82), (89, 88), (42, 90), (42, 165), (20, 165), (20, 89.8), (0, 89.8)]), {4: q(6), 5: q(4), 6: q(2)}); body = drill(body, 48, rin + q(128), z0 - q(50) if sg < 0 else z0, z0 + (0 if sg < 0 else q(50)), M_(16) * 1.1, 0, 12)
    body = drill(body, 48, rin + q(66), *sorted((z0 + sg * q(70), z0 + sg * q(94))), M_(8), 0, 10); body = cut(body, [mv(cyl(q(11), q(70), 0, n=10), RZ(a) @ T(rin + q(30), 0, z0 + sg * q(62.5)) @ RY(90)) for a in range(0, 360, 30) if a not in (90, 270)])
    for s in halves(body): A.add(f'{K}_seal_carrier_half', s, 'machined', why='turns with the shaft and holds the lips; in halves, so that seals are changed without lifting the rotor', how='rolled ring, turned, sawn, the joint milled')
    ear = box(q(44), q(26), q(40), 2) - cyl(M_(16) * 1.05, q(60), 0, n=12).rotate((90, 0, 0)).translate((q(4), q(30), 0)); A.add(f'{K}_seal_carrier_joint_lug', ear, 'machined', [RZ(a) @ T(rin + q(108), y * q(14), z0 + sg * q(66)) for a in (90, 270) for y in (1, -1)]); A.add(f'{K}_seal_carrier_joint_screw', bolt(M_(16), q(58)), 'bolt_black', [RZ(a) @ T(rin + q(112), q(27), z0 + sg * q(66)) @ RX(-90) for a in (90, 270)]); A.add(f'{K}_seal_carrier_joint_nut', nut(M_(16)), 'bolt_black', [RZ(a) @ T(rin + q(112), -q(27), z0 + sg * q(66)) @ RX(90) for a in (90, 270)])
    A.add(f'{K}_seal_carrier_screw', bolt(M_(16), q(38)), 'bolt_black', turn(polar(48, rin + q(128), z0 + sg * q(42)))); A.add(f'{K}_seal_carrier_torque_mark', stripe(M_(16), BOLT[M_(16)][2]), 'marking_red', turn(polar(48, rin + q(128), z0 + sg * q(42))))
    for k, s0 in enumerate((32, 71)):
        lip = [(s0 + .5, 38), (s0 + 21.5, 38), (s0 + 21.5, 31), (s0 + 8, 30), (s0 + 7, 22), (s0 + 15, 15), (s0 + 19, 9), (s0 + 17, 3), (s0 + 13.5, -.6), (s0 + 9, 3), (s0 + 3, 12), (s0 + .5, 20)]; A.add(f'{K}_lip_seal', rev(P_(lip)), 'rubber', why='two lips with fresh grease between them', how='HNBR, joined on site')
        A.add(f'{K}_seal_garter_spring', torus(2 * (rin + q(13.4)), q(6.4), 144).translate((0, 0, z0 + sg * q(s0 + 19))), 'stainless', why='keeps the lip on its track')
        A.add(f'{K}_grease_bead', lumpy(2 * (rin + q(3)), [(-q(4), q(3)), (q(5), q(4)), (q(4), -q(2.6)), (-q(4), -q(2.4))], z0 + sg * q(s0 + 24 if k else s0 + 26), .5, 60 + k + (sg > 0) * 7, 260), 'grease', why='a rim of grease outside each lip shows that it is fed')
    A.add(f'{K}_grease_collar', rev(P_([(54.5, 38), (70.5, 38), (70.5, 30), (66, 30), (66, 8), (59, 8), (59, 30), (54.5, 30)])), 'bronze', why='spreads grease between the lips')
    A.add(f'{K}_seal_clamp_strip', drill(sector(*sorted((z0 + sg * q(93), z0 + sg * q(101))), rin + q(8), rin + q(84), .2, 59.8, 30), 48, rin + q(66), z0 - q(120), z0 + q(120), 9, 3.75, 10), 'stainless', [RZ(60 * k + 26.25) for k in range(6)], why='opens in six pieces to reach the outer lip'); A.add(f'{K}_seal_clamp_screw', capscrew(M_(8), q(22)), 'bolt_zinc', turn(polar(48, rin + q(66), z0 + sg * q(101))))
    A.add(f'{K}_seal_grease_nipple', join(_hexhead(10), cyl(7, 14, 1, n=10), sphere(8, 10).translate((0, 0, 15))), 'brass', [RZ(a) @ T(rin + q(88), 0, z0 + sg * q(62.5)) @ RY(90) for a in range(0, 360, 30) if a not in (90, 270)], why='grease to the collar')
    # cover plate furniture: ribs, drain bottles, inspection ports
    zp = z0 + sg * q(20); r0, r1 = rin + q(172), zl; hh = q(52); rib = Manifold.extrude(poly([(r0, 0), (r1, 0), (r1, q(14)), (r1 - q(60), hh), (r0 + q(20), hh), (r0, q(30))]), q(10)).rotate((90, 0, 0)).translate((0, q(5), 0)); A.add(f'{K}_cover_rib', rib if sg > 0 else rib.mirror((0, 0, 1)), 'cast_paint_grey', [RZ(15 * k + 7.5) @ T(0, 0, zp) for k in range(24)], why='stiffens the cover', how='welded both sides')
    A.add(f'{K}_cover_rib_weld', weld([(r0 + q(4), q(6), 0), (r1 - q(4), q(6), 0)], q(5), step=q(12)), 'weld', [RZ(15 * k + 7.5) @ T(0, 0, zp) for k in range(24)])
    ba = [RZ(30 * k) @ T(q(1806), 0, zp) @ face for k in range(12)]; pa = [RZ(30 * k + 15) @ T(q(1806), 0, zp) @ face for k in range(12)]; rb = q(39); hz = rb + q(6)
    body = lathe([(0, 0), (rb - 3, 0), (rb, 3), (rb, q(104)), (rb * .62, q(116)), (rb * .62, q(120)), (rb * .56, q(120)), (rb * .56, q(115)), (rb - 2.5, q(102)), (rb - 2.5, 4), (0, 4)], 32); put = T(q(62), 0, hz) @ RY(-90); A.add(f'{K}_grease_bottle', body, 'polycarbonate', [m @ put for m in ba], why='collects the used grease, clear so that one sees when it is full'); A.add(f'{K}_grease_bottle_cap', join(cyl(rb * 1.45, q(20), 2, n=24), [box(3, 4, q(18), 0).translate((rb * .725, 0, q(10))).rotate((0, 0, 20 * j)) for j in range(18)]).translate((0, 0, q(114))) - cyl(q(26.4), q(40), 0, n=20).translate((0, 0, q(121))), 'plastic_red', [m @ put for m in ba])
    g = np.random.default_rng(5 + (sg > 0)); lv = [lathe([(0, 4.4), (rb - 3.2, 4.4), (rb - 3.2, q(x)), (rb * .5, q(x + 7)), (0, q(x + 3))], 24) for x in (22, 41, 66)]
    for j in range(3): A.add(f'{K}_used_grease', lv[j], 'grease', [m @ put for k, m in enumerate(ba) if k % 3 == j])
    A.add(f'{K}_grease_bottle_strap', join(ring(2 * rb + 5, 2 * rb + .4, q(14), 0, n=32), [box(3, q(22), q(14), 0).translate((-hz + 1.5, y * (rb * .9), q(7))) for y in (1, -1)], [box(hz * .55, 2.5, q(14), 0).translate((-hz * .72, y * (rb * .72), q(7))) for y in (1, -1)]), 'stainless', [m @ put @ T(0, 0, z) for m in ba for z in (q(18), q(78))]); A.add(f'{K}_grease_drain_elbow', join(cyl(q(44), q(10), 1, n=20), pipe([(0, 0, 0), (0, 0, hz), (q(30), 0, hz)], q(26), r=q(24))), 'brass', [m @ T(-q(98), 0, 0) for m in ba], why='way out for used grease')
    A.add(f'{K}_inspection_port', drill(ring(q(150), q(96), q(16), 2, n=40), 6, q(62), -1, q(20), 9, k=10), 'machined', pa); A.add(f'{K}_inspection_port_glass', cyl(q(112), q(10), 1, n=40).translate((0, 0, q(16.2))), 'polycarbonate', pa, why='look at the grease and the big ends of the rollers without opening'); A.add(f'{K}_inspection_port_frame', drill(ring(q(148), q(92), q(9), 2, n=40), 6, q(62), -1, q(20), 9, k=10).translate((0, 0, q(26))) , 'paint_blue', pa)
    A.add(f'{K}_inspection_port_screw', screw(8, q(34)), 'bolt_zinc', [m @ x for m in pa for x in polar(6, q(62), q(35))])


def covers(A):
    ho = lambda s, sg, z: cut(s, [mv(cyl(q(24), q(60), 0, n=12), RZ(30 * k) @ T(q(1708), 0, z - q(30))) for k in range(12)], [mv(cyl(q(96), q(60), 0, n=28), RZ(30 * k + 15) @ T(q(1806), 0, z - q(30))) for k in range(12)])
    # front: a ring shrunk in with the outer ring, and a flat cover small enough for the opening of the hub
    c0 = MB.cup1_x[0]; rn = q(1941); s = rev([(ZCF, rn), (c0 - q(.5), rn), (c0 - q(.5), RSI - q(.2)), (c0 - q(78), RSI - q(.2)), (c0 - q(78), rn + q(33)), (ZCF, rn + q(33))], {4: q(10), 5: q(3), 2: q(3)}); A.add('front_retainer_ring', drill(s, 96, q(1950), ZCF - 1, ZCF + q(30), M_(10), k=10), 'machined', why='keeps the outer ring of row 1 against its shoulder and carries the cover', how='rolled ring, shrunk in with the bearing')
    s = rev([(ZCF, RIN_F + q(90)), (ZCF, q(1939)), (ZCF + q(6), q(1939)), (ZCF + q(6), q(1925)), (ZCF, q(1925))][:1] + [(ZCF + q(6), RIN_F + q(90)), (ZCF + q(6), q(1940.5)), (ZCF, q(1940.5)), (ZCF, q(1959)), (ZCF - q(20), q(1959)), (ZCF - q(20), RIN_F + q(90))], {4: q(2), 5: q(4)}); s = drill(ho(s, -1, ZCF), 96, q(1950), ZCF - q(30), ZCF + 1, M_(10) + 1, k=10); s = drill(s, 48, RIN_F + q(128), ZCF - q(30), ZCF + q(8), M_(16), 0, 12); s = drill(drill(s, 3, q(1885), ZCF - q(30), ZCF + q(8), M_(20), 34, 12), 6, q(1908), ZCF - q(30), ZCF + q(8), M_(16), 4.5, 12)
    A.add('front_cover', s, 'cast_paint_grey', why='closes the bearing towards the hub, turns with the shaft', how='plate, turned, one piece, passes the opening of the hub'); A.add('front_cover_screw', capscrew(M_(10), q(42)), 'bolt_black', [m @ DN for m in polar(96, q(1950), ZCF - q(20))])
    A.add('front_grease_flinger', drill(rev([(ZC1 - q(6), q(1512)), (ZC1, q(1512)), (ZC1, q(1826)), (ZC1 - q(6), q(1826))]), 24, q(1720), ZC1 - q(9), ZC1 + 1, M_(12) + 1, 0, 10), 'galvanised', why='keeps grease at the rollers'); A.add('front_grease_flinger_screw', lathe([(0, -q(30)), (5, -q(30)), (5, 0), (11, 0), (8, 5), (0, 6)], 14), 'bolt_zinc', [m @ DN for m in polar(24, q(1720), ZC1 - q(6))])
    seal_pack(A, 'front', ZCF, -1, RIN_F, q(1926))
    # rear: one dished ring on the end of the shaft
    c1 = MB.cup2_x[1]; b30 = M_(30); s = rev([(c1 + q(.5), q(1944)), (c1 + q(.5), RSI - q(.2)), (ZE, RSI - q(.2)), (ZE, q(2100)), (ZE + q(38), q(2100)), (ZE + q(38), q(1968)), (ZCR + q(20), q(1968)), (ZCR + q(20), RIN_R + q(90)), (ZCR, RIN_R + q(90)), (ZCR, q(1944))], {3: q(4), 4: q(4), 5: q(12), 6: q(8), 9: q(16)}); s = drill(ho(s, 1, ZCR), 60, q(2048), ZE - 1, ZE + q(40), b30 * 1.1, k=12); s = drill(s, 48, RIN_R + q(128), ZCR - 1, ZCR + q(30), M_(16), 0, 12)
    A.add('rear_retainer_cover', s, 'cast_paint_grey', why='keeps the outer ring of row 2, closes the bearing and carries the rear seals', how='rolled ring and plate welded, stress relieved, turned'); at = polar(60, q(2048), ZE + q(38)); A.add('rear_cover_screw', bolt(b30, q(100)), 'bolt_black', at); A.add('rear_cover_torque_mark', stripe(b30, BOLT[b30][2]), 'marking_red', at)
    seal_pack(A, 'rear', ZCR, 1, RIN_R, q(1932))


# ------------------------------------------------------------------ on the nose flange behind the bearing: speed, shock, earth
def rear_instruments(A):
    zt = -q(5450); n = 120; a = np.radians((np.arange(4 * n) // 4 + np.tile([.03, .47, .53, .97], n)) * 360 / n); r = np.where((np.arange(4 * n) % 4) < 2, q(1990), q(1979)); tone = Manifold.extrude(poly(np.c_[r * np.cos(a), r * np.sin(a)]) - circle(2 * q(1968.2), 144), q(24)).translate((0, 0, zt))
    for s in halves(tone, 2): A.add('tone_ring_half', s, 'steel_worn', why='120 teeth for the speed sensors', how='laser cut, screwed on in halves')
    A.add('tone_ring_screw', capscrew(6, 16), 'bolt_zinc', [RZ(30 * k + 1.5) @ T(q(1980), 0, zt + q(12)) @ RY(90) for k in range(12)]); A.add('earth_contact_track', tube(-q(5423), -q(5407), q(1968.2), q(1976), 1), 'copper', why='lightning and shaft currents leave here, not through the rollers')
    RB = RNF; ang = [20, 80, 140, 200, 260, 320]; zf = -q(5150); allow = [RZ(a) for a in ang]     # the collar of the bedplate starts at station -5120: every foot ends before it
    arm = join(box(q(8), q(70), q(290), 1).translate((q(2114), 0, -q(5310))), box(q(2118) - RB, q(70), q(8), 1).translate(((q(2118) + RB) / 2, 0, -q(5169) - q(4))), Manifold.extrude(poly([(RB + q(40), 0), (q(2112), 0), (q(2112), -q(90))]), q(6)).rotate((90, 0, 0)).translate((0, q(3), -q(5176))), box(q(12), q(110), q(50), 1).translate((RB + q(6), 0, zf)))
    A.add('earthing_brush_bracket', arm, 'galvanised', allow); A.add('earthing_brush_bracket_screw', screw(M_(12), 30), 'bolt_zinc', [RZ(a) @ T(RB + q(12), y * q(36), zf + q(4)) @ RY(90) for a in ang for y in (1, -1)])
    A.add('earthing_brush_holder', join(box(q(100), q(52), q(24), 2) - box(q(120), q(34), q(13), 0), [box(q(10), q(62), q(30), 1).translate((q(45), 0, 0))]).translate((q(2060), 0, -q(5415))), 'brass', allow, why='guides the brush'); A.add('earthing_brush', box(q(90), q(32), q(12), 1).translate((q(2021), 0, -q(5415))), 'plastic_black', allow, why='silver graphite, worn to the curve of the track'); A.add('earthing_brush_spring', helix(q(9), q(2), q(6), 6, 10).rotate((0, 90, 0)).translate((q(2067), 0, -q(5415))), 'stainless', allow)
    A.add('earthing_lead', pipe(spline([(q(2098), q(6), -q(5402)), (q(2096), q(24), -q(5350)), (q(2098), q(44), -q(5270)), (q(2040), q(62), -q(5215)), (RB + q(22), q(78), -q(5196)), (RB + q(9), q(78), -q(5172))], 30), q(14), r=0), 'cable_earth', allow); A.add('earthing_lead_lug', join(box(q(30), q(22), 4, 1).translate((0, 0, 2)), cyl(q(17), q(24), 1, n=12).rotate((0, 90, 0)).translate((-q(38), 0, q(8.5))), _hexhead(10).translate((q(3), 0, 4))), 'copper', [RZ(a) @ T(RB + .2, q(78), -q(5140)) @ RY(90) @ RZ(180) for a in ang])
    for a in SPEED_A:
        A.add('speed_sensor_bracket', join(box(q(8), q(80), q(280), 1).translate((q(2064), 0, -q(5305))), box(q(2068) - RB, q(80), q(8), 1).translate(((q(2068) + RB) / 2, 0, -q(5169) - q(4))), box(q(12), q(110), q(50), 1).translate((RB + q(6), 0, zf))) - cyl(q(18), 40, 0, n=20).rotate((0, 90, 0)).translate((q(2050), 0, -q(5438))), 'stainless', RZ(a))
        A.add('speed_sensor', join(cyl(q(18), q(80), 1, n=20), ring(q(30), q(17), q(8), 1, n=6).translate((0, 0, q(58))), ring(q(30), q(17), q(8), 1, n=6).translate((0, 0, q(74))), cyl(q(14), q(16), 1, n=12).translate((0, 0, q(80)))).rotate((0, 90, 0)).translate((q(1994), 0, -q(5438))), 'stainless', RZ(a), why='three of them, two for the direction and one for safety')
        w = spline([(q(2090), 0, -q(5438)), (q(2106), 0, -q(5426)), (q(2096), 0, -q(5385)), (q(2076), 0, -q(5320)), (q(2076), 0, -q(5230)), (q(2050), 0, -q(5194)), (q(1960), 0, -q(5188)), (q(1850), 0, -q(5188)), (q(1775), 0, -q(5193)), (q(1720), 0, -q(5195)), (RNI + q(2), 0, -q(5195))], 60); A.add('speed_sensor_cable', pipe(w, 7, r=0), 'cable_black', RZ(a), why='through the wall of the nose, out of the way of the turning parts'); A.add('speed_sensor_bracket_screw', screw(M_(10), 24), 'bolt_zinc', [RZ(a) @ T(RB + q(12), y * q(42), zf + q(4)) @ RY(90) for y in (1, -1)])
        A.add('speed_sensor_gland', gland(7), 'brass', bore(a, -q(5195))); hc = q(23); c = 63.3 if a < 180 else 296.7; w = wrap([(a, -q(5195), q(12)), (a, -q(5195), q(34)), (a, -q(5228), hc), (a + (c - a) * .5, -q(5228), hc), (c - (.6 if c > a else -.6), -q(5228), hc)], RNI, 12); A.add('speed_sensor_cable', pipe(w, 7, r=0), 'cable_black'); A.add('sensor_cable_clip', pclip(7, hc), 'stainless', clips(w, q(240), q(110), hc))
    A.add('shock_sensor', join(_hex_(q(34), q(12)), cyl(q(28), q(40), 2, n=20).translate((0, 0, q(12))), cyl(q(12), q(16), 1, n=12).translate((0, 0, q(52)))), 'stainless', [bore(a, z) for a in (75, 285) for z in (-q(7690), -q(5700))], why='hears a damaged raceway')
def _hex_(af, h): return Manifold.extrude(CrossSection.circle(af / math.sqrt(3), 6), h)


# ------------------------------------------------------------------ inside the nose
def grease_lines(A):
    """two progressive distributor blocks at the top, 12 tubes from each, one to every grease hole"""
    zb = -q(6250); hh = q(10); od = 8 if S > .8 else 6; dl = q(17)
    for sd in (1, -1):
        for i, zf in enumerate(Z_FEED):
            dz = 1 if i else -1; zs = zb + dz * q(95)
            for k in range(6):
                a0 = 6 + k * 1.15; a1 = 30 * k + (30 if sd < 0 else 0); zl = zf - dz * (q(70) + dl * k); p = [(sd * a0, zs, q(28)), (sd * a0, zs + dz * q(40), hh), (sd * a0, zl, hh), (sd * a1, zl, hh), (sd * a1, zf - dz * q(26), hh), (sd * a1, zf, hh)][: 6]
                if abs(a1 - a0) < 12: p = [p[0], p[1], (sd * a0, zl, hh), (sd * a1, zl, hh), (sd * a1, zf, hh)]
                w = wrap(p, RNI, q(26)); A.add('grease_tube', pipe(w, od, r=0), 'stainless', why='one tube for each grease hole, so that a blocked one is found' if k == 0 else ''); A.add('grease_tube_clip', pclip(od, hh), 'galvanised', clips(w, q(420), q(230)))
        m = bore(sd * 9, zb, RNI - seat(q(150))); A.add('grease_distributor_block', join(box(q(150), q(150), q(12), 1, True), [box(q(36), q(130), q(46), 3).translate((x, 0, q(36))) for x in (-q(48), 0, q(48))], [cyl(q(16), q(16), 1, n=6).translate((x, y, q(58))) for x in (-q(48), 0, q(48)) for y in (-q(40), q(40))]), 'aluminium', m, why='progressive: its pistons feed one outlet after another', how='three discs of bored steel between end plates'); A.add('grease_distributor_screw', capscrew(8, 30), 'bolt_black', [m @ T(x, y, q(12)) for x in (-q(68), q(68)) for y in (-q(66), q(66))])
        A.add('grease_distributor_fitting', join(_hex_(q(14), q(16)), cyl(q(10), q(24), 1, n=10)), 'brass', [bore(sd * (6 + k * 1.15), zb + s * q(68), RNI - q(30)) @ RY(90 * s) for k in range(6) for s in (1, -1)]); A.add('grease_distributor_pulse_sensor', join(box(q(28), q(22), q(46), 2), gland(6).translate((0, 0, q(23)))), 'plastic_yellow', m @ T(0, 0, q(82)), why='counts the strokes')
    A.add('grease_inlet_fitting', join(cyl(q(26), q(16), 1, n=20), _hex_(q(20), q(26)), cyl(q(14), q(34), 1, n=12)), 'brass', [bore(a, z) for z in Z_FEED for a in FEED_A], why='banjo fitting on the drilled way through the nose to the inner ring')
    m = np.linalg.inv(F.SHAFTZ) @ F.NAC; p0 = m @ np.r_[PORT.grease_main_bearing[0], 1]; d = m[:3, :3] @ np.array(PORT.grease_main_bearing[1], float)
    for s in (1, -1):
        st = p0[:3] + np.array([0, s * q(20), 0]); top = RNI - q(42); st = st + d * q(2); w = [st, st + d * q(90), (top * .97, s * q(60), -q(5010)), (top * math.cos(rad(4)), s * top * math.sin(rad(4)), -q(5250)), (top * math.cos(rad(6)), s * top * math.sin(rad(6)), -q(5500)), (top * math.cos(rad(9)), s * top * math.sin(rad(9)), zb + q(230))]
        w = spline([np.asarray(x, float) for x in w], 50); w = np.r_[w, [np.array([top * math.cos(rad(9)), s * top * math.sin(rad(9)), zb + q(85)])]]; A.add('grease_supply_tube', pipe(w, 15, r=0), 'stainless', why='from the grease unit in the nacelle'); A.add('grease_supply_coupling', join(_hex_(27, 22), cyl(22, 34, 1, n=16)), 'brass', aim(st, d))
        A.add('grease_supply_clip', pclip(15, q(42)), 'galvanised', clips(w[14:], q(330), q(200), q(42)))


def power_tube(A):
    z0, z1 = PORT.hub_power[0][0], -q(5030); D = q(220); A.add('hub_power_tube', tube(z0, z1, D / 2 - 6, D / 2, 1, 48), 'galvanised', why='carries power and signals to the slip ring on the still shaft line'); A.add('hub_power_tube_flange', drill(ring(D + q(80), D - 1, q(16), 2, n=48), 8, D / 2 + q(24), -1, q(20), 14, k=12), 'galvanised', [T(0, 0, z0), T(0, 0, z1 - q(16))])
    A.add('hub_power_tube_flange_bolt', bolt(12, round(q(50))), 'bolt_zinc', polar(8, D / 2 + q(24), z0 + q(16)), why='holds the flange of the hub'); A.add('hub_power_tube_flange_screw', bolt(12, 30), 'bolt_zinc', [m @ DN for m in polar(8, D / 2 + q(24), z1 - q(16))])
    A.add('hub_power_cable', cyl(q(40), z1 - z0 - q(9), 0, n=20).translate((0, 0, z0 + 1)), 'cable_black', polar(6, q(72)), why='3 x 400 V for pitch and heaters, twice'); A.add('hub_signal_cable', cyl(q(20), z1 - z0 - q(9), 0, n=16).translate((0, 0, z0 + 1)), 'cable_orange', polar(2, q(22))); zs = [z0 + q(300) + (z1 - z0 - q(600)) * t for t in (0, 1 / 3, 2 / 3, 1)]
    A.add('hub_power_cable_spider', drill(cyl(D - q(13), q(14), 1, n=40), 6, q(72), -1, q(20), q(41), k=20) - at_all(cyl(q(21), q(30), 0, n=16).translate((0, 0, -2)), polar(2, q(22))), 'plastic_black', [T(0, 0, z) for z in np.linspace(z0 + q(20), z1 - q(34), 8)])
    A.add('tube_support_clamp', join(ring(D + q(28), D + 1, q(90), 2, n=48), [box(q(14), q(46), q(90), 1).translate((sx * q(8), sy * (D / 2 + q(34)), q(45))) for sx in (1, -1) for sy in (1, -1)]).translate((0, 0, -q(45))), 'paint_grey', [T(0, 0, z) @ RZ(45) for z in zs], how='two halves of 14 mm plate, rubber between'); A.add('tube_support_clamp_screw', bolt(12, 40), 'bolt_zinc', [T(0, 0, z) @ RZ(45) @ T(q(15), s * (D / 2 + q(38)), e) @ RY(90) for z in zs for s in (1, -1) for e in (-q(25), q(25))])
    arm = lambda a: RZ(a); ln = RNI - q(30) - D / 2 - q(16); A.add('tube_support_arm', join(ring(q(60), q(50), ln, 0, n=24), cyl(q(74), q(8), 1, n=24)).rotate((0, 90, 0)).translate((D / 2 + q(14.2), 0, 0)), 'paint_grey', [T(0, 0, z) @ RZ(a) for z in zs for a in (0, 80, 280)], why='three arms above the middle, so that a person can crawl through below'); A.add('tube_support_foot', drill(box(q(150), q(110), q(12), 2, True), 2, q(55), -1, q(14), 18, k=12), 'paint_grey', [bore(a, z, RNI - q(8) - seat(q(110))) for z in zs for a in (0, 80, 280)]); A.add('tube_support_rubber', box(q(150), q(110), q(8), 1, True), 'rubber', [bore(a, z, RNI - seat(q(110))) for z in zs for a in (0, 80, 280)]); A.add('tube_support_screw', bolt(16, 40), 'bolt_zinc', [bore(a, z, RNI - q(20) - seat(q(110))) @ T(x, 0, 0) for z in zs for a in (0, 80, 280) for x in (-q(55), q(55))]); A.add('tube_support_socket', ring(q(84), q(60), q(46), 2, n=24), 'paint_grey', [bore(a, z, RNI - q(20) - seat(q(110))) for z in zs for a in (0, 80, 280)]); A.add('tube_support_weld', fillet_ring(q(84), 6), 'weld', [bore(a, z, RNI - q(20) - seat(q(110))) for z in zs for a in (0, 80, 280)])


def walkway(A):
    xf = -q(985); w = 1100; z0, z1 = ZN0 + q(120), ZN1 - q(130); n = 3; l = (z1 - z0) / n; hw = min(w, 2 * math.sqrt(RNI ** 2 - xf ** 2) - 90); lie = np.array([[0, 0, 1, 0], [0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 1.]]); lie[:3, 1] = np.cross(lie[:3, 2], lie[:3, 0])
    pl = lambda z, y=0, x=xf: T(x, y, z) @ lie                                   # local x along the shaft, z up
    A.add('nose_floor_grating', grating(round(l - 8), round(hw)), 'galvanised', [pl(z0 + l * (k + .5)) for k in range(n)], why='flat floor in a round bore', how='welded bars 30 x 3, galvanised'); zb = [-q(x) for x in (7770, 6947, 6620, 6075, 5217)]; ye = math.sqrt(RNI ** 2 - (xf - 90) ** 2)
    A.add('nose_floor_beam', angle(2 * ye - 24, 60, 6).rotate((0, 0, 90)).translate((0, 0, -92)), 'galvanised', [pl(z) for z in zb]); A.add('nose_floor_grating_clip', join(box(60, 24, 3, 0).translate((0, 0, 1.5)), _hexhead(8).translate((0, 0, 3)), cyl(8, 70, 0, n=8).translate((0, 0, -68))), 'stainless', [pl(z0 + l * (k + e), s * (hw / 2 - 70)) for k in range(n) for e in (.08, .92) for s in (1, -1)])
    f = math.degrees(math.atan2(ye, xf - 90)); A.add('nose_floor_beam_foot', drill(box(140, 100, 10, 1, True), 2, 50, -1, 14, 17, k=12), 'galvanised', [bore(s * f, z, RNI - seat(100)) for z in zb for s in (1, -1)]); A.add('nose_floor_beam_screw', bolt(16, 34), 'bolt_zinc', [bore(s * f, z, RNI - 10 - seat(100)) @ T(x, 0, 0) for z in zb for s in (1, -1) for x in (50, -50)])
    for s in (1, -1):
        a = 104; r = RNI - 75; p = lambda z, rr=r: (rr * math.cos(rad(a)), s * rr * math.sin(rad(a)), z); A.add('nose_handrail', pipe([p(ZN0 + q(140), RNI - 4), p(ZN0 + q(150)), p(ZN1 - q(170)), p(ZN1 - q(160), RNI - 4)], 33.7, r=60), 'paint_yellow', why='hold when the platform sways'); A.add('nose_handrail_bracket', join(cyl(70, 8, 1, n=24), cyl(16, 57, 0, n=12)), 'paint_yellow', [bore(s * a, z, RNI - seat(70)) for z in (-q(7690), -q(7073), -q(6504), -q(6100), -q(5367))])
        rung = join(pipe([(0, -150, 1), (0, -150, 85), (0, 150, 85), (0, 150, 1)], 24, r=30), [cyl(60, 8, 1, n=20).translate((0, y, 0)) for y in (150, -150)], [ring(30, 23.8, 260 / 10, 0, n=16).rotate((90, 0, 0)).translate((0, y, 85)) for y in (-90, -40, 10, 60, 110)]); A.add('nose_ladder_rung', rung, 'galvanised', [bore(s * b, z, RNI - seat(60)) @ RZ(90) for b in (132, 119) for z in (ZN0 + q(180), ZN1 - q(300))], why='steps up from the floor to the hub and to the bedplate')
        # lamps, conduit, sockets
        al, ac = 52, 58; zl = [-q(x) for x in (7200, 6400, 5545)]; A.add('nose_lamp_body', join(box(300, 110, 40, 6, True), [box(8, 118, 52, 1, True).translate((x, 0, 0)) for x in (-110, 110)], gland(10).rotate((0, 90, 0)).translate((150, 0, 20))), 'plastic_grey', [bore(s * al, z, RNI - seat(110)) for z in zl], why='light inside the nose, on the safety supply'); A.add('nose_lamp_glass', box(270, 88, 38, 14, True).translate((0, 0, 40)), 'lamp', [bore(s * al, z, RNI - seat(110)) for z in zl])
        A.add('nose_lamp_guard', join([pipe([(x, -56, 38), (x, -56, 86), (x, 56, 86), (x, 56, 38)], 5, r=20) for x in (-90, -30, 30, 90)] + [pipe([(-130, y, 86), (130, y, 86)], 5) for y in (-26, 26)]), 'stainless', [bore(s * al, z, RNI - seat(110)) for z in zl]); w_ = wrap([(s * ac, ZN0 + q(260), 26), (s * ac, ZN1 - q(60), 26)], RNI, 0); A.add('nose_lamp_conduit', pipe(w_, 20, r=0), 'galvanised'); A.add('nose_lamp_conduit_clip', pclip(20, 26), 'galvanised', clips(w_, q(300)))


def bore_sensors(A):
    """temperature heads on the nose bore, shock sensors, their box and cables"""
    zj = -q(6700)
    for z, i in Z_TEMP: A.add('temperature_probe', cyl(6, RNO - RNI + q(24), 1, n=10), 'stainless', [skin(a, z, RNI) for a in TEMP_A], why='measures the inner ring where it is loaded'); A.add('temperature_probe_head', join(cyl(q(30), q(18), 1, n=6), cyl(q(48), q(40), 4, n=24).translate((0, 0, q(18))), cyl(q(52), q(12), 3, n=24).translate((0, 0, q(58))), gland(7).rotate((0, 90 if i == 0 else -90, 0)).translate((q(22) * (1 if i == 0 else -1), 0, q(38)))), 'aluminium', [bore(a, z) for a in TEMP_A])
    for a, b in ((45, 66), (135, 66), (225, -66), (315, -66)):
        far = a in (135, 225); hc, hh = q(23), q(50); sd = 1 if b > 0 else -1; cc = 58 if b > 0 else 302
        for z, i in Z_TEMP:
            s = 1 if i == 0 else -1; b_ = (b if b > 0 else 360 + b) + sd * (.65 if far else -.65); zl = z + s * q(200 if far else 145); up_ = 1 if b_ > a else -1; hop = [] if far else [(cc - up_ * 3, zl, hc), (cc - up_ * 1.5, zl, hh), (cc + up_ * 1.5, zl, hh), (cc + up_ * 3, zl, hc)]
            w = wrap([(a, z + s * q(46), q(38)), (a, z + s * q(90), hc), (a, zl, hc), *hop, (b_, zl, hc), (b_, zj - s * q(170), hc), (b_, zj - s * q(124), q(36))], RNI, 24); A.add('sensor_cable', pipe(w, 7, r=0), 'cable_black'); A.add('sensor_cable_clip', pclip(7, hc), 'stainless', clips(w, q(260), q(110), hc))
    for a, b in ((75, 68.6), (285, 291.4)):
        for z, s in ((-q(7690), 1), (-q(5700), -1)): hc = q(23); w = wrap([(a, z, q(66)), (a, z + s * q(8), q(84)), (a, z + s * q(70), q(70)), (a, z + s * q(110), hc), (a, zj - s * q(250), hc), (b, zj - s * q(190), hc), (b, zj - s * q(124), q(36))], RNI, 40); A.add('shock_sensor_cable', pipe(w, 7, r=0), 'cable_grey'); A.add('sensor_cable_clip', pclip(7, hc), 'stainless', clips(w, q(260), q(190), hc))
        c = 63.3 if a < 180 else 296.7; ht = q(48); w = wrap([(c, zj + q(124), q(36)), (c, zj + q(190), ht), (c, ZNF - q(4), ht)], RNI, 50); A.add('sensor_trunk_cable', pipe(w, 13, r=0), 'cable_blue', why='all signals of the bearing to the control cabinet'); A.add('sensor_trunk_cable_clip', pclip(13, ht), 'stainless', clips(w, q(260), q(150), ht))
    for s in (1, -1): m = bore(s * 66, zj, RNI - seat(216)); A.add('sensor_junction_box', join(box(220, 150, 70, 4, True), box(214, 144, 12, 4, True).translate((0, 0, 72)), [gland(8).rotate((0, 90 * e, 0)).translate((110 * e, y, 34)) for e in (1, -1) for y in (-45, -15, 15, 45)], [box(18, 40, 6, 1, True).translate((x, y, -1)) for x in (-85, 85) for y in (-88, 88)]), 'plastic_grey', m, why='collects temperature and shock signals of both rows'); A.add('sensor_junction_box_screw', capscrew(6, 20), 'stainless', [m @ T(x, y, 84) for x in (-98, 98) for y in (-62, 62)]); A.add('sensor_junction_box_label', plate(90, 40, 1).translate((0, 0, 84)), 'label_white', m)


def between_rows(A):
    """the hollow between the rows: radio thermometers on the turning side, a scraper and a suction pipe on the still side"""
    r = RIM - q(1.6)
    for z, d in ((MB.cup1_x[1] + q(210), -1), (MB.cup2_x[0] - q(210), 1)):
        m = [bore(a, z, r) for a in range(0, 360, 60)]; A.add('ring_thermometer_box', join(box(q(120), q(80), q(38), 4, True), [box(q(20), q(24), q(5), 1, True).translate((x, 0, 0)) for x in (-q(68), q(68))], gland(7).rotate((0, 90 * d, 0)).translate((d * q(60), q(20), q(18)))), 'plastic_grey', m, why='battery and radio: the outer rings turn, no cable can follow'); A.add('ring_thermometer_aerial', cyl(q(9), q(90), 2, n=12), 'plastic_black', [x @ T(-d * q(40), -q(22), q(37)) for x in m]); A.add('ring_thermometer_screw', capscrew(6, 14), 'stainless', [x @ T(k * q(71), 0, q(5)) for x in m for k in (1, -1)])
        w = spline([(d * q(70), q(20), q(18)), (d * q(100), q(20), q(20)), (d * q(132), q(10), q(30)), (d * q(165), 0, q(66)), (d * q(196), 0, q(74)), (d * q(209), 0, q(60))], 24); A.add('ring_thermometer_cable', pipe(w, 7, r=0), 'cable_black', m)
    zs = -q(6700); L_ = q(880); ro = RNO + q(38); bl = -q(1943)
    A.add('grease_scraper_blade', box(q(26), q(14), L_, 2).translate((-q(1927), q(70), zs)), 'plastic_white', why='stands still and takes old grease off the turning wall', how='polyurethane strip'); A.add('grease_scraper_holder', join(box(q(60), q(10), L_, 1).translate((-q(1896), q(58), zs)), box(q(10), q(150), L_, 1).translate((-q(1871), q(-12), zs)), box(q(44), q(10), L_, 1).translate((-q(1888), -q(82), zs)), [box(q(54), q(140), q(8), 1).translate((-q(1893), -q(12), zs + k * (L_ / 2 - q(4)))) for k in (1, -1)]) - cyl(q(42), q(60), 0, n=20).rotate((0, 90, 0)).translate((-q(1900), 0, zs)), 'galvanised', why='a trough upside down: the grease piles up in it'); A.add('grease_scraper_screw', screw(8, 26), 'bolt_zinc', [T(-q(1902), q(53), zs + k * q(105)) @ RX(90) for k in range(-4, 5)])
    for k in (1, -1): A.add('grease_scraper_arm', join(rhs(q(1866) - ro - q(20), q(60), q(60), 5).rotate((0, 0, 0)).translate((-(q(1866) + ro + q(20)) / 2, 0, 0)), box(q(20), q(180), q(120), 3).translate((-(ro + q(10)), 0, 0))), 'galvanised', T(0, -q(12), zs + k * q(300))); A.add('grease_scraper_arm_screw', bolt(M_(16), q(40)), 'bolt_zinc', [T(-(ro + q(20)), y * q(66) - q(12), zs + k * q(300) + e) @ RY(-90) for y in (1, -1) for e in (-q(36), q(36))]); A.add('grease_scraper_arm_gusset', Manifold.extrude(poly([(0, 0), (q(110), 0), (0, q(52))]), q(8)).translate((0, 0, -q(4))), 'galvanised', T(-(ro + q(20)), q(18), zs + k * q(300)) @ RZ(180) @ RX(180))
    A.add('grease_suction_pipe', tube(0, q(1880) - RNI + q(30), q(16), q(20), 1, 24), 'stainless', RZ(180) @ T(RNI - q(30), 0, zs) @ RY(90), why='draws the old grease out through spacer and nose'); A.add('grease_suction_flange', drill(ring(q(120), q(40.4), q(14), 2, n=32), 4, q(46), -1, q(20), 11, 45, 10), 'stainless', bore(180, zs, RNI - seat(q(120)))); A.add('grease_suction_flange_screw', screw(M_(10), 24), 'bolt_zinc', [bore(180, zs, RNI - q(14) - seat(q(120))) @ m for m in polar(4, q(46), 0, 45)])
    A.add('grease_in_trough', mv(hull([(x, y, z) for x, y in ((-q(1877), q(50)), (-q(1877), -q(70)), (-q(1922), q(48)), (-q(1934), q(20))) for z in (-L_ / 2 + q(20), L_ / 2 - q(20))]), T(0, 0, zs)) - cyl(q(41), q(300), 0, n=24).rotate((0, 90, 0)).translate((-q(2000), 0, zs)), 'grease')


def under_floor(A):
    """what lies under the grating: suction pump, cans for the old grease, conduits, a drain"""
    zs = -q(6700); yb = lambda y: -math.sqrt(RNI ** 2 - y * y)
    m = T(yb(75 * S) + 1, 0, zs + q(236)) @ np.array([[0, 0, 1, 0], [0, 1, 0, 0], [-1, 0, 0, 0], [0, 0, 0, 1.]]) ; A.add('grease_suction_pump', join(box(q(210), q(150), q(10), 1, True), cyl(q(96), q(120), 3, n=32).rotate((0, 90, 0)).translate((-q(100), 0, q(66))), [ring(q(106), q(94), q(5), 0, n=32).rotate((0, 90, 0)).translate((x, 0, q(66))) for x in np.arange(-q(90), q(10), q(14))], box(q(70), q(92), q(92), 4).translate((q(56), 0, q(62))), box(q(54), q(48), q(26), 2).translate((-q(40), 0, q(122)))), 'paint_blue', m, why='pumps the old grease into the cans'); A.add('grease_suction_pump_screw', screw(M_(10), 24), 'bolt_zinc', [m @ T(x, y, q(10)) for x in (-q(92), q(92)) for y in (-q(64), q(64))])
    A.add('grease_suction_hose', pipe(spline([(-RNI + q(30), 0, zs), (-RNI + q(66), 0, zs + q(4)), (-RNI + q(88), 0, zs + q(50)), (-RNI + q(84), 0, zs + q(105)), (-RNI + q(84), 0, zs + q(142))], 28), q(30), r=0), 'hose_black'); A.add('grease_suction_hose_clamp', ring(q(37), q(30), q(12), 1, n=20), 'stainless', [T(-RNI + q(34), 0, zs) @ RY(90), T(-RNI + q(84), 0, zs + q(126))])
    can = join(box(q(284), q(190), q(118), 14, True), cyl(q(52), q(16), 1, n=20).rotate((0, 90, 0)).translate((q(141), 0, q(80))), [box(q(150), q(10), q(4), 1).translate((0, y, q(119))) for y in (-q(40), 0, q(40))]); zc = [-q(x) for x in (6172, 5662, 5352)]; mc = [T(yb(95 * S) + q(6), 0, z) @ m_ for z in zc for m_ in (np.array([[0, 0, 1, 0], [0, 1, 0, 0], [-1, 0, 0, 0], [0, 0, 0, 1.]]),)]
    A.add('waste_grease_can', can, 'plastic_white', mc, why='ten litres each, carried out on every visit'); A.add('waste_grease_can_strap', join(box(q(26), q(196), 2, 0).translate((0, 0, q(120))), [box(q(26), 2, q(126), 0).translate((0, y * q(97), q(58))) for y in (1, -1)]), 'paint_orange', [x @ T(k * q(90), 0, 0) for x in mc for k in (1, -1)]); A.add('waste_grease_can_label', plate(q(120), q(60), .6), 'label_yellow', [x @ T(0, 0, q(121.2)) for x in mc]); A.add('waste_grease_hose', pipe(spline([(-RNI + q(112), 0, zs + q(196)), (-RNI + q(136), 0, zs + q(210)), (-RNI + q(142), 0, zs + q(270)), (-RNI + q(132), 0, zs + q(330)), (-RNI + q(120), 0, zs + q(352)), (-RNI + q(100), 0, zs + q(368))], 24), q(18), r=0), 'hose_black')
    for y in (-q(330), -q(290), q(290), q(330)):
        a = math.degrees(math.atan2(y, yb(y))); w = wrap([(a, ZN0 + q(60), q(30)), (a, ZN1 - q(80), q(30))], RNI, 0); A.add('floor_conduit', pipe(w, q(28), r=0), 'galvanised', why='power for lamps, pump and sockets'); A.add('floor_conduit_clip', pclip(round(q(28)), q(30)), 'galvanised', clips(w, q(380)))
    A.add('nose_drain_cup', join(ring(q(130), q(60), q(10), 2, n=32), cyl(q(58), 3, 0, n=24) - at_all(cyl(7, 9, 0, n=8).translate((0, 0, -2)), polar(6, q(16)))), 'stainless', bore(171, -q(5236), RNI - seat(q(130))), why='water and oil out to the bedplate')


def labels(A):
    """plates, warnings and painted marks a fitter looks for"""
    z = ZCF - q(20); d = lambda a, r, *w, size=(q(118), q(84)), mat=None: [A.add(n, s, m, on_face(a, r, z, True)) for n, s, m in data_plate(list(w), *size)]
    for a, w1, w2 in ((20.3, ('MAIN BEARING', 'ROW 1 2850/3980', 'NO. A01-1'), ('GREASE NLGI 1', '40 CM3', 'PER NIPPLE')), (200.3, ('MAIN SHAFT', 'EN-GJS-400', 'NO. A01'), ('SEALS', 'CHANGED ON', '__ . __ . __'))): d(a, q(1840), *w1); d(a, q(1740), *w2)
    A.add('front_cover_warning', plate(q(118), q(84), .8, r=6), 'label_yellow', [on_face(a, q(1812), z, True) for a in (110.4, 290.4, 65.4)]); A.add('front_cover_warning_text', join(text('TURNS', q(22), .5).translate((0, q(12), .8)), text('LOCK ROTOR FIRST', q(7.6), .5).translate((0, -q(20), .8))), 'plastic_black', [on_face(a, q(1812), z, True) for a in (110.4, 290.4, 65.4)])
    A.add('front_cover_numbers', join([mv(text(('G%d' if k % 2 == 0 else 'P%d') % (k // 2 + 1), q(26), .6), on_face(15 * k + (3.4 if k % 2 == 0 else -4.2), q(1900), z, True)) for k in range(24)]), 'plastic_black', why='numbers of drains and ports for the service list'); A.add('front_cover_lifting_eye', eyebolt(M_(20)), 'paint_orange', [m @ DN for m in polar(3, q(1885), z, 34)]); A.add('front_cover_jacking_screw', bolt(M_(16), q(36)), 'bolt_zinc', [m @ DN @ T(0, 0, q(6)) for m in polar(6, q(1908), z, 4.5)])
    z2 = ZCF - q(42); A.add('alignment_mark', join(box(q(34), q(9), .8, 0).translate((RIN_F + q(148), 0, z2 - .3)), box(.8, q(9), q(22), 0).translate((RIN_F + q(165.3), 0, (z + z2) / 2)), box(q(34), q(9), .8, 0).translate((RIN_F + q(182), 0, z - .3))), 'marking_red', [RZ(a) for a in (4, 94, 184, 274)], why='one stripe over the joint shows if the seal carrier has crept on the cover', how='brush')
    A.add('head_warning', plate(q(260), q(60), .8, r=5), 'label_yellow', [T(0, s * q(110.5), zz) @ RX(-90 * s) @ RZ(90) for s in (1, -1) for zz in (ZN0 + q(560), ZN1 - q(560))]); A.add('head_warning_text', text('MIND YOUR HEAD', q(22), .5).translate((0, 0, .8)), 'plastic_black', [T(0, s * q(110.5), zz) @ RX(-90 * s) @ RZ(90) for s in (1, -1) for zz in (ZN0 + q(560), ZN1 - q(560))])
    A.add('anchor_eye_pad', ring(q(110), q(22), q(18), 2, n=32), 'paint_yellow', [bore(a, zz, RNI - seat(q(110))) for a in (36, -36) for zz in (-q(7250), -q(5650))]); A.add('anchor_eye', eyebolt(M_(20)), 'paint_yellow', [bore(a, zz, RNI - q(18) - seat(q(110))) for a in (36, -36) for zz in (-q(7250), -q(5650))], why='for the lanyard, 15 kN')
    for zz in (-q(6720),): m = bore(41, zz, RNI - seat(q(110))); A.add('nose_socket_box', join(box(q(150), q(110), q(60), 5, True), [cyl(q(56), q(22), 2, n=24).translate((x, 0, q(59))) for x in (-q(36), q(36))], gland(10).rotate((0, 90, 0)).translate((q(75), 0, q(30)))), 'plastic_grey', m, why='power for hand tools'); A.add('nose_socket_lid', cyl(q(62), q(8), 2, n=24).translate((0, 0, q(81))), 'plastic_blue', [m @ T(x, 0, 0) for x in (-q(36), q(36))]); A.add('nose_socket_screw', capscrew(6, 16), 'stainless', [m @ T(x, y, q(60)) for x in (-q(66), q(66)) for y in (-q(46), q(46))])


FITS = [('nose', 'nose_floor_beam_screw tube_support_screw anchor_eye earthing_brush_bracket_screw speed_sensor_bracket_screw grease_distributor_screw grease_suction_pump_screw grease_suction_flange_screw sensor_junction_box_screw nose_socket_screw inspection_tube_screw temperature_probe shock_sensor'),
        ('main_shaft', 'grease_dam_angle_screw_row1 grease_dam_angle_screw_row2 ring_thermometer_screw'), ('shaft_coat_inside', 'grease_dam_angle_row1 grease_dam_angle_row2 ring_thermometer_screw'), ('grease_dam_angle_row1', 'grease_dam_angle_screw_row1'), ('grease_dam_angle_row2', 'grease_dam_angle_screw_row2'), ('grease_dam_sheet_row1', 'ring_thermometer_cable'), ('grease_dam_sheet_row2', 'ring_thermometer_cable'), ('grease_dam_angle_row1', 'ring_thermometer_cable'), ('grease_dam_angle_row2', 'ring_thermometer_cable'), ('grease_dam_lip_row1', 'grease_dam_sheet_row1'), ('grease_dam_lip_row2', 'grease_dam_sheet_row2'),
        ('ring_thermometer_box', 'ring_thermometer_screw ring_thermometer_cable ring_thermometer_aerial'), ('inner_ring_row1', 'temperature_probe'), ('inner_ring_row2', 'temperature_probe'), ('inner_spacer_upwind', 'grease_scraper_arm_screw'), ('inner_spacer_downwind', 'grease_scraper_arm_screw'), ('grease_scraper_arm', 'grease_scraper_arm_screw'), ('grease_scraper_holder', 'grease_scraper_screw grease_suction_pipe'), ('grease_scraper_blade', 'grease_scraper_screw'),
        ('preload_ring_half', 'preload_ring_joint_screw'), ('preload_ring_joint_strap', 'preload_ring_joint_screw'), ('clamp_ring', 'clamp_ring_locking_plate_screw'), ('clamp_ring_locking_plate', 'clamp_ring_locking_plate_screw'), ('tone_ring_half', 'tone_ring_screw'), ('rear_retainer_cover', 'tone_ring_screw'),
        ('front_seal_carrier_joint_lug', 'front_seal_carrier_half front_seal_carrier_joint_screw'), ('rear_seal_carrier_joint_lug', 'rear_seal_carrier_half rear_seal_carrier_joint_screw'), ('front_grease_bottle_cap', 'front_grease_bottle front_grease_drain_elbow'), ('rear_grease_bottle_cap', 'rear_grease_bottle rear_grease_drain_elbow'), ('front_grease_bottle_strap', 'front_grease_bottle'), ('rear_grease_bottle_strap', 'rear_grease_bottle'), ('front_lip_seal', 'front_seal_garter_spring front_seal_sleeve'), ('rear_lip_seal', 'rear_seal_garter_spring rear_seal_sleeve'),
        ('rotor_lock_rib', 'rotor_lock_housing'), ('rotor_lock_switch', 'rotor_lock_housing'), ('rotor_lock_piston_seal', 'rotor_lock_rod rotor_lock_pin'), ('rotor_lock_wiper', 'rotor_lock_wiper_screw'), ('rotor_lock_housing', 'rotor_lock_wiper_screw'), ('rotor_lock_guide_bush', 'rotor_lock_wiper_screw'), ('rotor_lock_hose', 'rotor_lock_hose_nipple rotor_lock_valve_block_nipple'), ('rotor_lock_valve_block', 'rotor_lock_valve_block_screw'),
        ('nose_lamp_body', 'nose_lamp_glass'), ('nose_lamp_glass', 'nose_lamp_guard'), ('nose_lamp_body', 'nose_lamp_guard'), ('nose_socket_box', 'nose_socket_screw nose_socket_lid'), ('sensor_junction_box', 'sensor_junction_box_screw'), ('nose_floor_beam', 'nose_floor_beam_foot nose_floor_grating_clip'), ('nose_handrail_bracket', 'nose_handrail'), ('tube_support_clamp', 'tube_support_clamp_screw'), ('tube_support_rubber', 'tube_support_screw'), ('hub_power_tube_flange', 'hub_power_tube'),
        ('grease_supply_coupling', 'grease_supply_tube'), ('grease_tube', 'grease_inlet_fitting grease_distributor_fitting'), ('grease_distributor_block', 'grease_distributor_screw'), ('grease_suction_pump', 'grease_suction_pump_screw waste_grease_hose grease_suction_hose'), ('grease_suction_hose_clamp', 'grease_suction_hose'), ('waste_grease_can', 'waste_grease_hose'), ('inspection_tube', 'inspection_tube_screw'), ('inspection_tube_cover', 'inspection_tube_screw'),
        ('earthing_brush_bracket', 'earthing_brush_bracket_screw'), ('earthing_lead_lug', 'earthing_lead'), ('earthing_lead', 'earthing_brush_holder earthing_brush_bracket'), ('speed_sensor_bracket', 'speed_sensor_bracket_screw speed_sensor_cable speed_sensor'), ('speed_sensor_cable', 'speed_sensor speed_sensor_gland')]
def fits(A):
    """drill and seat: the first part loses what the others fill. A part placed many times is cut once, by what stands round its first place, because the pattern repeats"""
    def corners(s_): b = np.array(s_.bounding_box()).reshape(2, 3); return np.array([[b[i][0], b[j][1], b[k][2]] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
    by = {}; [by.setdefault(p['name'], []).append(p) for p in A.parts]
    for host, guests in FITS:
        for p in by.get(host, []):
            inv = np.linalg.inv(p['at'][0]); hb = corners(p['solid']); lo, hi = hb.min(0), hb.max(0); tools = []
            for g in guests.split():
                for o in by.get(g, []):
                    c = corners(o['solid'])
                    for a in o['at']:
                        m = inv @ a; b = c @ m[:3, :3].T + m[:3, 3]
                        if (b.min(0) < hi).all() and (b.max(0) > lo).all(): tools.append(mv(o['solid'], m))
            if tools: p['solid'] = cut(p['solid'], tools)


def build():
    A = Asm('main_bearing', F.SHAFTZ)
    shaft(A); lock_disc(A); lock_pin(A); nose(A); clamp(A)
    for r in ROWS: bearing(A, *r)
    spacers(A); covers(A); rear_instruments(A); grease_lines(A); power_tube(A); walkway(A); bore_sensors(A); between_rows(A); under_floor(A); labels(A); fits(A)
    return A


if __name__ == '__main__':
    A = build(); t = sorted(((p['solid'].num_tri() * len(p['at']), p['solid'].num_tri(), len(p['at']), p['name']) for p in A.parts), reverse=True); print(A.pieces(), 'pieces', A.kinds(), 'kinds', sum(x[0] for x in t), 'triangles'); [print(*x) for x in t[:25]]
