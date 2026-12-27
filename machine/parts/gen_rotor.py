"""Generator rotor: the outer ring with 200 poles, its box front, the brake disc and everything screwed to them.
Frame SHAFTZ: z along the shaft (downwind +), x up, y to the right when you look downwind.
(a) = size assumed here, (c) = calculated here, anything else is read from layout.py.
"""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent)); from kit import *; from layout import *

# ------------------------------------------------------------------ numbers
P = G.poles; PIT = 360 / P
Rb, Ro, Ri = G.magnet_ro, G.rotor_ro, G.magnet_ri                      # rim bore, rim outside, face of the magnets
ZE = G.rotor_open_end_x; ZR1 = ZE - q(12)                              # end of the rotor; the rim's turned end face lies 12 back, room for the tooth band (a)
ZH = MB.shaft_flange_x[1]                                              # back of the shaft flange = joint face
BF = ZH - G.rotor_front_x[0]                                           # depth of the box at the shaft, 430
ZB1 = ZH; ZB0 = ZH - q(28)                                             # back plate 28
D0, D1, TF = BF, q(150), q(22)                                         # box depth at the shaft and at the rim, front plate 22
Rc0, Rc1 = MB.shaft_flange_od / 2 + q(5), MB.shaft_flange_od / 2 + q(75)   # collar of the hub ring round the shaft flange (a)
Rp = MB.rotor_bcd / 2
HO = q(88)                                                             # height of the ribs outside the rim: 7 mm less than the cover stands out (a)
RO = Ro + HO
COAT = .8                                                              # paint, drawn a little thick (a)
NW = 20                                                                # webs, as in the layout note
SKEW = 360 / 1200                                                      # (c) 200 poles and 240 slots cog 1200 times a turn: a skew of one such step, 0.3 degrees, takes it out
NB = 12; LB = G.stack / NB                                             # 12 blocks of 180.8 in each pole
NA = 60                                                                # axial ribs round the rim (a)
RING_Z = [ZH - D1 + q(18) + i * (G.x1 + q(12) - (ZH - D1 + q(18))) / 3 for i in range(4)]   # four ring ribs outside (a)

STEP = q(22)                                                           # the neck of the hub casting passes here: round the shaft the plate steps back so that 20 mm stay free (30 at cables and hands)
def zf(r): return max(ZH - D0 + (D0 - D1) * (r - Rc1) / (Ro - Rc1), ZH - D0 + STEP)     # outer face of the front plate: flat to RK, then a shallow cone
def pl(a, r, z): return RZ(a) @ T(r, 0, z)                             # x outwards, y round, z downwind
SL = (D0 - D1) / (Ro - Rc1); RK = Rc1 + STEP / SL
def cone(a, r, lift=0):
    """a place on the wind side of the front plate: z out of the plate (upwind), x outwards"""
    sl = SL if r > RK else 0; n = np.array([sl, 0, -1.]) / math.hypot(sl, 1); x = np.array([1., 0, sl]) / math.hypot(sl, 1); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, np.cross(n, x), n, [r, 0, zf(r)]; return RZ(a) @ m @ T(0, 0, lift)
def aft(a, r, z): return pl(a, r, z)                                   # z towards somebody who stands downwind
def outw(a, r, z): return pl(a, r, z) @ RY(90)                         # z out of the rim, x upwind
def skew_at(z): return SKEW * (z - G.centre_x) / G.stack

def sector(r0, r1, a0, a1, n=24):
    a = np.radians(np.linspace(a0, a1, n + 1)); return poly(np.r_[np.c_[r1 * np.cos(a), r1 * np.sin(a)], np.c_[r0 * np.cos(a[::-1]), r0 * np.sin(a[::-1])]])
def hx(d, l=10, wash=True):
    """plain hex screw, washer on z=0: about 130 triangles"""
    af, h, D = BOLT[d][1], BOLT[d][2], BOLT[d][3]; w = max(1.5, .16 * d); r = af / math.sqrt(3)
    head = Manifold.extrude(CrossSection.circle(r, 6), h * .82).translate((0, 0, w)); top = Manifold.extrude(CrossSection.circle(r, 6), h * .18, scale_top=(.86, .86)).translate((0, 0, w + h * .82))
    return join(head, top, Manifold.extrude(CrossSection.circle(D / 2, 12), w), Manifold.extrude(CrossSection.circle(d / 2, 8), l + .5).translate((0, 0, -l)))
def csk(d, h):
    """countersunk socket screw, seen from its head only: head face at z=0, body below"""
    return Manifold.extrude(CrossSection.circle(d, 14), h).translate((0, 0, -h)) - Manifold.extrude(CrossSection.circle(d * .5, 6), h).translate((0, 0, -h * .7))
def capscrew(d, l):
    return join(Manifold.extrude(CrossSection.circle(.75 * d, 16), d) - Manifold.extrude(CrossSection.circle(.45 * d, 6), d).translate((0, 0, .45 * d)), Manifold.extrude(CrossSection.circle(d / 2, 10), l + .5).translate((0, 0, -l)))
def sorted_ccw(p): p = np.array(p, float); a = .5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]); return p if a > 0 else p[::-1]
def bead(path, leg, step, k=6):
    """weld bead with ripples, few triangles"""
    p = np.asarray(path, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; m = max(4, int(s[-1] / step)); u = np.linspace(0, s[-1], m + 1); w = np.c_[[np.interp(u, s, p[:, i]) for i in range(3)]].T; closed = np.linalg.norm(p[0] - p[-1]) < 1; w = w[:-1] if closed else w
    a = np.arange(k) * 2 * pi / k; return sweep(np.c_[np.cos(a), np.sin(a)] * leg * .62, w, scale=1 + .12 * np.where(np.arange(len(w)) % 2, 1, -1), closed=closed)
def bead_ring(r, z, leg, m=480):
    a = np.linspace(0, 2 * pi, 361); return bead(np.c_[r * np.cos(a), r * np.sin(a), 0 * a + z], leg, 2 * pi * r / m)


# ------------------------------------------------------------------ rim
def pole_profile():
    """bore with 200 flat seats, 11 deep, for the pole carriers"""
    cw = q(138) / 2; o = []
    for i in range(P):
        for r, y in ((Rb, -cw), (Rb + q(11), -cw), (Rb + q(11), cw), (Rb, cw)): a = math.radians(i * PIT); o.append((r * math.cos(a) - y * math.sin(a), r * math.sin(a) + y * math.cos(a)))
    return CrossSection.non_zero(np.array(o))
def rim(A):
    z0 = ZB0; L = ZR1 - z0; zs = G.x0 - q(20)
    body = Manifold.extrude(CrossSection.circle(Ro, 360), L).translate((0, 0, z0)); bore = Manifold.extrude(CrossSection.circle(Rb, 400), L + 2).translate((0, 0, z0 - 1)); h = ZR1 + 2 - zs
    seats = Manifold.extrude(pole_profile(), h, 2, SKEW * h / G.stack).rotate((0, 0, skew_at(zs))).translate((0, 0, zs))
    sz = [ZB0 + q(17), RING_Z[1] + q(95), RING_Z[2] + q(95)]; rm_ = (Ro + Rb) / 2 + q(6); vee = [lathe([(Ro + 1, z - q(15)), (Ro + 1, z + q(15)), (rm_, z + q(3)), (Rb + q(11.2), z + q(13)), (Rb + q(11.2), z - q(13)), (rm_, z - q(3))], 360) for z in sz]
    A.add('rim_seam_metal', [v ^ body for v in vee], 'weld', why='double V through the whole plate, seen where the rim is cut', how='submerged arc from both sides, ground flush inside, ultrasonic test')
    A.add('rotor_rim', cut(body - bore - seats, vee, at_all(cyl(24.6, q(200), 0, n=12), [outw(a, Rb - q(20), G.brake_disc_x[0] - ZRB) for a in RIMB])), 'steel_plate', why='carries the flux from pole to pole and the pull of 200 magnet rows; stiff enough to keep a 10 mm gap', how='three courses of 127 mm plate, rolled, butt welded, annealed, bore and seats milled on a carousel')
    A.add('rim_topcoat', lathe([(Ro, RING_Z[0]), (Ro + COAT, RING_Z[0]), (Ro + COAT, ZR1 - 1), (Ro, ZR1 - 1)], 360), 'paint_white', why='the rim stands in salt wind', how='zinc, two coats of epoxy, one of polyurethane')
    A.add('rim_bore_coat', lathe([(Rb, ZB1), (Rb, zs - q(6)), (Rb - COAT, zs - q(7)), (Rb - COAT, ZB1)], 360), 'paint_grey', why='paint ends in a masked edge 6 mm before the milled seats')
    # box closing ring in front of the rim, with drain and dust slots beside every web
    cr = lathe([(Ro - q(40), zf(Ro - q(40)) + TF), (Ro, zf(Ro) + TF), (Ro, ZB0), (Ro - q(40), ZB0)], 360); sl = [mv(extrude(slot(q(90), q(18), 6), q(80)).rotate((0, 0, 90)).translate((0, 0, -q(60))), outw(i * 18 + s * 3.0, Ro, ZH - D1 + q(60))) for i in range(NW) for s in (1, -1)]
    A.add('box_closing_ring', cut(cr, sl), 'paint_white', why='closes the box at the rim', how='40 mm plate, rolled, welded to rim and plates')
    # seams
    A.add('rim_front_seam', bead_ring(Ro + 1, ZB0 + q(17), q(16)), 'weld', how='submerged arc, X seam')
    for z in (RING_Z[1] + q(95), RING_Z[2] + q(95)): A.add('rim_course_seam', bead_ring(Ro + 1, z, q(16)), 'weld', how='submerged arc, three courses')
    for c, (a, b) in enumerate(((ZB0, RING_Z[1] + q(95)), (RING_Z[1] + q(95), RING_Z[2] + q(95)), (RING_Z[2] + q(95), ZR1))): A.add('rim_long_seam', bead([(0, 0, a), (0, 0, b)], q(16), q(22)), 'weld', [pl(c * 41 + 3 + k * 120, Ro + 1, 0) for k in range(3)], how='plates of 11 m, three to a course, seams staggered')
    A.add('back_plate_seam', bead_ring(Rb - q(4), ZB1 + q(4), q(16)), 'weld')
    ribs_outside(A); bore_front(A); probes(A)

LUGS = [27, 93, 207, 273]                                              # azimuths of the lifting pockets (a)
RUNGS = [a for a in range(NA) if 12 <= a <= 18 or 42 <= a <= 48]
PROBE = [6, 21, 36, 51]                                                # pockets with a junction box for the magnet thermometers (a)
def ribs_outside(A):
    t = q(25); air = CrossSection.batch_boolean([slot(q(300), q(46), 6).rotate(90).translate((Ro + q(50), 0)).rotate(i * 6 + 3) for i in range(NA)], OpType.Add)
    HA = q(60); rl = Manifold.extrude(CrossSection.circle(Ro + HA, 360) - CrossSection.circle(Ro, 360) - CrossSection.batch_boolean([slot(q(300), q(24), 6).rotate(90).translate((Ro + q(34), 0)).rotate(i * 6 + 3) for i in range(NA)], OpType.Add), t).translate((0, 0, -t / 2)); A.add('rim_ring_rib_aft', rl, 'paint_white', T(0, 0, RING_Z[3]), why='28 lower than the others: the collar of the cover reaches over it')
    rg = Manifold.extrude(CrossSection.circle(RO, 360) - CrossSection.circle(Ro, 360) - air, t).translate((0, 0, -t / 2))
    A.add('rim_ring_rib', rg, 'paint_white', [T(0, 0, z) for z in RING_Z[:3]], why='keeps the rim round against the pull of the magnets; slots let the wind run along the fins', how='25 mm plate, flame cut in six pieces, welded')
    for s in (1, -1): A.add('ring_rib_seam', bead_ring(Ro + 2, s * (t / 2 + 2), q(9), 420), 'weld', [T(0, 0, z) for z in RING_Z])
    L = RING_Z[1] - RING_Z[0] - t; sn = q(22); H = HO - q(4)
    at = [pl(i * 6, Ro, RING_Z[k] + t / 2) for k in range(3) for i in range(NA)]
    for nm, ats, hh, x0 in (('rim_axial_rib', at[:2 * NA], H, L - 3), ('rim_axial_rib_aft', at[2 * NA:], HA - q(4), L - q(160))):
        pr = poly([(0, sn), (sn, 0), (L - sn, 0), (L, sn), (L, hh - 3), (L - 3, hh), (x0, H), (3, H), (0, H - 3)]) - circle(q(36), 12).translate((q(110), H * .55)) - circle(q(36), 12).translate((L - q(150), H * .45))
        rb = extrude(pr.mirror((1, 0)), q(20)).translate((0, 0, -q(10))).rotate((90, 0, 0)).rotate((0, -90, 0)).mirror((1, 0, 0)).mirror((0, 0, 1))      # x out, y thick, z along
        b = rb.bounding_box(); rb = rb.translate((-b[0], 0, -b[2]))
        A.add(nm, rb, 'paint_white', ats, why='with the rings a cage that stiffens the rim', how='20 mm plate, corners snipped for the weld and for water')
    wb = bead([(q(2), 0, sn), (q(2), 0, L - sn)], q(8), q(24), 5); A.add('axial_rib_weld', join(wb.translate((0, q(11), 0)), wb.translate((0, -q(11), 0))), 'weld', at)
    # cooling fins
    fl = L - q(230); fh = q(52); fn = extrude(poly([(0, 0), (fl, 0), (fl, fh * .6), (fl - fh * .4, fh), (fh * .4, fh), (0, fh * .6)]), q(6)).translate((0, 0, -q(3))).rotate((90, 0, 0)).rotate((0, -90, 0)); b = fn.bounding_box(); fn = fn.translate((-b[0], 0, -b[2]))
    busy = lambda k, i: (k == 0 and i in PROBE) or (k == 2 and i in RUNGS) or (k == 0 and any(abs(i * 6 + 3 - a) < 3 for a in LUGS)) or (k == 1 and i in (0, 30))
    A.add('rim_cooling_fin', fn, 'paint_white', [pl(i * 6 + 3 + j * .86, Ro, RING_Z[k] + q(170)) for k in range(3) for i in range(NA) if not busy(k, i) for j in (-2.5, -1.5, -.5, .5, 1.5, 2.5)], why='the magnets must stay under 80 degrees; the wind carries the loss of rim and magnets away', how='6 mm strip, stud welded')
    run_ = Manifold.hull_points(np.array([(x, y, z) for x, y in ((0, -q(9)), (0, q(9)), (q(60), q(7)), (q(150), q(2)), (q(105), -q(5))) for z in (0, .5)])); st_ = Manifold.hull_points(np.array([(x, y, z) for x, y in ((0, 0), (q(7), -q(60)), (q(16), -q(30)), (q(24), q(5)), (q(14), q(48)), (0, q(75))) for z in (0, .5)]))
    A.add('pocket_rust', run_, 'rust', [outw(a, Ro + COAT, G.brake_disc_x[0] - ZRB) @ RZ(90 if a % 360 < 180 else -90) @ T(q(20), 0, 0) for i, a in enumerate(RIMB) if i * 7919 % 10 < 2], why='salt water runs down from the bolts')
    A.add('pocket_stain', st_, 'rust', [outw(i * 6 + (.35 if i * 6 > 180 else 5.65), Ro + COAT, RING_Z[k] + t / 2 + q(4)) @ RY(180) @ T(0, 0, -.5) for k in range(3) for i in range(NA) if (i * 31 + k * 17) % 7 == 0], why='water stands in the corners')
    # rungs for the man who climbs round the rim
    A.add('climbing_rung', cyl(q(28), L + 2, 1, n=12), 'galvanised', [pl(i * 6 + 3 + s * 1.05, Ro + q(66), RING_Z[2] + t / 2 - 1) for i in RUNGS for s in (-1, 1)], why='steps round the rim between the ribs, 190 apart')
    A.add('rung_stay', box(q(52), q(12), q(20), 1), 'paint_white', [pl(i * 6 + 3 + s * 1.05, Ro + q(26.5), RING_Z[2] + L / 2) for i in RUNGS for s in (-1, 1)])
    # lifting
    eye = CrossSection.batch_boolean([CrossSection.hull_points([(q(42) + q(43) * math.cos(b_), y + q(43) * math.sin(b_)) for b_ in np.arange(28) * 2 * pi / 28] + [(COAT, y - q(56)), (COAT, y + q(56)), (q(14), y - q(56)), (q(14), y + q(56))]) for y in (0, q(97), -q(97))], OpType.Add) - CrossSection.batch_boolean([circle(q(44), 28).translate((q(42), y)) for y in (0, q(97), -q(97))], OpType.Add)
    A.add('lifting_block', extrude(eye, q(190), q(5)).translate((0, 0, -q(95))), 'paint_orange', [pl(a, Ro, RING_Z[0] + q(430)) for a in LUGS], why='four blocks of three eyes to lift the rotor and to turn it from lying to standing', how='flame cut from 190 mm slab, bored, full weld, tested to 1.5 times the load')
    A.add('lifting_block_weld', bead([(0, -q(155), -q(98)), (0, q(155), -q(98)), (0, q(155), q(98)), (0, -q(155), q(98)), (0, -q(155), -q(98))], q(14), q(16)), 'weld', [pl(a, Ro + 4, RING_Z[0] + q(430)) for a in LUGS])
    tp = [outw(a, Ro + COAT, RING_Z[1] + t / 2 + L / 2) for a in (3, 183)]; A.add('turning_pad', cut(cyl(q(360), q(56), q(5), n=64), cyl(q(150), q(60), 0, n=40).translate((0, 0, q(20))), at_all(cyl(q(46), q(40), 0, n=16), polar(12, q(135), q(28))), at_all(cyl(q(28), q(40), 0, n=12), polar(12, q(135), -5))), 'machined', tp, why='seat of the trunnion with which the rotor is turned in the shop')
    A.add('turning_pad_bolt', capscrew(27, q(27.5)), 'bolt_black', [m @ x for m in tp for x in polar(12, q(135), q(28))]); A.add('turning_pad_plug', join(cyl(q(148), q(22), q(3), n=40).translate((0, 0, q(20))), box(q(90), q(14), q(14)).translate((0, 0, q(48)))), 'plastic_yellow', tp, why='keeps salt out of the thread')
    A.add('turning_pad_weld', bead(np.c_[q(184) * np.cos(np.linspace(0, 2 * pi, 49)), q(184) * np.sin(np.linspace(0, 2 * pi, 49)), np.full(49, 4.)], q(14), q(16)), 'weld', tp)
    A.add('lift_mark', text('LIFT HERE', q(34), .8), 'plastic_black', [outw(a, Ro + COAT - .05, RING_Z[0] + q(620)) @ RZ(90) for a in LUGS])
    A.add('turning_pad_strap', box(q(20), q(300), q(70), 2).translate((0, 0, q(34))), 'paint_white', [m @ T(s * q(290), 0, 1) for m in tp for s in (1, -1)], why='spreads the load of the trunnion into the rim')

def bore_front(A):
    """bore between back plate and first magnet: knees, targets, straps"""
    kn = [pl(i * 6 + 3, Rb - q(140), ZB1) for i in range(NA) if i * 6 + 3 not in WIN]
    k = extrude(poly([(0, 0), (q(140), 0), (q(140), q(178)), (q(118), q(178)), (0, q(22))]) - circle(q(34), 12).translate((q(112), q(36))), q(16)).translate((0, 0, -q(8))).rotate((90, 0, 0)); b = k.bounding_box(); k = k.translate((-b[0], 0, -b[2]))
    A.add('rim_knee', k, 'paint_grey', kn, why='stiffens the corner between box and rim, where the gap is decided', how='16 mm plate, all round weld')
    kw = bead([(q(6), q(9), q(3)), (q(134), q(9), q(3)), (q(137), q(9), q(8)), (q(137), q(9), q(172))], q(8), q(16), 5); A.add('rim_knee_weld', join(kw, kw.mirror((0, 1, 0))), 'weld', kn)
    tg = [6, 48, 96, 144, 186, 228, 276, 324]
    A.add('gap_sensor_target', plate(q(120), q(200), q(6), [(x * q(45), y * q(85), q(9)) for x in (1, -1) for y in (1, -1)], 4, .6), 'ground', [pl(a, Rb, ZB1 + q(175)) @ RY(-90) for a in tg], why='the four gap sensors on the stator measure against these plates', how='ground 6 mm plate, trued to 0.05 mm')
    A.add('target_screw', capscrew(8, q(5.5)), 'stainless', [pl(a, Rb - q(6), ZB1 + q(175)) @ RY(-90) @ T(x * q(45), y * q(85), 0) for a in tg for x in (1, -1) for y in (1, -1)])


# ------------------------------------------------------------------ poles
def poles(A):
    z0, L = G.x0, G.stack; ex = q(16); cw = q(138) / 2; mw = G.magnet_w / 2; hd = q(.9); xi = Ri + hd; base = Rb + .3
    tw = lambda cs, a, b, n=2: Manifold.extrude(cs, b - a, n, SKEW * (b - a) / G.stack).rotate((0, 0, skew_at(a))).translate((0, 0, a))
    allp = [RZ(i * PIT) for i in range(P)]
    c = poly([(base, -cw + .5), (Rb + q(11), -cw + .5), (Rb + q(11), cw - .5), (base, cw - .5)])
    A.add('pole_carrier', tw(c, z0 - ex, G.x1 + ex), 'machined', allp, why='a pole is glued and tested outside, then pushed in along the shaft', how='S355 plate, edges milled, skewed by 0.3 degrees')
    half = [(xi, .56 * mw), (xi + q(3.6), mw), (base, mw)]                   # loaf: 3.6 lower at the sides, for a smoother voltage (a)
    m = Manifold.hull_points(np.array([(x + (q(1) if e and x < base else 0), sy * y, z) for x, y in half for sy in (1, -1) for e in (0, 1) for z in ((q(1), LB - q(1)) if e else (q(2), LB - q(2)))]))
    blocks = [RZ(i * PIT + skew_at(z0 + (j + .5) * LB)) @ T(0, 0, z0 + j * LB) for i in range(P) for j in range(NB)]
    A.add('magnet_block', m, 'magnet', blocks, why='200 poles of 12 blocks make the field; next poles point the other way', how='NdFeB, sintered, ground, nickel coated, glued, magnetised on the carrier')
    f = q(4.5); loaf = CrossSection.hull_points([(x, sy * y) for x, y in half for sy in (1, -1)] + [(base + 5, mw), (base + 5, -mw)]); s = (loaf.offset(hd, JoinType.Miter) + rect(hd, 2 * (mw + f)).translate((base - hd / 2, 0))) - loaf.offset(.01, JoinType.Miter) - rect(q(30), q(400)).translate((base + q(15), 0))
    A.add('magnet_cover', Manifold.extrude(poly(s), LB - q(2.4)).translate((0, 0, q(1.2))), 'stainless', blocks, why='holds the splinters if a block breaks, keeps salt off', how='0.9 mm sheet 1.4301, folded, laser welded to the carrier')
    # wedge between two poles: stem in the gap of the carriers, shoulders on their edges
    hw = math.radians(PIT / 2) * (Rb + q(5)) - cw - .4; sh = hw + q(1.6)
    k = poly([(Rb - .1, -hw), (Rb - .1, hw), (Rb - q(1), hw), (Rb - q(1), sh), (Rb - q(13), sh), (Rb - q(16), sh - q(3)), (Rb - q(16), -sh + q(3)), (Rb - q(13), -sh), (Rb - q(1), -sh), (Rb - q(1), -hw)])
    A.add('pole_wedge', tw(k, z0 - ex, G.x1 + ex), 'laminate', [m_ @ RZ(PIT / 2) for m_ in allp], why='presses two pole carriers into their seats', how='pultruded glass epoxy: neither magnetic nor conducting, drilled for eight screws')
    for y in (1, -1): A.add('pole_resin', tw(poly(sorted_ccw([(Rb - q(1.2), y * q(65.3)), (Rb - q(1.2), y * q(67.3)), (Rb - q(12), y * q(67.4)), (Rb - q(14), y * q(66.4)), (Rb - q(11), y * q(65.2))])), z0 + 1, G.x1 - 1), 'resin', allp, why='fills the slit between cover and wedge so that nothing rattles or rusts', how='poured with the rotor lying down')
    ns = 8; A.add('wedge_screw', csk(q(12), 1.8), 'bolt_black', [RZ((i + .5) * PIT + skew_at(z)) @ T(Rb - q(16.6), 0, z) @ RY(-90) for i in range(P) for z in [z0 + (j + .5) * L / ns for j in range(ns)]], why='M12 countersunk, glued')
    # end stops
    es = cut(box(q(24), q(104), q(22), q(1.5)), at_all(Manifold.extrude(CrossSection.circle(q(5.6), 8), q(60)).translate((0, 0, -q(30))).rotate((0, 90, 0)), [T(0, y * q(34), 0) for y in (1, -1)])); ends = ((z0 - ex - q(11.2), 'pole_stop_front'), (G.x1 + ex + q(11.2), 'pole_stop_aft')); Rs = Rb - q(12.4)
    for zz, name in ends: A.add(name, es, 'machined', [RZ(i * PIT + skew_at(zz)) @ T(Rs, 0, zz) for i in range(P)], why='a pole cannot walk along the shaft')
    A.add('pole_stop_screw', hx(10, q(23.5)), 'bolt_zinc', [RZ(i * PIT + skew_at(zz)) @ T(Rs - q(12), y * q(34), zz) @ RY(-90) for i in range(P) for zz, _ in ends for y in (1, -1)])


# ------------------------------------------------------------------ box front
MAN = [9 + 36 * i for i in range(10)]; HAND = [27 + 36 * i for i in range(10)]; WIN = [27 + 72 * i for i in range(5)]     # bays with a man hole, with hand holes, with a window (a)
Rm, Rh, Rw = q(3780), (q(3080), q(4260)), q(4925); Dm, Dw = q(600), q(190)
HB = [(x * q(80), y) for x in (-1, 0, 1) for y in (q(160), -q(160))] + [(sx * (q(80) + q(160) * math.cos(b)), q(160) * math.sin(b)) for sx in (1, -1) for b in (-.75, 0, .75)]   # bolts of a hand hole cover
EYES = [cone(9 + 18 * i + 4.4, q(r)) for r in (2840, 4760) for i in range(NW)]          # nothing taller than a weld inside r 2640: the neck of the hub casting passes there
def box_front(A):
    drill = cyl(q(45), q(140), 0, n=20); hz = ZH + q(100)
    hr = lathe([(Rp - q(40), ZH), (Rp - q(46), ZH + q(6)), (Rp - q(46), hz - q(6)), (Rp - q(40), hz), (Rc1 - q(25), hz), (Rc1, hz - q(25)), (Rc1, zf(Rc1)), (Rc1 - q(6), zf(Rc1)), (Rc0, zf(Rc1) + q(24)), (Rc0, ZH - q(60)), (MB.shaft_flange_od / 2 + .4, ZH - q(56)), (MB.shaft_flange_od / 2 + .4, ZH)], 240)
    A.add('hub_ring', cut(hr, at_all(drill.translate((0, 0, ZH - q(20))), polar(MB.rotor_n, Rp, start=180 / MB.rotor_n)), at_all(cyl(q(30), q(60), 0, n=12).translate((0, 0, hz - q(40))), polar(16, Rc1 - q(48), start=11.25))), 'machined', why='takes 21 MNm from the box into the shaft flange', how='forged ring S355NL, turned, spigot on the shaft flange')
    man = [mv(cyl(Dm + q(20), D0 * 2, 0, n=48), pl(a, Rm, ZH - D0 * 1.5)) for a in MAN]; hand = [mv(extrude(slot(q(420), q(260), 36), q(300)), pl(a, r, zf(r) - q(100))) for a in HAND for r in Rh]; win = [mv(cyl(Dw, q(600), 0, n=32), pl(a, Rw, ZH - q(400))) for a in WIN]
    fp = lathe([(Rc1, zf(Rc1)), (RK, zf(RK)), (Ro, zf(Ro)), (Ro, zf(Ro) + TF), (RK, zf(RK) + TF), (Rc1, zf(Rc1) + TF)], 240); A.add('box_front_plate', cut(fp, man, hand, win, at_all(cyl(12, q(120), 0, n=10).translate((0, 0, -q(60))), [cone(a, r) @ T(x, y, 0) for a in HAND for r in Rh for x, y in HB]), at_all(cyl(q(20.4), q(120), 0, n=12).translate((0, 0, -q(60))), EYES)), 'paint_white', why='the wind side of the box that keeps the gap even', how='22 mm plate in ten sectors, pressed to a cone, butt welded')
    bp = lathe([(Rc1, ZB0), (Rb, ZB0), (Rb, ZB1), (Rc1, ZB1)], 240); A.add('box_back_plate', cut(bp, man, win), 'paint_grey', why='the plate next to the stator', how='28 mm plate in ten sectors')
    ri, ro = Rc1 + 1, Ro - q(41); A.add('box_front_primer', cut(lathe([(RK + q(181), zf(RK + q(181)) + TF - .3), (ro, zf(ro) + TF - .3), (ro, zf(ro) + TF + .5), (RK + q(181), zf(RK + q(181)) + TF + .5)], 240), man, hand, win), 'primer_red', why='the inside of a closed box gets primer only'); A.add('box_back_primer', cut(ring(2 * ro, 2 * ri, .8, 0, 240).translate((0, 0, ZB0 - .7)), man, win), 'primer_red')
    A.add('box_front_doubler', cut(lathe([(Rc1, zf(Rc1) + TF), (RK, zf(RK) + TF), (RK + q(180), zf(RK + q(180)) + TF), (RK + q(180), zf(RK + q(180)) + TF + q(6)), (RK + q(168), zf(RK + q(168)) + TF + q(10)), (RK, zf(RK) + TF + q(10)), (Rc1, zf(Rc1) + TF + q(10))], 240), at_all(cyl(q(20.4), q(200), 0, n=12).translate((0, 0, -q(100))), EYES[:NW]), hand), 'primer_red', why='10 mm more plate where the box is 22 shallower: plate, plate and depth together stay as stiff as 430 mm deep with 22 (calculated: t1 t2 / (t1 + t2) x (distance of the plates) squared = 2.13 million mm3 against 2.02)', how='ring in five pieces, welded inside the front plate')
    # webs with their openings
    r0, r1 = Rc1, Ro - q(40); rd = RK + q(181); pts = [(r0, zf(r0) + TF + q(10)), (RK, zf(RK) + TF + q(10)), (rd, zf(rd) + TF + q(10)), (rd, zf(rd) + TF), (r1, zf(r1) + TF), (r1, ZB0 - q(35)), (r1 - q(35), ZB0), (r0 + q(35), ZB0), (r0, ZB0 - q(35))]; hol = [(q(2790), q(220)), (q(3260), q(200)), (q(3780), q(180)), (q(4270), q(140)), (q(4700), q(100))]; mid = lambda r: (zf(r) + TF + ZB0) / 2
    w = poly(pts); w = w if w.area() > 0 else poly(pts[::-1]); w = w - CrossSection.batch_boolean([circle(d + q(16), 28).translate((r, mid(r))) for r, d in hol], OpType.Add)
    wb = Manifold.extrude(w, q(16)).translate((0, 0, -q(8))).rotate((90, 0, 0)); A.add('box_web', wb, 'primer_red', [RZ(18 * i) for i in range(NW)], why='twenty webs tie the two plates into one stiff box', how='16 mm plate, flame cut, welded through the hand holes')
    for r, d in hol: A.add('web_hole_ring', ring(d + q(16), d, q(50), 1, n=28).translate((0, 0, -q(25))), 'primer_red', [RZ(18 * i) @ T(r, 0, mid(r)) @ RX(90) for i in range(NW)], how='flat bar rolled round the edge of the hole')
    for s in (1, -1):
        A.add('web_weld_front', bead([(r0 + q(40), s * q(9), zf(r0) + TF + q(13)), (RK, s * q(9), zf(RK) + TF + q(13)), (rd, s * q(9), zf(rd) + TF + q(11)), (rd + q(12), s * q(9), zf(rd) + TF + q(4)), (r1, s * q(9), zf(r1) + TF + q(3))], q(9), q(45), 5), 'weld', [RZ(18 * i) for i in range(NW)]); A.add('web_weld_back', bead([(r0 + q(40), s * q(9), ZB0 - q(3)), (r1 - q(40), s * q(9), ZB0 - q(3))], q(9), q(45), 5), 'weld', [RZ(18 * i) for i in range(NW)])
    box_inside(A, mid); front_outside(A); front_gear(A); back_side(A); covers(A)

def box_inside(A, mid):
    """ring webs between the radial webs, corner plates"""
    for r in (q(3400), q(4540)):
        hw = math.degrees(q(8.5) / r); h0, h1 = zf(r) + TF + .5, ZB0; h = h1 - h0; rw = extrude(sector(r - q(7), r + q(7), hw, 18 - hw, 10), h); d = min(h * .52, q(170)); rw = cut(rw, [mv(cyl(d, q(200), 0, n=24), RZ(a) @ T(r - q(100), 0, h / 2) @ RY(90)) for a in (4.6, 9, 13.4)])
        at = [RZ(18 * i) @ T(0, 0, h0) for i in range(NW)]; A.add('box_ring_web', rw, 'primer_red', at, why='stops the plates from bulging between the webs', how='14 mm plate, bent, holes flame cut')
        a = np.radians(np.linspace(hw + .1, 18 - hw - .1, 12)); w = lambda rr, z: bead(np.c_[rr * np.cos(a), rr * np.sin(a), 0 * a + z], q(8), q(45), 5); A.add('ring_web_weld', join(w(r + q(8), h - q(3)), w(r - q(8), h - q(3)), w(r - q(8), q(4))), 'weld', at)
        A.add('ring_web_corner_weld', join(*[bead([(r + sr * q(8), 0, q(12)), (r + sr * q(8), 0, h - q(12))], q(8), q(24), 5) for sr in (1, -1)]), 'weld', [m @ RZ(a_) for m in at for a_ in (hw, 18 - hw)])
    cg = extrude(poly([(0, 0), (q(150), 0), (q(150), q(20)), (q(20), q(150)), (0, q(150))]), q(14)).translate((0, 0, -q(7))).rotate((90, 0, 0)); A.add('hub_ring_gusset', cg.translate((Rc1, 0, 0)).mirror((0, 0, 1)), 'primer_red', [RZ(18 * i + a) @ T(0, 0, ZB0) for i in range(NW) for a in (4.5, 9, 13.5)], why='leads the bolt load of the hub ring into the back plate')

def front_gear(A):
    """what people need on the wind side: rungs, eyes, plates"""
    st = pipe([(0, -q(150), 5.5), (0, -q(150), q(75)), (0, q(150), q(75)), (0, q(150), 5.5)], 22, r=q(35), n=10)
    A.add('front_step', st, 'paint_yellow', [cone(a, r) for a in (45, 225) for r in np.arange(q(2820), q(3380), q(250))], why='from the hub to the man hole when the rotor is locked'); A.add('front_step_pad', at_all(box(q(60), q(60), q(6), 1), [T(0, s * q(150), 3) for s in (1, -1)]), 'paint_white', [cone(a, r) for a in (45, 225) for r in np.arange(q(2820), q(3380), q(250))])
    ey = EYES
    A.add('anchor_eye', eyebolt(20), 'paint_yellow', [m @ T(0, 0, q(14)) for m in ey], why='hook of the safety line, 12 kN'); A.add('anchor_boss', cut(cyl(q(60), q(15), 2, n=24), cyl(q(20.4), q(40), 0, n=12).translate((0, 0, -5))), 'machined', ey)
    for n, s_, m in data_plate(['GENERATOR ROTOR', f'{DIAL["rated_power_MW"]} MW  {P} POLES', f'A01  {DIAL["tip_speed_m_s"] / (DIAL["rotor_diameter_m"] / 2) * 30 / pi:.1f} RPM'], q(360), q(160)): A.add(n, s_, m, [cone(a, q(2800)) @ RZ(-90) for a in (9, 189)])
    mk = extrude(sector(q(4985), q(5025), -4, 3, 10), .8) + extrude(poly([(q(4960) * math.cos(math.radians(3)), q(4960) * math.sin(math.radians(3))), (q(5050) * math.cos(math.radians(3)), q(5050) * math.sin(math.radians(3))), (q(5005) * math.cos(math.radians(4.4)), q(5005) * math.sin(math.radians(4.4)))]), .8)
    A.add('turning_arrow', mk.warp_batch(lambda v: np.c_[v[:, 0], v[:, 1], np.array([zf(math.hypot(x, y)) for x, y in v[:, :2]]) - .9 + v[:, 2]]), 'paint_blue', [RZ(a) for a in (9, 117, 225)], how='stencil')
    # hub ring to shaft: earth braid
    A.add('hub_earth_strap', sweep([(-q(16), -1.5), (q(16), -1.5), (q(16), 1.5), (-q(16), 1.5)], bends([(q(2322), 0, MB.shaft_flange_x[0] - 1.7), (q(2356), 0, MB.shaft_flange_x[0] - 1.7), (Rc0 - 1.9, 0, MB.shaft_flange_x[0] - q(62)), (Rc0 - 1.9, 0, MB.shaft_flange_x[0] - q(150))], q(14), 4), up=(0, 1, 0)), 'copper_tinned', [RZ(360 / MB.rotor_n * (k * 12 + 3)) for k in range(8)], why='lightning goes round the joint'); A.add('hub_earth_screw', hx(12, .7), 'stainless', [RZ(360 / MB.rotor_n * (k * 12 + 3)) @ m for k in range(8) for m in (T(q(2338), 0, MB.shaft_flange_x[0] - 3.2) @ RX(180), T(Rc0 - 3.4, 0, MB.shaft_flange_x[0] - q(132)) @ RY(-90))])

def probes(A):
    """magnet thermometers: probe in the rim, junction box in a pocket, cable over the front plate to a plug beside the hub"""
    zb = RING_Z[0] + q(270)
    for i in PROBE:
        a = i * 6 + 3; m = outw(a, Ro + COAT, zb); ac = a - 1.4; e = q(5312)
        A.add('probe_box', box(q(150), q(170), q(62), 5, base=True), 'aluminium', m @ T(0, 0, q(8)), why='joins six thermometers to one cable'); A.add('probe_box_lid', join(box(q(142), q(162), q(8), 2, base=True), *[cyl(9, q(11), 1, n=10).translate((x * q(60), y * q(70), 0)) for x in (1, -1) for y in (1, -1)]), 'aluminium', m @ T(0, 0, q(70)))
        A.add('probe_box_foot', box(q(190), q(60), q(8), 1, base=True), 'galvanised', m)
        A.add('probe_head', join(cyl(q(34), q(20), 2, n=16), _hx6(q(30), q(16)).translate((0, 0, q(20)))), 'stainless', [outw(a + x, Ro + 1, zb + z) for x, z in ((-1.7, q(230)), (0, q(300)), (1.7, q(230)))], why='feels the back of a magnet through the rim')
        for x, z in ((-1.7, q(230)), (0, q(300)), (1.7, q(230))): A.add('probe_lead', pipe(spline([(Ro + q(36), math.radians(x) * Ro, zb + z), (Ro + q(58), math.radians(x) * Ro * .95, zb + z - q(10)), (Ro + q(44), math.radians(x) * Ro * .55, zb + q(150)), (Ro + q(38), math.radians(x) * Ro * .5, zb + q(86))], 14), q(9), r=0, n=6), 'cable_orange', RZ(a))
        A.add('probe_gland', gland(q(9)), 'brass', [RZ(a) @ T(Ro + q(38), math.radians(x) * Ro * .5, zb + q(74.5)) for x in (-1.7, 0, 1.7)])
        lay = [(r, 0, zf(r) - q(13)) for r in (q(2772), q(2860), q(3000), q(3500), q(4000), q(4500), q(4900), q(5010))]; over = [(q(5092), 0, zf(q(5130)) - q(54)), (q(5130), 0, zf(q(5130)) - q(56)), (q(5168), 0, zf(q(5130)) - q(54)), (q(5232), 0, ZH - D1 - q(26)), (q(5290), 0, ZH - D1 - q(22)), (e, 0, ZH - D1 + q(20)), (e, q(20), zb - q(190)), (q(5305), q(90), zb - q(135)), (q(5305), q(90), zb - q(94.5))]
        A.add('probe_cable', pipe(spline(lay + over, 90), q(16), r=0, n=8), 'cable_orange', RZ(ac)); A.add('probe_cable_clip', join(box(q(22), q(70), 3, .3).translate((0, 0, 1.5)), cut(box(q(22), q(26), q(26), 2).translate((0, 0, q(13))), cyl(q(16.6), q(60), 0, n=12).rotate((0, 90, 0)).translate((-q(30), 0, q(13)))), hx(6, 1).translate((0, q(24), 3)), hx(6, 1).translate((0, -q(24), 3))), 'galvanised', [cone(ac, r) for r in np.arange(q(2880), q(5040), q(196))] + [pl(ac, q(5130), zf(q(5130)) - q(42)) @ RX(180)]); A.add('probe_cable_gland', gland(q(16)), 'brass', RZ(ac) @ T(q(5305), q(90), zb - q(74.5)) @ RX(180))
        A.add('probe_plug', join(box(q(110), q(80), q(56), 4, base=True), cyl(q(44), q(36), 3, n=20).rotate((0, -90, 0)).translate((-q(54), 0, q(28)))), 'plastic_grey', cone(ac, q(2715)), why='the cable from the hub plugs in here')
def _hx6(af, h): return Manifold.extrude(CrossSection.circle(af / math.sqrt(3), 6), h)

def front_outside(A):
    # slot welds over every web, sector seams, ring seams
    A.add('web_slot_weld', extrude(slot(q(110), q(24), 6), q(5), q(2)), 'weld', [cone(18 * i, r, -1) for i in range(NW) for r in np.arange(q(2560), q(5000), q(244)) if abs(r - RK) > q(60)], why='the front plate goes on last: it is welded to the webs through slots')
    A.add('front_sector_seam', bead([(Rc1 + q(25), 0, zf(Rc1)), (RK, 0, zf(RK)), (Ro - q(10), 0, zf(Ro - q(10)))], q(11), q(24)), 'weld', [RZ(18 + 36 * i + 4) for i in range(10)])
    A.add('front_hub_seam', bead_ring(Rc1 + q(11), zf(Rc1) + q(3), q(10), 420), 'weld'); A.add('front_rim_seam', bead_ring(Ro - q(2), zf(Ro), q(12)), 'weld')
    # stiffeners in the wind: two at each side of every bay
    L = q(2060); rs = q(2900); st = extrude(poly([(0, 0), (L, 0), (L, q(24)), (L - q(130), q(82)), (q(420), q(82)), (0, q(18))]), q(14)).translate((0, 0, -q(7))).rotate((90, 0, 0)); A.add('front_stiffener', st, 'paint_white', [cone(a + s * 6.1, rs) for a in range(9, 360, 18) for s in (1, -1)], why='keeps the plate from humming between the webs', how='flat bar 14 mm, 82 high')
    wl = bead([(q(10), q(8), 1), (L - q(10), q(8), 1)], q(7), q(45), 5); A.add('front_stiffener_weld', join(wl, wl.translate((0, -q(16), 0))), 'weld', [cone(a + s * 6.1, rs) for a in range(9, 360, 18) for s in (1, -1)])
    # balance ring with threaded holes, plugs and weights
    rb = q(5130); zb = zf(rb) - q(42); br = cut(lathe([(rb - q(38), zb), (rb + q(38), zb), (rb + q(38), zf(rb + q(38))), (rb - q(38), zf(rb - q(38)))], 240), at_all(cyl(q(20), q(60), 0, n=10), [pl(3 * i + 1.5, rb, zb - q(24)) for i in range(120)])); A.add('balance_ring', br, 'machined', why='120 threaded holes M20 for balance weights', how='turned bar, welded on')
    wt = [a for a in range(120) if a in range(14, 21) or a in range(63, 68) or a in (97, 98, 99)]
    A.add('balance_hole_plug', cyl(q(26), q(7), 1.5, n=12), 'plastic_yellow', [pl(3 * i + 1.5, rb, zf(rb) - q(42)) @ RX(180) for i in range(120) if i not in wt and i not in [round((a * 6 + 3 - 1.4 - 1.5) / 3) for a in PROBE]])
    for k, th in enumerate((q(24), q(40))): A.add('balance_weight', cut(extrude(sector(rb - q(46), rb + q(46), -1.35, 1.35, 4), th, 2).translate((-rb, 0, 0)), cyl(q(22), q(90), 0, n=12).translate((0, 0, -5))), 'galvanised', [pl(3 * i + 1.5, rb, zf(rb) - q(42) - th) for j, i in enumerate(wt) if j % 2 == k], why='brings the centre of mass to the shaft line'); A.add('balance_weight_bolt', hx(20, th + q(34)), 'bolt_zinc', [pl(3 * i + 1.5, rb, zf(rb) - q(42) - th) @ RX(180) for j, i in enumerate(wt) if j % 2 == k])
    for i in range(NW): A.add('bay_number', text(str(i + 1), q(120), .8), 'paint_dark', cone(18 * i + 9 - 3.7, q(4660)) @ RZ(-90), how='stencil')
    A.add('drain_rust', Manifold.hull_points(np.array([(x, y, z) for x, y in ((0, -q(7)), (0, q(7)), (q(150), q(3)), (q(190), 0), (q(120), -q(5))) for z in (0, .6)])), 'rust', [cone(18 * i + s * 3, Ro - q(195)) for i in range(NW) for s in (1, -1) if (i * 7 + s) % 5 < 2], why='water that stood in the box runs out here')

def back_side(A):
    A.add('back_sector_seam', bead([(Rc1 + q(10), 0, ZB1), (Rb - q(150), 0, ZB1)], q(11), q(24)), 'weld', [RZ(36 * i + 4) for i in range(10)]); A.add('back_hub_seam', bead_ring(Rc1 + q(5), ZB1 + q(5), q(16), 360), 'weld')
    L = q(2030); st = extrude(poly([(0, 0), (L, 0), (L, q(20)), (L - q(120), q(70)), (q(120), q(70)), (0, q(20))]), q(14)).translate((0, 0, -q(7))).rotate((90, 0, 0)); at = [pl(a + s * 6.1, q(2800), ZB1) for a in range(9, 360, 18) for s in (1, -1)]
    A.add('back_fan_rib', st, 'paint_grey', at, why='stiffens the plate and stirs the air over the winding heads'); wl = bead([(q(10), q(8), 1), (L - q(10), q(8), 1)], q(7), q(45), 5); A.add('back_fan_rib_weld', join(wl, wl.translate((0, -q(16), 0))), 'weld', at)

def bh(s, n, r, d): return cut(s, at_all(cyl(d, q(80), 0, n=12).translate((0, 0, -q(20))), polar(n, r, start=180 / n)))
def covers(A):
    nt = join([box(q(570), 5, 5, 0).translate((0, y, 0)) for y in np.arange(-q(250), q(251), q(50))] + [box(5, q(570), 5, 0).translate((x, 0, 4)) for x in np.arange(-q(250), q(251), q(50))]) ^ cyl(q(572), 40, 0, n=48).translate((0, 0, -20)); A.add('man_way_net', join(nt, ring(q(595), q(566), q(24), 1, n=48).translate((0, 0, -q(10)))), 'galvanised', [pl(a, Rm, ZB1 - q(8)) for a in MAN], why='a dropped tool must not reach the gap'); A.add('man_way_net_latch', join(box(q(60), q(26), q(6), 1), hx(10, 1).translate((q(18), 0, 3))), 'stainless', [pl(a, Rm, ZB1 + q(17.2)) @ RZ(b) @ T(q(306), 0, 0) for a in MAN for b in (45, 135, 225, 315)])
    d = Dm + q(150); n = 16; rr = Dm / 2 + q(45); zt = lambda a: cone(a, Rm)
    slv = cut(cyl(Dm + q(20), q(700), 0, n=48), cyl(Dm - q(4), q(720), 0, n=48).translate((0, 0, -10))).translate((Rm, 0, -q(350) + (zf(Rm) + ZH) / 2)); keep = lathe([(Rm - q(600), zf(Rm - q(600)) - q(14)), (Rm + q(600), zf(Rm + q(600)) - q(14)), (Rm + q(600), ZB1 + q(14)), (Rm - q(600), ZB1 + q(14))], 90)
    A.add('man_way_sleeve', slv ^ keep, 'paint_white', [RZ(a) for a in MAN], why='a man reaches the winding heads through the closed box', how='12 mm plate, rolled')
    A.add('man_hole_frame', bh(ring(d, Dm + q(26), q(14), 1.5, n=48), n, rr, 17), 'machined', [zt(a) for a in MAN]); A.add('man_hole_gasket', bh(ring(d - q(6), Dm + q(26), q(5), .5, n=48), n, rr, 17), 'rubber', [cone(a, Rm, q(14)) for a in MAN])
    hub = bh(lathe([(0, q(30)), (rr - q(74), q(24)), (rr - q(39), 0), (d / 2 - 2, 0), (d / 2, 2), (d / 2, q(10)), (rr - q(35), q(10)), (rr - q(70), q(34)), (0, q(40))], 48), n, rr, 17); rib = join([box(q(420), q(10), q(26), 1).translate((0, 0, q(46))).rotate((0, 0, 60 * i)) for i in range(3)])
    A.add('man_hole_cover', join(hub, rib), 'paint_white', [cone(a, Rm, q(19)) for a in MAN], why='closed at sea, opened to look at the gap', how='dished 10 mm plate')
    A.add('man_hole_bolt', hx(16, q(28.5)), 'bolt_zinc', [cone(a, Rm, q(29)) @ m for a in MAN for m in polar(n, rr, start=11.25)])
    A.add('man_hole_handle', pipe([(-q(80), 0, 0), (-q(80), 0, q(60)), (q(80), 0, q(60)), (q(80), 0, 0)], 16, r=q(22)), 'galvanised', [cone(a, Rm, q(53.4)) @ T(q(225) * s, 0, 0) @ RZ(90) for a in MAN for s in (1, -1)])
    # hand holes
    sl = lambda k, h: extrude(slot(q(420) + k, q(260) + k, 36), h, 1.5)
    hd = lambda s: cut(s, at_all(cyl(13, q(60), 0, n=10).translate((0, 0, -q(20))), [T(x, y, 0) for x, y in HB]))
    A.add('hand_hole_gasket', hd(sl(q(108), q(5))), 'rubber', [cone(a, r) for a in HAND for r in Rh]); A.add('hand_hole_cover', hd(join(sl(q(120), q(12)), sl(-q(40), q(24)))).translate((0, 0, q(5))), 'paint_white', [cone(a, r) for a in HAND for r in Rh], why='through these the webs were welded')
    A.add('hand_hole_bolt', hx(12, q(28)), 'bolt_zinc', [cone(a, r, q(17)) @ T(x, y, 0) for a in HAND for r in Rh for x, y in HB]); A.add('hand_hole_grip', pipe([(-q(55), 0, 0), (-q(55), 0, q(45)), (q(55), 0, q(45)), (q(55), 0, 0)], 12, r=q(16)), 'galvanised', [cone(a, r, q(28)) for a in HAND for r in Rh])
    # windows
    A.add('window_sleeve', (cut(cyl(Dw - 1, q(400), 0, n=32), cyl(Dw - q(16), q(420), 0, n=32).translate((0, 0, -10))).translate((Rw, 0, -q(200) + (zf(Rw) + ZH) / 2)) ^ lathe([(Rw - q(200), zf(Rw - q(200)) - q(6)), (Rw + q(200), zf(Rw + q(200)) - q(6)), (Rw + q(200), ZB1 + q(8)), (Rw - q(200), ZB1 + q(8))], 90)), 'paint_white', [RZ(a) for a in WIN], why='a look at winding heads and gap without opening the box')
    A.add('window_glass', cyl(Dw + q(30), q(15), 1, n=32), 'polycarbonate', [cone(a, Rw, q(8)) for a in WIN]); A.add('window_frame', cut(ring(Dw + q(90), Dw - q(10), q(30), 2, n=32), at_all(cyl(q(10.6), q(80), 0, n=10).translate((0, 0, -q(20))), polar(8, Dw / 2 + q(28))), cyl(Dw + q(32), q(24), 0, n=32).translate((0, 0, -1))), 'machined', [cone(a, Rw, 0) for a in WIN]); A.add('window_screw', hx(10, q(29)), 'stainless', [cone(a, Rw, q(30)) @ m for a in WIN for m in polar(8, Dw / 2 + q(28))])
    lab = plate(q(210), q(150), 1.2, r=6); A.add('magnet_warning', lab, 'label_yellow', [cone(a, q(4640)) @ RZ(-90) for a in HAND]); A.add('magnet_warning_text', join(text('DANGER', q(26), .5).translate((0, q(42), 1)), text('STRONG', q(18), .5).translate((0, q(8), 1)), text('MAGNETS', q(18), .5).translate((0, -q(18), 1)), text('NO PACEMAKER', q(12), .5).translate((0, -q(48), 1))), 'plastic_black', [cone(a, q(4640)) @ RZ(-90) for a in HAND])


# ------------------------------------------------------------------ joint to the shaft
def shaft_joint(A):
    d = MB.rotor_d; hz = ZH + q(100); zu = MB.shaft_flange_x[0]; n = MB.rotor_n; at = polar(n, Rp, start=180 / n)
    g = hz - zu; w = q(8); A.add('joint_stud', join(cyl(d, g + 2 * (w + 1.55 * d), d * .06, n=20).translate((0, 0, zu - w - 1.55 * d))), 'bolt_black', at, why='96 studs M42 clamp the rotor to the shaft flange by friction', how='rolled thread, 10.9, pulled with a hydraulic tensioner')
    nt = _nut(d); ws = ring(BOLT[d][3], d * 1.06, w, 0, n=20)
    for z, m, s in ((hz, np.eye(4), 'aft'), (zu, RX(180), 'front')):
        A.add('joint_nut', nt, 'bolt_black', [a @ T(0, 0, z) @ m @ T(0, 0, w) for a in at]); A.add('joint_washer', ws, 'bolt_zinc', [a @ T(0, 0, z) @ m for a in at])
        A.add('torque_stripe', join(box(q(26), 7, .8, .1).translate((q(26), 0, w + .8 * d + .3)), box(q(36), 7, .8, .1).translate((q(53), 0, .4)), box(.9, 7, w + .8 * d, .1).translate((BOLT[d][1] / 2 + .3 + 0, 0, (w + .8 * d) / 2))), 'marking_red', [a @ T(0, 0, z) @ m @ RZ((i * 37) % 11 - 5) for i, a in enumerate(at)], why='shows at a glance if a nut has moved')
    A.add('jacking_screw', hx(30, q(30)), 'bolt_zinc', polar(16, Rc1 - q(48), hz, 11.25), why='presses the rotor off its spigot')
    A.add('flange_seal_ring', torus(2 * Rc0 - q(4), q(5.2), 180), 'rubber', T(0, 0, ZH - q(66)), why='keeps salt water out of the joint')
def _nut(d): af = BOLT[d][1]; h = .8 * d; r = af / math.sqrt(3); return cut(join(Manifold.extrude(CrossSection.circle(r, 6), h * .84), Manifold.extrude(CrossSection.circle(r, 6), h * .16, scale_top=(.88, .88)).translate((0, 0, h * .84))), cyl(d * .99, h + 2, 0, n=20).translate((0, 0, -1)))


# ------------------------------------------------------------------ open end: disc, labyrinth, tooth band, marks
NS_ = 12; SEG = 360 / NS_
# Rotor lock: 8 pins of 90 mm push in the direction of turning, FL on the worst one (from the lead; 22.9 MNm with one blade level is 0.57 MN a pin if all share alike). Plate S355J2+N 50 mm: yield 335 (EN 10025-2). Joints after EN 1993-1-8, screws 10.9.
RL, PIN, BORE, BOD, FL = q(4985), q(90), q(92), q(124), 1.5e6 * S * S  # the circle moved in from 5030: there only 43 mm of plate stood outside the hole and 86 are needed
TRACK = (G.brake_disc_r[0], q(4880)); RS = G.brake_disc_r[1] - q(24)   # pads reach 4860; circle of the disc screws
AX = [-14, -12.75, -11.5, *np.linspace(-8.6, -1.4, 6), *np.linspace(1.4, 8.6, 6), 11.5, 12.75, 14]       # 18 disc screws in each piece, none outside a lock hole
RAD = sorted([(a + b) / 2 for a, b in zip(AX, AX[1:]) if b - a < 2] + [-10, 0, 10])                          # bolts through the rim, each between two disc screws
RIMB = [SEG * (i + .5) + a for i in range(NS_) for a in RAD]; ZRB = q(32); CT = q(58)
def lock_sums():
    """all in N and mm: name -> (load, what it bears)"""
    t = G.brake_disc_x[1] - G.brake_disc_x[0]; fy, fu, As = 335, 1000, 353 * S * S; web = FL / (2 * t * fy) + BOD / 3; m24 = .5 * fu * As / 1.25
    return dict(bush=(FL / PIN / (t + q(4)), 1.5 * 650), plate=(FL / BOD / t, 1.5 * fy), web_out=(web, G.brake_disc_r[1] - RL - BOD / 2), web_in=(web, RL - BOD / 2 - G.brake_disc_r[0]), web_track=(0, RL - BOD / 2 - TRACK[1]), along=(FL / (2 * t * fy) + 2 * BOD / 3, math.radians(5) * RL - BOD / 2), screws=(FL * RL / RS / len(AX) / 1e3, m24 / 1e3), rim=(FL * RL / Rb / len(RAD) / 1e3, m24 / 1e3))
def open_end(A):
    b0, b1 = G.brake_disc_r; z0, z1 = G.brake_disc_x; t = z1 - z0; rc, rl, seg = RS, RL, SEG; k = lock_sums(); say = lambda n, u: f'{k[n][0]:.0f} of {k[n][1]:.0f} {u}'
    for n, v in k.items(): assert v[0] <= v[1], ('rotor lock', n, v)
    slots = [slot(q(96), q(14), 8).translate((q(4822), 0)).rotate(a) for a in np.arange(-12.5, 13, 5)]; bolts = [circle(q(26), 16).translate((rc, 0)).rotate(a) for a in AX]; lk = [circle(BOD, 40).translate((rl, 0)).rotate(a) for a in (-10, 0, 10)]
    p = sector(b0, b1, -seg / 2 + .02, seg / 2 - .02, 30) - CrossSection.batch_boolean(slots + bolts + lk, OpType.Add); ds = extrude(p, t, q(2)); ds = cut(ds, at_all(cyl(q(20), q(40), 0, n=16), [pl(a, q(5103), t - q(20)) for a in (-12.1, 12.1)]), at_all(cyl(q(39), q(30), 0, n=16).translate((0, 0, t - q(26))), [pl(a, rc, 0) for a in AX]))
    segs = [RZ(seg * (i + .5)) @ T(0, 0, z0) for i in range(NS_)]; A.add('brake_disc_segment', ds, 'ground', segs, why=f"six calipers and the eight pins of the rotor lock hold the rotor here; twelve pieces so that poles can be drawn. At {FL / 1e6:.1f} MN on one lock hole: plate behind the bush {say('plate', 'MPa')}, steel outside the hole {k['web_out'][1]:.0f} mm and inside {k['web_in'][1]:.0f} where {k['web_out'][0]:.0f} are needed, {k['web_track'][1]:.0f} mm to the brake track", how='50 mm plate S355J2+N, flame cut, lock holes bored in one setting, ground on both sides')
    A.add('brake_disc_screw', capscrew(24, q(60)), 'bolt_black', [s @ pl(a, rc, t - q(26)) for s in segs for a in AX], why=f"{len(AX)} screws M24 10.9 in each piece: with {FL / 1e6:.1f} MN on its lock hole {say('screws', 'kN')} of shear a screw")
    pc = sector(q(4890), b1 - 1, -seg / 2 + .05, seg / 2 - .05, 30) - CrossSection.batch_boolean([circle(q(41), 16).translate((rc, 0)).rotate(a) for a in AX] + [circle(BOD + 1, 40).translate((rl, 0)).rotate(a) for a in (-10, 0, 10)], OpType.Add); A.add('disc_paint', Manifold.extrude(pc, .5), 'paint_grey', [s @ T(0, 0, t) for s in segs], why='only the track of the pads stays bare')
    A.add('disc_dowel', cyl(q(20), q(24), 2, n=16), 'ground', [s @ pl(a, q(5103), t - q(20)) for s in segs for a in (-12.1, 12.1)], why='brings each piece back to the same place')
    for i, m in enumerate(segs): A.add('disc_piece_number', text(str(i + 1), q(34), .6), 'paint_white', m @ pl(-5, q(5000), t + .5) @ RZ(-90)); A.add('disc_draw_hole', csk(q(16), 1.5), 'bolt_zinc', [m @ pl(a, q(5040), t + .6) for a in (-7, 7)], why='plugged threads to draw the piece off')
    A.add('lock_bush', ring(BOD, BORE, t + q(4), q(3), n=40).translate((0, 0, -q(4))), 'steel_worn', [s @ pl(a, rl, 0) for s in segs for a in (-10, 0, 10)], why=f"the 90 mm pins of the rotor lock and of the walking gear go in here: {say('bush', 'MPa')}; bronze would flow", how='42CrMo4 quenched and tempered, yield 650, bored 92, pressed in, changed when worn')
    ca = cut(extrude(sector(q(5086), Rb - .3, -seg / 2 + .05, seg / 2 - .05, 30), CT, q(2)), at_all(cyl(24.4, q(60), 0, n=12).translate((0, 0, CT - q(38))), [pl(a, rc, 0) for a in AX]), at_all(cyl(24.4, q(60), 0, n=12), [outw(a, Rb - q(42), CT + .2 - ZRB) for a in RAD])); A.add('disc_carrier', ca, 'machined', [RZ(seg * (i + .5)) @ T(0, 0, z0 - CT - .2) for i in range(NS_)], why='carries the disc inside the rim', how='turned ring S355NL cut in twelve, comes off with the disc')
    A.add('carrier_bolt', hx(24, Ro - Rb + q(41)), 'bolt_zinc', [outw(a, Ro + COAT, z0 - ZRB) for a in RIMB], why=f"{len(RAD)} bolts M24 10.9 to a piece, through the rim into the disc carrier: with a locked rotor {say('rim', 'kN')} of shear a bolt")
    A.add('carrier_bolt_stripe', box(q(9), q(56), 1, .1), 'marking_red', [outw(a, Ro + COAT, z0 - ZRB) @ T(0, 0, 4 + BOLT[24][2] + .3) @ RZ((i * 53) % 90) for i, a in enumerate(RIMB)])
    A.add('labyrinth_screw', csk(q(11), 1.8), 'stainless', [outw(30 * i + (j + .5) * 5, Ro + q(12.6), z0 - q(1.2)) for i in range(12) for j in range(6)])
    # labyrinth ring
    zl = z0 - q(8.5); zz = [(Ro, zl), (Ro + q(12), zl), (Ro + q(12), ZE - q(44))]             # the collar's two rings stand at ZE-32 and ZE-14 from Ro+52 outwards, its brush at ZE-52: the fins run between them with 4 mm on each side
    for u, h in ((ZE - q(44), q(58)), (ZE - q(26), q(58))): zz += [(Ro + h, u), (Ro + h, u + q(6)), (Ro + q(16), u + q(8)), (Ro + q(16), u + q(17.9))]
    zz = zz[:-1] + [(Ro + q(40), ZE - q(17.5)), (Ro + q(40), ZR1), (Ro, ZR1)]; lb = lathe([(r, z) for r, z in zz], 360, 29.98); A.add('labyrinth_segment', lb, 'aluminium', [RZ(30 * i + .01) for i in range(12)], why='three fins run in the collar of the cover and keep rain and spray out', how='turned from rolled ring, cut in twelve')
    # tooth band
    nt = 400; r0, r1 = Rb + q(6), Rb + q(48); tp = 360 / nt
    k = 40; ns = nt // k; prof = []
    for i in range(k): a = i * tp; prof += [(r1, a + .04), (r1, a + tp * .5), (r1 - q(16), a + tp * .5 + .02), (r1 - q(16), a + tp)]
    prof += [(r0, a) for a in np.linspace(k * tp, .04, 20)]; tb = Manifold.extrude(poly([(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for r, a in prof]), q(8)); A.add('speed_tooth_band', cut(tb, at_all(cyl(q(13), q(30), 0, n=12).translate((0, 0, -5)), [pl(a, r0 + q(12), 0) for a in (2, 11, 20, 29, 34)])), 'machined', [RZ(36 * i) @ T(0, 0, ZR1) for i in range(ns)], why='400 teeth: two pick-ups on the stator read speed and direction', how='water cut from 8 mm sheet in ten pieces')
    A.add('tooth_band_screw', capscrew(8, q(3)), 'stainless', [RZ(36 * i) @ pl(a, r0 + q(12), ZR1 + q(3)) for i in range(ns) for a in (2, 11, 20, 29, 34)])
    # pole marks
    for s, c in (('N', 0), ('S', 1)): A.add('pole_mark_' + s.lower(), text(s, q(24), .6), 'paint_red' if s == 'N' else 'paint_blue', [aft((i + .0) * PIT + skew_at(ZR1), Rb + q(66), ZR1) @ RZ(-90) for i in range(c, P, 2)])
    for i in range(0, P, 5): A.add('pole_number', text(f'{i + 1:03d}', q(26), .6), 'plastic_black', aft(i * PIT + skew_at(ZR1), Rb + q(102), ZR1) @ RZ(-90), how='stencil')
    # earthing straps across the joints of the disc
    A.add('disc_earth_strap', sweep([(-1.5, -q(13)), (1.5, -q(13)), (1.5, q(13)), (-1.5, q(13))], bends([(0, -q(64), 1.6), (0, -q(30), 1.6), (0, -q(14), q(11)), (0, q(14), q(11)), (0, q(30), 1.6), (0, q(64), 1.6)], q(14), 4), up=(0, 0, 1)), 'copper_tinned', [aft(30 * i, q(5046), ZE) for i in range(12)], why='bearing currents and lightning do not jump the joints', how='tinned braid 25 mm2 with pressed eyes')
    A.add('disc_earth_screw', hx(12, .7), 'stainless', [aft(30 * i, q(5046), ZE) @ T(0, y, q(3)) for i in range(12) for y in (-q(48), q(48))])


# ------------------------------------------------------------------ marks of the hand, wear, dirt
def blot(rx, ry, seed, t=.3, n=22, rough=1.):
    """uneven patch with a soft outline: chipped paint, a dab of the brush, a stain"""
    g = np.random.default_rng(seed); a = np.arange(n) * 2 * pi / n; r = .78 + sum(rough * w * g.uniform(.4, 1) * np.cos(k * a + g.uniform(0, 6.3)) for k, w in ((2, .10), (3, .11), (5, .07), (7, .04))); return Manifold.extrude(poly(np.c_[rx * r * np.cos(a), ry * r * np.sin(a)]), t)
_O = [(.30, 1), (.10, .85), (.03, .5), (.12, .1), (.30, 0), (.48, .14), (.54, .5), (.46, .88), (.26, .99)]
PEN = {'0': [_O], 'O': [_O], '1': [[(.12, .74), (.34, 1), (.31, 0)]], '2': [[(.05, .78), (.20, .98), (.42, .95), (.50, .75), (.35, .45), (.02, .03), (.55, .02)]], '3': [[(.05, .95), (.45, .98), (.22, .6), (.48, .42), (.45, .1), (.2, -.02), (.02, .12)]], '4': [[(.38, 1), (.03, .35), (.56, .37)], [(.42, .62), (.38, -.02)]],
       '5': [[(.5, .98), (.12, .97), (.08, .56), (.35, .6), (.52, .35), (.38, .03), (.03, .05)]], '6': [[(.42, .98), (.12, .6), (.04, .25), (.2, 0), (.45, .1), (.48, .35), (.28, .48), (.06, .3)]], '7': [[(.03, .95), (.52, .97), (.2, 0)], [(.12, .5), (.42, .53)]], '8': [[(.45, .85), (.25, 1), (.07, .8), (.25, .55), (.48, .28), (.28, 0), (.05, .22), (.22, .52), (.45, .85)]], '9': [[(.47, .7), (.25, .52), (.06, .72), (.22, .98), (.46, .9), (.46, .55), (.35, 0)]],
       'N': [[(.05, 0), (.07, 1), (.5, .02), (.53, 1)]], 'S': [[(.48, .88), (.28, 1), (.07, .8), (.25, .55), (.48, .3), (.3, 0), (.03, .12)]], 'U': [[(.05, 1), (.06, .25), (.25, 0), (.46, .2), (.5, 1)]], 'T': [[(0, .97), (.58, 1)], [(.3, .98), (.28, 0)]], 'K': [[(.08, 1), (.06, 0)], [(.5, 1), (.08, .45), (.52, 0)]], 'V': [[(.02, 1), (.27, 0), (.55, 1)]], 'M': [[(.02, 0), (.1, 1), (.3, .35), (.52, 1), (.58, 0)]],
       'R': [[(.06, 0), (.08, 1), (.4, .95), (.45, .7), (.1, .5), (.52, 0)]], 'W': [[(0, 1), (.15, 0), (.3, .6), (.45, 0), (.6, 1)]], 'B': [[(.08, 0), (.08, 1), (.4, .9), (.38, .6), (.1, .53), (.48, .4), (.45, .08), (.06, 0)]], 'X': [[(.03, 1), (.52, 0)], [(.5, 1), (.02, 0)]], '-': [[(.08, .5), (.45, .52)]]}
def pen(s, size, seed, t=.35, width=.12):
    """written by hand with a paint pen: strokes with round ends, no letter like the last one"""
    g = np.random.default_rng(seed); x, o = 0, []; w = size * width; c = [(w / 2 * math.cos(a), w / 2 * math.sin(a)) for a in np.arange(6) * pi / 3 + .2]
    for ch in s:
        if ch == ' ': x += .45 * size; continue
        k, sk, tl = g.uniform(.88, 1.1), g.uniform(.05, .2), g.uniform(-.06, .06)
        for st in PEN[ch]:
            p = np.array(st, float) + g.uniform(-.025, .025, (len(st), 2))
            if len(p) > 4: q = np.r_[p[:1], np.stack([.75 * p[:-1] + .25 * p[1:], .25 * p[:-1] + .75 * p[1:]], 1).reshape(-1, 2), p[-1:]]; p = np.r_[q[:1], q[2:-2], q[-1:]] if len(q) > 6 else q
            p = np.c_[(p[:, 0] + sk * p[:, 1]) * size * k + x, (p[:, 1] + tl * p[:, 0]) * size * k + g.uniform(-.03, .03) * size]; o += [CrossSection.hull_points([(u[0] + e, u[1] + f) for u in (a, b) for e, f in c]) for a, b in zip(p, p[1:])]
        x += g.uniform(.68, .80) * size
    q = CrossSection.batch_boolean(o, OpType.Add).simplify(size * .006); x0, y0, x1, y1 = q.bounds(); return Manifold.extrude(q.translate((-(x0 + x1) / 2, -(y0 + y1) / 2)), t)
def by_hand(A):
    g = np.random.default_rng(15); inn = lambda a, r, z, turn=0: pl(a, r, z) @ RY(-90) @ RZ(turn); U = g.uniform
    # paint pen on the poles: number at the open end, batch at the front end, a tick over every stop screw
    zt = G.x0 + (NB - .5) * LB; zf_ = G.x0 + .5 * LB; at = lambda i, z: i * PIT + skew_at(z)
    for i in range(P): A.add('pole_pen_number', pen(f"{i + 1}{'NS'[i % 2]}", q(34), i), 'plastic_black', inn(at(i, zt), Ri + .05, zt + U(-14, 14), U(-5, 5)) @ T(0, U(-6, 6), 0), how='paint pen, by the man who pushed the pole in')
    for k in range(8): A.add('magnet_batch_mark', pen(('B7 40', 'B7 41', 'B8 02', 'B8 03', 'B8 11', 'B9 20', 'B9 21', 'B9 34')[k], q(24), 900 + k), 'paint_blue', [inn(at(i, zf_), Ri + .05, zf_ + U(-30, 30), U(-7, 7)) for i in range(k * 2, P, 16)], how='paint pen')
    ends = (G.x0 - q(16) - q(11.2), G.x1 + q(16) + q(11.2)); hz = Rb - q(24.4) - (BOLT[10][2] + .16 * 10); A.add('pole_stop_tick', box(q(4), q(17), .5, .05), 'marking_red', [RZ(at(i, z)) @ T(hz - .2, y * q(34), z) @ RY(-90) @ RZ(U(-60, 60)) for i in range(P) for z in ends for y in (1, -1)], why='drawn when the torque was checked')
    # scratches where poles slid past each other, filings that the magnets have caught
    for k in range(4): A.add('cover_scratch', Manifold.extrude(poly(sorted_ccw([(0, 0), (q(30 + 14 * k), -q(1.4)), (q(70 + 14 * k), 0), (q(28), q(1.6))])), .12), 'steel_worn', [inn(at(i, z), Ri + .02, z - q(30), U(-14, 14)) @ T(0, U(-20, 20), 0) for i, j in zip(g.integers(0, P, 110), g.integers(0, NB, 110)) for z in [G.x0 + (j + .5) * LB]], why='the pole beside it was pushed in later')
    for k in range(3): h = np.random.default_rng(70 + k); pt = h.normal(size=(22, 3)); pt = pt / np.linalg.norm(pt, axis=1)[:, None] * h.uniform(.5, 1, 22)[:, None] * [q(5), q(9), q(7)]; A.add('iron_filings', Manifold.hull_points(pt), 'cast_raw', [RZ(at(i, G.x1) + s * .72) @ T(Ri + q(7), 0, G.x1 + q(2)) @ RZ(U(-20, 20)) for i, s in zip(g.integers(0, P, 26), g.choice([-1, 1], 26))], why='swarf from the shop hangs on the corners of the magnets')
    # chipped and worn paint
    ringz = lambda n, zs: [(U(0, 360), zs[int(g.integers(0, len(zs)))] + U(-6, 6)) for _ in range(n)]
    for k in range(4): A.add('rib_paint_chip', blot(q(8), q(22), 100 + k, n=18, rough=1.6), 'primer_red', [outw(a, RO - .1, z) for a, z in ringz(60, RING_Z[:3])], why='slings and ladders have knocked the edges'); A.add('rib_bare_edge', blot(q(4), q(12), 120 + k, n=14), 'steel_worn', [outw(a, RO - .1, z) for a, z in ringz(24, RING_Z[:3])])
    for k in range(3): A.add('axial_rib_chip', blot(q(26), q(8), 130 + k, n=18, rough=1.6), 'primer_red', [outw(int(i) * 6, Ro + HO - q(4) - .1, RING_Z[int(r)] + U(80, 640)) for i, r in zip(g.integers(0, NA, 50), g.integers(0, 3, 50))])
    A.add('shackle_wear', ring(q(44), q(42.4), q(176), .2, n=28).translate((0, 0, -q(88))), 'steel_worn', [pl(a, Ro + q(42), RING_Z[0] + q(430)) @ T(0, y, 0) for a in LUGS for y in (0, q(97), -q(97))], why='the shackle pins have rubbed the paint off')
    A.add('lifting_block_chip', blot(q(9), q(30), 190, n=18, rough=1.6), 'steel_worn', [pl(a, Ro + q(84.9), RING_Z[0] + q(430)) @ T(0, y, U(-70, 70)) @ RY(90) @ RZ(90) for a in LUGS for y in (0, q(97), -q(97))])
    A.add('step_wear', ring(22.9, 21.9, q(150), .1, n=12).translate((0, 0, -q(75))).rotate((90, 0, 0)), 'steel_worn', [cone(a, r) @ T(0, U(-20, 20), q(75)) for a in (45, 225) for r in np.arange(q(2820), q(3380), q(250))], why='boots')
    A.add('rung_wear', ring(q(28.8), q(27.9), q(260), .1, n=12), 'steel_worn', [pl(i * 6 + 3 + s * 1.05, Ro + q(66), RING_Z[2] + U(90, 440)) for i in RUNGS for s in (-1, 1)])
    for k in range(3): A.add('bolt_paint_chip', blot(q(23), q(25), 140 + k, .35), 'primer_red', [cone(a, Rm, q(29) - .02) @ polar(16, Dm / 2 + q(45), start=11.25)[j] for a in MAN for j in range(16) if g.random() < .16], why='the socket has turned here more than once')
    # brush and pen on the plates
    for k in range(6): A.add('touch_up_paint', blot(q(170), q(75), 150 + k, .35, 30, 1.3), 'paint_tower', [cone(U(0, 360), r) @ RZ(U(0, 180)) for r in (q(2750), q(2790), q(4840), q(5010))], why='a scratch painted over with what was in the tin')
    for t_, a, r in (('UT OK', 22, 3500), ('VT OK', 58, 4350), ('MT OK', 94, 3380), ('R2 14MM', 130, 4460), ('UT OK', 166, 3560), ('VT OK', 202, 3440), ('W18', 238, 4400), ('MT OK', 274, 3620), ('UT OK', 310, 4300), ('VT OK', 346, 3500)): A.add('weld_test_mark', pen(t_, q(48), a), 'plastic_black', cone(a + 1.0, q(r)) @ RZ(U(-12, 12)), how='marker pen, by the weld inspector'); A.add('weld_test_mark', pen(t_, q(48), a + 1), 'marking_white', pl(36 * ((a - 22) // 36) + 5.1, q(r) - q(260), ZB1) @ RZ(U(-12, 12)))
    for k in range(3):
        for j in range(3): A.add('weld_test_mark', pen(('UT OK', 'VT', 'UT 7')[(j + k) % 3], q(44), 950 + 3 * j + k), 'plastic_black', outw([4.1, 45.1, 86.1][j] + k * 120 + .9, Ro + COAT - .05, RING_Z[j] + q(130)) @ RZ(90 + U(-8, 8)))
    # brake disc: lines worn by the pads, match marks over the joints, grease round the bushes, first rust
    b0 = G.brake_disc_r[0]; z1 = G.brake_disc_x[1]; seg = 360 / NS_; sl = CrossSection.batch_boolean([slot(q(100), q(18), 8).translate((q(4822), 0)).rotate(a) for a in np.arange(-12.5, 13, 5)], OpType.Add)
    wear = CrossSection.batch_boolean([sector(b0 + q(r), b0 + q(r + w), -seg / 2 + .05, seg / 2 - .05, 14) for r, w in ((7, 2), (21, 1.2), (26, 3), (48, 1), (63, 2.5), (69, 1), (92, 2.5))], OpType.Add) - sl; A.add('pad_track_line', Manifold.extrude(wear, .15), 'steel_worn', [RZ(seg * (i + .5)) @ T(0, 0, z1 - .02) for i in range(NS_)], why='grit between pad and disc')
    for k in range(3): A.add('disc_flash_rust', blot(q(4 + 2 * k), q(20 + 11 * k), 160 + k, .15, 18, 1.5), 'rust', [pl(a, q(4884) + U(-4, 4), z1) for a in U(0, 360, 14)], why='salt air on bare steel'); A.add('lock_bush_grease', Manifold.extrude(blot(q(90), q(84), 170 + k, 1, 40).slice(.5) - circle(BOD + .6, 40), .8), 'grease', [pl(30 * i + 15 + a, RL, z1 + .4) @ RZ(U(0, 360)) for i in range(NS_) for j, a in enumerate((-10, 0, 10)) if (i * 3 + j) % 6 == k])
    A.add('disc_match_mark', box(q(60), 5, .5, .05), 'marking_white', [aft(30 * i + d, q(5085) - q(6), z1 + .7) @ RZ(90) for i in range(NS_) for d in (-.42, .42)], why='each piece goes back beside its old neighbour', how='paint pen')
    # hub ring: a chalk line from shaft to rotor, oil that came with the tensioner
    for k in range(3): A.add('tensioner_oil', blot(q(30), q(20), 180 + k, .25), 'oil', [RZ(360 / MB.rotor_n * (int(i) + 1)) @ T(q(2420), 0, ZH + q(100)) @ RZ(U(0, 180)) for i in g.integers(0, 96, 9)], why='a few drops from the hydraulic tensioner')


def build():
    A = Asm('gen_rotor', F.SHAFTZ); rim(A); poles(A); box_front(A); shaft_joint(A); open_end(A); by_hand(A); return A

if __name__ == '__main__':
    import time, collections; t = time.time(); A = build(); c = collections.Counter(); k = collections.Counter()
    for p in A.parts: n = p['solid'].num_tri(); c[p['name']] += n * len(p['at']); k[p['name']] += len(p['at']); assert n <= 60000, (p['name'], n)
    for n, v in c.most_common(): print(f'{n:28s}{k[n]:6d}{v:10d}')
    print(A.pieces(), 'pieces', A.kinds(), 'kinds', sum(c.values()), 'triangles', round(time.time() - t, 1), 's')
