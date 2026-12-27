"""Cast bedplate elbow, yaw bearing with outside gear, drives, brake calipers, tower flange joint. Nacelle frame."""
from layout import *
from gen import fm_add, xfm, prism_mesh, prism


def plane_at(t):
    p, g = elbow(t); xd = np.cross([0, 1, 0], g)
    return Plane(origin=Vector(*p), x_dir=Vector(*xd), z_dir=Vector(*g))


def stations(core):
    """evenly spaced section planes: uneven ones make the loft bulge. The pattern ends inside both flanges, so no two faces coincide"""
    return np.linspace(P.t_base, P.len - P.t_fl + q(4), 10) if core else np.linspace(q(12), P.len - q(12), 11)


def tube_solid(wall=0., off=0., core=False):
    """outer pattern, or the core. The core's two ends lie flat on the flanges: on the slanted section planes the foot flange came out 56 mm thick at the front instead of 130"""
    pls = [plane_at(elbow_t(x)) for x in stations(core)]
    if core: pls[0] = Plane(origin=pls[0].origin, x_dir=(1, 0, 0), z_dir=Vector(*P.d0)); e = plane_at(1); pls[-1] = Plane(origin=pls[-1].origin, x_dir=e.x_dir, z_dir=e.z_dir)
    return loft([(pl_ * Circle(elbow_r(elbow_t(x), wall and bed_wall(elbow_t(x))) + off)).face() for pl_, x in zip(pls, stations(core))])


def bulkhead():
    """what the core leaves standing half way: a web with a round hole, a bead round the hole and a hollow of 150 mm where it meets the wall"""
    t_, r_, at = v('bed_web'); t_, r_ = q(t_), q(r_); pl = plane_at(at); R = elbow_r(at) + q(20); ri = elbow_r(at, bed_wall(at)); h = t_ / 2; k = q(150); b = q(75); a = [math.radians(x) for x in range(0, 91, 15)]
    side = [(r_, q(60)), (r_ + q(12), b), (r_ + 2 * b - q(12), b), (r_ + 2 * b + q(25), h)] + [(ri - k + k * math.sin(x), h + k * (1 - math.cos(x))) for x in a] + [(R, h + k)]
    f = make_face(Polyline(*side, *[(r, -z) for r, z in side[::-1]], close=True)); return Location(pl) * revolve(Plane.XZ * f, Axis.Z, 360)


def openings():
    """door at the back: (shape, collar shape)"""
    z1 = Y.z_top + P.t_base; o = []
    def slot(w, h, l_, grow=0.):
        w, h = w + 2 * grow, h + 2 * grow
        return Plane.YZ * extrude(Rot(0, 0, 90) * SlotOverall(h, w), amount=l_)
    zc = z1 + q(1475)                                                        # door frame starts above the foot fillet; two steps lead up to the sill
    for g in (0, 1): o.append(Pos(q(900), 0, zc) * slot(q(800), q(1700), q(2800), q(230) * g))
    d = [(o[0], o[1])]                                                       # no side windows: the sides are where the elbow bends when it flattens
    return d


def bedplate_shape(collars=True):
    """the casting without bolt holes; kept in build/ under a key made of every number it depends on, because the booleans take a minute"""
    import hashlib, inspect
    key = json.dumps([S, collars, {k: str(x) for k, x in P.items()}, {k: str(x) for k, x in Y.items()}, E_.r_sfl, L.r_nfl, L.zs, L.u_bed, v('nose_flange_id')], sort_keys=True, default=str) + inspect.getsource(_bedplate) + inspect.getsource(tube_solid) + inspect.getsource(openings) + inspect.getsource(stations) + inspect.getsource(elbow_r) + inspect.getsource(bulkhead) + str(v('bed_web'))
    f = ROOT / 'build' / f"bedplate_{hashlib.sha1(key.encode()).hexdigest()[:12]}.brep"
    if f.exists(): return import_brep(str(f)).solids()[0]
    b = _bedplate(collars); f.parent.mkdir(exist_ok=True); export_brep(b, str(f)); return b


def _bedplate(collars=True):
    z0, z1 = Y.z_top, Y.z_top + P.t_base; ri = Y.r_ii; ro = P.r0 + .8 * P.flare0 + q(20); A3 = (Align.CENTER, Align.CENTER, Align.MIN)
    core = tube_solid(P.t, core=True) - bulkhead(); body = tube_solid()
    if collars:
        for hole, col in openings(): body += tube_solid(0, q(130)) & col          # frame round the door, 130 mm proud outside
    nd = Y.n; ang = [360 * (i + .5) / nd for i in range(nd)]; rb_ = Y.r_boss + q(98)
    ring = Pos(0, 0, z0) * Cylinder(ro, P.t_base, align=A3)
    for a in ang: ring += Rot(0, 0, a) * (Pos(Y.r_dr, 0, z0) * Cylinder(rb_, P.t_base + q(60), align=A3) + Pos((P.r0 + Y.r_dr) / 2 - q(60), 0, z0 + P.t_base / 2) * Box(Y.r_dr - P.r0 + q(120), 2 * rb_, P.t_base))
    fz = z1 - q(5); ring += revolve(Plane.XZ * make_face(Polyline((P.r0 + q(190), fz), (P.r0 + q(85), fz + q(75)), (P.r0 + q(20), fz + q(190)), (P.r0 - q(75), fz + q(380)), (P.r0 - q(75), fz), close=True)), Axis.Z, 360)      # outside fillet at the foot
    ring += Pos(0, 0, z0 - q(12)) * Cylinder(Y.r_ii - .1, q(13), align=A3)      # spigot that centres the yaw ring; the lip starts there
    body += ring
    # no gussets at the bosses: their tips were the hottest spots of the whole casting (254 MPa), and the ring is thick enough without them
    pl = plane_at(1); tf = P.t_fl; rin, rout = q(v('nose_flange_id')) / 2, E_.r_sfl
    body += Location(pl) * Pos(0, 0, -tf) * Cylinder(rout, tf, align=A3)
    body += Location(pl) * Pos(0, 0, -tf - q(330)) * Cone(P.r1 - q(14), P.r1 + q(48), q(330) + 1, align=A3)       # outside fillet, cut as a cone
    # and no ribs behind the stator flange: their toes read 268 MPa. The stator frame itself keeps the flange flat
    body -= core
    body -= Pos(0, 0, z0 + Y.t_lip) * Cylinder(ri, P.t_base + q(30), align=A3); body -= Pos(0, 0, z0 - q(20)) * Cylinder(Y.r_lip, P.t_base + q(50), align=A3)      # bore over the ring, then a thinner lip that carries the calipers
    body -= Location(pl) * Pos(0, 0, -tf - q(80)) * Cylinder(rin, tf + q(81), align=A3)
    body -= [Rot(0, 0, a) * Pos(Y.r_dr, 0, z0 - 1) * Cylinder(Y.r_boss, P.t_base + q(100), align=A3) for a in ang]
    for hole, col in openings(): body -= hole
    if isinstance(body, (list, ShapeList)) or len(body.solids()) > 1: ss = sorted(body.solids(), key=lambda x: -x.volume); print('bedplate pieces', [round(x.volume * 7.1e-9, 2) for x in ss]); body = ss[0]
    return body


def build(R_):
    ref = D['masses']['reference_items']
    body = bedplate_shape(); z1 = Y.z_top + P.t_base
    bare = body
    # bolt holes in both machined faces
    pl = plane_at(1); tf = P.t_fl
    def holes(pcd, d, n_): return [Location(pl) * Rot(0, 0, 360 * i / n_) * Pos(pcd / 2, 0, -tf / 2) * Cylinder(d / 2, tf * 1.3) for i in range(n_)]
    body -= holes(L.nose_pcd, L.nose_bolt + 3, L.nose_n); body -= holes(L.nose_pcd2, L.nose_bolt + 3, L.nose_n2); body -= holes(E_.st_pcd, L.stator_bolt + 3, 72)
    body -= [Rot(0, 0, 360 * (i + .5) / Y.nb) * Pos(Y.r_up, 0, Y.z_top + P.t_base / 2) * Cylinder((Y.bolt + q(6)) / 2, P.t_base * 1.2) for i in range(Y.nb)]
    def pick(f):
        if f.geom_type != GeomType.PLANE: return False
        n = f.normal_at(f.center()); c_ = f.center()
        return (abs(n.Z) > .999 and c_.Z < z1 - 1) or abs(Vector(*P.d1).dot(n)) > .9995
    R_.part('bedplate', 'Bedplate elbow, ductile iron casting', body, material='EN-GJS-400-18-LT ductile iron', dens='cast_iron', process='resin sand casting with one core that leaves through the tower end, chills at the flanges, faces machined on a floor borer', finish='cast_paint', located='yaw ring spigot', held=f'{Y.nb} studs M{Y.bolt} into the yaw inner ring, each with a 100 mm distance sleeve under the nut',
            access='800 x 1700 mm door at the back', ref=ref['bedplate'], mesh=mesh_of(bare, 'cast_paint', 7, .6, pick))
    # studs seen on the nose flange inside and outside
    Mf = np.eye(4); Mf[:3, :3] = np.array([[*pl.x_dir], [*pl.y_dir], [*pl.z_dir]]).T; Mf[:3, 3] = np.array([*pl.origin]) * 1e-3
    for id_, nm, bt, pcd, n_, acc in (('nose_studs', 'nose, inner row', L.nose_bolt, L.nose_pcd, L.nose_n, 'inside the elbow'), ('nose_studs_outer', 'nose, outer row', L.nose_bolt, L.nose_pcd2, L.nose_n2, 'from the nacelle floor and a ladder, 100 mm clear round each nut'), ('stator_studs', 'stator frame', L.stator_bolt, E_.st_pcd, 72, 'nacelle side')):
        R_.part(id_, f'Stud M{bt} with nut, {nm} to bedplate', mesh=bolt_mesh(bt, .35 * bt), qty=n_, material='42CrMo4 10.9 zinc flake', process='bought', finish='galvanised', located='hole', held='hydraulic tensioner', access=acc, step=False, mass=math.pi / 4 * bt ** 2 * 7 * bt * 7.85e-6,
                at=[Mf @ R('z', 360 * i / n_) @ T(pcd / 2e3, 0, -tf * 1e-3) @ R('x', 180) for i in range(n_)])
    # ------------------------------------------------ yaw bearing
    nb = int(math.pi * Y.pcd / (Y.ball * 1.12)); z0 = Y.z0; h = Y.h; rb = Y.ball / 2; zr = (z0 + q(5) + h * .30, z0 + q(5) + h * .72); ga = Y.gap / 2
    def zprof(pts, rad=None): return revolve(face_xz(pts, rad), Axis.Z, 360)
    rim = Y.d_gear / 2
    outer = [(Y.r_oi, z0), (rim - q(12), z0), (rim, z0 + q(12)), (rim, z0 + h - q(60)), (rim - q(70), z0 + h - q(50)), (rim - q(70), z0 + h), (Y.r_oi, z0 + h)]
    OUT = zprof(outer)
    groove = [Pos(0, 0, z) * Torus(Y.pcd / 2, rb * 1.05) for z in zr]
    OUT -= groove
    zg = Y.zg; md = Y.mod
    def tooth():
        r_, rr, a_ = Y.d_gear / 2, Y.d_gear / 2 - 1.25 * md, Y.d_gear / 2 + md; w = lambda r: math.pi * md / 4 - (r - r_) * math.tan(math.radians(20))
        return [(rr - 2, -w(rr) * 1.05), (a_, -w(a_)), (a_, w(a_)), (rr - 2, w(rr) * 1.05)]
    rr = Y.d_gear / 2 - 1.25 * md
    outer2 = [(Y.r_oi, z0), (rr, z0), (rr, z0 + h - q(60)), (rr - q(20), z0 + h - q(50)), (rr - q(20), z0 + h), (Y.r_oi, z0 + h)]
    OUT = zprof(outer2) - groove
    za, zb = z0 + q(10), z0 + h - q(62); gm = zlathe([(Y.r_oi, zb), (rr - q(20), zb), (rr - q(20), z0 + h), (Y.r_oi, z0 + h)], 'machined', 200); fm_add(gm, zlathe([(Y.r_oi, z0), (rr, z0), (rr, za), (Y.r_oi, za)], 'machined', 200)); tm, t2 = Mesh(), Mesh(); tp_ = tooth()
    pt = lambda x, y, a: (x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)); ri_ = Y.r_oi; st_ = 2 * math.pi / zg; Oz = [pt(x, y, st_ * i) for i in range(zg) for x, y in tp_]; Iz = [pt(ri_, 0, st_ * (i - .5)) for i in range(zg)]; no_, ni = 4 * zg, zg
    side, flat = [], []
    for k_ in range(no_): j_ = (k_ + 1) % no_; tm.add([(*Oz[k_], za), (*Oz[j_], za), (*Oz[j_], zb), (*Oz[k_], zb)], [(0, 1, 2), (0, 2, 3)], 'oiled')
    for i in range(zg):
        j_ = (i + 1) % zg; o_ = [4 * i + k_ for k_ in range(4)] + [4 * j_]; tr_ = [(no_ + i, o_[0], o_[1]), (no_ + i, o_[1], o_[2]), (no_ + i, o_[2], o_[3]), (no_ + i, o_[3], no_ + j_), (no_ + j_, o_[3], o_[4])]; flat += tr_
        t2.add([(*Iz[j_], za), (*Iz[i], za), (*Iz[i], zb), (*Iz[j_], zb)], [(0, 1, 2), (0, 2, 3)], 'machined')
    allp = Oz + Iz; t2.add([(*x, zb) for x in allp], flat, 'oiled'); t2.add([(*x, za) for x in allp], [(a_, c_, b_) for a_, b_, c_ in flat], 'machined')
    fm_add(gm, tm); fm_add(gm, t2)
    tooth_v = zg * (2.25 * md * math.pi * md / 2) * (h - q(72))
    inner = [(Y.r_ii, z0 + Y.gap), (Y.r_io, z0 + Y.gap), (Y.r_io, z0 + Y.gap + h), (Y.r_ii, z0 + Y.gap + h)]
    INN = zprof(inner) - groove; zt_ = z0 + Y.gap + h; INN -= [Rot(0, 0, 360 * (i + .5) / Y.nb) * Pos(Y.r_up, 0, zt_ - Y.l_tap * Y.bolt / 2) * Cylinder(Y.bolt * .455, Y.l_tap * Y.bolt + 1) for i in range(Y.nb)]
    sb = Y.bolt_low; ns = int(v('tower_bolt_n')); r_low = q(v('tower_bolt_pcd')) / 2; OUT -= [Rot(0, 0, 360 * i / ns) * Pos(r_low, 0, z0 + Y.l_tap * sb / 2) * Cylinder(sb * .455, Y.l_tap * sb + 1) for i in range(ns)]
    R_.part('yaw_outer_ring', f'Yaw bearing outer ring with {zg} teeth, module {md}', OUT, gm, material='42CrMo4+QT, raceways and teeth induction hardened', process='ring rolled, turned, hobbed, hardened, ground', finish='machined', located='tower flange spigot', held=f'{ns} studs M{sb} from below, tapped {Y.l_tap * sb:.0f} mm deep into its under side', access='from the yaw deck in the tower', ref=ref['yaw'],
            mass=(OUT.volume + tooth_v) * 1e-9 * 7850, note='reference mass is the whole yaw system')
    R_.part('yaw_inner_ring', 'Yaw bearing inner ring', INN, zlathe(inner, 'machined', 160), material='42CrMo4+QT, raceways induction hardened', process='ring rolled, turned, hardened, ground', finish='machined', located='bedplate spigot', held=f'{Y.nb} studs M{Y.bolt} tapped {Y.l_tap * Y.bolt:.0f} mm deep into its top face', access='from inside the bedplate')
    R_.part('yaw_balls', f'Yaw bearing balls, 2 rows', mesh=ball_ring(nb, Y.pcd / 2, zr[0], rb, zr[1]), qty=2 * nb, material='100Cr6', process='bought', finish='ground', located='raceway', held='spacers', access='filling plug in the outer ring', step=False, mass=4 / 3 * math.pi * rb ** 3 * 7.85e-6, kind='computed')
    disc = [(Y.r_disc_i, 0), (Y.r_tow, 0), (Y.r_tow, Y.t_disc), (Y.r_disc_i, Y.t_disc)]; DISC = zprof(disc) - [Rot(0, 0, 360 * i / ns) * Pos(r_low, 0, Y.t_disc / 2) * Cylinder((sb + q(6)) / 2, Y.t_disc * 1.2) for i in range(ns)]
    R_.part('yaw_disc', 'Yaw brake disc, clamped between tower and bearing', DISC, zlathe(disc, 'ground', 160), material='S355J2+N 40 mm', process='six sectors burned from plate, butt welded, both faces ground after welding', finish='ground', located='tower flange', held='the yaw ring studs', access='from the yaw deck')
    ft, fi = q(v('tower_flange_t')), q(v('tower_flange_ri')); tf_ = [(fi, -ft), (Y.r_tow - q(24), -ft), (Y.r_tow - q(24), -q(420)), (Y.r_tow, -q(420)), (Y.r_tow, 0), (fi, 0)]
    R_.part('tower_top_flange', 'Tower top flange, for reference', zprof(tf_), zlathe(tf_, 'paint_marine', 160, fins={4: 'machined'}), qty=0, material='S355NL forged ring', process='ring rolled', finish='paint_marine', located='tower shell, welded in the shop', held='weld to the tower', access='from the yaw deck inside the tower', note='owned by the support designer; drawn here so the joint can be seen, mass counted there')
    R_.part('yaw_studs_lower', f'Stud M{sb}, yaw ring to tower', mesh=bolt_mesh(sb, 1. * sb), qty=ns, material='10.9 zinc flake', process='bought', finish='galvanised', located='holes', held='hydraulic tensioner', access='from the yaw deck below', step=False, mass=(math.pi / 4 * sb ** 2 * (Y.l_tap * sb + Y.t_disc + q(v('tower_flange_t')) + 1.95 * sb) + 1.2 * sb ** 3) * 7.85e-6,
            at=[R('z', 360 * i / ns) @ T(r_low * 1e-3, 0, -q(v('tower_flange_t')) * 1e-3) @ R('x', 180) for i in range(ns)])
    sb = Y.bolt; ls = q(100); SL = Cylinder(sb * .85, ls, align=(Align.CENTER, Align.CENTER, Align.MIN)) - Cylinder((sb + q(4)) / 2, ls * 2.2); M_up = [R('z', 360 * (i + .5) / Y.nb) @ T(Y.r_up * 1e-3, 0, z1 * 1e-3) for i in range(Y.nb)]
    R_.part('yaw_stud_sleeves', 'Distance sleeve under the nut, so the stud is long enough to stay springy', SL, mesh_of(SL, 'galvanised', 4, .6), qty=Y.nb, material='42CrMo4+QT', process='sawn from tube, faced', finish='galvanised', located='stud', held='nut', access='inside the bedplate', at=M_up)
    R_.part('yaw_studs_upper', f'Stud M{sb}, bedplate to yaw ring', mesh=bolt_mesh(sb, 1. * sb), qty=Y.nb, material='10.9 zinc flake', process='bought', finish='galvanised', located='holes', held='hydraulic tensioner', access='inside the bedplate, 95 mm from stud to casting wall', step=False, mass=(math.pi / 4 * sb ** 2 * (Y.l_tap * sb + P.t_base + ls + 1.95 * sb) + 1.2 * sb ** 3) * 7.85e-6,
            at=[m @ T(0, 0, ls * 1e-3) for m in M_up])
    # ------------------------------------------------ yaw drives
    nd = Y.n; ang = [360 * (i + .5) / nd for i in range(nd)]
    rp, zp, mp = Y.d_pin / 2, Y.zp, Y.mod
    pin = Mesh(); bot, top = z0 + q(15), z0 + h - q(70); pts = []
    for i in range(zp):
        a = 2 * math.pi * i / zp
        for da, r_ in ((-.30, rp - 1.25 * mp), (-.13, rp + mp), (.13, rp + mp), (.30, rp - 1.25 * mp)): b = a + da * 2 * math.pi / zp; pts.append((r_ * math.cos(b), r_ * math.sin(b)))
    pr = np.array(pts); n = len(pr)
    for i in range(n): j = (i + 1) % n; pin.add([(*pr[i], bot), (*pr[j], bot), (*pr[j], top), (*pr[i], top)], [(0, 1, 2), (0, 2, 3)], 'oiled')
    for z, fl in ((top, 0), (bot, 1)): t = np.array([(n, i, (i + 1) % n) for i in range(n)]); pin.add([(*p, z) for p in pr] + [(0, 0, z)], t[:, [0, 2, 1]] if fl else t, 'machined')
    PIN = Pos(0, 0, bot) * extrude(Face(Wire.make_polygon([Vector(*p, 0) for p in pr], close=True)), amount=top - bot, dir=(0, 0, 1))
    Md = [R('z', a) @ T(Y.r_dr * 1e-3) for a in ang]
    R_.part('yaw_pinion', f'Yaw pinion, {zp} teeth module {mp}', PIN, pin, qty=nd, material='18CrNiMo7-6 case hardened', process='forged, hobbed, ground', finish='oiled', located='drive output shaft', held='one forging with the output shaft', access='comes up through the boss with the drive: tip circle 475, bore 499', at=Md, extras=dict(turns_about='local z', ratio_to_yaw=-round(Y.zg / Y.zp, 3)))
    ze = z1 + q(60); zt = ze + q(30); r_e = Y.r_boss - .5; ring_ = [(q(185) + .5, ze - q(100)), (r_e, ze - q(100)), (r_e, ze), (q(330), ze), (q(330), zt), (q(185) + .5, zt)]; EC = zprof(ring_)
    R_.part('yaw_drive_ring', 'Eccentric ring in the drive boss, 3 mm of throw to set the tooth play', EC, zlathe(ring_, 'machined', 40), qty=nd, material='S355J2+N', process='turned, outer spigot bored 3 mm out of centre', finish='machined', located='boss bore', held='the drive screws', access='goes in over the pinion, then the drive', at=Md)
    dp = [(0, top), (q(120), top), (q(120), zt - q(60)), (q(185), zt - q(60)), (q(185), zt), (q(330), zt), (q(330), zt + q(50)), (q(215), zt + q(50)), (q(215), zt + q(330)), (q(190), zt + q(350)), (q(190), zt + q(560)), (q(165), zt + q(580)), (q(165), zt + q(700)), (q(200), zt + q(700)), (q(200), zt + q(730)), (q(150), zt + q(740)), (q(150), zt + q(1180)), (q(110), zt + q(1220)), (0, zt + q(1220))]
    DR = zprof(dp); dm = zlathe(dp, 'cast_paint', 28)
    R_.part('yaw_drive', 'Yaw drive, four stage planetary with brake motor', DR, dm, qty=nd, material='cast iron housing', dens='cast_iron', process='bought', finish='cast_paint', located='eccentric ring', held='20 screws M24 on 600 mm', access='crane hook above, 600 mm round each', mass=1350 * S ** 3, kind='assumed', note='class weight for a drive of about 100 kN m running and 200 kN m held; a maker\'s sheet settles it', at=Md)
    # ------------------------------------------------ yaw brake calipers: 500 x 310 x 274, three pistons of 120 mm each side, 138 mm pads, as the maker's sheet says; the yoke stands inside the disc
    nc = Y.nc; mid = Y.t_disc / 2; hh = q(137); rc = Y.r_pad - q(76); w_, d_ = q(500), q(310); k = Mesh(); half = hh - Y.t_disc / 2 - q(14) ; atc = [R('z', 360 * (i + .5) / nc) @ T(rc * 1e-3) for i in range(nc)]
    BX = lambda x0, x1, y, z0_, z1_: Pos((x0 + x1) / 2, 0, (z0_ + z1_) / 2) * Box(x1 - x0, y, z1_ - z0_)
    C1 = BX(-d_ / 2, d_ / 2, w_, mid + hh - half, mid + hh) + BX(-d_ / 2, d_ / 2, w_, mid - hh, mid - hh + half) + BX(-d_ / 2, Y.r_disc_i - rc - q(8), w_, mid - hh, mid + hh)
    C1 = C1.solids()[0]; C1 = chamfer(C1.edges().filter_by(Axis.Z), q(22))
    for y in (-1, 0, 1): C1 += Pos(q(76), y * q(135), mid - hh - q(12)) * Cylinder(q(56), q(24.4))
    R_.part('yaw_caliper', 'Yaw brake caliper, hydraulic, three 120 mm pistons each side', C1, mesh_of(C1, 'cast_paint', 2, .5), qty=nc, material='EN-GJS-500-7', dens='cast_iron', process='bought', finish='cast_paint', located='caliper block', held='10 screws M36 through yoke, block and lip', access='from the yaw deck, lowered on a hand winch', mass=210 * S ** 3, at=atc, kind='published', note='size, pistons and weight from the maker\'s sheet: Svendborg BSAB 120, P-7575-SV 7/20 page 46')
    PD = BX(q(76 - 69), q(76 + 69), q(362), Y.t_disc, Y.t_disc + q(14)) + BX(q(76 - 69), q(76 + 69), q(362), -q(14), 0)
    R_.part('yaw_pads', 'Brake pad pair, organic, 14 mm with 7 to wear', PD, mesh_of(PD, 'rubber', 4, .6), qty=nc, material='organic friction lining on steel backing', process='bought', finish='rubber', located='caliper pocket', held='end stops', access='slides out sideways with the caliper in place', mass=2 * .362 * .138 * .014 * 3000, at=atc, kind='assumed', note='area and thickness published on the same page; density 3000 assumed')
    zb0, zb1 = mid + hh, Y.z_top - q(12); BK = BX(-d_ / 2, d_ / 2, w_, zb0, zb1).solids()[0]; BK = chamfer(BK.edges().filter_by(Axis.Z), q(22)); BK -= [Pos(q(62), y * q(116), (zb0 + zb1) / 2) * Box(q(136), q(196), (zb1 - zb0) * 1.1) for y in (-1, 1)]
    bh = [(x, y * q(100)) for x in (-q(118), -q(48)) for y in (-2, -1, 0, 1, 2)]; BK -= [Pos(x, y, (zb0 + zb1) / 2) * Cylinder(q(19.5), (zb1 - zb0) * 1.1) for x, y in bh]
    R_.part('yaw_caliper_block', 'Block that hangs the caliper down to the disc', BK, mesh_of(BK, 'cast_paint', 3, .5), qty=nc, material='EN-GJS-400-18-LT', dens='cast_iron', process='sand cast, both faces milled in one setting', finish='cast_paint', located='two dowels in the lip', held='the caliper screws', access='from the yaw deck', at=atc)
    bm = Mesh(); d36 = mbolt(q(36)); zs_ = Y.z_top + Y.t_lip
    for x, y in bh: fm_add(bm, xfm(bolt_mesh(d36, .4 * d36), T(x * 1e-3, y * 1e-3, zs_ * 1e-3)))
    R_.part('yaw_caliper_screws', f'Screw M{d36} through yoke, block and lip', mesh=bm, qty=len(bh) * nc, material='42CrMo4 10.9 zinc flake', process='bought', finish='galvanised', located='holes', held='tightened by torque', access='nut from inside the elbow, head from the yaw deck', step=False, mass=(math.pi / 4 * d36 ** 2 * (2 * hh + zb1 - zb0 + Y.t_lip + q(12) + 1.3 * d36) + 2.6 * d36 ** 3) * 7.85e-6, at=atc)

def zlathe(pts, fin, n=96, fins=None):
    """lathe round Z from (r, z) points"""
    m = lathe([(z, r) for r, z in pts][::-1], None, fin, n, fins={len(pts) - 2 - k if k < len(pts) - 1 else len(pts) - 1: f for k, f in (fins or {}).items()})
    A = np.array([[0, 1., 0], [0, 0, 1.], [1., 0, 0]])   # X -> Z, Y -> X, Z -> Y
    o = Mesh()
    for f, LL in m.g.items(): o.g[f] = [(V @ A.T, N @ A.T, I) for V, N, I in LL]
    return o


def ball_ring(n, r, z, rb, z2):
    m = Mesh(); k, l_ = 6, 4; V, I = [], []
    for i in range(l_ + 1):
        t = math.pi * i / l_
        for j in range(k): a = 2 * math.pi * j / k; V.append((math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t)))
    for i in range(l_):
        for j in range(k): a, b = i * k + j, i * k + (j + 1) % k; I += [(a, a + k, b), (b, a + k, b + k)]
    V = np.array(V); I = np.array(I)
    for zz in (z, z2):
        for i in range(0, 1): a = 0; m.add(V * rb + [r, 0, zz], I, 'ground', V)   # balls are hidden by the rings: the page shows one pair in the section, the count is in the part list
    return m
