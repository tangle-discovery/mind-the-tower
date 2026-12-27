"""Direct drive generator: wound stator segments inside, magnet rotor outside, brake disc, frame. Built along the shaft."""
from layout import *


def rt(r, a):
    """radius and angle from the vertical -> (y, z) with y to the left"""
    return (-r * math.sin(a), r * math.cos(a))


KEY_TEETH = lambda k: (k // 2 - 4, k // 2 + 3) if k >= 8 else (0, k - 1)          # the two teeth of a segment that carry a dovetail
BOLT_TEETH = lambda k: sorted({0, k // 2 - 3, k // 2 - 1, k // 2, k // 2 + 2, k - 1} - set(KEY_TEETH(k)))


def seg_poly(E, teeth):
    """closed sheet with yoke; sheets end in the middle of a slot"""
    N = E.slots; tp = 2 * math.pi / N; hw = E.tooth_w / 2; a0 = -teeth / 2 * tp; P_ = []
    w0 = E.r_so - q(4); wd = q(rg('wedge_groove_depth_mm', 4))
    for i in range(teeth):
        c_ = a0 + (i + .5) * tp
        pt = lambda x, y: rt(math.hypot(x, y), c_ + math.atan2(y, x))
        tip = math.sqrt(E.r_so ** 2 - hw ** 2); fl = math.sqrt(E.r_sb ** 2 - hw ** 2)
        if i == 0: P_.append(rt(E.r_sb, a0 + q(.25) / E.r_sb))
        P_ += [pt(fl, -hw), pt(w0 - q(14), -hw), pt(w0 - q(9), -hw + wd), pt(w0 - q(5), -hw + wd), pt(w0, -hw), pt(tip, -hw), pt(E.r_so, 0), pt(tip, hw), pt(w0, hw), pt(w0 - q(5), hw - wd), pt(w0 - q(9), hw - wd), pt(w0 - q(14), hw), pt(fl, hw)]
    a1 = a0 + teeth * tp
    P_.append(rt(E.r_sb, a1 - q(.25) / E.r_sb))
    k = teeth
    for j in range(k + 1):
        P_.append(rt(E.r_sy, a1 - (a1 - a0) * j / k + (q(.25) / E.r_sy if j == k else -q(.25) / E.r_sy if j == 0 else 0)))
        i = k - 1 - j; c_ = a0 + (i + .5) * tp; pt = lambda x, y: rt(math.hypot(x, y), c_ + math.atan2(y, x))
        if i in KEY_TEETH(k): b_ = math.sqrt(E.r_sy ** 2 - q(12) ** 2); P_ += [pt(b_, q(12)), pt(E.r_sy + q(14), q(20)), pt(E.r_sy + q(18), q(20)), pt(E.r_sy + q(18), -q(20)), pt(E.r_sy + q(14), -q(20)), pt(b_, -q(12))]      # dovetail for a frame key, behind the middle of a tooth where the yoke carries least
        elif i >= 0: P_.append(rt(E.r_sy, c_))
    return P_


def prism_mesh(poly, u0, u1, fin, caps=True, fin_side=None, m=None, skip=None):
    m = m or Mesh(); P_ = np.array(poly, float); n = len(P_); area = sum(P_[i][0] * P_[(i + 1) % n][1] - P_[(i + 1) % n][0] * P_[i][1] for i in range(n)) / 2
    if area < 0: P_ = P_[::-1]
    V, I = [], []
    for i in range(n):
        if skip and skip(P_[i], P_[(i + 1) % n]): continue
        a, b = P_[i], P_[(i + 1) % n]; k = len(V)
        V += [(u0, *a), (u0, *b), (u1, *b), (u1, *a)]; I += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
    m.add(V, I, fin_side or fin)
    if caps:
        t = _tri(P_)
        m.add([(u1, *p) for p in P_], t, fin); m.add([(u0, *p) for p in P_], t[:, [0, 2, 1]], fin)
    return m


def _tri(P_):
    from core import _earcut
    return _earcut(np.asarray(P_))


def prism(poly, u0, u1):
    f = Face(Wire.make_polygon([Vector(u0, *p) for p in poly], close=True))
    s = extrude(f, amount=u1 - u0, dir=(1, 0, 0)); return s


def build(R_):
    E = L.E; N = E.slots; tp = 2 * math.pi / N; rc = E.r_so; seg = E.nseg; tps = N // seg; ref = D['masses']['reference_items']
    t0 = [R('x', 360 * i / seg) for i in range(seg)]
    # ------------------------------------------------ stator segment core
    poly = seg_poly(E, tps); nd_ = E.ducts; pk_ = (E.stack - nd_ * E.duct_w) / (nd_ + 1); tca = lambda i: math.degrees((i - (tps - 1) / 2) * tp); rcb = E.r_sy + q(26); hb_ = lambda s_, u_, l_: s_ - [Rot(tca(i), 0, 0) * Pos(u_ - 1, 0, rcb) * Rot(0, 90, 0) * Cylinder(q(9), l_ + 2, align=(Align.CENTER, Align.CENTER, Align.MIN)) for i in BOLT_TEETH(tps)]
    pack = hb_(prism(poly, E.u0, E.u0 + pk_), E.u0, pk_); core = Compound(children=[pack.moved(Location((k * (pk_ + E.duct_w), 0, 0))) for k in range(nd_ + 1)])      # one packet, placed 37 times
    def core_mesh():
        """yoke and teeth as one bar up to the wedge groove, tooth tips as the real packets with the air ducts between them"""
        m = Mesh(); cut = E.r_so - q(4.2); low = [p if math.hypot(*p) < cut else tuple(np.array(p) * cut / math.hypot(*p)) for p in poly]; prism_mesh([p for i, p in enumerate(low) if math.dist(p, low[i - 1]) > q(.4)], E.u0, E.u1, 'lamination_stack', True, m=m)
        nd = E.ducts; pk = (E.stack - nd * E.duct_w) / (nd + 1); hw = E.tooth_w / 2; tip = math.sqrt(E.r_so ** 2 - hw ** 2)
        for i in range(tps):
            c_ = (-tps / 2 + i + .5) * tp; pt = lambda x, y: rt(math.hypot(x, y), c_ + math.atan2(y, x)); P5 = [pt(E.r_so - q(4.4), -hw), pt(tip, -hw), pt(E.r_so, 0), pt(tip, hw), pt(E.r_so - q(4.4), hw)]
            for k in range(nd + 1): a = E.u0 + k * (pk + E.duct_w); prism_mesh(P5, a, a + pk, 'lamination_stack', True, m=m)
        return m
    R_.part('stator_core', f'Stator segment core, {tps} teeth', core, core_mesh(), simple=prism(poly, E.u0, E.u1), qty=seg, material='M350-50A electrical steel, 0.5 mm, C5 varnish', dens='lamination', process='sheets punched, lapped half on half, pressed and welded on the back', finish='lamination_stack',
            located='two dovetail keys on the frame rim', held='two dovetail keys, 28 screws M16 from inside the drum', access='from both ends with the rotor off; one segment lifts out radially', ref=None, parent='drive', at=t0, note='20 segments, joints in mid slot, so no coil crosses a joint')
    # end pressure plates with fingers
    pp = seg_poly(E, tps); fins = [p for p in pp]
    th = q(22); fing = Mesh()
    for (a, b) in ((E.u0 - th, E.u0), (E.u1, E.u1 + th)): prism_mesh([(y * 1., z * 1.) for y, z in pp], a, b, 'machined', True, m=fing)
    ps = [hb_(prism(pp, a, b), a, b - a) for a, b in ((E.u0 - th, E.u0), (E.u1, E.u1 + th))]
    R_.part('stator_pressure', 'End pressure plates with tooth fingers (pair)', Compound(children=ps), fing, qty=seg, material='1.4301 stainless, non magnetic', process='laser cut 22 mm', finish='machined', located='core bolts', held='6 through bolts M16 behind the teeth', access='from the ends', parent='drive', at=t0)
    # bolts through the stack, keys in the yoke, screws from inside the frame
    db = mbolt(q(16)); cbm = Mesh(); lc = E.stack + 2 * th + 2.4 * db
    for i in BOLT_TEETH(tps):
        for u_, a_ in ((E.u0 - th, -90), (E.u1 + th, 90)): fm_add(cbm, xfm(bolt_mesh(db, .3 * db), R('x', tca(i)) @ T(u_ * 1e-3, 0, rcb * 1e-3) @ R('y', a_)))
    R_.part('stator_core_bolts', f'Through bolt M{db} with two nuts, insulated by a tube', mesh=cbm, qty=len(BOLT_TEETH(tps)) * seg, material='1.4301 A2-70, glass epoxy tube', process='bought', finish='machined', located='holes behind the teeth', held='tightened to 40 kN each, 0.7 MPa on the sheets', access='both ends', parent='drive', at=t0, step=False, mass=math.pi / 4 * db ** 2 * lc * 7.9e-6 + .1 * S ** 3)
    ky = [(-q(11.5), E.r_sy + q(.5)), (q(11.5), E.r_sy + q(.5)), (q(19.2), E.r_sy + q(14)), (q(19.2), E.r_sy + q(17.4)), (-q(19.2), E.r_sy + q(17.4)), (-q(19.2), E.r_sy + q(14))]; tk = [m_ @ R('x', tca(i)) for m_ in t0 for i in KEY_TEETH(tps)]
    E.key_u = [E.u0 + q(x) * E.stack / q(2170) for x in (60, 150, *(320 + 170 * i for i in range(10)), 2020, 2110)]; ksm = Mesh()
    for u_ in E.key_u: fm_add(ksm, xfm(bolt_mesh(db, 0, nut=.63), T(u_ * 1e-3, 0, E.r_si * 1e-3) @ R('x', 180)))
    R_.part('stator_key', 'Dovetail key, holds a stator segment to the drum', prism(ky, E.u0, E.u1), prism_mesh(ky, E.u0, E.u1, 'machined'), qty=2 * seg, material='42CrMo4+QT', process='drawn section, sawn, 14 threads', finish='machined', located='slot in the yoke', held=f'{len(E.key_u)} screws M{db}', access='slides out along the shaft once its screws are slack', parent='drive', at=tk, note='the magnets pull each segment outward with 669 kN; the 28 screws of a segment clamp with 1960 kN')
    R_.part('stator_key_screws', f'Screw M{db} 8.8 into the dovetail key', mesh=ksm, qty=2 * seg * len(E.key_u), material='8.8 zinc flake', process='bought', finish='galvanised', located='holes in the drum', held='70 kN of preload, tightened by torque', access='from inside the drum, through the 620 mm ways', parent='drive', at=tk, step=False, mass=math.pi / 4 * db ** 2 * (E.stator_rim + 2.2 * db) * 7.85e-6)
    # ------------------------------------------------ coils
    hw = E.tooth_w / 2 + q(rg('slot_liner_mm', .5)); wi = q(rg('coil_side_width_mm')); r0c = E.r_sb + q(rg('slot_bottom_pad_mm', 1.5)); r1c = r0c + q(rg('coil_side_height_mm'))
    E.coil_w, E.coil_h = wi, r1c - r0c
    half = E.stack / 2 + th + q(4); hb_ = 0
    def loop(off, k=13):
        """the way round one tooth in the (u, y) plane: two straight sides and a true half circle at each end, as wide as the strip can bend on edge"""
        rr = hw + off; return [(E.uc + sg * half + rr * math.cos(b), rr * math.sin(b)) for sg, a_ in ((1, -90), (-1, 90)) for b in [math.radians(a_ + 180 * j / (k - 1)) for j in range(k)]]
    laps, h_tape = 7, q(.9)
    def coil_mesh():
        """one closed bar bent round the tooth; on the heads the mica tape lies half over itself, so every lap ends in a small step"""
        m = Mesh(); sec = []
        for sg, a_ in ((1, -90), (-1, 90)):
            for j in range(laps):
                for f in (0, .5, 1): b = math.radians(a_ + 180 * (j + f) / laps); sec.append((sg * half, b, h_tape * f))
        def ring(cx, b, d):
            c_, s_ = math.cos(b), math.sin(b); P = lambda r, z: (E.uc + cx + r * c_, r * s_, z); return [P(hw - d, r0c - d), P(hw + wi + d, r0c - d), P(hw + wi + d, r1c + d), P(hw - d, r1c + d)], [(0, 0, -1), (c_, s_, 0), (0, 0, 1), (-c_, -s_, 0)], (-s_, c_, 0)
        S_ = [ring(*x) for x in sec]; n = len(S_)
        for i in range(n):
            (A_, NA, tA), (B_, NB, tB) = S_[i], S_[(i + 1) % n]; step = abs(sec[i][2] - h_tape) < 1e-9 and sec[i][1] == sec[(i + 1) % n][1] and sec[i][0] == sec[(i + 1) % n][0]
            for k in range(4):
                l = (k + 1) % 4; q4 = [A_[k], A_[l], B_[l], B_[k]]; N4 = [tA] * 4 if step else [NA[k], NA[k], NB[k], NB[k]]; m.add(q4, [(0, 2, 1), (0, 3, 2)], 'copper_insulated', N4)
        return m
    def coil_full():
        m = coil_mesh(); u_ = E.uc + half; hz = r0c
        for y, z in ((-hw - wi * .5, r0c + q(16)), (hw + wi * .5, r1c - q(16))):          # start and finish of the winding leave at the rear and turn in to the rings
            z1_ = E.r_sy - q(34); box_mesh(u_ + q(2), u_ + q(9), y - q(10.5), y + q(10.5), z1_, z + q(3), 'copper_insulated', m); box_mesh(u_ + q(9), u_ + q(12), y - q(12), y + q(12), z1_ + q(18), z1_ + q(46), 'laminate_bare', m)
        return m
    fo = Face(Wire.make_polygon([Vector(x, y, r0c) for x, y in loop(wi)], close=True), [Wire.make_polygon([Vector(x, y, r0c) for x, y in loop(0)], close=True)])
    coil = extrude(fo, amount=r1c - r0c, dir=(0, 0, 1))
    ta = [R('x', 360 * (i + .5) / N) for i in range(N)]
    phase = 'AabBCcaABbcC'  # 12 slots, 10 poles, double layer; capital and small letters wind opposite ways
    R_.part('stator_coil', 'Tooth coil, form wound', coil, coil_full(), qty=N, material='Cu-ETP strip, mica tape, VPI epoxy class H', dens='copper', process='wound on a former, taped, slid over the tooth, whole segment vacuum impregnated', finish='copper_insulated', located='tooth', held='slot wedge', access='segment out, wedge driven out axially',
            parent='drive', at=ta, mass=rg('copper_mass_t') * 1e3 * S ** 3 / N * 1.12, note='copper from analysis/nacelle/generator plus 12 percent for insulation, leads and connections', extras=dict(winding='12 slots per 10 poles: ' + phase))
    # every head is tied to the ring under it with loops of glass cord, and a felt block sits between neighbours
    ls = Mesh(); crown = half + hw; rx = (crown - q(1), crown + q(27)); rz = (r0c - q(26), r0c - q(2)); tc, wc = q(2.6), q(2.6); G_ = lambda d: [(crown - h_tape - d, r1c + h_tape + d), (crown + wi + h_tape + d, r1c + h_tape + d), (rx[1] + d, rz[1]), (rx[1] + d, rz[0] - d), (rx[0] - d, rz[0] - d), (crown - h_tape - d, r0c)]
    for sg in (1, -1):
        for y in (-q(11), -q(3.5), q(3.5), q(11)):
            O_, I_ = [(E.uc + sg * x, z) for x, z in G_(tc)], [(E.uc + sg * x, z) for x, z in G_(q(.1))]; ne = len(O_)
            for i in range(ne):
                j = (i + 1) % ne; o0, o1, i0, i1_ = [np.array(v_) for v_ in (O_[i], O_[j], I_[i], I_[j])]; P3 = lambda p_, s2: (p_[0], y + s2 * wc, p_[1])
                for q4 in ([P3(o0, -1), P3(o1, -1), P3(o1, 1), P3(o0, 1)], [P3(i0, 1), P3(i1_, 1), P3(i1_, -1), P3(i0, -1)], [P3(o0, 1), P3(o1, 1), P3(i1_, 1), P3(i0, 1)], [P3(i0, -1), P3(i1_, -1), P3(o1, -1), P3(o0, -1)]): ls.add(q4, [(0, 1, 2), (0, 2, 3)] if sg > 0 else [(0, 2, 1), (0, 3, 2)], 'laminate_bare')
        yb = (E.slot_w / 2 - wi - q(rg('slot_liner_mm', .5))) + q(1.5); rot = 2 * math.pi / N / 2; xb = E.uc + sg * (half + q(4)); M_ = Mesh(); box_mesh(xb - q(9), xb + q(9), -yb, yb, r1c - q(20), r1c + q(2.5), 'laminate_bare', M_); fm_add(ls, xfm(M_, R('x', math.degrees(rot))))
    R_.part('coil_lashing', 'Cord loops that tie a coil head to its ring, and the felt block to the next coil, both ends', mesh=ls, qty=N, material='glass cord soaked in epoxy, glass felt', dens='epoxy_glass', process='tied by hand before the segment is dipped', finish='laminate_bare', located='coil heads', held='cured resin', access='from both ends', parent='drive', at=[R('x', 360 * (i + .5) / N) for i in range(N)], mass=.35 * S ** 3, step=False, kind='assumed')
    for K, x0 in (('front', E.uc - half - hw - q(27)), ('rear', E.uc + half + hw - q(1))):
        pr = [(x0, r0c - q(26)), (x0 + q(28), r0c - q(26)), (x0 + q(28), r0c - q(2)), (x0, r0c - q(2))]
        R_.part(f'surge_ring_{K}', f'Ring that ties the coil heads, {K}', rev(pr), lathe(pr, None, 'laminate_bare', 160), material='glass epoxy, wound', dens='epoxy_glass', process='filament wound in 20 arcs, scarfed', finish='laminate_bare', located='coil heads', held='lashing', access='from the ends', parent='drive')
    # wedges in pieces, with slits over the air ducts
    wy = E.slot_w / 2; w1 = E.r_so - q(4); gd = q(rg('wedge_groove_depth_mm', 4)) - q(.6)
    wp = [(-(wy + gd), w1 - q(8.6)), (wy + gd, w1 - q(8.6)), (wy + gd, w1 - q(5)), (wy - q(1), w1), (-(wy - q(1)), w1), (-(wy + gd), w1 - q(5))]
    npw = 7; lw = (E.stack + q(16)) / npw; wm_ = Mesh(); wsh = []
    for k in range(npw): a = E.u0 - q(8) + k * lw; prism_mesh(wp, a + q(.8), a + lw - q(.8), 'laminate_bare', True, m=wm_); wsh.append(prism(wp, a + q(.8), a + lw - q(.8)))
    R_.part('slot_wedge', f'Slot wedge, magnetic glass epoxy, {npw} pieces', Compound(children=wsh), wm_, qty=N, material='iron filled glass epoxy, mu_r about 3', dens='epoxy_glass', process='pultruded, cut to length', finish='laminate_bare', located='tooth grooves', held='driven in over a ripple spring', access='from the end with a brake disc sector off',
            parent='drive', at=[R('x', 360 * i / N) for i in range(N)])
    # ------------------------------------------------ connection rings: four systems, each a quarter with three phases and a star point
    ns_ = int(rg('three_phase_systems', 4)); nr_ = 4
    for k in range(nr_):
        r_ = E.r_sy - q(48) - k * q(34); uu = E.uc + half + q(16)
        pr = [(uu, r_), (uu + q(12), r_), (uu + q(12), r_ + q(24)), (uu, r_ + q(24))]; nm = ('phase U', 'phase V', 'phase W', 'star point')[k]
        R_.part(f'phase_ring_{k + 1}', f'Connection ring, {nm}, one per system', rev(pr, None, 360 / ns_ - 3), lathe(pr, None, 'copper_insulated', 40, a0=0, a1=360 / ns_ - 3), qty=ns_, material='Cu-ETP bar 24 x 12, taped', dens='copper', process='rolled, brazed on site', finish='copper_insulated', located='glass epoxy cleats on the frame', held='cleats', access='from the rear', parent='drive', at=[R('x', 360 * j / ns_ + 1.5) for j in range(ns_)])
    clt = Mesh(); box_mesh(E.uc + half - q(4), E.uc + half + q(36), -q(16), q(16), E.r_sy - q(170), E.r_sy - q(14), 'laminate_bare', clt)
    R_.part('ring_cleat', 'Cleat for the connection rings', mesh=clt, qty=40, material='glass epoxy', dens='epoxy_glass', process='milled', finish='laminate_bare', located='frame', held='2 bolts M12', access='rear', parent='drive', step=False, mass=.9 * S ** 3, at=[R('x', 9 * i + 4.5) for i in range(40)])
    # ------------------------------------------------ stator frame weldment
    rt_, t_t = E.r_tube, E.t_tube; uf1, uf0 = L.u_bed, L.u_bed - E.t_sfl; a_, b_ = E.u_sp; tpz = E.t_sp; ro = E.r_sy; ri = E.r_si
    tube = [(a_ - q(30), rt_), (uf1, rt_), (uf1, E.r_sfl + .1), (uf1 + q(25), E.r_sfl + .1), (uf1 + q(25), E.r_sfl + q(28)), (uf0, E.r_sfl + q(28)), (uf0, rt_ + t_t), (a_ - q(30), rt_ + t_t)]      # the lip over the bedplate flange centres the stator
    F_ = rev(tube, {6: q(30)}) - [Rot(45 * i + 22.5, 0, 0) * Pos((b_ + uf0) / 2, 0, rt_) * Cylinder(q(150), q(400)) for i in range(8)]; fb = L.stator_bolt; nf = 72; F_ = ring_holes(F_, uf0 - 1, uf1 + 1, E.st_pcd, fb + 3, nf); 
    nw = 20; rman = (rt_ + t_t + ri) / 2; holes = lambda rr, dd, n_, ph: [Rot(ph + 360 * i / n_, 0, 0) * Pos(a_ - q(100), 0, rr) * Rot(0, 90, 0) * Cylinder(dd / 2, (b_ - a_) + q(400), align=(Align.CENTER, Align.CENTER, Align.MIN)) for i in range(n_)]
    man = holes(rman, q(620), nw, 180 / nw)
    P1 = rev([(a_, rt_ + t_t), (a_ + tpz, rt_ + t_t), (a_ + tpz, ri), (a_, ri)]) - man; P2 = rev([(b_ - tpz, rt_ + t_t), (b_, rt_ + t_t), (b_, ri), (b_ - tpz, ri)]) - man
    rim = rev([(E.u0 + q(20), ri), (E.u1 - q(20), ri), (E.u1 - q(20), ro), (E.u0 + q(20), ro)])
    dk = mbolt(q(16)) / 2 + q(.75); pr_ = [(E.u0 + q(20), ri), (E.u1 - q(20), ri), (E.u1 - q(20), ro), (E.u0 + q(20), ro)]; w_ = rev(pr_, None, 360 / seg); c_ = w_.center(CenterOf.MASS); w_ = Rot(-math.degrees(math.atan2(-c_.Y, c_.Z)), 0, 0) * w_
    w_ = w_ - [Rot(tca(i), 0, 0) * Pos(u_, 0, (ri + ro) / 2) * Cylinder(dk, ro - ri + q(20)) for i in KEY_TEETH(tps) for u_ in E.key_u]; w_ = w_.solids()[0] if len(w_.solids()) == 1 else w_; rim = [w_.moved(Location((0, 0, 0), (360 * s_ / seg, 0, 0))) for s_ in range(seg)]      # one ring in truth; drawn as twenty like arcs so the file holds the 28 key holes once
    webs = []; tw = q(20)
    for i in range(nw):
        w = Pos((a_ + b_) / 2, 0, (rt_ + t_t + ri) / 2) * Box(b_ - a_ - 2 * tpz, tw, ri - rt_ - t_t + q(6))
        w -= Pos((a_ + b_) / 2, 0, rman) * Rot(90, 0, 0) * Cylinder(q(380), q(100)); webs.append(Rot(360 * i / nw, 0, 0) * w)
    fr = Compound(children=[F_, P1, P2] + rim + webs)
    fm = mesh_of(F_, 'cast_paint', 8, .3, lambda f: f.geom_type == GeomType.PLANE and abs(f.normal_at(f.center()).X) > .99 and f.center().X > uf1 - 1)
    for sh_ in (P1, P2): fm_add(fm, mesh_of(sh_, 'cast_paint', 5, .9))
    fm_add(fm, lathe([(E.u0 + q(20), ri), (E.u1 - q(20), ri), (E.u1 - q(20), ro), (E.u0 + q(20), ro)], None, 'cast_paint', 120, fins={2: 'machined'}))
    w1_ = mesh_of(webs[0], 'cast_paint', 8, .8)
    for i in range(nw): fm_add(fm, xfm(w1_, R('x', 360 * i / nw)))
    R_.part('stator_frame', 'Stator frame, welded drum with two plates and twenty webs', fr, fm, simple=Compound([F_, P1, P2, rev(pr_)] + webs), material='S355J2+N plate 20, 35, 45 and 46.6 mm', process='welded, stress relieved, rim turned to 0.3 mm run out', finish='cast_paint', located='25 mm lip over the bedplate flange, 0.1 mm of play', held=f'{nf} studs M{fb}; eight 300 mm hand holes in the tube reach the rear seal', access='620 mm ways through both plates',
            parent='drive', ref=None)
    # ------------------------------------------------ rotor
    up = E.u_rp; tb_, tf_, tr = q(v('rotor_plate_back')), q(v('rotor_plate_front')), q(v('rotor_rib')); h0, h1 = q(v('rotor_box_depth_in')), q(v('rotor_box_depth_out')); rr0 = E.rot_pcd / 2 - q(85); rhub = L.r_shfl + .1; rc = rhub + q(70); uh = up + q(100)
    hubr = [(up, rr0), (uh, rr0), (uh, rc), (up + tb_ - h0, rc), (up + tb_ - h0, rhub), (up, rhub)]                    # forged ring, L section: flange behind the shaft flange, collar round it
    HR = ring_holes(rev(hubr, {3: q(10), 4: q(10)}), up - 1, uh + 1, E.rot_pcd, L.rot_bolt + 3, 90); nr = 20; rm2 = (rc + E.r_ri) / 2
    uf_ = lambda r: up + tb_ - h0 + (h0 - h1) * (r - rc) / (E.r_ro - rc)                                                    # front plate is a shallow cone
    man2 = [Rot(9 + 360 * i / nr, 0, 0) * Pos(up - h0 - q(50), 0, rm2) * Rot(0, 90, 0) * Cylinder(q(290), h0 + q(300), align=(Align.CENTER, Align.CENTER, Align.MIN)) for i in range(nr)]
    PL = rev([(up, rc - q(2)), (up + tb_, rc - q(2)), (up + tb_, E.r_ro), (up, E.r_ro)]) - man2
    PF = rev([(uf_(rc), rc - q(2)), (uf_(rc) + tf_, rc - q(2)), (uf_(E.r_ro) + tf_, E.r_ro), (uf_(E.r_ro), E.r_ro)]) - man2
    CL = [(uf_(E.r_ro) + tf_ - q(1), E.r_ro - q(42)), (up + q(1), E.r_ro - q(42)), (up + q(1), E.r_ro), (uf_(E.r_ro) + tf_ - q(1), E.r_ro)]
    slv = [Rot(9 + 360 * i / nr, 0, 0) * (Pos(uf_(rm2) - q(12), 0, rm2) * Rot(0, 90, 0) * (Cylinder(q(302), up + tb_ + q(12) - uf_(rm2), align=(Align.CENTER, Align.CENTER, Align.MIN)) - Cylinder(q(290), h0 + q(400)))) for i in range(nr)]
    rb_ = extrude(face_xz([(up + q(1), rc - q(1)), (uf_(rc) + tf_ - q(1), rc - q(1)), (uf_(E.r_ro - q(40)) + tf_ - q(1), E.r_ro - q(40)), (up + q(1), E.r_ro - q(40))]), amount=tr / 2, both=True)
    ribs = [Rot(360 * i / nr, 0, 0) * rb_ for i in range(nr)]
    RP = Compound(children=[HR, PL, PF, rev(CL)] + ribs + slv)
    rm = lathe(hubr, None, 'machined', 120); [fm_add(rm, mesh_of(x, 'paint_marine', 3, .9)) for x in (PL, PF)]; fm_add(rm, lathe(CL, None, 'paint_marine', 240)); s1m = mesh_of(slv[0], 'paint_marine', 6, .6); r1m = mesh_of(rb_, 'paint_marine', 8, .8)
    for i in range(nr): fm_add(rm, xfm(s1m, R('x', 360 * i / nr))); fm_add(rm, xfm(r1m, R('x', 360 * i / nr)))
    R_.part('rotor_plate', 'Generator rotor front, closed box: two plates, twenty webs, forged hub ring', RP, rm, material='S355J2+N plate 28, 22 and 16 mm; ring S355NL forged', process='welded through the hand holes, stress relieved, hub face turned', finish='paint_marine', located='collar fits over the shaft flange, 0.1 mm of play', held=f'90 bolts M{L.rot_bolt}', access='580 mm sleeves through the box into the generator, closed with covers at sea', parent='spin', note='a flat plate with ribs let the open end sag 10 mm, see analysis/nacelle/airgap.py')
    R_.part('rotor_bolts', f'Bolt M{L.rot_bolt}, generator rotor to shaft', mesh=bolt_mesh(L.rot_bolt, .3 * L.rot_bolt), qty=90, material='10.9 zinc flake', process='bought', finish='galvanised', located='holes', held='hydraulic tensioner', access='from behind the plate through the 600 mm ways', parent='spin', step=False, mass=math.pi / 4 * L.rot_bolt ** 2 * 7.5 * L.rot_bolt * 7.85e-6,
            at=[R('x', 360 * i / 90) @ T(uh * 1e-3, 0, E.rot_pcd / 2e3) @ R('y', 90) for i in range(90)])
    E.r_rb = E.r_mi + q(.6) + E.magnet_h + q(.3) + q(12.5)      # bore of the rim: hood, magnet, glue, carrier
    rimp = [(up + tb_, E.r_rb), (E.u_rim1, E.r_rb), (E.u_rim1, E.r_ro + q(70)), (E.u_rim1 - q(60), E.r_ro + q(70)), (E.u_rim1 - q(90), E.r_ro), (up + tb_, E.r_ro)]
    R_.part('rotor_rim', 'Rotor rim, magnetic yoke and carrying ring in one', rev(rimp), lathe(rimp, None, 'paint_marine', 240, fins={0: 'machined', 1: 'machined'}), material='S355J2+N, rolled and butt welded from 125 mm plate', process='rolled in three courses, welded, annealed, bore turned round to 1 mm', finish='paint_marine', located='front plate', held='full weld to the front plate',
            access='outside is in the wind', parent='spin')
    # ------------------------------------------------ magnets
    nb = int(rg('magnet_blocks_per_pole', 9)); np_ = E.poles; hm, wm = E.magnet_h, E.magnet_w; rb0 = E.r_ri; ch = q(2.5); hood = q(.6); gap = q(.3)
    lbl = q(rg('magnet_block_length_mm', 240)); nl_ = max(1, round(E.stack / lbl)); nw_ = max(1, round(nb / nl_)); lb = (E.stack - (nl_ - 1) * gap) / nl_; wb = (wm - (nw_ - 1) * gap) / nw_
    mm = Mesh(); zi = E.r_mi + hood; zt_ = zi + hm      # the hood lies under the magnet, so the magnet starts 0.6 mm further out than the field model has it: 0.9 percent less field by hand, 58.4 / (58.4 + 1.05 x 10.8) against 10.2
    prof = [(-wm / 2 + ch, zi), (wm / 2 - ch, zi), (wm / 2, zi + ch), (wm / 2, zt_), (-wm / 2, zt_), (-wm / 2, zi + ch)]
    mm = prism_mesh(prof, E.u0, E.u1, 'magnet_coated')                          # one closed bar; the glue joints between blocks lie on it as thin dark strips, closed front and back
    def strip(a0, a1, y0, y1): z = zi - q(.25); c_ = [(a0, y0, z), (a1, y0, z), (a1, y1, z), (a0, y1, z)]; mm.add(c_, [(0, 2, 1), (0, 3, 2)], 'rubber'); mm.add(c_, [(0, 1, 2), (0, 2, 3)], 'rubber')
    jw = q(.5); yw = wm / 2 - ch
    for i in range(1, nl_): a = E.u0 + E.stack * i / nl_; strip(a - jw, a + jw, -yw, yw)
    for j in range(1, nw_): y = -wm / 2 + wm * j / nw_; strip(E.u0, E.u1, y - jw, y + jw)
    block = Box(lb, wb, zt_ - zi); ms = [block.moved(Location((E.u0 + i * (lb + gap) + lb / 2, -wm / 2 + j * (wb + gap) + wb / 2, (zi + zt_) / 2))) for i in range(nl_) for j in range(nw_)]
    pol = [dict(pole='N' if i % 2 == 0 else 'S') for i in range(np_)]
    R_.part('magnet_row', f'Magnet row for one pole, {nl_} by {nw_} blocks glued together, insulated from each other', Compound(children=ms), mm, simple=prism(prof, E.u0, E.u1), qty=np_, material='NdFeB ' + str(rg('magnet_grade', 'N40SH')) + ', aluminium vapour coat', dens='ndfeb', process='sintered, ground, coated, glued to the carrier, magnetised in the carrier', finish='magnet_coated', located='carrier', held='glue and stainless hood', access='carrier slides out along the shaft', parent='spin',
            at=[R('x', 360 * (i + .5) / np_) for i in range(np_)], extras=dict(note='poles alternate: even index has its north pole towards the stator'), names=[f"magnet_row__{i:03d}_{'NS'[i % 2]}" for i in range(np_)])
    # carrier plate with milled edges, and an end stop at each end
    pp_ = 2 * math.pi * rb0 / np_; cwid = pp_ - q(22); cz0 = zt_ + q(.3); cz1 = cz0 + q(12); ex = q(14)      # 0.3 mm of glue, 12 mm of plate, back turned to the bore of the rim
    back = lambda w, r_: [(y, math.sqrt(r_ ** 2 - y ** 2)) for y in np.linspace(w / 2, -w / 2, 5)]
    cp = [back(cwid, E.r_rb - .02)[4], (-cwid / 2, cz0 + q(3)), (-cwid / 2 + q(3), cz0), (cwid / 2 - q(3), cz0), (cwid / 2, cz0 + q(3))] + back(cwid, E.r_rb - .02)[0:4]
    cm_ = prism_mesh(cp, E.u0 - ex, E.u1 + ex, 'machined')
    for a in (E.u0 - ex + q(2), E.u1 + q(2)): box_mesh(a, a + q(10), -wm * .36, wm * .36, E.r_mi + q(16), cz0, 'machined', cm_)
    for a, d_ in ((E.u0 - ex, -1), (E.u1 + ex, 1)):                                # two screws in each end stop
        for y in (-wm * .2, wm * .2): disc = [(a + d_ * q(.0) + (d_ > 0) * -q(1.8) + (d_ < 0) * q(1.8), y + q(7) * math.cos(t_), (E.r_mi + q(16) + cz0) / 2 + q(7) * math.sin(t_)) for t_ in np.linspace(0, 2 * math.pi, 7)[:-1]]; cm_.add(np.array(disc) + [d_ * q(2.2), 0, 0], [(0, i, i + 1) for i in range(1, 5)] + [(0, i + 1, i) for i in range(1, 5)], 'rubber')
    R_.part('magnet_carrier', 'Magnet carrier plate with end stops', prism(cp, E.u0 - ex, E.u1 + ex), cm_, qty=np_, material='S355 12 mm, carries flux', process='milled edges, back turned to the radius of the rim', finish='machined', located='two keys on the rim', held='end stop screwed to the rim', access='slides out from the brake end', parent='spin', at=[R('x', 360 * (i + .5) / np_) for i in range(np_)])
    hp_ = [(-wm / 2 - hood, cz0), (-wm / 2 - hood, E.r_mi + ch), (-wm / 2 + ch, E.r_mi), (wm / 2 - ch, E.r_mi), (wm / 2 + hood, E.r_mi + ch), (wm / 2 + hood, cz0), (wm / 2, cz0), (wm / 2, zi + ch), (wm / 2 - ch, zi), (-wm / 2 + ch, zi), (-wm / 2, zi + ch), (-wm / 2, cz0)]
    hm_ = prism_mesh(hp_, E.u0, E.u1, 'machined'); capp = [(-wm / 2 - hood, cz0), (-wm / 2 - hood, E.r_mi + ch), (-wm / 2 + ch, E.r_mi), (wm / 2 - ch, E.r_mi), (wm / 2 + hood, E.r_mi + ch), (wm / 2 + hood, cz0)]; caps_ = [(E.u0 - hood, E.u0), (E.u1, E.u1 + hood)]; [prism_mesh(capp, a_, b_, 'machined', True, m=hm_) for a_, b_ in caps_]
    R_.part('magnet_hood', 'Stainless hood over a magnet row, 0.6 mm, closed at both ends', Compound(children=[prism(hp_, E.u0, E.u1)] + [prism(capp, a_, b_) for a_, b_ in caps_]), hm_, qty=np_, material='1.4301 stainless 0.6 mm', process='folded, laser welded to the carrier', finish='machined', located='carrier', held='weld', access='with the carrier', parent='spin', at=[R('x', 360 * (i + .5) / np_) for i in range(np_)], extras=dict(hide_for_view=True, note='shown only when the page wants the closed machine; hide it to see the magnet blocks'))
    kw_ = pp_ - cwid - q(1); kp = [(-kw_ / 2, E.r_rb - q(.6)), (-kw_ / 2, cz0 + q(3)), (-kw_ / 2 - q(3), cz0), (-kw_ / 2 - q(3), cz0 - q(6)), (kw_ / 2 + q(3), cz0 - q(6)), (kw_ / 2 + q(3), cz0), (kw_ / 2, cz0 + q(3)), (kw_ / 2, E.r_rb - q(.6))]      # 0.6 mm short of the rim, so its wings press the carriers and not the rim
    km = prism_mesh(kp, E.u0 - ex, E.u1 + ex, 'machined'); kb = mbolt(q(12)); nsb = 15
    for j in range(nsb):
        uu = E.u0 + (j + .5) * E.stack / nsb; rr_ = q(7.5); c8 = [(uu + rr_ * math.cos(t_), rr_ * math.sin(t_), cz0 - q(6.15)) for t_ in np.linspace(0, 2 * math.pi, 7)[:-1]]; km.add(c8, [(0, i + 1, i) for i in range(1, 5)] + [(0, i, i + 1) for i in range(1, 5)], 'rubber')
    R_.part('magnet_key', f'Key between magnet carriers, {nsb} screws M{kb}', prism(kp, E.u0 - ex, E.u1 + ex), km, qty=np_, material='1.4301 stainless, non magnetic', process='drawn section, drilled', finish='machined', located='tapped holes in the rim', held=f'{nsb} countersunk screws M{kb}, staked', access='from inside before the stator goes in', parent='spin', at=[R('x', 360 * i / np_) for i in range(np_)])
    # ------------------------------------------------ brake disc and calipers
    b0, b1 = E.r_brake; ub = E.u_rim1; bd = [(ub, b0), (ub + E.t_brake, b0), (ub + E.t_brake, E.r_ro + q(62)), (ub, E.r_ro + q(62))]
    BD = rev(bd); nl = 40; lock = [Rot(4.5 + 360 * i / nl, 0, 0) * Pos(ub - 10, 0, q(5010)) * Rot(0, 90, 0) * Cylinder(q(62), q(200), align=(Align.CENTER, Align.CENTER, Align.MIN)) for i in range(nl)]
    BD -= lock; bm_ = mesh_of(BD, 'ground', 1.5, .9); BD = ring_holes(BD, ub - 1, ub + E.t_brake + 1, 2 * (E.r_ro - q(10)), mbolt(q(30)) + 2, 80)
    R_.part('brake_disc', 'Brake and lock disc in eight sectors', BD, bm_, material='S355J2+N 50 mm', process='burned out in sectors, ground flat', finish='ground', located='rim spigot', held='80 screws M30', access='sectors come off to reach wedges and magnets', ref=ref['brake'], parent='spin', note='turns with the rotor; the reference carries 24.3 t of brake here')
    # calipers on brackets from the stator frame
    ncal = 6; cal = caliper(q(1)); uc_ = ub + E.t_brake / 2
    R_.part('rotor_caliper', 'Hydraulic caliper, holding brake', cal[0], cal[1], qty=ncal, material='EN-GJS-500-7 body, organic pads', dens='cast_iron', process='bought', finish='cast_paint', located='bracket', held='6 bolts M36', access='from the nacelle behind the generator', parent='drive', at=[R('x', a) @ T(uc_ * 1e-3, 0, (b0 + q(140)) * 1e-3) for a in (30, 90, 150, 210, 270, 330)], kind='assumed')
    br = Pos(ub - q(5), 0, (E.r_si + b0) / 2 - q(60)) * Box(q(60), q(420), b0 - E.r_si + q(330))
    br = Pos((E.u1 - q(20) + uc_ + q(210)) / 2, 0, E.r_si - q(30)) * Box(uc_ + q(210) - E.u1 + q(20), q(420), q(60)) + Pos(uc_ + q(190), 0, (E.r_si + b0) / 2 + q(30)) * Box(q(50), q(420), b0 - E.r_si + q(180))
    R_.part('caliper_bracket', 'Caliper and lock pin bracket', br, qty=ncal, material='S355J2+N 60 mm', process='welded', finish='cast_paint', located='stator rim', held='full weld', access='nacelle', parent='drive', at=[R('x', a) for a in (30, 90, 150, 210, 270, 330)])


def caliper(k):
    b = Pos(q(-75), 0, 0) * Box(q(100), q(400), q(300)) + Pos(q(75), 0, 0) * Box(q(100), q(400), q(300)) + Pos(0, 0, -q(105)) * Box(q(260), q(400), q(90))
    b = fillet(b.edges().filter_by(Axis.X), q(18)) if False else b
    for y in (-1, 1): b += Pos(q(150), y * q(100), q(30)) * Rot(0, 90, 0) * Cylinder(q(70), q(70)) + Pos(q(-150), y * q(100), q(30)) * Rot(0, 90, 0) * Cylinder(q(70), q(70))
    return b, mesh_of(b, 'cast_paint', 2, .4)


def fm_add(a, b):
    for f, LL in b.g.items(): a.g.setdefault(f, []).extend(LL)
    return a


def xfm(m, M):
    """copy of a mesh moved by a 4x4 whose translation is in metres"""
    o = Mesh(); A = M[:3, :3]; t = M[:3, 3] * 1e3
    for f, LL in m.g.items(): o.g[f] = [(V @ A.T + t, N @ A.T, I) for V, N, I in LL]
    return o
