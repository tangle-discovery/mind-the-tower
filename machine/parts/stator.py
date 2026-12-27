"""Generator stator of the 15 MW direct drive machine: 20 wound segments, connection rings, frame, air and water cooling, rotor brakes, barring gear.
Frame SHAFTZ: z = station along the shaft (downwind positive), x up, angle a runs from x towards y (to the right when you look downwind).
Main sizes from layout.G. Winding, wedge and strip sizes: analysis/nacelle/generator/results.json (calculated there). Everything marked (a) is assumed here.
Winding: 240 tooth coils, 12 slots to 10 poles, pattern AabBCcaABbcC, four three phase systems (every fourth segment), two paths a phase, ten coils in series a path."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from kit import *
from layout import *

X0, X1, XM = G.x0, G.x1, G.centre_x                              # stack: upwind end, downwind end, middle
NS_, NT = G.segments, G.slots // G.segments                      # 20 segments of 12 teeth
TP = 360 / G.slots; SP = 360 / NS_                               # pitch of a tooth 1.5, of a segment 18 degrees
SEG = [RZ(SP * i) for i in range(NS_)]                           # middle of a segment; the joints are at 9 + 18 i
TOOTH = [RZ(TP * (i + .5)) for i in range(G.slots)]
SLOT = [RZ(TP * i) for i in range(G.slots)]
BAYS = [SP * (i + .5) for i in range(NS_)]                       # middle of the 20 rooms between the webs
HW = G.tooth_w / 2; R0 = G.slot_bottom_r + q(1.5); CH = q(111.8); R1 = R0 + CH; CW = q(26.0); CI = HW + q(.5)     # coil: bottom, height, top, side width, inside half width
CROWN = q(12) + CI + CW                                          # the head stands so far out of the stack (74.5)
ZH = X1 + CROWN                                                  # downwind face of the winding heads
XP0, XP1 = G.spider_plates_x; PT = G.spider_t; RT = G.stator_tube_r[1]; RIM = G.stator_ri
FACE = XP1                                                       # outer face of the downwind plate; the upwind plate's outer face is XP0
PAIR = [0, 1, 2, 0, 1, 2]                                        # phase of the six coil pairs of a segment
COL = ('busbar_red', 'plastic_yellow', 'plastic_blue')
COILA = [-8.25 + 1.5 * c for c in range(12)]                     # coil middle inside its segment
_d = {0: -8.25, 1: -6.75, 2: -5.25, 3: -4.55, 4: -6.0, 5: -7.5}; DROP = [_d[c] if c < 6 else -_d[11 - c] for c in range(12)]        # where its lead goes down: nothing within 4.3 degrees of the middle, so a caliper fits there
RINGX = [FACE + q(22 + 40 * s) for s in range(4)]                # the four systems stand behind one another
RINGR = [q(4796 - 25 * j) for j in range(6)]                     # rows: phase 1, 2, 3, each with two paths
FIRST = {1: 1, 2: 2, 3: 3, 0: 4}                                 # system -> its first segment, next to the terminal boxes
CAL = [2, 5, 8, 12, 15, 18]                                      # segments with a rotor brake caliper
BAR = [7, 13]                                                    # segments with barring gear
JB, HP = 15, 12                                                  # rooms whose fan opening is shut by the marshalling cabinet and by the brake oil panel
FAN_D = [0, 1, 5, 7, 9, 10, 13, 14, 16, 19]; FILT_D = [i for i in range(20) if i not in FAN_D]; NOTRAY = (3, 4)                 # downwind plate: fans and filters
FAN_U = [0, 2, 3, 7, 8, 10, 12, 13, 17, 18]; FILT_U = [i for i in range(20) if i not in FAN_U]; NOTRAY_U = (4, 5, 15, 16)      # upwind plate: the rotor lock of main_bearing stands on webs 5 and 15, its valve blocks on 4 and 16


# ---------------------------------------------------------------- small helpers
def sector(r0, r1, a0, a1, n=8):
    a = np.radians(np.linspace(a0, a1, n + 1)); return CrossSection.non_zero(np.r_[np.c_[r1 * np.cos(a), r1 * np.sin(a)], np.c_[r0 * np.cos(a), r0 * np.sin(a)][::-1]])
def arc(r0, r1, a0, a1, z0, z1, n=None): return Manifold.extrude(sector(r0, r1, a0, a1, n or max(2, int((a1 - a0) / 1.8))), z1 - z0).translate((0, 0, z0))
def blk(x0, x1, y0, y1, z0, z1, c=0): return box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), c).translate(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
def rz(pts, w): """outline of (r, z) points, w wide across: a plate standing in the radial plane"""; return Manifold.extrude(poly(pts), w).rotate((90, 0, 0)).translate((0, w / 2, 0))
def ribbon(pts, t):
    """flat bar of thickness t along (r, z) points, as an outline"""
    p = np.array(pts, float); d = np.diff(p, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; n = np.c_[-d[:, 1], d[:, 0]]; m = [n[0]] + [(a + b) / (1 + a @ b) for a, b in zip(n, n[1:])] + [n[-1]]; m = np.array(m) * t / 2; return np.r_[p + m, (p - m)[::-1]]
@functools.lru_cache(None)
def hexb(d, l, nut_=False):
    """plain hex bolt for long rows: washer on z=0, head above with a chamfer, shank below. 60 to 110 triangles"""
    s = BOLT[min(BOLT, key=lambda k: abs(k - d))]; af, h = s[1], (.8 * d if nut_ else s[2]); r = af / math.sqrt(3); w = max(1.5, .16 * d); big = d >= 24; hx = lambda r, z: [(r * math.cos(k * pi / 3), r * math.sin(k * pi / 3), z) for k in range(6)]
    if d <= 16 and not nut_: return join(hull(hx(r, w - .2), hx(r * .93, w + h)), Manifold.extrude(CrossSection.circle(s[3] / 2, 9), w), Manifold.extrude(CrossSection.circle(d * .56, 4), l + .5).translate((0, 0, -l)) if l else hull(hx(r, w - .2), hx(r * .93, w + h)))
    o = [hull(hx(r, w - .2), hx(r, w + h * .8), hx(r * .87, w + h)), Manifold.extrude(CrossSection.circle(s[3] / 2, 14 if big else 10), w)]
    if l: o.append(Manifold.extrude(CrossSection.circle(d / 2, 10 if big else 6), l + .5).translate((0, 0, -l)))
    if nut_: o.append(cyl(d, .55 * d, d * .1, n=10).translate((0, 0, w + h - .1 * d)))
    return join(o)
def many(*s): """solids that do not touch each other, as one part"""; return join(*s)
@functools.lru_cache(None)
def hoop(D, d, n=24, deg=360, k=6): """bent wire: a ring with a hexagon section"""; a = np.arange(k) * 2 * pi / k; return lathe(np.c_[D / 2 + d / 2 * np.cos(a), d / 2 * np.sin(a)], n, deg)
@functools.lru_cache(None)
def gl(d): """small gland, 70 triangles"""; return join(Manifold.extrude(CrossSection.circle(d * .95, 6), d * .4), cyl(d * 1.5, d * 1.1, d * .2, n=8).translate((0, 0, d * .3)))
@functools.lru_cache(None)
def pclip(od, foot, w=16): """pipe clip on a foot at x = -foot, pipe along z through 0,0, one screw"""; t = 3; return join(Manifold.extrude(CrossSection.circle(od / 2 + t, 12) - CrossSection.circle(od / 2, 12), w), blk(-foot, -od / 2 - 1, -od * .3, od * .3, 0, w), blk(-foot, -foot + 4, -od * 1.5, od * 1.5, 0, w), mv(hexb(8, 0), T(-foot + 4, od * 1.05, w / 2) @ RY(90))).translate((0, 0, -w / 2))
@functools.lru_cache(None)
def pclamp(od, foot, w=60): """two half clamp with rubber gap for the big mains, foot at x = -foot"""; t = 9; e = od / 2 + t; r = Manifold.extrude(CrossSection.circle(e, 36) - CrossSection.circle(od / 2, 36), w); return join(r, *[blk(-14, 14, s * (e - 3), s * (e + 24), 0, w, 2) for s in (1, -1)], blk(-foot, -od / 2 - 2, -od * .22, od * .22, 0, w), blk(-foot, -foot + 12, -od * .62, od * .62, 0, w, 1), *[mv(hexb(12, 28), T(14, s * (e + 11), w / 2) @ RY(90)) for s in (1, -1)], *[mv(hexb(16, 0), T(-foot + 12, s * od * .45, w / 2) @ RY(90)) for s in (1, -1)]).translate((0, 0, -w / 2))
@functools.lru_cache(None)
def pflange(od, n=8): t = 24; return join(*[lathe([(od / 2 - 1, s * 1.5), (od * .84, s * 1.5), (od * .85, s * t), (od * .6, s * (t + 1)), (od / 2 + 2, s * (t + 32)), (od / 2 - 1, s * (t + 32))][::s], 40) for s in (1, -1)], ring(od * 1.25, od, 3.2, 0, n=32).translate((0, 0, -1.6)), *[m @ x if False else mv(x, m) for m in polar(n, od * .71, start=22.5) for x in (hexb(20, 2 * t + 20).translate((0, 0, t)), hexb(20, 0).rotate((180, 0, 0)).translate((0, 0, -t)))])
def stripe(d, nut_=False):
    """torque paint: a line over the top, down the flat and on the washer"""
    s = BOLT[d]; h = .8 * d if nut_ else s[2]; w = max(1.5, .16 * d); e = s[1] / 2; y = d * .06
    return join(blk(d * .56 if nut_ else e * .1, e + .8, -y, y, w + h, w + h + .8), blk(e, e + .8, -y, y, w, w + h + .8), blk(e, s[3] * .54, -y, y, w, w + .8))
UP = RX(180)                                                     # looks upwind
def bead(path, leg, step=45):
    """weld bead with ripples, five sides"""
    p = np.asarray(path, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; m = max(3, int(s[-1] / step)); p = np.stack([np.interp(np.linspace(0, s[-1], m), s, p[:, i]) for i in range(3)], 1); a = np.arange(5) * 2 * pi / 5; return sweep(np.c_[np.cos(a), np.sin(a)] * leg * .66, p, scale=1 + .16 * (-1) ** np.arange(m))
def hose(path, d, n=20):
    """slack hose that leaves both fittings straight"""
    p = [np.array(x, float) for x in path]; l = lambda a, b: a + (b - a) / np.linalg.norm(b - a) * min(d * .5, .3 * np.linalg.norm(b - a)); p = [p[0], l(p[0], p[1])] + p[1:-1] + [l(p[-1], p[-2]), p[-1]]; return pipe(spline(p, n), d, r=0, n=12)
def arcpath(r, a0, a1, z, n=24): a = np.radians(np.linspace(a0, a1, n)); return np.c_[r * np.cos(a), r * np.sin(a), 0 * a + z]
def pol(r, a, z): return np.array([r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z])


WS = 'weld stud with nut, so the drum plate stays closed'


# ---------------------------------------------------------------- the laminated segment
def lam_outline(tip=G.stator_r):
    P = []; w0 = G.stator_r - q(3.7); wd = q(4)
    e = math.degrees(q(.25) / G.slot_bottom_r)
    def pt(c, x, y): t = math.radians(c); return x * math.cos(t) - y * math.sin(t), x * math.sin(t) + y * math.cos(t)
    P.append(tuple(pol(G.slot_bottom_r, -9 + e, 0)[:2]))
    for c in COILA:
        f, t = math.sqrt(G.slot_bottom_r ** 2 - HW ** 2), math.sqrt(tip ** 2 - HW ** 2)
        P += [pt(c, f, -HW), pt(c, w0 - q(10), -HW), pt(c, w0 - q(5), -HW + wd), pt(c, t, -HW), pt(c, t, HW), pt(c, w0 - q(5), HW - wd), pt(c, w0 - q(10), HW), pt(c, f, HW)]
    P.append(tuple(pol(G.slot_bottom_r, 9 - e, 0)[:2])); P += [tuple(pol(G.stator_yoke_ri, a, 0)[:2]) for a in np.linspace(9 - e, -9 + e, 10)]
    return CrossSection.non_zero(np.array(P))
ZB = [X0 + q(195) + k * (G.stack - q(390)) / 7 for k in range(8)]       # stations of the dovetail bolts
DOVE = (-6, 0, 6); CST = (-3, 3); CSR = q(4908)       # dovetail bars and clamping studs of one segment (a)
def dove(g=0): r = G.stator_yoke_ri; return poly([(r - 1, -q(14) - g), (r + q(15) + g, -q(20) - g), (r + q(15) + g, q(20) + g), (r - 1, q(14) + g)])


def segments(A):
    pk = (G.stack - G.ducts * G.duct_w) / (G.ducts + 1); step = pk + G.duct_w
    o = lam_outline() - CrossSection.batch_boolean([dove(q(.3)).rotate(a) for a in DOVE] + [CrossSection.circle(q(11.6), 6).translate(tuple(pol(CSR, a, 0)[:2])) for a in CST], OpType.Add)
    A.add('lamination_packet', Manifold.extrude(o, pk), 'lamination', [s @ T(0, 0, X0 + k * step) for s in SEG for k in range(G.ducts + 1)], why='carries the flux; thin sheets keep eddy currents small', how='0.5 mm electrical steel, punched, varnished, stacked half on half')
    sp = many([blk(q(4898), q(5060), y - q(3), y + q(3), 0, G.duct_w).rotate((0, 0, c)) for c in COILA for y in (0,)])
    A.add('duct_spacer', sp, 'stainless', [s @ T(0, 0, X0 + pk + k * step) for s in SEG for k in range(G.ducts)], why='keeps two packets 5 mm apart so that air can blow through', how='drawn bars spot welded to a thicker end sheet')
    # clamping: plates, fingers, studs
    pl = Manifold.extrude(sector(G.stator_yoke_ri + 1, G.slot_bottom_r - q(1), -8.96, 8.96, 12) - CrossSection.batch_boolean([CrossSection.circle(q(11), 12).translate(tuple(pol(CSR, a, 0)[:2])) for a in CST] + [dove(q(1)).rotate(a) for a in DOVE], OpType.Add), q(22))
    A.add('end_pressure_plate', pl, 'stainless', [s @ T(0, 0, X1) for s in SEG] + [s @ T(0, 0, X0 - q(22)) for s in SEG], why='presses the stack; not magnetic, or the end field would heat it', how='laser cut 22 mm plate')
    fg = many(*[hull([(x, y + s * q(7), z) for x, z in ((q(4927), 0), (q(5058), 0), (q(5052), q(11.5)), (q(4927), q(11.5))) for s in (1, -1)]) for y in (-q(22), 0, q(22))])
    A.add('pressure_finger', fg, 'stainless', [t @ T(0, 0, X1) for t in TOOTH] + [t @ T(0, 0, X0 - q(11.5)) for t in TOOTH], why='keeps the teeth from fanning open and humming', how='bars welded to the pressure plate')
    st = [s @ RZ(a) @ T(CSR, 0, 0) for s in SEG for a in CST]
    A.add('clamping_stud', cyl(q(20), G.stack + q(80), q(2), n=12), 'bolt_black', each(st, T(0, 0, X0 - q(40))), why='pulls the stack together at 1 MPa', how='rolled thread, insulated with a glass sleeve')
    n20 = hexb(20, 0) - cyl(q(20.2), 60, 0, n=12).translate((0, 0, -5))
    A.add('clamping_nut', n20, 'bolt_zinc', each(st, T(0, 0, X1 + q(22))) + each(st, T(0, 0, X0 - q(22)) @ UP))
    A.add('clamping_nut_paint', stripe(20, True), 'marking_red', each(st, T(0, 0, X1 + q(22)) @ RZ(35)) + each(st, T(0, 0, X0 - q(22)) @ UP))
    # dovetail bars bolted to the rim from inside
    ds = [s @ RZ(a) for s in SEG for a in DOVE]
    A.add('dovetail_bar', Manifold.extrude(dove(), G.stack - q(30)).translate((0, 0, X0 + q(15))), 'machined', ds, why='holds the segment against 670 kN of magnetic pull and lets it slide in from the end', how='cold drawn, milled')
    A.add('dovetail_bolt', join(Manifold.extrude(CrossSection.circle(q(15), 8), q(20)), Manifold.extrude(CrossSection.circle(q(10), 6), G.stator_yoke_ri - RIM).translate((0, 0, -(G.stator_yoke_ri - RIM) + .1))), 'bolt_black', [d @ T(RIM, 0, z) @ RY(-90) for d in ds for z in ZB], why='from inside the rim, so a segment can be changed at sea')


# ---------------------------------------------------------------- coils
def track(rin, w, x0, x1, secs, bul=0, rnd=0):
    """closed bar bent round a tooth: secs = list of (side, angle, swelling). rnd: size of the round on the two outer edges"""
    V = []; H = G.stack / 2 + q(12); k_ = 6 if rnd else 4
    for sg, b, d in secs:
        c, s = math.cos(math.radians(b)), math.sin(math.radians(b)); g_ = bul * (abs(s) < .99); P = lambda r, x: (x, r * (1 + g_ if r < rin + w / 2 else 1 - 1.5 * g_) * s, XM + sg * H + r * (1 + g_ if r < rin + w / 2 else 1 - 1.5 * g_) * c)
        V += [P(rin - d, x0 - d), P(rin + w + d - rnd, x0 - d), P(rin + w + d, x0 - d + rnd), P(rin + w + d, x1 + d - rnd), P(rin + w + d - rnd, x1 + d), P(rin - d, x1 + d)] if rnd else [P(rin - d, x0 - d), P(rin + w + d, x0 - d), P(rin + w + d, x1 + d), P(rin - d, x1 + d)]
    n = len(secs); F_ = []
    for i in range(n):
        for k in range(k_): a, b, c_, d_ = k_ * i + k, k_ * i + (k + 1) % k_, k_ * ((i + 1) % n) + (k + 1) % k_, k_ * ((i + 1) % n) + k; F_ += [(a, b, c_), (a, c_, d_)]
    m = Manifold(_mesh(V, F_)); return m if m.volume() > 0 else Manifold(_mesh(V, [f[::-1] for f in F_]))
def _mesh(v, f):
    from manifold3d import Mesh
    return Mesh(vert_properties=np.asarray(v, np.float32), tri_verts=np.asarray(f, np.uint32))
def ends(k): return [(sg, a0 + 180 * j / k, 0) for sg, a0 in ((1, -90), (-1, 90)) for j in range(k + 1)]


def coils(A):
    laps = 6; sec = [(sg, a0 + 180 * (j + f) / laps, q(.9) * f) for sg, a0 in ((1, -90), (-1, 90)) for j in range(laps) for f in (0, .96)]
    tape = track(CI, CW, R0, R1, sec, 0, q(2.6)) - track(CI + q(2), CW - q(4), R0 + q(2), R1 - q(2), ends(4), .01)
    A.add('tooth_coil_insulation', tape, 'mica_tape', TOOTH, why='2 mm of mica holds the 3.3 kV converter pulses', how='mica glass tape, half lapped, vacuum impregnated')
    n = 13; h = (CH - q(4)) / n
    A.add('tooth_coil_copper', join([track(CI + q(2), CW - q(4), R0 + q(2) + i * h + q(.08), R0 + q(2) + (i + 1) * h - q(.08), ends(4), .01) for i in range(n)]), 'copper_enamel', TOOTH, why='13 turns, each two strips of 22 x 4 on one another (drawn as one)', how='wound on a former, strip on edge')
    # slot: pad, filler between the two coil sides, spring, wedges
    hs = lambda r: r * math.tan(math.radians(TP / 2)) - HW / math.cos(math.radians(TP / 2)); L_ = G.stack + q(16)
    A.add('slot_bottom_pad', blk(G.slot_bottom_r + q(.1), R0 - q(.1), -hs(R0) + 1, hs(R0) - 1, X0 - q(8), X1 + q(8)), 'laminate', SLOT, how='glass laminate 1.3 mm')
    g = lambda r: hs(r) - q(.5) - CW - q(.15)
    A.add('slot_filler', Manifold.extrude(poly([(R0 + 1, -g(R0)), (R1 - 1, -g(R1)), (R1 - 1, g(R1)), (R0 + 1, g(R0))]), L_).translate((0, 0, X0 - q(8))), 'laminate', SLOT, why='keeps the sides of two neighbouring coils apart and tight', how='conformable glass felt, cured in the slot')
    w1 = G.stator_r - q(4); u = hs(w1); gd = q(3.4); f0, f1 = q(17), q(22); npw = 5; lw = L_ / npw
    ws = [(w1, u - 1), (w1 - q(4.7), u + gd), (w1 - q(9.4), u - 1), (w1 - q(9.4), f1), (R1 + q(.4), f1), (R1 + q(.4), f0), (w1 - q(9.4), f0)]
    ws = ws + [(a, -b) for a, b in ws[::-1]]
    A.add('slot_wedge', Manifold.extrude(poly(ws), lw - q(1.6)).translate((0, 0, X0 - q(8) + q(.8))), 'laminate', [s @ T(0, 0, k * lw) for s in SLOT for k in range(npw)], why='holds the coils in; its two feet leave an air channel over the copper', how='pultruded glass epoxy with iron powder, driven in from the end')
    # heads: brace ring, cords, blocks between the heads
    for nm, z in (('downwind', ZH - q(34)), ('upwind', X0 - CROWN + q(14))):
        A.add('head_brace_ring_' + nm, arc(R0 - q(31), R0 - q(3), 0, 35.6, z, z + q(20), 24), 'laminate', [RZ(36 * i + 9) for i in range(10)], why='ties all heads into one hoop, so a short circuit cannot bend them', how='filament wound glass, ten arcs, scarfed and lashed')
    cr = CI + CW; d = q(1.2); loop = [(R1 + d + .2, ZH + d), (R0 - q(32.4), ZH + d), (R0 - q(32.4), ZH - q(35.4)), (R0 - q(1.8), ZH - q(35.4)), (R0 - q(1.8), ZH - CW - q(8)), (R1 + d + .2, ZH - CW - q(8))]
    cord = many([rz(ribbon(loop + loop[:1], q(2.4)), q(4.6)).translate((0, y, 0)) for y in (-q(19.4), -q(14.2), q(14.2), q(19.4))])
    MIR = T(0, 0, 2 * XM) @ np.diag([1., -1, -1, 1])             # turns a part of the downwind end round to the upwind end
    band = join([rz(ribbon(loop + loop[:1], q(2.4)), q(10)).translate((0, y, 0)) for y in (-q(13), q(13))]); A.add('head_lashing', band, 'rope', each(TOOTH, MIR)); A.add('head_lashing', cord, 'rope', TOOTH, why='ties the coil head to the brace ring', how='glass cord soaked in epoxy, four turns, tied by hand')
    gap = R1 * math.tan(math.radians(TP / 2)) - CI - CW; b0 = X1 + q(14)
    A.add('head_spacer_block', join(blk(R1 - q(34), R1 - q(6), -gap + 1.3, gap - 1.3, X1 + q(9), X1 + q(36)), blk(R1 - q(30), R1 - q(10), -q(14), q(14), X1 + q(36), X1 + q(40)), blk(R0 + q(12), R0 + q(38), -gap + 1, gap - 1, X1 + q(9), X1 + q(34))), 'laminate', SLOT + each(SLOT, MIR), why='keeps neighbouring heads apart under short circuit forces', how='milled glass laminate, wrapped in felt')
    A.add('head_block_tie', many([rz(ribbon([(R1 - q(35), X1 + q(41)), (R1 - q(5), X1 + q(41)), (R1 - q(5), X1 + q(20)), (R1 - q(35), X1 + q(20)), (R1 - q(35), X1 + q(41))], q(1.6)), q(3)).translate((0, y, 0)) for y in (-q(6), q(6))]), 'rope', SLOT)


# ---------------------------------------------------------------- series links, leads, connection rings, risers
def lane_of(c): return {3: 2, 8: 2}.get(c, 0)
def lacing(A):
    # lacing cord round the brace ring in every gap between two heads, wound three times and knotted
    zr, r0, r1 = ZH - q(34), R0 - q(31), R0 - q(3); lp = [(r0 - q(1.3), zr - q(1.3)), (r1 + q(1.3), zr - q(1.3)), (r1 + q(1.3), zr + q(21.3)), (r0 - q(1.3), zr + q(21.3)), (r0 - q(1.3), zr - q(1.3))]
    one = join(rz(ribbon(lp, q(2.4)), q(15)), blk(r1 + q(2), r1 + q(8), -q(5), q(5), zr + q(4), zr + q(14), 2)); MIR = T(0, 0, 2 * XM) @ np.diag([1., -1, -1, 1])
    A.add('brace_ring_lacing', rz(ribbon(lp, q(2.4)), q(15)), 'rope', each(SLOT, MIR)); A.add('brace_ring_lacing', one, 'rope', SLOT, why='closes the hoop between two heads', how='glass cord, three turns and a knot, cured with the resin')
    # resin that ran down the heads while the segment hung in the oven, always towards the ground
    rng = np.random.default_rng(7)
    for v in range(5):
        l = q(18 + 9 * v); w = q(3.4 + .5 * v); y0 = q((-7, 5, 0, 7, -4)[v]); rt = R0 + q(30 + 13 * v); drop = hull(*[(rt - t_ * l, y0 + sx * w * h_, ZH + .75 + z_ * h_) for t_, h_ in ((0, .3), (.3, .55), (.8, .8), (.95, 1.0), (1.04, .7)) for sx in (-1, 1) for z_ in (0, q(2.1))])
        A.add('resin_run', drop, 'resin', [TOOTH[i] for i in sorted(rng.choice(240, 22, replace=False))], why='left from the impregnation, harmless')


def connections(A):
    zl = ZH + q(3)                                               # inner face of the front plane of bars (disc of the rotor brake starts 25 behind the heads)
    a = TP / 2; rl = R1 - q(28)
    lk = join(arc(rl, rl + q(22), -a - .16, a + .16, zl, zl + q(8), 4), *[blk(rl, rl + q(22), -q(9), q(9), ZH + .9, zl + .5).rotate((0, 0, s * a)) for s in (1, -1)])
    prs = [s @ RZ(-7.5 + 3 * k) for s in SEG for k in range(6)]
    A.add('series_link', lk, 'mica_tape', prs, why='joins the two coils of a pair; the two strips of a turn change place here', how='copper strip 22 x 8, brazed, taped')
    A.add('series_link_cap', join(*[(box(q(30), q(36), q(12), q(3)) - box(q(22.4), q(50), q(8.4), 0).translate((0, 0, -q(1.5)))).translate((rl + q(11), 0, zl + q(5.5))).rotate((0, 0, s * a)) for s in (1, -1)]), 'resin', prs, why='seals the brazed joint', how='moulded cap filled with resin')
    # leads: from the bottom of each coil, along under the heads where needed, down past the rim, upwind to its ring
    z0, z1 = zl, zl + q(8); zb0, zb1 = z0 - q(13), z0 - q(5); w = q(22); ru = q(4822); rs = R0 + q(18)
    row = {5: q(4889), 4: q(4889) - q(0), 3: q(4889)}
    leads, caps, tails = {}, [], []
    for c in range(12):
        ac, ad = COILA[c], DROP[c]; k = c // 2; p, g = PAIR[k], k // 3; j = 2 * p + g
        for s in range(4):
            xr = RINGX[s] + q(10)
            pth = rz(np.array(ribbon([(rs + q(10), z0 + q(4)), (ru + q(6), z0 + q(4)), (ru, z0 - q(4)), (ru, xr + q(12)), (ru - q(8), xr + q(4)), (RINGR[j] - q(9), xr + q(4))], q(8))), w).rotate((0, 0, ad))
            o = [pth]
            if abs(ac - ad) > .1:
                lane = {5: 0, 4: 1, 3: 2}[c if c < 6 else 11 - c]; rr = (q(4872), q(4898), q(4846))[lane]; lo, hi = sorted((ac, ad)); e_ = math.degrees(w / 2 / rr)
                o = [rz(ribbon([(rr, z0 + q(4)), (ru + q(6), z0 + q(4)), (ru, z0 - q(4)), (ru, xr + q(12)), (ru - q(8), xr + q(4)), (RINGR[j] - q(9), xr + q(4))], q(8)), w).rotate((0, 0, ad)), arc(rr, rr + w, lo - e_, hi + e_, z0 - q(12.4), z0 - q(4.4)), blk(rr + .3, rr + w - .3, -w / 2 - .4, w / 2 + .4, z0 - q(12), z1 - .3).rotate((0, 0, ad)), blk(rr + .3, rs + q(10), -w / 2, w / 2, z0, z1).rotate((0, 0, ac)), blk(rr + .3, rr + w - .3, -w / 2 - .4, w / 2 + .4, z0 - q(12), z1 - .3).rotate((0, 0, ac))]
            A.add('coil_lead_phase_%d' % (p + 1), join(o), 'mica_tape', [SEG[i] for i in range(s, 20, 4)], why='start of the coil, two strips 22 x 4 in one tape, to its connection ring', how='bent on a jig, taped, brazed')
        caps += [] if lane_of(c) == 2 else [ad]
    A.add('lead_joint_cap', (box(q(38), q(31), q(16), q(4)) - box(q(60), q(22.4), q(8.4), 0)).translate((q(4848), 0, z0 + q(4))), 'resin', [s @ RZ(x) for s in SEG for x in caps], why='covers the brazed joint between coil and ring lead', how='polyester cap, cast full of resin')
    A.add('lead_colour_sleeve', (box(q(12), q(26), q(12), 0) - box(q(8.4), q(22.4), q(20), 0)).translate((q(4822), 0, 0)), 'plastic_white', [s @ RZ(x) @ T(0, 0, X1 - q(8)) for s in SEG for x in caps], why='wire number')
    # rings
    for s in range(4):
        x = RINGX[s]; f = FIRST[s]
        for k in range(6):
            p, g = PAIR[k], k // 3; j = 2 * p + g; r = RINGR[j]; i_, o_ = sorted((DROP[2 * k], DROP[2 * k + 1])); e = .13
            A.add('connection_ring_phase_%d' % (p + 1), arc(r - q(10), r + q(10), o_ - e, 72 + i_ + e, x, x + q(10), 40), COL[p], [RZ(18 * (f + 4 * m)) for m in range(4)], why='takes one path of ten coils from segment to segment, four segments on', how='copper bar 20 x 10, rolled, sleeved')
            A.add('connection_ring_joint', (box(q(24), q(36), q(23), q(2)).translate((0, 0, q(9))) - box(q(20.4), q(60), q(10.4), 0).translate((0, 0, q(5))) - blk(-q(9.4), q(40), -q(11.2), q(11.2), q(9.8), q(18.2))).translate((r, 0, x)), 'resin', [RZ(18 * (f + 4 * m) + v_) for m in range(5) for v_ in (o_, i_)], why='brazed joint of lead and ring', how='cast in a mould')
            ta = -8.4 - 1.25 * (3 - p); A.add('phase_tail', arc(r - q(10), r + q(10), ta - .25, i_ + e, x, x + q(10)), COL[p], RZ(18 * f))
            A.add('star_tail', arc(r - q(10), r + q(10), o_ - e, 10.6, x, x + q(10)), COL[p], RZ(18 * (f + 16)))
        for p in range(3):
            ta = -8.4 - 1.25 * (3 - p); rb = q(4612)
            A.add('phase_riser', cut(blk(rb, RINGR[2 * p] + q(10), -q(20), q(20), x + q(10), x + q(20), q(1)), mv(cyl(q(17), 60, 0, n=16), T(rb + q(20), 0, x - 10))), 'copper', RZ(18 * f + ta), why='joins the two paths of a phase and carries 925 A to the cable lug', how='sawn from flat copper, tinned at the joint')
            A.add('phase_riser_bolt', mv(hexb(12, 0), T(0, 0, 0)), 'bolt_zinc', [RZ(18 * f + ta) @ T(RINGR[2 * p + g], y, x + q(20)) for g in (0, 1) for y in (-q(10), q(10))])
        A.add('star_bar', blk(RINGR[5] - q(12), RINGR[0] + q(12), -q(20), q(20), x + q(10), x + q(20), q(1)), 'copper', RZ(18 * (f + 16) + 10.3), why='star point of one system')
        A.add('star_bar_bolt', hexb(12, 0), 'bolt_zinc', [RZ(18 * (f + 16) + 10.3) @ T(r, 0, x + q(20)) for r in RINGR])
    # cleats: glass combs on the plate every 6 degrees
    lo, hi = RINGR[5] - q(24), RINGR[0] + q(16); prof = poly([(lo, FACE), (hi, FACE), (hi, RINGX[3] + q(28)), (lo, RINGX[3] + q(28))]) - CrossSection.batch_boolean([rect(q(21), q(11)).translate((r, x + q(5))) for r in RINGR for x in RINGX], OpType.Add)
    at = [RZ(3 + 6 * i) for i in range(60)]
    A.add('ring_cleat', Manifold.extrude(prof, q(26)).rotate((90, 0, 0)).translate((0, q(13), 0)), 'laminate', at, why='holds 24 rings apart when a short circuit pushes them', how='glass epoxy, slots milled, in halves')
    A.add('ring_cleat_foot', join(angle(q(44), q(50), q(6)).rotate((0, 0, 0))).rotate((0, 0, 90)).rotate((0, 0, 0)).translate((lo - q(50), 0, FACE)), 'galvanised', at)
    A.add('ring_cleat_bolt', hexb(12, 0), 'bolt_zinc', [m @ T(lo - q(25), y, FACE + q(6)) for m in at for y in (0,)], how=WS)
    lead_details(A, zl)


# ---------------------------------------------------------------- frame
RMAN, RFAN = q(2755), q(3540)
LR = (q(3915), q(3945)); LY = (q(100), q(36)); LZ = q(30)          # oil lines of the rotor lock on the upwind plate: radius, where they come through the drum (in the room of the oil panel), height over the plate
def lock_line_holes(nm): return [RZ(BAYS[HP]) @ T(math.sqrt(r * r - y * y), y, XP0) for r, y in zip(LR, LY)] if nm == 'upwind' else []
def frame(A):
    fx0, fx1 = G.stator_flange_x; ri = G.stator_tube_r[0]; bc = G.stator_bcd / 2; rf = bc + q(95)
    tube = lathe([(ri, XP0 - q(30)), (RT, XP0 - q(30)), (RT, fx0 - q(30)), (RT + q(12), fx0 - q(8)), (RT + q(30), fx0), (rf - q(4), fx0), (rf, fx0 + q(4)), (rf, fx1 - q(4)), (rf - q(4), fx1), (ri + q(6), fx1), (ri, fx1 - q(6))], 160)
    tube = cut(tube, at_all(cyl(q(G.stator_d + 4), q(140), 0, n=12), polar(G.stator_n, bc, fx0 - q(15))))
    A.add('stator_tube', tube, 'cast_paint_white', why='carries the whole stator, torque and pull, to the bedplate', how='rolled plate 45 mm with a forged flange, welded, face turned')
    st = polar(G.stator_n, bc, fx0)
    A.add('frame_stud', join(hexb(G.stator_d, q(110), True), cyl(q(G.stator_d), q(105), q(3), n=12).translate((0, 0, -q(214)))), 'bolt_black', each(st, UP), why='120 studs M56 hold 20 MNm by friction', how='10.9, tensioned hydraulically')
    A.add('frame_stud_paint', stripe(56, True), 'marking_red', each(st, UP))
    gx = q(170); A.add('flange_gusset', rz([(RT + q(31), fx0 - .2), (rf - q(12), fx0 - .2), (rf - q(12), fx0 - q(18)), (RT + q(20), fx0 - gx), (RT + .2, fx0 - gx), (RT + .2, fx0 - q(31)), (RT + q(13), fx0 - q(9))], q(18)), 'cast_paint_white', [RZ(1.5 + 9 * i) for i in range(40)], how='welded all round')
    # rim in 20 plates with air slots
    zr0, zr1 = X0 + q(20), X1 - q(20); nr = 7; L_ = zr1 - zr0; slots_ = []
    for a in (-7.75, -4.4, -1.6, 1.6, 4.4, 7.75):
        for k in range(nr): slots_.append(Manifold.extrude(slot(q(230), q(74), 6), q(90)).rotate((0, 90, 0)).translate((RIM - q(20), 0, zr0 + (k + .5) * L_ / nr)).rotate((0, 0, a)))
    slots_ += [mv(cyl(q(20.6), q(90), 0, n=6), RZ(a) @ T(RIM - q(20), 0, z) @ RY(90)) for a in DOVE for z in ZB]
    rim = cut(Manifold.extrude(sector(RIM, G.stator_yoke_ri - .3, -8.97, 8.97, 9), L_).translate((0, 0, zr0)), slots_)
    A.add('stator_rim_plate', rim, 'cast_paint_white', SEG, why='back of the segments; the slots let the cooling air out of the stack', how='46.6 mm plate, rolled, slots burned, outside turned after welding')
    A.add('rim_seam', bead([pol(RIM, 9, z) for z in (zr0, zr1)], q(12), 60), 'weld', SEG)
    # two plates with ways and fan openings, in five sectors
    hole = lambda r, a, sec: sec.translate((r, 0)).rotate(a); ov = CrossSection.hull_points([(x + q(260) * math.cos(t), q(260) * math.sin(t)) for x in (-q(125), q(125)) for t in np.arange(24) * pi / 12]); fc = CrossSection.circle(q(305), 40); ins = CrossSection.circle(q(150), 24); hs_ = CrossSection.circle(q(45), 16)
    for nm, z in (('upwind', XP0), ('downwind', XP1 - PT)):
        cs = [hole(RMAN, a, ov.offset(q(20.3), JoinType.Round, 2, 24)) for a in BAYS[:4]] + [hole(RFAN, a, fc) for a in BAYS[:4]] + [hole(q(4120), a, ins) for a in BAYS[:4]] + [hole(q(4590), a + d, hs_) for a in BAYS[:4] for d in (-5.2, 5.2)]
        pl_ = Manifold.extrude(sector(RT, RIM, 0.02, 71.98, 48) - CrossSection.batch_boolean(cs, OpType.Add), PT).translate((0, 0, z)); sec_ = {i: [] for i in range(5)}
        def drill(at, d, deep=PT + 2):
            for m in at: a_ = math.degrees(math.atan2(m[1, 3], m[0, 3])) % 360; [sec_[int(b_ // 72) % 5].append(mv(cyl(d, deep, 0, n=12), RZ(-72 * (int(b_ // 72) % 5)) @ m)) for b_ in {(a_ - .3) % 360, (a_ + .3) % 360}]
        if nm == 'upwind': drill([RZ(a) @ T(q(2370), 0, z - 1) @ b for a in (90, 270) for b in polar(8, q(136), start=22.5)], q(26)); drill([RZ(a) @ T(q(2472) + x, y, z - 1) for a in (72, 288) for x in (-q(55), q(55)) for y in (-q(44), q(44))], q(12.6), q(26))
        drill([m @ T(0, 0, -2) for m in lock_line_holes(nm)], q(22), PT + 4)
        for i in range(5): A.add(f'spider_plate_{nm}', cut(pl_, sec_[i]) if sec_[i] else pl_, 'cast_paint_white', RZ(72 * i), why='one of the two walls of the drum', how='35 mm plate burned in five sectors, butt welded')
        zf = z if nm == 'upwind' else z + PT
        A.add('plate_butt_seam', bead([(q(2215), 0, zf), (q(4825), 0, zf)], q(9), 40), 'weld', [RZ(72 * i) for i in range(5)])
        A.add('plate_seam_tube', bead(arcpath(RT + q(4), 0, 90, zf + (q(5) if nm == 'downwind' else -q(5)), 40), q(16), 60), 'weld', [RZ(90 * i) for i in range(4)])
        A.add('plate_seam_rim', bead(arcpath(RIM - q(5), 0, 90, zf + (q(5) if nm == 'downwind' else -q(5)), 60), q(16), 90), 'weld', [RZ(90 * i) for i in range(4)])
        o_ = ov.offset(q(20), JoinType.Round, 2, 24)
        A.add('manway_rim', Manifold.extrude(o_ - ov, q(75)).translate((RMAN, 0, z - q(20))), 'cast_paint_white', [RZ(a) for a in BAYS], why='stiffens the plate where it is cut', how='bent flat 75 x 20, welded')
    # webs
    z0, z1 = XP0 + PT, XP1 - PT; Lw = z1 - z0; zm = (z0 + z1) / 2; t = q(20)
    wo = blk(RT + .2, RIM - .2, -t / 2, t / 2, z0, z1); big = Manifold.extrude(rect(q(980.4), q(900.4), q(300), 24), q(60)).rotate((90, 0, 0)).translate((q(3130), q(30), zm)); sm = mv(cyl(q(420.5), q(60), 0, n=32), RX(90)).translate((q(4020), q(30), zm)); sm2 = [s.translate((0, 0, d)) for s in [sm] for d in (-q(520), q(520))]
    rim_slots = [blk(q(4775), q(4840), -q(40), q(40), z - q(45), z + q(45), q(20)) for z in ZB[1:-1]]
    WEB = SEG
    A.add('spider_web', cut(wo, big, sm, *sm2, *rim_slots), 'cast_paint_white', WEB, why='twenty of them carry the pull of the magnets to the tube', how='20 mm plate, openings burned, edges ground')
    A.add('web_opening_rim', Manifold.extrude(rect(q(980), q(900), q(300), 24) - rect(q(956), q(876), q(288), 24), q(90)).rotate((90, 0, 0)).translate((q(3130), q(45), zm)), 'cast_paint_white', WEB)
    for s in (1, -1):
        A.add('web_seam', bead([(RT + q(30), s * t / 2, z1 - q(3)), (RIM - q(20), s * t / 2, z1 - q(3))], q(10), 60), 'weld', WEB); A.add('web_seam', bead([(RIM - q(3), s * t / 2, z0 + q(20)), (RIM - q(3), s * t / 2, z1 - q(20))], q(10), 60), 'weld', WEB)
    ry = [SEG[i] for i in range(1, 20) if i != 10]; sg = lambda i: -1 if i < 10 else 1
    A.add('web_stiffener', blk(-q(6), q(6), 0, q(90), z0 + q(1), z1 - q(1)), 'cast_paint_white', [SEG[i] @ T(r, sg(i) * t / 2, 0) @ (np.eye(4) if sg(i) > 0 else RX(180) @ T(0, 0, -2 * zm)) for i in range(20) for r in (q(3710), q(4310), q(2440)) if not (r == q(2440) and i in (5, 15))], why='keeps the thin web from buckling under the pull', how='flat 90 x 12, welded both sides')
    A.add('web_hole_rim', join([mv(ring(q(420), q(400), q(70), 0, n=24), T(q(4020), q(35), zm + d) @ RX(90)) for d in (-q(520), 0, q(520))]), 'cast_paint_white', WEB, how='bent flat, welded')
    A.add('web_foot_seam', bead([(RT + q(3), t / 2 + q(3), z0 + q(20)), (RT + q(3), t / 2 + q(3), z1 - q(20))], q(12), 50), 'weld', WEB); A.add('web_seam', bead([(RT + q(30), t / 2, z0 + q(3)), (RIM - q(20), t / 2, z0 + q(3))], q(10), 60), 'weld', WEB)
    # small inspection covers at r 4120, on both plates
    cov = cyl(q(380), q(8), q(2), n=32)
    for z, m in ((FACE, np.eye(4)), (XP0, UP)):
        A.add('inspection_cover', join(cov, mv(pipe(bends([(0, -q(55), 0), (0, -q(55), q(42)), (0, q(55), q(42)), (0, q(55), 0)], q(18), 3), q(12), r=0, n=8), T(q(60), 0, q(6)))), 'galvanised', [RZ(a) @ T(q(4120), 0, z) @ m for a in BAYS], why='to look at the cooler and the web seam')
        A.add('inspection_cover_bolt', hexb(12, 0), 'bolt_zinc', [RZ(a) @ T(q(4120), 0, z) @ m @ b @ T(0, 0, q(8)) for a in BAYS for b in polar(8, q(170))], how=WS)
    # lifting lugs, jacking pads, plates with numbers
    A.add('lifting_lug', join(lug(q(230), q(45), q(80)), blk(-q(140), q(140), -q(35), q(35), 0, q(14), 2)), 'paint_orange', [RZ(a) @ T(q(4480), 0, FACE) @ RZ(90) for a in (18, 162, 198, 342)] + [RZ(a) @ T(q(4480), 0, XP0) @ UP @ RZ(90) for a in (18, 162, 198, 342)], why='the drum is turned and lifted by these four')
    for i in range(20): A.add('segment_number', text(f'S{i + 1:02d}', q(70), 1.2), 'plastic_black', RZ(SP * (i + .5)) @ T(q(4502), -q(235), FACE - .2) @ RZ(-90))


# ---------------------------------------------------------------- cooling: air through the stack, water in the coolers
R_W, R_C, XR = q(4205), q(3965), FACE + q(165)                   # ring mains: warm, cold; station (a)
COOL_L = q(1360)
def coolers(A):
    z0, z1 = XP0 + PT, XP1 - PT; zm = (z0 + z1) / 2; L_ = COOL_L; W = q(1130); r0, r1 = q(4450), q(4640); at = [RZ(a) for a in BAYS]; nf = 100; p = L_ / nf
    A.add('cooler_fin_pack', join([blk(r0, r1, -W / 2, W / 2, zm - L_ / 2 + i * p + p * .3, zm - L_ / 2 + i * p + p * .4) for i in range(nf)]), 'alu_fin', at, why='takes 34 kW out of the air of one segment', how='aluminium fins pressed on tubes; every fourth fin drawn')
    ty = [(r, y) for i, r in enumerate((q(4488), q(4545), q(4602))) for y in np.arange(-W / 2 + q(40) + (i % 2) * q(20), W / 2 - q(30), q(76))]
    A.add('cooler_tube', join([cyl(q(22), L_ + q(7), 0, n=6).translate((r, y, zm - L_ / 2 - q(3.5))) for r, y in ty]), 'copper', at, how='expanded into the fins, so tube and fin share metal')
    ub = many([mv(hoop(q(76), q(22), 6, 180, 6), T(r, y + q(38), zm + L_ / 2 + q(8.2)) @ RX(90)) for r, y in ty[::2] if y < W / 2 - q(100)]); A.add('cooler_return_bend', ub, 'copper', at)
    es = join([blk(r0 - q(15), r1 + q(15), -W / 2 - q(5), W / 2 + q(5), zm + s * (L_ / 2 + q(6)) - q(2), zm + s * (L_ / 2 + q(6)) + q(2)) for s in (1, -1)] + [blk(r0 - q(15), r1 + q(15), s * (W / 2 + q(5)) - q(2), s * (W / 2 + q(5)) + q(2), zm - L_ / 2 - q(4), zm + L_ / 2 + q(4)) for s in (1, -1)] + [blk(r0 - q(17), r0 - q(13), s * (W / 2 - q(12)) - q(20), s * (W / 2 - q(12)) + q(20), zm - L_ / 2, zm + L_ / 2) for s in (1, -1)])
    A.add('cooler_frame', es, 'galvanised', at)
    pos = [(s, z) for s in (1, -1) for z in (zm - q(540), zm, zm + q(540))]; yb = (r0 - q(42)) * math.tan(math.radians(9)) - q(10.6) / math.cos(math.radians(9))
    A.add('cooler_bracket', join(*[blk(r0 - q(42), r0 - q(17.2), min(s * (W / 2 - q(40)), s * yb), max(s * (W / 2 - q(40)), s * yb), z - q(35), z + q(35), 2) for s, z in pos]), 'galvanised', at)
    A.add('cooler_bracket_bolt', hexb(16, 0), 'bolt_zinc', [m @ T(r0 - q(42), s * (W / 2 - q(12)), z + d) @ RY(-90) for m in at for s, z in pos for d in (-q(18), q(18))])
    # headers and stubs through the plate
    zh = zm + L_ / 2 + q(90); od = q(168.3)
    for nm, s in (('warm', 1), ('cold', -1)):
        h = join(pipe([(q(4590), s * q(80), zh), (q(4590), s * (W / 2 - q(20)), zh)], q(60.3), r=0), *[blk(q(4560), q(4620), y - q(4), y + q(4), zh - q(33), zh + q(27)) for y in (s * q(80), s * (W / 2 - q(20)))], *[cyl(q(22), q(82), 0, n=8).translate((q(4602), s * y, zh - q(82))) for y in (q(140), q(292), q(444))])
        A.add('cooler_header_' + nm, h, 'stainless', at)
        a_ = s * 5.2; sa = pol(q(4590), a_, 0); A.add('cooler_stub_' + nm, join(pipe([(sa[0], sa[1], zh + q(30.3)), (sa[0], sa[1], FACE + q(50))], q(48.3), r=0), cyl(q(86), q(10), 1).translate((sa[0], sa[1], FACE + .2)), _hx(q(62), q(24)).translate((sa[0], sa[1], FACE + q(40)))), 'stainless', at, why='water in and out through the plate')
        rr = R_W if s > 0 else R_C; b_ = 3.4 if s > 0 else -5.2; dr = pol(1, b_, 0) if s > 0 else (pol(1, b_, 0) + [0, 0, 1]) / math.sqrt(2); B0 = pol(rr, b_, XR) + dr * (od / 2 - .3); P0 = pol(q(4590), a_, FACE + q(64.3)); P1 = B0 + dr * q(76)
        way = [P0, P0 + [0, 0, q(60)], (P0 + P1) / 2 + [q(10), 0, q(70)], P1 + dr * q(60), P1] if s > 0 else [P0, P0 + [0, 0, q(120)], pol(q(4430), a_, FACE + q(310)), pol(q(4230), a_, FACE + q(362)), P1 + dr * q(70), P1]
        A.add('cooler_hose_' + nm, hose(way, q(50), 20), 'hose_black', at, why='lets a segment and its cooler move', how='EPDM hose with textile braid')
        A.add('cooler_hose_clamp', hoop(q(55.6), q(5.4), 16), 'stainless', [m @ T(*(P0 + [0, 0, q(12)])) for m in at] + [m @ aim(P1 + dr * q(12), dr) for m in at])
        ba = [m @ aim(B0, dr) for m in at]
        A.add('ring_main_branch_' + nm, cyl(q(48.3), q(20), 1), 'stainless', ba); A.add('ring_main_valve_' + nm, join(cyl(q(74), q(40), q(6), n=20).translate((0, 0, q(20))), cyl(q(16), q(50), 1, n=12).rotate((0, 90, 0)).translate((q(25), 0, q(40))), blk(q(72), q(78), -q(10), q(80), q(30), q(50), 1), _hx(q(62), q(16)).translate((0, 0, q(59.8)))), 'brass', ba, why='shuts one cooler off; the machine runs on with nineteen')
    M = np.linalg.inv(F.SHAFTZ) @ F.NAC; ends_ = []
    for nm, rr, mt, sa in (('warm', R_W, 'marking_red', 41.5), ('cold', R_C, 'paint_blue', 50.9)):
        A.add('ring_main_' + nm, pipe(arcpath(rr, sa + .37, sa + 89.63, XR, 40), od, q(3), r=0), 'stainless', [RZ(90 * i) for i in range(4)], why='feeds twenty coolers with the same pressure', how='stainless 168.3 x 3, bent in quarters')
        A.add('ring_main_flange', pflange(round(od, 1)), 'stainless', [RZ(90 * i + sa) @ T(rr, 0, XR) @ RX(-90) for i in range(4)])
        A.add('ring_main_clamp', pclamp(round(od, 1), q(165)), 'galvanised', [aim(pol(rr, a, XR), pol(1, a + 90, 0), up=pol(1, a, 0)) for a in np.arange(18, 361, 18)], why='on the plate, rubber lined')
        A.add('ring_main_arrow', join(blk(-q(50), q(20), -q(9), q(9), 0, 1.5), Manifold.extrude(poly([(q(20), -q(22)), (q(60), 0), (q(20), q(22))]), 1.5)), mt, [RZ(a) @ T(rr, 0, XR + od / 2 - .5) @ RZ(90) for a in np.arange(29, 360, 36)])
        k = 0 if nm == 'warm' else 1; P = PORT.coolant_stator[k]; p0 = (M @ np.r_[P[0], 1])[:3]; d = M[:3, :3] @ np.array(P[1], float); al = -45.4 if k == 0 else -52.0; tgt = pol(rr, al, XR + od / 2 - q(1)); p0 = p0 + d; e1 = p0 + d * q(22.2)
        pth = bends([e1, p0 + d * q(230), pol(rr, al, p0[2] - q(330)), tgt], q(150)); A.add('main_pipe_' + nm, pipe(pth, od, q(3), r=0), 'stainless', why='from the nacelle main to the ring', how='bends 1 d, welded')
        A.add('main_port_flange_' + nm, flange(q(285), od, q(22), 8, q(240), q(22), 1, 22.5), 'stainless', aim(p0, d), why='face, gasket and bolts agreed with `cooling`')
        A.add('main_weld', torus(od + 2, q(8), 40), 'weld', [aim(e1 + d * q(2), d), aim(tgt + [0, 0, 1], (0, 0, 1))]); ends_.append((p0 + d * q(68), d))
    (a, da), (b, db) = ends_; g_ = b - a; g_ -= (g_ @ da) * da; D_ = float(np.linalg.norm(g_)); u = g_ / D_
    for c, sgn in ((a, -1), (a + g_, 1)): A.add('main_support', pclamp(round(od, 1), round(D_ / 2, 2)), 'galvanised', aim(c, da, up=np.cross(da, sgn * u)), why='ties the two mains to one another, so neither can swing')
def _hx(af, h): return Manifold.extrude(CrossSection.circle(af / math.sqrt(3), 6), h)


def fans(A):
    D = q(560)
    where = [RZ(BAYS[i]) @ T(RFAN, 0, FACE) for i in FAN_D] + [RZ(BAYS[i]) @ T(RFAN, 0, XP0) @ UP for i in FAN_U]
    cas = join(lathe([(D / 2, -q(60)), (D / 2 + q(4), -q(60)), (D / 2 + q(4), 0), (D / 2 + q(85), 0), (D / 2 + q(85), q(6)), (D / 2 + q(4), q(6)), (D / 2 + q(4), q(190)), (D / 2 + q(34), q(190)), (D / 2 + q(34), q(195)), (D / 2, q(195))], 48))
    cas = cas - cyl(q(17), q(120), 0, n=10).rotate((-90, 0, 0)).translate((0, D / 2 - q(40), q(150)))
    A.add('fan_casing', cas, 'galvanised', where, why='twenty small fans: 1.5 m3/s each, the loss of one does not stop the machine (calculated 30 m3/s in all)', how='spun sheet with flange')
    A.add('fan_casing_bolt', hexb(12, 0), 'bolt_zinc', [w @ b @ T(0, 0, q(6)) for w in where for b in polar(12, D / 2 + q(60), start=15)], how=WS)
    bl = []
    for i in range(9):
        a = np.linspace(q(75), D / 2 - q(6), 5); s = []
        for r in a: t = math.radians(62 - 30 * (r - q(75)) / (D / 2)); c = q(95) * (1 - .25 * (r / D)); s.append([(r, -c / 2 * math.sin(t), -c / 2 * math.cos(t)), (r, c / 2 * math.sin(t), c / 2 * math.cos(t))])
        bl.append(join([hull(*[np.array(p) + np.array(o) for p in s[k] + s[k + 1] for o in ((0, q(2), 0), (0, -q(2), 0))]) for k in range(4)]).rotate((0, 0, 40 * i)))
    A.add('fan_impeller', join(lathe([(0, -q(50)), (q(60), -q(50)), (q(80), -q(36)), (q(82), q(45)), (0, q(45))], 32), *bl).translate((0, 0, q(20))), 'aluminium', where, how='cast blades, set at 28 degrees, balanced')
    A.add('fan_motor', join(cyl(q(150), q(190), q(8), n=32).translate((0, 0, q(72))), cyl(q(28), q(20), 0, n=12).translate((0, 0, q(65.2))), cyl(q(166), q(40), q(10), n=32).translate((0, 0, q(250))), *[blk(q(70), q(88), -q(1.5), q(1.5), q(90), q(245)).rotate((0, 0, 15 * i)) for i in range(24)], blk(-q(130), -q(70), -q(45), q(45), q(110), q(200), q(5))), 'paint_blue', each(where, RZ(-90)), why='2.2 kW, on the converter side of the fan so it is cooled by the air', how='aluminium housing')
    A.add('fan_strut', join([blk(q(88.2), D / 2 - .1, -q(3), q(3), q(150), q(185), 1).rotate((0, 0, 45 + 90 * i)) for i in range(4)]), 'galvanised', where)
    A.add('fan_guard', many([hoop(d, q(5), 24, 360, 4) for d in np.linspace(q(190), D + q(40), 7)] + [blk(q(92), D / 2 + q(24), -q(2.5), q(2.5), -q(7), -q(3)).rotate((0, 0, 60 * i)) for i in range(6)]).translate((0, 0, q(201))), 'bolt_zinc', where, why='keeps fingers out')
    A.add('fan_gland', gl(q(14)) - cyl(q(14.2), q(60), 0, n=8).translate((0, 0, -q(20))), 'plastic_black', each(where, T(0, q(130), q(150)) @ RX(-90)) + each(where, T(0, D / 2 + q(4), q(150)) @ RX(-90)))
    # return air openings: dust filter boxes
    fw = [RZ(BAYS[i]) @ T(RFAN, 0, FACE) for i in FILT_D if i not in (JB, HP)] + [RZ(BAYS[i]) @ T(RFAN, 0, XP0) @ UP for i in FILT_U]; S_ = q(620)
    A.add('filter_box', join(Manifold.extrude(rect(S_, S_) - rect(S_ - q(6), S_ - q(6)), q(150)), Manifold.extrude(rect(S_ + q(60), S_ + q(60)) - rect(S_ - q(6), S_ - q(6)), q(4)), Manifold.extrude(rect(S_, S_) - rect(S_ - q(60), S_ - q(60)), q(4)).translate((0, 0, q(146)))), 'galvanised', fw, why='keeps brake dust and salt out of the winding')
    z_ = q(50); n = 28; zig = [(-S_ / 2 + q(6) + (S_ - q(12)) * i / (2 * n), z_ + (q(80) if i % 2 else 0)) for i in range(2 * n + 1)]
    A.add('filter_cassette', Manifold.extrude(poly(zig + [(x, z + q(3)) for x, z in zig[::-1]]), S_ - q(14)).rotate((90, 0, 0)).translate((0, (S_ - q(14)) / 2, 0)), 'filter_paper', fw, how='pleated, class M5')
    A.add('filter_grid', many([blk(-S_ / 2 + q(28), S_ / 2 - q(28), y - 1.5, y + 1.5, q(147), q(150)) for y in np.linspace(-q(260), q(260), 12)] + [blk(x - 1.5, x + 1.5, -S_ / 2 + q(28), S_ / 2 - q(28), q(143), q(146.5)) for x in np.linspace(-q(260), q(260), 12)]), 'stainless', fw)
    A.add('filter_latch', join(blk(-q(12), q(12), -q(6), q(6), q(30), q(110)), blk(-q(8), q(8), -q(16), -q(5), q(96), q(134))), 'stainless', [w @ RZ(a) @ T(x, -S_ / 2 - q(6), 0) for w in fw for a in (0, 90, 180, 270) for x in (-q(200), q(200))])
    A.add('filter_box_bolt', hexb(10, 0), 'bolt_zinc', [w @ RZ(a) @ T(x, S_ / 2 + q(16), q(4)) for w in fw for a in (0, 90, 180, 270) for x in (-q(240), 0, q(240))])


# ---------------------------------------------------------------- rotor brakes and barring gear
DZ0, DZ1 = G.brake_disc_x; DM, DR = (DZ0 + DZ1) / 2, G.brake_disc_r[0]; BOT = DR - q(190); DN = DZ1 + q(150); UP0 = DZ0 - q(88)
RO = (q(4068), q(4102)); ZO = FACE + q(35)                       # the two oil rings, between and under the water mains (a)
def caliper_parts(w, bolts=()):
    """caliper over the inner edge of the disc: downwind half, upwind half, bridge. The upwind half is thin: there are only 100 mm between disc and stack"""
    top = DR + q(100); o = CrossSection.hull_points([(BOT, -w / 2), (BOT, w / 2), (DR + q(20), w / 2), (top, w / 2 - q(50)), (top, -w / 2 + q(50)), (DR + q(20), -w / 2)]); h = CrossSection.batch_boolean([CrossSection.circle(q(15.2), 14).translate(b) for b in bolts], OpType.Add) if bolts else CrossSection()
    br = CrossSection.square((DR - q(30) - BOT, w)).translate((BOT, -w / 2)); e = lambda p, z0, z1: Manifold.extrude(p - h, z1 - z0).translate((0, 0, z0)); return e(o, DZ1 + q(24), DN), e(o, UP0, DZ0 - q(24)), e(br, DZ0 - q(24), DZ1 + q(24))
def lock_lines(A):
    """two tubes from the oil panel through the drum to the valve blocks of the rotor lock on the upwind plate (webs 72 and 288)"""
    P = RZ(BAYS[HP]); d = q(14); up = FACES[1]; nut_ = lambda h=q(16): _hx(q(24), h) - cyl(d + .4, q(60), 0, n=8).translate((0, 0, -q(10)))
    for r, y in zip(LR, LY):
        x = math.sqrt(r * r - y * y); A.add('rotor_lock_line', pipe([(RFAN + q(100.2), y, FACE + q(70)), (RFAN + q(230), y, FACE + q(70)), (RFAN + q(230), y, XP0 + q(420)), (x, y, XP0 + q(250)), (x, y, XP0 - q(1))], d, r=q(42), n=8), 'stainless', P, why='oil for the two pins of the rotor lock', how='cold drawn tube 14 x 2, through the drum')
        A.add('lock_line_nut', nut_(), 'bolt_zinc', [P @ T(RFAN + q(230), y, FACE + q(8.2)), P @ T(x, y, XP0 + PT + .2), P @ T(RFAN + q(100.2), y, FACE + q(70)) @ RY(90)])
        s_ = 1 if r == LR[0] else -1; e = math.degrees(q(25) / r) * s_; a0, a1 = 72 + e, 288 - e; k = 60; ring_ = [pol(r, -a, LZ) for a in np.linspace(a0, a1, k)]
        en = lambda a, y_: (RZ(-a) @ np.r_[q(2540.2), y_, LZ, 1])[:3]
        pts = np.array([en(72, -q(25) * s_)] + ring_[:1] + ring_[1:-1] + ring_[-1:] + [en(288, q(25) * s_)]); A.add('rotor_lock_ring_line', pipe(bends(pts, [q(45)] + [0] * (k - 2) + [q(45)], 4), d, r=0, n=8), 'stainless', up)
        A.add('lock_line_nut', nut_(q(18)), 'bolt_zinc', [up @ RZ(-72) @ T(q(2540.4), -q(25) * s_, LZ) @ RY(90), up @ RZ(-288) @ T(q(2540.4), q(25) * s_, LZ) @ RY(90)])
        A.add('lock_line_tee', join(box(q(26), q(26), q(26), 2), cyl(q(20), q(17), 1, n=10).translate((0, 0, -q(29.6)))) - cyl(d + .4, q(60), 0, n=8).rotate((90, 0, 0)).translate((0, q(30), 0)), 'bolt_zinc', up @ RZ(-BAYS[HP] - math.degrees(math.asin(y / r))) @ T(r, 0, LZ))
        ca = [a + (.25 if s_ > 0 else -.25) for a in np.arange(77, 288, 9)]; A.add('lock_line_clip', pclip(d, LZ, q(14)), 'galvanised', [up @ aim(pol(r, -a, LZ), pol(1, -a + 90, 0), up=pol(1, -a, 0)) for a in ca if abs(a - 225) > 2.5] + [up @ RZ(-a) @ T(x_ + (q(16) if s_ > 0 else 0), y_, LZ) @ aim((0, 0, 0), (1, 0, 0), up=(0, -1, 0)) for a, y_ in ((72, -q(25) * s_), (288, q(25) * s_)) for x_ in np.arange(q(2750), q(3850), q(350))])
def brakes(A):
    w = q(400); at = [SEG[i] for i in CAL]; f = FACE; b1 = q(4632); tb = [(BOT + q(38), y) for y in (-q(150), -q(75), q(75), q(150))] + [(BOT + q(110), y) for y in (-q(165), q(165))]
    d, u, m = caliper_parts(w, tb); cx = [(DR + q(35), s * q(92)) for s in (1, -1)]; top = DR + q(100)
    A.add('brake_caliper_downwind_half', join(d, *[cyl(q(136), q(34), q(6), n=40).translate((x, y, DN - q(2))) for x, y in cx]), 'paint_yellow', at, why='holds the rotor while people work on it', how='spheroidal iron, bored'); A.add('brake_caliper_upwind_half', u, 'paint_yellow', at); A.add('brake_caliper_bridge', m, 'machined', at)
    pad = Manifold.extrude(CrossSection.hull_points([(DR + q(4), -q(165)), (DR + q(4), q(165)), (DR + q(70), q(165)), (DR + q(94), q(130)), (DR + q(94), -q(130)), (DR + q(70), -q(165))]), q(14))
    A.add('brake_pad', pad, 'bronze', [a @ T(0, 0, z) for a in at for z in (DZ0 - q(15), DZ1 + q(1))], how='sintered bronze lining on a steel back'); A.add('brake_pad_back', pad.scale((1, 1, 8 / 14)), 'steel_plate', [a @ T(0, 0, z) for a in at for z in (DZ0 - q(23.5), DZ1 + q(15.2))])
    A.add('brake_piston_cover', join(cyl(q(112), q(14), q(4), n=32), _hx(q(46), q(14)).translate((0, 0, q(12)))), 'machined', [a @ T(x, y, DN + q(32)) for a in at for x, y in cx]); A.add('brake_piston_screw', hexb(8, 0), 'bolt_black', [a @ T(x, y, DN + q(46)) @ b for a in at for x, y in cx for b in polar(6, q(44), start=30)])
    A.add('brake_caliper_bolt', hexb(30, q(230)), 'bolt_black', [a @ T(x, y, DN) for a in at for x, y in tb], why='clamps the two halves over the bridge'); A.add('brake_bolt_paint', stripe(30), 'marking_red', [a @ T(x, y, DN) for a in at for x, y in tb])
    # bracket: two cheeks, saddle and foot plate on the drum; stays under the connection rings
    fb = [(x, y) for x in (q(4368), q(4478), q(4588)) for y in (-q(170), q(170))]
    A.add('brake_bracket_cheek', rz([(q(4330), f + q(30)), (q(4330), f + q(150)), (q(4470), DN - q(10)), (BOT - q(34), DN - q(10)), (BOT - q(34), f + q(195)), (b1, f + q(195)), (b1, f + q(30))], q(30)), 'cast_paint_white', [a @ T(0, y, 0) for a in at for y in (-q(115), q(115))], how='30 mm plate, welded')
    A.add('brake_bracket_foot', cut(blk(q(4330), b1, -q(202), q(202), f, f + q(30), 2), at_all(cyl(q(31), q(60), 0, n=14), [T(x, y, f - 10) for x, y in fb])), 'cast_paint_white', at)
    A.add('brake_bracket_saddle', blk(BOT - q(34), BOT, -q(200), q(200), UP0 + q(10), DN, 2), 'machined', at); A.add('brake_bracket_rib', blk(q(4400), q(4440), -q(99.8), q(99.8), f + q(30), f + q(260)), 'cast_paint_white', at)
    for y in (-q(115), q(115)): A.add('brake_bracket_seam', bead([(q(4336), y - q(17), f + q(33)), (q(4626), y - q(17), f + q(33))], q(10), 18), 'weld', at); A.add('brake_bracket_seam', bead([(q(4336), y + q(17), f + q(33)), (q(4626), y + q(17), f + q(33))], q(10), 18), 'weld', at)
    A.add('brake_foot_bolt', hexb(30, q(29)), 'bolt_black', [a @ T(x, y, f + q(30)) for a in at for x, y in fb]); A.add('brake_foot_paint', stripe(30), 'marking_red', [a @ T(x, y, f + q(30)) for a in at for x, y in fb])
    A.add('brake_hose_fitting', elbow_fitting(q(16)), 'bolt_zinc', [a @ T(x, y, DN + q(58)) @ RZ(180) for a in at for x, y in cx]); A.add('brake_bleed_screw', join(_hx(q(14), q(8)), cyl(q(8), q(20), 1, n=10)), 'brass', [a @ T(BOT + q(170), y, DN) for a in at for y in (-q(22), q(22))])
    A.add('brake_wear_switch', join(box(q(50), q(34), q(60), 3, True), gl(q(10)).translate((0, 0, q(60)))), 'plastic_yellow', [a @ T(BOT + q(90), 0, DN) for a in at])
    # oil: two rings, a tee and a hose at every caliper piston
    ang = np.arange(144) * 2.5
    for nm, r in zip(('pressure', 'return'), RO): A.add('brake_oil_ring_' + nm, pipe(np.array([pol(r, a, ZO) for a in ang]), q(18), closed=True, n=8), 'stainless', how='cold drawn tube, bent on site'); A.add('brake_oil_clip', pclip(q(18), q(35)), 'galvanised', [aim(pol(r, a, ZO), pol(1, a + 90, 0), up=pol(1, a, 0)) for i in range(20) for a in ((18 * i - 3.6, 18 * i + 4.4) if r < q(4080) else (18 * i - 4.3, 18 * i + 5.1))])
    tee = join(box(q(32), q(32), q(32), 2), cyl(q(26), q(56), 1, n=10).rotate((90, 0, 0)).translate((0, q(28), 0)), cyl(q(24), q(18), 1, n=10).translate((0, 0, q(14)))) - cyl(q(18.4), q(80), 0, n=8).rotate((90, 0, 0)).translate((0, q(40), 0))
    for i in CAL:
        a = SP * i
        for (x, y), r in zip(cx, RO):
            s = 1 if y > 0 else -1; Q = pol(r, a + s * 1.6, ZO + q(32)); E_ = (RZ(a) @ np.r_[x - q(31.5), y, DN + q(85.2), 1])[:3]; er = pol(1, a, 0)
            A.add('brake_oil_tee', tee, 'bolt_zinc', RZ(a + s * 1.6) @ T(r, 0, ZO)); A.add('brake_hose', hose([Q] + [(RZ(a) @ np.r_[x_, s * y_, z_, 1])[:3] for x_, y_, z_ in ((r, q(116), FACE + q(190)), (r + q(20), q(128), FACE + q(300)), (q(4240), q(170), FACE + q(430)), (q(4430), q(172), DN + q(50)), (q(4590), q(125), DN + q(96)), (q(4690), q(94), DN + q(88)))] + [E_], q(20), 34), 'hose_black')
    # oil panel over one closed fan opening
    M = np.linalg.inv(F.SHAFTZ) @ F.NAC; p0 = (M @ np.r_[PORT.hyd_rotor_lock[0], 1])[:3]; dr = M[:3, :3] @ np.array(PORT.hyd_rotor_lock[1], float); P = RZ(BAYS[HP]) @ T(RFAN, 0, FACE)
    with A.inside(P):
        A.add('brake_oil_panel', plate(q(660), q(680), q(8), [(q(230), y, q(22)) for y in LY], r=q(12)), 'galvanised', why='shuts a fan opening and carries the oil gear of the rotor brake'); A.add('brake_oil_panel_bolt', hexb(12, 0), 'bolt_zinc', [T(x, y, q(8)) for x in (-q(310), 0, q(310)) for y in (-q(320), q(320))], how=WS)
        A.add('brake_valve_block', box(q(200), q(270), q(110), 4, True), 'aluminium', T(0, 0, q(8)), why='opens and shuts the six calipers and feeds the rotor lock', how='milled from the solid')
        vx = [(x, y) for x in (-q(50), q(50)) for y in (-q(85), 0, q(85))]; A.add('valve_stem', join(cyl(q(40), q(24), 2, n=20), cyl(q(20), q(76), 1, n=14).translate((0, 0, q(20)))), 'bolt_zinc', [T(x, y, q(118)) for x, y in vx]); A.add('valve_coil', join(box(q(50), q(50), q(48), 4, True), blk(-q(14), q(14), q(24), q(48), q(8), q(38), 2)) - cyl(q(20.4), q(90), 0, n=14).translate((0, 0, -q(10))), 'plastic_black', [T(x, y, q(143)) for x, y in vx]); A.add('valve_coil_nut', join(_hx(q(24), q(8))), 'plastic_blue', [T(x, y, q(214)) for x, y in vx])
        ac = lathe([(0, 0), (q(24), 0), (q(24), q(30)), (q(38), q(38)), (q(57), q(70)), (q(57), q(330)), (q(38), q(366)), (q(14), q(376)), (q(14), q(396)), (0, q(396))], 28)
        A.add('brake_accumulator', ac, 'paint_red', [T(-q(200), s * q(245), q(80)) @ RY(90) for s in (1, -1)], why='shuts the brake when the power is gone'); A.add('accumulator_clamp', pclamp(q(114), q(72), q(30)), 'galvanised', [T(x, s * q(245), q(80)) @ RY(90) @ RZ(180) for s in (1, -1) for x in (-q(80), q(90))])
        A.add('oil_filter', join(cyl(q(80), q(150), q(8), n=24), _hx(q(60), q(20)).translate((0, 0, q(148)))), 'paint_dark', T(-q(230), 0, q(8)), how='bought, 10 micron')
        A.add('valve_block_manometer', join(cyl(q(63), q(28), 3, n=28), cyl(q(12), q(24), 1, n=10).translate((0, 0, -q(23)))), 'stainless', [T(q(210), y, q(31)) for y in (-q(60), q(60))]); A.add('manometer_face', cyl(q(54), 1, 0, n=28), 'label_white', [T(q(210), y, q(59)) for y in (-q(60), q(60))])
        y = -q(100); r = RO[0]; A.add('panel_oil_pipe', pipe([(q(100.2), y, q(70)), (q(160), y, q(70)), (q(270), y, q(35)), (math.sqrt(r * r - y * y) - RFAN - q(16.5), y, q(35))], q(18), r=q(40), n=8), 'stainless'); A.add('brake_oil_tee', tee, 'bolt_zinc', T(-RFAN, 0, 0) @ RZ(math.degrees(math.asin(y / r))) @ T(r, 0, q(35)))
        y = -q(36); r = RO[1]; k_ = 40; e = np.array([math.sqrt(r * r - y * y) - RFAN, y, q(35)]); dv = np.array([-math.cos(math.radians(k_)), 0, math.sin(math.radians(k_))]); A.add('brake_oil_tee', tee, 'bolt_zinc', T(-RFAN, 0, 0) @ RZ(math.degrees(math.asin(y / r))) @ T(r, 0, q(35)) @ RY(-90 + k_), why='turned up, so its pipe passes over the pressure ring')
        A.add('panel_oil_pipe', pipe([(q(100.2), y, q(70)), (q(180), y, q(70)), (q(300), y, q(60)), (q(455), y, q(60)), e + dv * q(60), e + dv * q(32.3)], q(18), r=q(26), n=8), 'stainless')
        iv = np.linalg.inv(P); a_ = (iv @ np.r_[p0, 1])[:3]; dl = iv[:3, :3] @ dr
        yn = iv[:3, :3] @ M[:3, 1]
        for y in (-q(40), q(40)):
            s0 = a_ + yn * (q(30) * (1 if (yn[1] * y) > 0 else -1)) + dl * q(12); e_ = np.array([-q(100), y * 1.6, q(62)]); A.add('hydraulic_supply_hose', hose([s0 + dl * q(44), s0 + dl * q(260), (s0 + e_) / 2 + [q(-60), 0, -q(150)], e_ + [-q(170), 0, q(30)], e_ - [q(24.2), 0, 0]], q(25), 34), 'hose_black', why='from the port of the hydraulic unit'); A.add('hydraulic_port_nut', join(_hx(q(41), q(30)), cyl(q(30), q(43.5), 2, n=16)), 'bolt_zinc', [aim(s0, dl), aim(e_ - [0, 0, 0], (-1, 0, 0)) @ np.diag([.6, .6, .55, 1])])
    lock_lines(A)
    # barring gear: a small caliper that walks on the disc, pushed by two cylinders
    w = q(150); d, u, m = caliper_parts(w); ab = [SEG[i] for i in BAR]; sh = BOT - q(84); zr = (DM - q(50), DM + q(110)); rr_ = BOT - q(45); ze = DN + q(50); rods = [(rr_, z) for z in zr]
    A.add('barring_caliper', join(d, u, m, cyl(q(110), q(20), q(5), n=32).translate((DR + q(35), 0, DN - q(1)))), 'paint_orange', ab, why='grips the disc and walks: turns the rotor 1.4 degrees a stroke to bring the next blade down (calculated)', how='bought'); A.add('barring_pad', Manifold.extrude(sector(DR + q(4), DR + q(92), -.85, .85), q(22)), 'bronze', [a @ T(0, 0, z) for a in ab for z in (DZ0 - q(23.5), DZ1 + q(1))])
    ho = lambda r, z, D: cyl(D, q(1200), 0, n=20).rotate((90, 0, 0)).translate((r, q(600), z))
    A.add('barring_guide_rail', many([cyl(q(50), q(446), 3, n=20).rotate((90, 0, 0)).translate((r, q(223), z)) for r, z in rods]), 'ground', ab); A.add('barring_shoe', cut(blk(sh, BOT, -w / 2, w / 2, DM - q(90), DM + q(150), 4), [ho(r, z, q(50.4)) for r, z in rods]), 'machined', ab)
    pl = cut(rz([(q(4330), f + q(20)), (q(4330), f + q(170)), (q(4470), ze + q(60)), (BOT + q(110), ze + q(60)), (BOT + q(110), DN + q(5)), (BOT - q(5), DN + q(5)), (BOT - q(5), DM - q(120)), (b1, f + q(195)), (b1, f + q(20))], q(40)), [ho(r, z, q(50.4)) for r, z in rods], ho(BOT + q(50), ze, q(41)))
    A.add('barring_bracket', join(pl.translate((0, q(185), 0)), pl.translate((0, -q(185), 0)), blk(q(4330), b1, -q(206), q(206), f, f + q(21)), blk(q(4330), q(4360), -q(170), q(170), f + q(15), f + q(150))), 'cast_paint_white', ab, how='welded'); A.add('barring_foot_bolt', hexb(24, 0), 'bolt_black', [a @ T(x, y, f + q(21)) for a in ab for x in (q(4380), q(4480), q(4580)) for y in (-q(134), q(134))], how=WS)
    A.add('barring_cylinder', join(cyl(q(84), q(190), 3, n=24), ring(q(110), q(80), q(18), 1, n=24), cyl(q(30), q(26), 2, n=12).rotate((90, 0, 0)).translate((0, -q(38), q(40))), cyl(q(30), q(26), 2, n=12).rotate((90, 0, 0)).translate((0, -q(38), q(150)))), 'paint_dark', [a @ T(BOT + q(50), s * q(205.2), ze) @ RX(-90 * s) for a in ab for s in (1, -1)]); A.add('barring_rod', cyl(q(40), q(166.8), 2, n=20), 'ground', [a @ T(BOT + q(50), s * q(38.2), ze) @ RX(-90 * s) for a in ab for s in (1, -1)]); A.add('barring_yoke', blk(BOT + q(12), BOT + q(88), -q(38), q(38), DN, DN + q(95), 4), 'machined', ab)


# ---------------------------------------------------------------- power cables and terminal boxes
def power(A):
    M = np.linalg.inv(F.SHAFTZ) @ F.NAC; W, Hh, Dp = q(740), q(600), q(430); XC = (q(190), 0, -q(190)); ZW = (-q(291), -q(151)); YP = (-q(200), -q(60))       # columns U V W; depth where the winding's cable comes down; height of the row the converter's cable comes in at: inner and outer system
    bolt12 = join(hexb(12, q(19)), hexb(12, 0).rotate((180, 0, 0)).translate((0, 0, -q(19)))); hole12 = lambda *at: [mv(cyl(q(13.6), q(60), 0, n=12), T(0, 0, -q(30))).transform(np.asarray(a)[:3, :4]) for a in at]
    for b, P in enumerate(PORT.gen_power):
        B_ = M @ T(*P[0]) @ RY(90) @ RZ(90)                       # x = nacelle y (left), y = up, z = the port's way out
        sysm = BOXSYS[b]
        with A.inside(B_):
            sh = q(3); G_ = [T(x, Hh / 2, z) @ RX(-90) for z in ZW for x in XC]; gp = [(x, y) for y in YP for x in XC]
            shell = Manifold.extrude(rect(W, Hh, q(12)) - rect(W - 2 * sh, Hh - 2 * sh, q(9)), Dp - q(6)).translate((0, 0, -Dp)); back = blk(-W / 2 + 1, W / 2 - 1, -Hh / 2 + 1, Hh / 2 - 1, -Dp, -Dp + sh); fl_ = Manifold.extrude(rect(W - 4, Hh - 4, q(10)) - rect(W - q(50), Hh - q(50)), q(3)).translate((0, 0, -q(9.2)))
            front = cut(Manifold.extrude(rect(W, Hh, q(12)), q(6)).translate((0, 0, -q(6))), at_all(cyl(q(66), 40, 0, n=20).translate((0, 0, -20)), [T(x, y, 0) for x, y in gp]), blk(-W / 2 + q(70), W / 2 - q(70), q(60), Hh / 2 - q(40), -50, 50))
            A.add('terminal_box_body', cut(join(shell, back, fl_), at_all(cyl(q(68), 60, 0, n=20).translate((0, 0, -30)), G_)), 'paint_grey', why='where the winding ends and the converter cable begins', how='3 mm sheet, folded and welded'); A.add('terminal_box_front', front, 'aluminium', why='not magnetic, or the single cables would heat it')
            A.add('terminal_box_window', blk(-W / 2 + q(55), W / 2 - q(55), q(45), Hh / 2 - q(25), .1, q(6)), 'polycarbonate', why='to see the lugs with a thermal camera'); A.add('terminal_box_screw', hexb(8, 0), 'bolt_zinc', [T(x, y, q(6)) for x in np.linspace(-W / 2 + q(65), W / 2 - q(65), 6) for y in (q(53), Hh / 2 - q(33))] + [T(s * (W / 2 - q(12)), y, 0) for s in (1, -1) for y in np.linspace(-Hh / 2 + q(25), Hh / 2 - q(25), 5)] + [T(x, -Hh / 2 + q(12), 0) for x in np.linspace(-W / 2 + q(90), W / 2 - q(90), 4)])
            A.add('cable_gland_62', gland(q(62)) - cyl(q(62.8), q(300), 0, n=20).translate((0, 0, -q(50))), 'brass', [T(x, y, 0) for x, y in gp] + G_)
            for k, (zw, yp) in enumerate(zip(ZW, YP)):
                f_ = zw - q(22); yb = yp - q(22); leg = f_ + (q(70) if k == 0 else q(63))
                bar = join(blk(-q(20), q(20), yb - q(10), q(170), f_ - q(10), f_), blk(-q(20), q(20), yb - q(10), yb, f_ - q(10), leg)); zh = (f_ + q(20), f_ + q(48))
                bar = cut(bar, hole12(T(0, q(110), f_), T(0, q(138), f_), *[T(0, yb, z) @ RX(90) for z in zh])); A.add('terminal_bar', bar, 'copper_tinned', [T(x, 0, 0) for x in XC], why='takes one phase of one system from the winding cable to the converter cable', how='bent flat copper 40 x 10, tinned')
                A.add('terminal_bar_bolt', bolt12, 'bolt_zinc', [T(x, y, f_ + q(9)) for x in XC for y in (q(110), q(138))] + [T(x, yb + q(9), z) @ RX(-90) for x in XC for z in zh])
                sy = (q(30), -q(130)) if k == 0 else (q(30),); zs = f_ - q(10)
                A.add('terminal_bushing', lathe([(0, 0), (q(26), 0), (q(26), q(8)), (q(18), q(12)), (q(18), q(18)), (q(27), q(23)), (q(18), q(29)), (q(18), q(35)), (q(27), q(40)), (q(18), q(46)), (q(22), q(52)), (q(22), q(60)), (0, q(60))], 20), 'porcelain', [T(x, y, zs - q(60)) for x in XC for y in sy], why='holds the bar away from the box, 3.3 kV class')
                A.add('terminal_bushing_rail', blk(-W / 2 + q(3.1), W / 2 - q(3.1), -q(30), q(30), zs - q(72), zs - q(60), 1), 'galvanised', [T(0, y, 0) for y in sy], how='welded to the side walls')
                lug_ = cut(join(blk(-q(20), q(20), q(95), q(164), 0, q(9), 2), cyl(q(44), q(79.5), 3, n=20).rotate((-90, 0, 0)).translate((0, q(160), q(22.2)))), hole12(T(0, q(110), 0), T(0, q(138), 0))); A.add('box_cable_lug', lug_, 'copper_tinned', [T(x, 0, f_ + .1) for x in XC])
                for x, nm in zip(XC, 'UVW'): A.add('terminal_mark', text(f'{sysm[k] + 1}{nm}', q(18 if k == 0 else 24), 1), 'plastic_black', T(x, -q(130) if k == 0 else q(18), .1))
            A.add('terminal_warning_label', Manifold.extrude(poly([(-q(45), -q(36)), (q(45), -q(36)), (0, q(42))]), 1), 'label_yellow', T(q(306), -q(66), .1))
            for n_, s_, m_ in data_plate(['GENERATOR A01', '3.3 kV  15 MW', 'TERMINAL BOX %d' % (b + 1)], q(98), q(64)): A.add(n_, s_, m_, T(-q(304), -q(66), .1))
            A.add('terminal_box_eye', join(torus(q(44), q(12), 16), cyl(q(20), q(16), 1, n=12).rotate((90, 0, 0)).translate((0, -q(22), 0))), 'bolt_zinc', [T(sx * (W / 2 - q(40)), Hh / 2 + q(37.8), z) for sx in (1, -1) for z in (-Dp + q(50), -q(50))], why='to lift the box')
            A.add('terminal_box_head_plate', blk(-q(260), q(260), -q(230), q(230), -Dp - q(14), -Dp - .1), 'galvanised'); A.add('box_earth_strap', join(rz(ribbon([(0, 0), (q(40), 0), (q(90), q(40)), (q(150), q(40)), (q(190), 0), (q(230), 0)], q(4)), q(30)).translate((0, 0, q(3))), *[hexb(12, 0).translate((x, 0, q(4))) for x in (q(16), q(214))]), 'copper_tinned', T(W / 2, -q(180), -Dp + q(60)) @ RY(90) @ RZ(90))
        # pedestal over a web
        aw, rc = ((54, q(3175)), (72, q(3465)))[b]; n = B_[:3, 2]; pt = (B_ @ np.r_[0, 0, -Dp - q(14.1), 1])[:3]; t_ = lambda s_: mv(s_, RZ(aw)).trim_by_plane(tuple(-n), float(-n @ pt)); zt_ = FACE + q(14)
        ch = join(*[blk(rc - q(215), rc + q(215), y - q(8), y + q(8), zt_, zt_ + q(900)) for y in (-q(88), q(88))], blk(rc - q(8), rc + q(8), -q(82), q(82), zt_, zt_ + q(900))) - blk(rc - q(120), rc - q(40), -q(200), q(200), zt_ + q(90), zt_ + q(230), 20) - blk(rc + q(40), rc + q(120), -q(200), q(200), zt_ + q(90), zt_ + q(230), 20)
        A.add('terminal_box_pedestal', t_(ch), 'cast_paint_white', why='stands on a web, stiff enough for twelve heavy cables', how='16 mm plate, welded'); A.add('terminal_pedestal_foot', blk(rc - q(240), rc + q(240), -q(140), q(140), FACE, zt_, 2), 'cast_paint_white', RZ(aw)); A.add('terminal_pedestal_bolt', hexb(16, 0), 'bolt_zinc', [RZ(aw) @ T(rc + x, y, zt_) for x in (-q(215), -q(72), q(72), q(215)) for y in (-q(118), q(118))], how=WS)
        # six cables from the risers to the box
        for si, s in enumerate(sysm):
            for p in range(3):
                th, x = riser_at(s, p); g_ = B_ @ G_[3 * si + p]
                A.add('phase_cable_lug', cut(join(blk(-q(22), q(26), -q(20), q(20), .1, q(9), 2), cyl(q(44), q(90), 3, n=20).rotate((0, -90, 0)).translate((-q(20), 0, q(22.2)))), mv(cyl(q(17), 60, 0, n=12), T(0, 0, -20))), 'copper_tinned', RZ(th) @ T(q(4632), 0, x)); A.add('phase_lug_bolt', join(hexb(16, q(19)), hexb(16, 0).rotate((180, 0, 0)).translate((0, 0, -q(19.2)))), 'bolt_zinc', RZ(th) @ T(q(4632), 0, x + q(9)))
                A.add('phase_cable', pipe(cable_path(th, x, g_[:3, 3], g_[:3, 2], p, CABV[b][si]), q(62), r=0, n=16), 'cable_black', why='3.3 kV single core 400 mm2, two paths of one phase')
BOXSYS = ((1, 2), (3, 0))                                        # which systems a box takes: inner bars, outer bars
def riser_at(s, p): return 18 * FIRST[s] - 8.4 - 1.25 * (3 - p), RINGX[s] + q(20)
CABV = (((4380, 0, 300, 330, -150, 4100, 2, 360, 20, 0, .5), (4380, 0, 300, 330, -100, 4100, 2, 360, 20, 0, .5)),) * 2
def cable_path(th, x, ge, gd, p, u, n=44):
    """from the riser's lug, over the water mains, down into the gland. u: shape numbers found by a search for the widest gaps (/tmp tool, not kept)"""
    k = p - 1; a = pol(u[0], th + u[1] + k * u[9], FACE + u[2]); m1 = pol(u[5], th + u[6] + k * u[10], FACE + u[7]); m2 = ge + gd * u[3] + [0, 0, u[4]]; z = x + q(22.2)
    return spline([pol(q(4521.5), th, z), pol(q(4505), th, z + 1), pol(q(4480), th, z + u[8]), a, m1, m2, ge + gd * q(130), ge + gd * q(75), ge + gd * q(35), ge, ge - gd * q(59.5)], n)


# ---------------------------------------------------------------- probes, heaters, ladder, trays
PBY = q(112)                                                     # the probe boxes stand beside the middle of the bay, out of the way of the phase cables
def details(A):
    z0, z1 = XP0 + PT, XP1 - PT; zmid = (z0 + z1) / 2
    ps = [-7.5, -4.5, -1.5, 1.5, 4.5, 7.5]
    A.add('winding_probe', join(cyl(q(6), q(14), 1, n=8).translate((R1 - q(20), 0, X1 + q(54))), blk(R1 - q(27), R1 - q(13), -q(4), q(4), X1 + q(40), X1 + q(56), 1)), 'stainless', [s @ RZ(a) for s in SEG for a in ps] if False else [s @ RZ(a) for s in SEG for a in (-7.5, 1.5, 7.5)], why='platinum probe between two coil sides')
    A.add('probe_box', join(box(q(120), q(200), q(80), 4, True), *[gl(q(9)).rotate((0, 90, 0)).translate((q(60) - .5, y, q(40))) for y in (-q(70), -q(35), 0, q(35), q(70))]), 'plastic_grey', [f_ @ RZ(a) @ T(q(4390), PBY, 0) for f_ in FACES for a in BAYS]); A.add('probe_box_lid_screw', Manifold.extrude(CrossSection.circle(q(6), 8), q(3)), 'stainless', [f_ @ RZ(a) @ T(q(4390) + x, y + PBY, q(80)) for f_ in FACES for a in BAYS for x in (-q(48), q(48)) for y in (-q(88), q(88))])
    A.add('space_heater', join(*[pipe([(q(3950), -q(350), zz), (q(3950), q(350), zz)], q(16), r=0, n=6) for zz in (-q(40), q(40))], *[cyl(q(60), 2, 0, n=6).rotate((90, 0, 0)).translate((q(3950), y, zz)) for zz in (-q(40), q(40)) for y in np.arange(-q(330), q(331), q(60))], blk(q(3910), q(3990), q(350), q(430), -q(80), q(120), 4), blk(q(3910), q(3990), -q(360), -q(350), -q(60), q(120), 1)), 'stainless', [RZ(BAYS[i]) @ T(0, 0, z1 - q(120)) for i in range(0, 20, 2)], why='keeps the winding dry when the machine stands still')
    # floor in the lower rooms and rungs on the webs
    for a, x, y, w_ in ((171, 4235, 673, 760), (189, 4235, -673, 760), (153, 3790, 1750, 560), (207, 3790, -1750, 560)):
        P_ = T(-q(x), q(y), (z0 + z1) / 2); A.add('bay_grating', grating(1500, w_), 'galvanised', P_ @ RY(90) @ RX(0), why='floor of the lower rooms'); A.add('grating_bearer', angle(z1 - z0 - .4, 50, 5).rotate((0, 0, 0)), 'galvanised', [P_ @ RY(90) @ T(0, s * (w_ / 2 - 60) - 25, -80.2) for s in (1, -1)], how='from plate to plate')
    A.add('web_rung', join(pipe(bends([(0, 0, 0), (0, q(150), 0), (q(0), q(150), q(400)), (0, 0, q(400))], q(50), 3), q(28), r=0, n=6)), 'paint_yellow', [SEG[i] @ T(r, q(10) * (1 if i < 10 else -1), (z0 + z1) / 2 - q(680)) @ (np.eye(4) if i < 10 else np.diag([1., -1, 1, 1])) for i in range(1, 20) if i != 10 for r in np.arange(q(2350), q(4300), q(280))], why='climbing inside the drum')
    A.add('bay_lamp', join(box(q(90), q(70), q(600), 6)), 'lamp', [RZ(a) @ T(q(2275), 0, (z0 + z1) / 2) for a in BAYS]); A.add('bay_lamp_base', join(box(q(29.6), q(96), q(660), 4)), 'plastic_grey', [RZ(a) @ T(q(2215.1), 0, (z0 + z1) / 2) for a in BAYS])
    # condensate tray under the lower coolers, with drain
    A.add('drip_tray', join(arc(q(4742), q(4745), -7.2, 7.2, z0 + q(60), z1 - q(60), 8), *[arc(q(4715), q(4745), s * 7.2 - .03, s * 7.2 + .03, z0 + q(60), z1 - q(60), 1) for s in (1, -1)], *[arc(q(4715), q(4745), -7.2, 7.2, z - 1.5, z + 1.5, 8) for z in (z0 + q(60), z1 - q(60))], *[arc(q(4744), RIM - .1, a_ - .35, a_ + .35, z - q(20), z + q(20), 1) for a_ in (-6, 6) for z in (zmid - q(600), zmid + q(600))]), 'stainless', [RZ(a) for a in BAYS if 120 < a < 240], why='catches condensate and leaks')
    trays(A)
    covers(A)
    cabinet(A)
    small_things(A)


def lead_details(A, zl):
    """combs under the rim for the leads, end stops of the segments"""
    zc = X1 - q(44); cb = Manifold.extrude(sector(q(4808), RIM - .3, 4.2, 8.62, 6) - CrossSection.batch_boolean([rect(q(10), q(24)).translate((q(4822), 0)).rotate(d) for d in DROP[6:]], OpType.Add), q(16)).translate((0, 0, zc))
    A.add('lead_comb', cb, 'laminate', SEG, why='keeps the leads off the rim edge and from rattling', how='milled glass laminate, two halves')
    A.add('lead_comb', cb.mirror((0, 1, 0)), 'laminate', SEG)
    A.add('lead_comb_screw', hexb(8, 0), 'bolt_zinc', [s @ RZ(k * v_) @ T(q(4829), 0, zc + q(16)) for s in SEG for k in (1, -1) for v_ in (4.9, 6.38, 7.87)])
    st = blk(RIM + q(4), G.stator_yoke_ri - q(3), -q(45), q(45), 0, q(17), 2); at = [s @ RZ(a) for s in SEG for a in DOVE]; E_ = [T(0, 0, X1 - q(20)), T(0, 0, X0 + q(20)) @ UP]
    A.add('segment_stop', st, 'machined', [a @ e for e in E_ for a in at], why='stops the segment sliding out along its dovetails'); A.add('segment_stop_bolt', hexb(12, 0), 'bolt_black', [a @ e @ T((RIM + G.stator_yoke_ri) / 2, y, q(17)) for e in E_ for a in at for y in (-q(24), q(24))])
    A.add('gap_sensor', join(blk(R1 - q(60), G.stator_r - q(2), -q(9), q(9), X1 + q(11.5), X1 + q(19)), blk(R1 - q(20), G.stator_r - q(3), -q(7), q(7), X1 + q(19), X1 + q(24))), 'plastic_blue', [TOOTH[i] for i in range(7, 240, 30)], why='measures the 10 mm air gap at eight places while the machine runs')


# ---------------------------------------------------------------- cables of fans, probes and heaters
FACES = [T(0, 0, FACE), T(0, 0, XP0) @ UP]                       # both plates, z pointing away from the drum
TR0, TR1, TW, TZ = q(2420), q(3690), q(120), q(58)                # radial trays: from, to, width, height over the plate (a)
LANE = ('fan_supply_cable', 'air_probe_cable', 'heater_control_cable', 'heater_cable', 'winding_probe_cable')
YK = (-q(42), -q(22), -q(5), q(13), q(34)); DK = (q(14), q(12), q(10), q(16), q(12)); MK = ('cable_black', 'cable_grey', 'cable_blue', 'cable_black', 'cable_grey'); RK = [q(2276 + 14.6 * k) for k in range(5)]
def tray_run(k): z = TZ + q(8.3) + DK[k] / 2; return z, [(TR0 + q(150), YK[k], z), (TR0 - q(20), YK[k] * .9, z + q(20)), (RK[k], YK[k] * .7, z + q(20)), (RK[k], YK[k] * .7 + q(110), z + q(20))]
def trays(A):
    w, zt = TW, TZ; web = [(0, i) for i in range(20) if i not in NOTRAY] + [(1, i) for i in range(20) if i not in NOTRAY_U]; place = lambda fi: RZ(SP * fi[1]) @ FACES[fi[0]]; at = [place(x) for x in web]
    A.add('cable_tray_radial', join([blk(TR0, TR1, s * w / 2 - 1, s * w / 2 + 1, zt, zt + q(40)) for s in (1, -1)] + [blk(r - q(12), r + q(12), -w / 2 + .5, w / 2 - .5, zt, zt + q(8)) for r in np.linspace(TR0 + q(40), TR1 - q(40), 7)]), 'galvanised', at, why='along the webs, out of the way of the manways')
    br = join(blk(-q(20), q(20), -q(50), q(50), 0, q(4)), blk(-q(20), q(20), -q(4), 0, 0, zt - .2), blk(-q(20), q(20), -q(56), q(56), zt - q(4), zt - .2)); ab = [m @ T(r, 0, 0) for m in at for r in np.linspace(TR0 + q(40), TR1 - q(40), 4)]
    A.add('tray_bracket', br, 'galvanised', ab); A.add('tray_bracket_bolt', hexb(10, 0), 'bolt_zinc', [m @ T(0, y, q(4)) for m in ab for y in (-q(32), q(32))], how=WS)
    gen = [place(x) for x in web if not (x[0] == 0 and x[1] in (15, 16))]; pp = lambda pts, k, r=q(60): pipe(bends(pts, r, 4), DK[k], r=0, n=8); bay = lambda sg, r, y, z: (RZ(9 * sg) @ np.r_[r, y, z, 1])[:3]
    # fan: motor, out through the casing, over to the tray of the next web, down to the basket. The fan's bay lies at -9 degrees seen from its tray
    D = q(560); z, tail = tray_run(0); g = lambda x, y, z: bay(-1, RFAN + x, y, z); fw = [place((0, (i + 1) % 20)) for i in FAN_D] + [place((1, j)) for j in FAN_U]
    A.add('fan_supply_cable', pp([g(0, q(146), q(150)), g(0, D / 2 + q(60), q(150)), g(-q(50), q(430), q(135)), (q(3480), YK[0], z + q(30)), (q(3330), YK[0], z)] + tail, 0, q(70)), MK[0], fw)
    # air probe, from the same side
    z, tail = tray_run(1); A.add('air_probe_cable', pp([bay(-1, q(3990), q(311.5), q(20)), bay(-1, q(3985), q(350), q(20)), bay(-1, q(3930), q(420), q(8)), (q(3800), -q(76), q(8)), (q(3715), YK[1], z + q(2)), (q(3600), YK[1], z)] + tail, 1, q(26)), MK[1], gen)
    # heaters stand inside the drum: their cables come through the plate
    for k, r in ((2, q(3772)), (3, q(3738))): z, tail = tray_run(k); A.add(LANE[k], pp([(r, YK[k], q(24)), (r, YK[k], z + q(2)), (q(3640), YK[k], z)] + tail, k, q(26)), MK[k], gen); A.add('plate_gland', gl(DK[k]) - cyl(DK[k] + .4, q(60), 0, n=8).translate((0, 0, -q(20))), 'brass', [m @ T(r, YK[k], 0) for m in gen], why='lets the heater cable through the drum plate')
    # winding probes, from the box in the bay at +9 degrees
    z, tail = tray_run(4); A.add('winding_probe_cable', pp([bay(1, q(4352), PBY - q(118), q(30)), bay(1, q(4345), PBY - q(170), q(26)), bay(1, q(4310), PBY - q(270), q(8)), (q(4060), q(184), q(8)), (q(3870), q(98), q(8)), (q(3760), q(52), q(10)), (q(3690), YK[4], z + q(3)), (q(3600), YK[4], z)] + tail, 4), MK[4], gen)
    A.add('probe_box_gland', gl(q(12)) - cyl(q(12.4), q(60), 0, n=8).translate((0, 0, -q(20))), 'plastic_black', [f_ @ RZ(a) @ T(q(4352), PBY - q(100), q(30)) @ RX(90) for f_ in FACES for a in BAYS])
    A.add('cable_tie_strip', blk(-q(2), q(2), -q(53), q(45), zt + q(25), zt + q(27)), 'plastic_black', [m @ T(r, 0, 0) for m in at for r in np.arange(q(2640), q(3300), q(200))])
    # basket round the tube with the collected cables; upwind it leaves room for the rotor lock
    bk = lambda a: join(arc(q(2262), q(2352), 0, a, zt + q(2), zt + q(5), int(a / 3)), arc(q(2261), q(2263), 0, a, zt + q(2), zt + q(40), int(a / 3)), arc(q(2351), q(2353), 0, a, zt + q(2), zt + q(18), int(a / 3)))
    A.add('cable_basket_ring', bk(89.6), 'galvanised', [FACES[0] @ RZ(90 * i) for i in range(4)]); A.add('cable_basket_ring', bk(57.4), 'galvanised', [FACES[1] @ RZ(a) for a in (-57.6, .2, 122.4, 180.2)])
    A.add('basket_foot', join(blk(q(2268), q(2326), -q(3), q(3), 0, zt + q(1.8)), blk(q(2268), q(2326), -q(3), q(37), 0, q(5))), 'galvanised', [FACES[0] @ RZ(a) for a in BAYS] + [FACES[1] @ RZ(a) for a in BAYS if min(a % 180, 180 - a % 180) < 56])
    for k in range(5):
        for n_, dg, fs in ((72, 360, [FACES[0]]), (24, 115, [FACES[1] @ RZ(a) for a in (-57.5, 122.5)])): A.add('collecting_cable', hoop(2 * RK[k], DK[k], n_, dg).translate((0, 0, zt + q(5.4) + DK[k] / 2)), MK[k], fs)
    # the two trays beside the marshalling cabinet carry its cables; the fan next to web 15 keeps its own
    P = RZ(BAYS[JB]) @ T(RFAN, 0, FACE)
    for j, sg in ((15, -1), (16, 1)):
        L = np.linalg.inv(place((0, j))) @ P
        for k in range(5):
            y = (q(180) - q(90) * k) if sg < 0 else (-q(180) + q(90) * k); G = P @ T(y, sg * q(350), q(150)) @ RX(-90 * sg); A.add('cabinet_gland', gl(DK[k]) - cyl(DK[k] + .4, q(60), 0, n=8).translate((0, 0, -q(20))), 'plastic_black', G)
            if j == 15 and k == 0: continue
            z, tail = tray_run(k); s_ = [(L @ np.r_[y - dx, sg * q(t), zz, 1])[:3] for t, dx, zz in ((364, 0, q(150)), (410, 0, q(148)), (450, q(20), q(128)))]; r_ = s_[-1][0]
            A.add('cabinet_cable', pp(s_ + [(r_ - q(110), YK[k], zt + q(52)), (max(r_ - q(300), q(2700)), YK[k], z)] + tail, k, q(50)), MK[k], place((0, j)))


OPEN = (6, 9, 10, 13, 18)                                        # rooms whose manway stands open
def covers(A):
    """manways: closed by covers with a window, because the fans need a closed drum; five stand open"""
    ov = CrossSection.hull_points([(x + q(300) * math.cos(t), q(300) * math.sin(t)) for x in (-q(125), q(125)) for t in np.arange(24) * pi / 12]); wn = CrossSection.circle(q(130), 20)
    op = OPEN; cl = [RZ(BAYS[i]) @ FACES[0] @ T(RMAN, 0, q(25)) for i in range(20) if i not in op] + [RZ(a) @ FACES[1] @ T(RMAN, 0, q(25)) for a in BAYS]; sw = [RZ(BAYS[i]) @ FACES[0] @ T(RMAN, q(300), q(26)) @ RX(-98) @ T(0, -q(300), -q(6)) for i in op]
    lid = join(Manifold.extrude(ov - wn, q(6)), blk(-q(385), -q(180), -q(3), q(3), q(5), q(28)), blk(q(180), q(385), -q(3), q(3), q(5), q(28))); every = cl + sw
    A.add('manway_cover', lid, 'paint_white', every, why='shuts the drum so that the fans pull through the coolers', how='6 mm plate with ribs'); A.add('manway_window', Manifold.extrude(CrossSection.circle(q(150), 20), q(8)).translate((0, 0, q(6))), 'polycarbonate', every); A.add('manway_window_ring', Manifold.extrude(CrossSection.circle(q(160), 20) - CrossSection.circle(q(128), 20), q(4)).translate((0, 0, q(14))), 'galvanised', every); A.add('manway_window_screw', hexb(8, 0), 'bolt_zinc', [m @ b for m in every for b in polar(8, q(145), q(18))])
    A.add('manway_gasket', Manifold.extrude(ov.offset(-q(20), JoinType.Round, 2, 24) - ov.offset(-q(38), JoinType.Round, 2, 24), q(5)).translate((0, 0, -q(5))), 'rubber', every)
    A.add('manway_hinge', join(blk(-q(40), q(40), q(264), q(306), q(6), q(12)), mv(cyl(q(16), q(90), 0, n=10), T(-q(45), q(306), q(10)) @ RY(90)), blk(-q(40), q(40), q(306), q(336), q(2), q(8)), blk(-q(40), q(40), q(330), q(338), -q(24.8), q(8))), 'stainless', [m @ T(x, 0, 0) for m in cl for x in (-q(110), q(110))])
    A.add('manway_clamp', join(cyl(q(22), q(26), 0, n=8).translate((0, 0, q(6))), blk(-q(10), q(10), -q(34), q(34), q(32), q(42)), blk(-q(12), q(12), -q(44), q(20), q(6.2), q(12))), 'bolt_zinc', [m @ T(x, y, 0) @ RZ(a) for m in cl for x, y, a in ((-q(125), -q(284), 0), (0, -q(284), 0), (q(125), -q(284), 0), (q(326), -q(201), 45), (-q(326), -q(201), -45))])
    A.add('manway_handle', pipe(bends([(0, 0, 0), (0, 0, q(50)), (q(130), 0, q(50)), (q(130), 0, 0)], q(18), 2), q(14), r=0, n=6), 'stainless', [m @ T(x, -q(210), q(5)) for m in every for x in (-q(270), q(140))])


def cabinet(A):
    """marshalling cabinet of the stator over one closed fan opening, door open"""
    W, H_, D_ = q(700), q(640), q(260)
    with A.inside(RZ(BAYS[JB]) @ T(RFAN, 0, FACE) @ RZ(90)):
        A.add('marshalling_cabinet', join(Manifold.extrude(rect(W, H_, q(6)) - rect(W - 4, H_ - 4, q(4)), D_), blk(-W / 2 + 1, W / 2 - 1, -H_ / 2 + 1, H_ / 2 - 1, 0, 3), Manifold.extrude(rect(W - 3, H_ - 3) - rect(W - q(50), H_ - q(50)), 2).translate((0, 0, D_ - 2))), 'paint_grey', why='all probe, heater, fan and brake wires of the stator meet here')
        dr = RY(-105); hp = T(W / 2 + q(12), 0, D_ + q(6)); door = join(blk(-W, 0, -H_ / 2, H_ / 2, 0, 2), Manifold.extrude(rect(W, H_) - rect(W - 4, H_ - 4), q(22)).translate((-W / 2, 0, -q(22)))); hp = hp @ RY(105)
        A.add('cabinet_door', door, 'paint_grey', hp); A.add('cabinet_door_lock', join(cyl(q(30), q(16), 2, n=16), blk(-q(5), q(5), -q(45), q(20), q(14), q(24), 1)), 'plastic_black', [hp @ T(-W + q(30), y, 2) for y in (-q(200), q(200))]); A.add('cabinet_hinge', cyl(q(12), q(60), 1, n=12).rotate((90, 0, 0)), 'stainless', [T(W / 2 + q(6.1), y + q(30), D_ + q(1)) for y in (-q(250), 0, q(250))])
        A.add('cabinet_drawing_pocket', join(blk(-W + q(120), -q(120), -q(120), q(110), -q(24), -q(21)), blk(-W + q(120), -q(120), -q(123), -q(120), -q(24), .1)), 'plastic_grey', hp); A.add('cabinet_mounting_plate', join(blk(-W / 2 + q(35), W / 2 - q(35), -H_ / 2 + q(28), H_ / 2 - q(28), q(20), q(23)), *[cyl(q(16), q(18), 0, n=10).translate((x, y, 3)) for x in (-q(300), q(300)) for y in (-q(280), q(280))]), 'galvanised')
        ys = (q(202), q(68), -q(68), -q(202)); A.add('din_rail', join(blk(-q(270), q(270), -q(17), q(17), 0, 2), *[blk(-q(270), q(270), s * q(17) - 1, s * q(17) + 1, 0, q(7)) for s in (1, -1)]), 'galvanised', [T(0, y, q(23)) for y in ys])
        A.add('wire_duct', join(blk(-q(280), q(280), -q(15), q(15), 0, 2), *[blk(-q(280) + i * q(14), -q(280) + i * q(14) + q(8), s * q(15) - 1, s * q(15) + 1, 1, q(55)) for i in range(40) for s in (1, -1)], blk(-q(280), q(280), -q(17), q(17), q(55), q(57))), 'plastic_grey', [T(0, y, q(23)) for y in (q(268), q(135), 0, -q(135), -q(268))])
        A.add('terminal_block', join(blk(-q(2.6), q(2.6), -q(24), q(24), q(6), q(46)), blk(-q(2.6), q(2.6), -q(12), q(12), q(46), q(54))), 'plastic_grey', [T(-q(240) + i * q(6), y, q(23)) for y in ys[2:] for i in range(70)]); A.add('terminal_block_earth', blk(-q(3), q(3), -q(25), q(25), q(6), q(50)), 'plastic_yellow', [T(q(190) + i * q(7), y, q(23)) for y in ys[2:] for i in range(6)])
        A.add('fan_contactor', join(blk(-q(22), q(22), -q(40), q(40), q(6), q(80), 2), blk(-q(18), q(18), -q(24), q(24), q(80), q(92), 2)), 'plastic_black', [T(-q(240) + i * q(48), ys[0], q(23)) for i in range(10)]); A.add('motor_breaker', join(blk(-q(22), q(22), -q(44), q(44), q(6), q(70), 2), cyl(q(20), q(12), 2, n=12).translate((0, 0, q(69)))), 'plastic_white', [T(-q(240) + i * q(48), ys[1], q(23)) for i in range(10)])
        for k in range(9): x = -q(230) + k * q(52); A.add('cabinet_wire_bundle', cable([(x, q(247.6), q(56)), (x, q(247), q(88)), (x, q(243), q(107)), (x, q(224), q(106.3))], q(6), 8), ('cable_blue', 'cable_black', 'cable_grey')[k % 3])


def small_things(A):
    z0, z1 = XP0 + PT, XP1 - PT; zm = (z0 + z1) / 2
    # sheet that shuts the gap round a cooler
    r = q(4662); hw = r * math.tan(math.radians(9)) - q(12); L_ = q(1368); sh = Manifold.extrude(rect(z1 - z0 - 4, 2 * hw) - rect(L_, q(1144)), 3).rotate((0, 90, 0)).translate((r, 0, zm))
    at = [RZ(a) for a in BAYS]; A.add('air_baffle', sh, 'galvanised', at, why='makes all the air go through the fins'); A.add('air_baffle_screw', hexb(8, 0), 'bolt_zinc', [m @ T(r, s * q(650), z) @ RY(-90) for m in at for s in (1, -1) for z in np.linspace(z0 + q(120), z1 - q(120), 5)])
    A.add('baffle_angle', join(*[angle(z1 - z0 - 10, q(40), q(4)).rotate((0, 90, 0)).rotate((0, 0, 0 if s > 0 else 0)).translate((r - q(42), s * (hw - q(29)) - q(20), zm)) for s in (1, -1)]), 'galvanised', at)
    A.add('air_probe', join(_hx(q(24), q(12)), cyl(q(22), q(38), 2, n=12)), 'stainless', [f_ @ m @ T(q(3990), q(300), 0) for f_ in FACES for m in at], why='temperature of the air behind each cooler')
    # braided earth straps over the joints of the pipes and from drum to flange
    br = lambda l, h, w: rz(ribbon([(-l / 2, 0), (-l * .3, 0), (-l * .12, h), (l * .12, h), (l * .3, 0), (l / 2, 0)], q(4)), w).translate((0, 0, q(3)))
    A.add('earth_strap', join(br(q(230), q(26), q(26)), *[hexb(12, 0).translate((s * q(98), 0, q(4))) for s in (1, -1)]), 'copper_tinned', [RZ(a) @ T(q(4480), q(235), FACE) for a in range(9, 360, 36)] + [RZ(4.5 + 45 * i) @ T(RT + q(3), 0, FACE + q(190)) @ RY(90) for i in range(8)], why='one earth for the whole drum', how='tinned copper braid')
    # vents, drains, thermometers on the mains
    od = q(168.3)
    for a, nm in ((0, 'vent'), (180, 'drain')):
        for rr in (R_W, R_C): A.add('ring_main_' + nm, join(cyl(q(26.9), q(70), 1, n=16), cyl(q(44), q(46), q(6), n=16).translate((0, 0, q(50))), _hx(q(36), q(16)).translate((0, 0, q(94))), blk(-q(8), q(100), -q(8), q(8), q(70), q(76), 1)), 'brass', RZ(a + 1.6) @ T(rr, 0, XR + od / 2 - 1), why='air out at the top' if a == 0 else 'water out at the bottom')
    A.add('ring_main_thermometer', join(cyl(q(14), q(60), 1, n=12), _hx(q(27), q(14)).translate((0, 0, q(8))), cyl(q(80), q(22), 3, n=28).rotate((0, 0, 0)).translate((0, 0, q(58)))), 'stainless', [RZ(a) @ T(rr, 0, XR + od / 2 - 1) for a in (-29, 151) for rr in (R_W, R_C)]); A.add('ring_main_thermometer_face', cyl(q(68), 1, 0, n=28), 'label_white', [RZ(a) @ T(rr, 0, XR + od / 2 + q(79)) for a in (-29, 151) for rr in (R_W, R_C)])
    A.add('grab_handle', pipe(bends([(0, 0, 0), (0, 0, q(70)), (q(300), 0, q(70)), (q(300), 0, 0)], q(26), 2), q(22), r=0, n=8), 'paint_yellow', [RZ(BAYS[i]) @ T(q(2660), -q(345), FACE) for i in OPEN])
    A.add('smoke_detector', join(cyl(q(100), q(20), 3, n=24), cyl(q(70), q(40), 8, n=24)), 'plastic_white', [RZ(BAYS[i]) @ T(q(3905), 0, XP1 - PT) @ UP for i in range(1, 20, 4)])
    A.add('drum_lamp', join(box(q(500), q(70), q(60), 5, True)), 'lamp', [RZ(a) @ T(q(4480), 0, FACE + q(30)) @ RZ(90) for a in (0, 72, 108, 180, 252, 288, 306)]) if False else None
    for a, l in ((9 + 18 * 1, ['STATOR A01', '240 SLOTS  200 POLES', '15 MW']), (9 + 18 * 13, ['STATOR FRAME', 'S355  STRESS RELIEVED', 'LIFT AT 4 LUGS ONLY'])): [A.add(n_, s_, m_, RZ(a) @ T(q(3990), q(0), FACE) @ RZ(-90)) for n_, s_, m_ in data_plate(l, 180, 90)] if False else [A.add(n_, s_, m_, RZ(a) @ T(q(4390), -q(235), FACE) @ RZ(-90)) for n_, s_, m_ in data_plate(l, 220, 120)]


def build():
    A = Asm('stator', F.SHAFTZ)
    for f in (segments, coils, lacing, connections, frame, coolers, fans, brakes, power, details): f(A)
    return A


if __name__ == '__main__':
    import time
    t = time.time(); A = Asm('stator', F.SHAFTZ); tot = 0
    for f in (segments, coils, lacing, connections, frame, coolers, fans, brakes, power, details):
        n = len(A.parts); f(A); P = A.parts[n:]; tr = sum(p['solid'].num_tri() * len(p['at']) for p in P); tot += tr; print(f'{f.__name__:12} {sum(len(p["at"]) for p in P):6} pieces {tr:9} tri {time.time() - t:6.1f} s')
    print(A.pieces(), 'pieces', A.kinds(), 'kinds', tot, 'triangles')
    for p in sorted(A.parts, key=lambda p: -p['solid'].num_tri() * len(p['at']))[:int(sys.argv[1]) if len(sys.argv) > 1 else 16]: print(f"  {p['name']:32} {p['solid'].num_tri():6} x {len(p['at']):5} = {p['solid'].num_tri() * len(p['at']):8}")
