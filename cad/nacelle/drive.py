"""Main shaft, nose, two tapered roller bearings, seals, clamp rings and the hub joint. Built along the shaft."""
from layout import *

GJS = 'EN-GJS-400-18-LT ductile iron'


# the bearing block: sizes that replace the ones in layout.py, all with the sums in analysis/nacelle/bearings/README.md
L.hub_n = int(v('hub_bolt_n'))                                              # studs to the hub, from design.json, which the rotor reads too; drive_check.py has the sums for this count and for 84
L.r_heel = L.r_nose_i + q(45)                                               # inner foot of the clamp ring, on the nose end
L.w_seal = q(44)                                                            # length of a seal carrier with two lips
L.u_rs = L.u_k2[1] + q(51)                                                  # rear seal carrier starts here: 8 mm air, scavenge pipe, 9 mm air behind the face of cone 2
L.u_flare = L.u_rs + q(64); L.r_flare = q(1760)                             # the nose flare starts behind the seal land
L.r_neck = q(1937)                                                          # the big roller ends reach 1935: cone 1 goes in and out with its rollers
def mir(prof, u, sgn):
    """row profile (a, r) -> (station, r); a grows towards the large roller end, which faces away from the other bearing"""
    p = [(u + sgn * a, r) for a, r in prof]; return p if sgn > 0 else p[::-1]


def cup_profile():
    a0, a1 = B.a_cup; s_, l_ = B.cupS, B.cupL; k = (l_[1] - s_[1]) / (l_[0] - s_[0])
    r = lambda a: s_[1] + k * (a - s_[0])
    return [(a0, r(a0)), (a1, r(a1)), (a1, B.od / 2), (a0, B.od / 2)]


def cone_profile():
    a0, a1 = B.a_con; s_, l_ = B.conS, B.conL; g = B.al; d = np.array([math.cos(g), math.sin(g)]); n = np.array([-math.sin(g), math.cos(g)])
    rib = B.rib; lip = .05 * B.dL
    p1 = l_ + n * rib; p0 = s_ + n * lip                                    # guide rib at the large end, retaining lip at the small end
    e1 = p1 + d * q(3); e0 = p0 - d * q(3)
    bore = B.bore / 2
    return [(a0, bore), (a0, max(e0[1] - q(4), bore + q(20))), tuple(e0), tuple(p0), tuple(s_), tuple(l_), tuple(p1), (a1, p1[1] + q(4)), (a1, bore)]


def wear_band(u0, sg, load):
    """the track the rollers polish on the inner raceway. The inner ring stands still, so the same arc at the top carries the most in every turn.
    The width follows the square root of the load on a roller there (assumed; an opened bearing would settle it), 0.15 mm proud of the raceway so it can be seen, closed all round"""
    s_, l_ = B.conS, B.conL; d = (l_ - s_) / np.linalg.norm(l_ - s_); n = np.array([-d[1], d[0]]); mid = (s_ + l_) / 2; nq = len(load); N = 180; m = Mesh(); V = []
    for i in range(N):
        a = 2 * math.pi * i / N; w = B.L * .46 * math.sqrt(np.interp(a / (2 * math.pi) * nq, range(nq + 1), list(load) + [load[0]]) / max(load)); c_, s2 = math.cos(a), math.sin(a)
        for x, h in ((-w, .15), (w, .15), (w, .02), (-w, .02)): p = mid + d * x + n * h * S; V.append((u0 + sg * p[0], p[1] * s2, p[1] * c_))
    I = [(4 * i + k, 4 * i + (k + 1) % 4, 4 * ((i + 1) % N) + (k + 1) % 4, 4 * ((i + 1) % N) + k) for i in range(N) for k in range(4)]; T_ = [t for a, b, c, d_ in I for t in ((a, b, c), (a, c, d_))]
    m.add(V, T_ if sg < 0 else [(a, c, b) for a, b, c in T_], 'oiled'); return m


def roller():
    """roller profile (x along its own axis, radius); big end at +x. Ends turned hollow, corners rounded, last fifth of the length relieved"""
    a = B.L / 2; rs, rl = B.dS / 2, B.dL / 2; c = q(6); rel = q(.12); t = math.tan(B.be); f = .3 * B.L
    r = lambda x: B.Dm / 2 + x * t
    return [(-a + q(9), 0), (a - q(9), 0), (a - q(9), .42 * rl), (a, .50 * rl), (a, rl - c), (a - c, rl - rel), (f, r(f)), (-f, r(-f)), (-a + c, rs - rel), (-a, rs - c), (-a, .50 * rs), (-a + q(9), .42 * rs)]


def segment():
    """one cage segment, a closed frame round one roller, in the roller frame: x along the roller, y round the ring, z outward"""
    tp = math.tan(math.pi / B.Z); sg, cg = math.sin(B.al), math.cos(B.al); hp = lambda x, z: (B.pcd / 2 + x * sg + z * cg) * tp - q(.6)
    R0 = lambda x: B.Dm / 2 + x * math.tan(B.be) + q(1.2); xe, xi = B.L / 2 + q(24), B.L / 2 + q(1.5); zl, zh = -q(36), q(40); ch = q(4); m = Mesh(); sh = []
    def sec(x, sgn):
        x_ = min(max(x, -B.L / 2), B.L / 2); zz = np.linspace(zh, zl, 7); inner = [(math.sqrt(R0(x_) ** 2 - z * z), z) for z in zz]
        o = [(hp(x, zl) - ch, zl), (hp(x, zl + ch), zl + ch), (hp(x, zh - ch), zh - ch), (hp(x, zh) - ch, zh)]
        return [(x, sgn * y, z) for y, z in o + inner]
    def loft_mesh(A_, B_, fin):
        n = len(A_); A_, B_ = np.array(A_), np.array(B_); cen = (A_.mean(0) + B_.mean(0)) / 2
        def tri(P3):
            nn = np.cross(P3[1] - P3[0], P3[2] - P3[0]); return P3, nn
        for i in range(n):
            j = (i + 1) % n; P4 = np.array([A_[i], A_[j], B_[j], B_[i]]); m.add(P4, [(0, 1, 2), (0, 2, 3)], fin)
        for sec_ in (A_, B_):
            from core import _earcut
            m.add(sec_, _earcut(sec_[:, 1:]), fin)
        # orientation: use the signed volume of the piece
    for s_ in (1, -1):
        A_, B_ = sec(-xe, s_), sec(xe, s_); k0 = len(m.g.get('carbon', [])); loft_mesh(A_, B_, 'carbon'); orient(m, 'carbon', k0)
        f = lambda P_: Face(Wire.make_polygon([Vector(*x) for x in P_], close=True)); sh.append(loft([f(A_), f(B_)], ruled=True))
    for x0, x1 in ((-xe, -xi), (xi, xe)):
        w = R0(min(max((x0 + x1) / 2, -B.L / 2), B.L / 2)) + q(2); z0, z1 = q(17), zh; box_mesh(x0, x1, -w, w, z0, z1, 'carbon', m); sh.append(Pos((x0 + x1) / 2, 0, (z0 + z1) / 2) * Box(x1 - x0, 2 * w, z1 - z0))
        for y in (-.45, .45): box_mesh(x0 - q(1.5), x1 + q(1.5), y * w - q(9), y * w + q(9), z1 - q(16), z1 - q(5), 'machined', m)      # drilled grease or oil slots read as inserts
    return m, Compound(children=sh)


def orient(m, fin, k0):
    """turn the triangles of a closed piece outward, judged by the piece's own signed volume per face group"""
    L_ = m.g[fin][k0:]; allv = np.vstack([v for v, _, _ in L_]); c = allv.mean(0)
    # find a consistent winding by ray parity against the whole piece
    T_ = np.vstack([V[I] for V, _, I in L_])
    for k, (V, N, I) in enumerate(L_):
        out = []
        for t in I:
            P3 = V[t]; n_ = np.cross(P3[1] - P3[0], P3[2] - P3[0]); l_ = np.linalg.norm(n_)
            if l_ < 1e-9: continue
            n_ /= l_; o = P3.mean(0) + n_ * 1e-3 + np.array([1.7e-4, 2.3e-4, 1.1e-4]) * 0; d = n_ + np.array([.0131, .0217, .0173]); d /= np.linalg.norm(d)
            e1, e2 = T_[:, 1] - T_[:, 0], T_[:, 2] - T_[:, 0]; h = np.cross(d, e2); a_ = np.einsum('ij,ij->i', e1, h); ok = np.abs(a_) > 1e-9; f = np.where(ok, 1 / np.where(ok, a_, 1), 0); s_ = o - T_[:, 0]; u = f * np.einsum('ij,ij->i', s_, h); q_ = np.cross(s_, e1); v_ = f * (q_ @ d); tt = f * np.einsum('ij,ij->i', e2, q_)
            hits = int((ok & (u > 0) & (v_ > 0) & (u + v_ < 1) & (tt > 1e-6)).sum()); out.append(t if hits % 2 == 0 else t[[0, 2, 1]])
        I2 = np.array(out); m.g[fin][k0 + k] = (V, smooth_normals(V, I2), I2)


def shaft_profile():
    """section of the main shaft (station, radius) and the radius of each corner"""
    ro, rf = L.r_sh, L.r_shfl; i1 = L.r_seat_o; im = i1 - q(45)
    u = [L.u_hub, L.u_shfl2, L.u_sh_end]
    sh = [(u[0], i1 + q(6)), (L.u_c1[0] - q(90), i1 + q(6)), (L.u_c1[0] - q(78), i1), (L.u_c1[1], i1), (L.u_c1[1], im), (L.u_c2[0], im), (L.u_c2[0], i1), (L.u_sh_end, i1),
          (L.u_sh_end, ro), (u[1] + q(150), ro), (u[1], ro + q(150)), (u[1], rf), (u[0], rf)]
    rad = {4: q(12), 5: q(12), 7: q(3), 8: q(8), 9: q(120), 10: q(60), 11: q(6), 12: q(6)}
    return sh, rad


def nose_profile():
    """section of the nose. The flare starts behind the seal land. The bore stays narrow up to the flange and the corner under cone 2 is a relief groove with a large radius: both cut the stress there, see drive_check.py.
    The seat of cone 1 is relieved over the stud threads"""
    ri, rs, rh, rfl = L.r_nose_i, L.r_seat_i, L.r_shoulder, L.r_nfl; uf = L.u_bed - L.t_nfl
    rfi, rc_ = q(1300), L.r_flare; cb = mbolt(q(48)); ue = L.u_nose + 2.2 * cb; no = [(L.u_nose, ri), (uf + q(20), ri), (L.u_bed - q(50), rfi), (L.u_bed + q(15), rfi), (L.u_bed + q(15), q(v('nose_flange_id')) / 2 - .05), (L.u_bed, q(v('nose_flange_id')) / 2 - .05), (L.u_bed, rfl), (uf, rfl), (uf, rc_), (L.u_flare, rh), (L.u_k2[1], rh), (L.u_k2[1], rs - q(6)), (L.u_k2[1] - q(60), rs - q(6)), (L.u_k2[1] - q(75), rs), (L.u_k2[0] - q(40), rs), (L.u_k2[0] - q(60), rs - q(4)), (L.u_k1[1] + q(60), rs - q(4)), (L.u_k1[1] + q(40), rs), (ue + q(6), rs), (ue, rs - q(.5)), (L.u_nose, rs - q(.5))]      # half a millimetre off over the threads, so the pull of the studs cannot swell the seat against cone 1
    rn = {1: q(120), 2: q(40), 6: q(5), 7: q(5), 8: q(40), 9: q(60), 11: q(26), 12: q(20)}
    return no, rn


def clamp_profile():
    """section of the clamp ring: one foot on the nose end, one on the inner ring, studs between them"""
    us, uk = L.u_k1[0] - L.clamp_t, L.u_k1[0]; ri, rc = L.r_nose_i, L.r_seat_i + q(70)
    return [(us, ri), (L.u_nose, ri), (L.u_nose, L.r_heel), (uk, L.r_heel), (uk, rc), (us, rc)], {4: q(5), 5: q(4)}


def build(R_):
    n = 144; WA = 30
    def cutl(pts, r, fin, n_=n, **k):
        """the drum in two pieces: 300 degrees, and a 60 degree window at the top"""
        return lathe(pts, r, fin, n_ * 300 // 360, a0=WA, a1=360 - WA, **k), lathe(pts, r, fin, n_ * 60 // 360, a0=-WA, a1=WA, **k)
    # ------------------------------------------------ main shaft
    (sh, rad), (no, rn), (cr, crr) = shaft_profile(), nose_profile(), clamp_profile(); ro, i1, im = L.r_sh, L.r_seat_o, L.r_seat_o - q(45); u = [L.u_hub, L.u_shfl2, L.u_sh_end]
    S_ = rev(sh, rad)
    hb = mbolt(q(v('hub_bolt_d'))); nh = L.hub_n; rb2 = mbolt(q(30)); nrr = 60
    S_ = ring_holes(S_, u[0] - 1, u[0] + 2.1 * hb, L.hub_pcd, hb, nh)
    rbt = L.rot_bolt; nr = 90
    S_ = ring_holes(S_, u[0] - 1, u[1] + 1, E_.rot_pcd, rbt + 3, nr); S_ = ring_holes(S_, L.u_sh_end - 2.2 * rb2, L.u_sh_end + 1, 2 * (i1 + q(58)), rb2, nrr)
    m, mw = cutl(sh, rad, 'cast_paint', arc=2, fins={0: 'machined', 2: 'ground', 3: 'machined', 5: 'machined', 6: 'ground', 7: 'machined', 10: 'machined', 12: 'machined'})
    R_.part('main_shaft', 'Main shaft, hollow, with hub flange', S_, m, material=GJS, dens='cast_iron', process='sand cast upright with chills at the seats, stress relieved, turned and ground in one setting',
            finish='cast_paint', located='two outer bearing rings', held='rear cup shoulder takes thrust, preload by the clamp ring', access='through the hub', ref=D['masses']['reference_items']['lss'], parent='spin', extras=dict(axis='x'), window=mw)
    # ------------------------------------------------ nose
    ri, rs, rh, uf = L.r_nose_i, L.r_seat_i, L.r_shoulder, L.u_bed - L.t_nfl; cb = mbolt(q(48)); nc = int(rb('clamp_ring_bolts'))
    N_ = rev(no, rn); nb = L.nose_bolt
    N_ = ring_holes(N_, uf + q(18), L.u_bed + 1, L.nose_pcd, nb, L.nose_n); N_ = ring_holes(N_, uf + q(18), L.u_bed + 1, L.nose_pcd2, nb, L.nose_n2); N_ = ring_holes(N_, L.u_nose - 1, L.u_nose + 2.2 * cb, L.clamp_pcd, cb, nc)
    # oil or grease ways: eight radial 20 mm ways to each cone, and two inspection ports between the rows
    um = (L.u_k1[1] + L.u_k2[0]) / 2
    for a in (90, 270): N_ -= Rot(a, 0, 0) * Pos(um, 0, (ri + rs) / 2) * Cylinder(q(90), q(400))
    ys = L.clamp_pcd / 2 * math.sin(math.pi / nc); uo = (L.u_k1[0] - q(68), L.u_rs - q(26))      # scavenge pipes: half a stud pitch to each side of the lowest point; stations front and rear
    ujet = um - q(420); ways = lambda d_: [Rot(30 * j, 0, 0) * Pos(ujet, 0, rs) * Cylinder(d_ / 2, q(700)) for j in range(12)]; N_ -= [w for w in ways(q(26))]      # twelve oil ways, a jet screwed into each
    for y in (-ys, ys): N_ -= Pos(uo[1], y, -(ri + rh) / 2) * Cylinder(q(20), q(400))
    m = lathe(no, rn, 'cast_paint', n, fins={3: 'machined', 4: 'machined', 5: 'machined', 6: 'machined', 9: 'ground', 10: 'machined', 13: 'ground', 17: 'ground', 18: 'machined', 19: 'machined', 20: 'machined'})
    R_.part('nose', 'Nose (turret), stationary', N_, m, material=GJS, dens='cast_iron', process='sand cast, turned, seats ground', finish='cast_paint', located='15 mm spigot in the bedplate flange, 0.1 mm of play', held=f'{L.nose_n} studs M{nb} inside and {L.nose_n2} outside the wall of the bedplate, screwed blind into the flange',
            access=f'clear way {2 * ri:.0f} mm for a person into the hub', ref=D['masses']['reference_items']['nose'], parent='drive')
    # ------------------------------------------------ bearings
    ref = D['masses']['reference_items']; loads = roller_loads()
    for i, (u0, sg) in enumerate(((B.u1, -1), (B.u2, 1)), 1):
        cu, co = mir(cup_profile(), u0, sg), mir(cone_profile(), u0, sg); K = f'mb{i}'
        fc = {(0 if sg > 0 else 2): 'ground'}
        steel = '18CrNiMo7-6 case hardened' if B.Dm > 100 else '100Cr6'
        cc = rev(cu, {2: q(8), 3: q(8)} if sg > 0 else {0: q(8), 1: q(8)})
        cm1, cmw = cutl(cu, None, 'machined', fins=fc)
        R_.part(f'{K}_cup', f'Main bearing {i}: outer ring (cup)', cc, cm1, material=steel, process='ring rolled, carburised, ground and honed', finish='ground', located='shaft bore and shoulder', held='interference fit; a ring behind it stops creep', access='through the shaft end, shaft warmed', parent='spin', window=cmw)
        ck = rev(co, {0: q(20 if sg < 0 else 8), 8: q(8 if sg < 0 else 20)})
        R_.part(f'{K}_cone', f'Main bearing {i}: inner ring (cone)', ck, lathe(co, None, 'machined', n, fins={(4 if sg > 0 else 3): 'ground', (5 if sg > 0 else 2): 'ground'}), material=steel, process='ring rolled, carburised, ground and honed; guide rib ground to the roller end sphere', finish='ground',
                located='nose seat and shoulder', held='clamp ring through the spacer', access='from the hub side', parent='drive')
        R_.meshes[f'{K}_wear_band'] = wear_band(u0, sg, loads[i - 1]); R_.node(f'{K}_wear_band', 'drive', None, f'{K}_wear_band', dict(material='polished track on the raceway', process='running', finish='oiled', note='a mark, not a part. The inner ring stands still and the weight of the rotor hangs on its top, so the top arc is loaded in every turn. Width drawn from the load on each roller'))
        ratio = cage_speed()
        M = T(u0 * 1e-3); FL_ = np.eye(4) if sg > 0 else R('z', 180)              # the cage node keeps the axis of the shaft; the front row is turned round below it, roller by roller
        R_.node(f'{K}_cage_spin', 'drive', M, None, dict(turns_about='local x', cage_speed_over_shaft=round(ratio[0], 5), roller_load_kN_from_top=loads[i - 1], note='rollers and cage segments are children: turn this node by shaft angle times the ratio, then each roller about its own local x. Loads are per roller at 10 m/s, one value every 6 degrees from the top, towards +y; the zone stands still'))
        PL_ = [R('x', 360 * j / B.Z) @ FL_ @ T(0, 0, B.pcd / 2e3) @ R('y', -math.degrees(B.al)) for j in range(B.Z)]
        if i == 1: seg_m, seg_s = segment()
        R_.part(f'{K}_cage', f'Main bearing {i}: cage segment, one per roller', seg_s, seg_m, qty=B.Z, material='PEEK with 30 percent carbon fibre', dens='grp', process='injection moulded, pocket milled', finish='carbon', located='rides on its roller', held='the ring of segments closes with 5 mm of play left', access='with its roller', mass=seg_s.volume * 1e-9 * 1400, parent=f'{K}_cage_spin', at=PL_)
        ro_ = roller(); rfill = {}
        rs_ = rev(ro_); rmesh = lathe(ro_, None, 'ground', 32, fins={1: 'machined', 2: 'machined', 10: 'machined', 11: 'machined'})
        R_.part(f'{K}_roller', f'Main bearing {i}: tapered roller', rs_, rmesh, qty=B.Z, material='18CrNiMo7-6 case hardened', process='forged, carburised, ground, logarithmic crown', finish='ground', located='cage pocket and guide rib', held='raceways', access='row 1 comes out into the hub on its inner ring, after cover and clamp ring; row 2 only with the shaft off',
                parent=f'{K}_cage_spin', at=PL_, extras=dict(turns_about='local x', roller_speed_over_shaft=round(ratio[1] * sg, 4)))
    # ------------------------------------------------ spacer, clamp ring, retainers, seals, covers
    sp = [(L.u_k1[1], rs + q(.3)), (L.u_k2[0], rs + q(.3)), (L.u_k2[0], rs + q(38)), (L.u_k1[1], rs + q(38))]
    R_.part('cone_spacer', 'Spacer between the inner rings, ground to set preload', rev(sp) - ways(q(44)) - [Rot(a, 0, 0) * Pos(um, 0, rs) * Cylinder(q(95), q(400)) for a in (90, 270)], lathe(sp, None, 'machined', n), material='C45 normalised', process='rolled ring, faces ground to a length measured on assembly', finish='machined', located='nose', held='clamped between the cones', access='replaced only with the bearing', parent='drive')
    uk = L.u_k1[0]; us = uk - L.clamp_t; rc = rs + q(70)
    CR = ring_holes(rev(cr, crr), us - 1, L.u_nose + 1, L.clamp_pcd, cb + 3, nc)
    for y in (-ys, ys): CR -= Pos(uo[0], y, -(ri + rc) / 2) * Cylinder(q(20), q(400))
    R_.part('clamp_ring', 'Clamp ring, front inner ring', CR, lathe(cr, crr, 'machined', n, arc=1), material='S355J2+N', process='rolled ring, turned; seal land ground', finish='machined', located='set true to the seat within 0.1 mm, then three fitted pins', held=f'{nc} studs M{cb}, between a foot on the nose end and a foot on the cone', access='from the hub side, tensioner reaches every stud', parent='drive')
    R_.part('clamp_studs', f'Stud M{cb} with nut, clamp ring', mesh=bolt_mesh(cb, .4 * cb), qty=nc, material='42CrMo4 10.9', process='bought', finish='galvanised', located='tapped nose end', held='tensioned in four rounds while the shaft is turned', access='from the hub side', parent='drive', step=False,
            mass=math.pi / 4 * cb ** 2 * 6 * cb * 7.85e-6, at=[R('x', 360 * j / nc) @ T(us * 1e-3, 0, L.clamp_pcd / 2e3) @ R('y', -90) for j in range(nc)])
    # front: a ring with a neck, shrunk into the shaft behind the outer ring; the cover is a flat plate on the neck, small enough for the 3920 opening of the hub
    ua = us + q(4); up = ua + q(20); u0_, u1_ = L.u_c1[0] - q(78), L.u_c1[0] - q(.5); rk = L.r_neck; rp = q(1948); fb = mbolt(q(12)); nf = 60
    fr_ = [(up, rk), (u1_, rk), (u1_, i1), (u0_, i1), (u0_, rk + q(33)), (up, rk + q(33))]; frr = {2: q(3), 4: q(10)}
    frm, frw = cutl(fr_, None, 'machined'); FR = ring_holes(rev(fr_, frr), up - 1, up + 2.2 * fb, 2 * rp, fb, nf)
    R_.part('front_retainer', 'Front ring with neck, carries the cover', FR, frm, material='S355J2+N', process='rolled ring, turned', finish='machined', located='shaft bore, against the outer ring', held='shrunk in with the outer ring in one heat, 1.0 to 1.4 mm tight on the diameter', access='stays in for good; row 1 passes through it', parent='spin', window=frw)
    rl = rc + q(38)
    fc_ = [(ua, rl), (ua + q(41), rl), (ua + q(41), rl - q(12)), (ua + L.w_seal, rl - q(12)), (ua + L.w_seal, rl + q(28)), (up, rl + q(28)), (up, rk - q(30)), (up + q(6), rk - q(30)), (up + q(6), rk - q(.3)), (up, rk - q(.3)), (up, rk + q(18)), (ua, rk + q(18))]; fr = {5: q(8)}
    FC = ring_holes(rev(fc_, fr), ua - 1, up + 1, 2 * rp, fb + 1.5, nf); rpo = q(1712)
    for a in range(0, 360, 60): FC -= Rot(a, 0, 0) * Pos(us, 0, rpo) * Rot(0, 90, 0) * Cylinder(q(75), q(300))
    R_.part('front_cover', 'Front seal cover with six inspection ports, turns with the shaft', FC, lathe(fc_, fr, 'machined', n), material='S355J2+N', process='plate and ring welded, turned', finish='machined', located='spigot in the neck of the front ring', held=f'{nf} screws M{fb}', access='from the hub side; one piece, passes the opening of the hub, lifted by three eyes', parent='spin', extras=dict(removable=True))
    pc = [(0, 0), (q(12), 0), (q(12), q(88)), (0, q(88))]
    R_.part('inspection_plug', 'Inspection port cover', rev(pc), lathe(pc, None, 'machined', 24), qty=6, material='S355', process='turned', finish='machined', located='port', held='4 screws M10', access='hand', parent='spin', at=[R('x', a) @ T((ua - q(12)) * 1e-3, 0, rpo * 1e-3) for a in range(0, 360, 60)], extras=dict(removable=True))
    R_.part('front_cover_screws', f'Screw M{fb}, front cover', mesh=bolt_mesh(fb, 0, nut=.63), qty=nf, material='8.8 zinc flake', process='bought', located='cover', held='thread in the neck of the front ring', access='from the hub side, inside the opening of the hub', parent='spin', step=False, mass=.07 * (fb / 12) ** 3, finish='galvanised',
            at=[R('x', 360 * j / nf) @ T(ua * 1e-3, 0, rp * 1e-3) @ R('y', -90) for j in range(nf)], extras=dict(removable=True))
    ls = q(22)
    for K, uu, rin in (('front_seal', ua + q(3), rc), ('rear_seal', L.u_rs + q(3), rh)):
        for j in (0, 1):
            pr = [(uu + j * ls, rin), (uu + j * ls + q(3), rin), (uu + j * ls + q(15), rin + q(12)), (uu + j * ls + q(16), rin + q(38)), (uu + j * ls, rin + q(38))]
            R_.part(f'{K}_{j + 1}', f'{K.replace("_", " ")} lip {j + 1}', rev(pr), lathe(pr, None, 'rubber', n), material='HNBR 80 Shore A with garter spring', dens='rubber', process='extruded, joined on site so it can be renewed without lifting the rotor', finish='rubber', located='bore of the seal carrier', held='clamp strip', access='from the hub' if K[0] == 'f' else 'from behind, between seal carrier and nose flange; needs hand holes in the stator frame tube', parent='spin')
    # rear: one dished ring on the shaft end keeps the outer ring, closes the space behind the rollers and carries the lips on the nose. It goes over the nose before cone 2 and hangs there until the shaft is on
    r2 = rh + q(38); rw = q(1945); us2 = L.u_rs; ut = us2 + q(22)
    rr = [(L.u_c2[1] + q(.5), rw), (ut, rw), (ut, r2 + q(28)), (us2, r2 + q(28)), (us2, r2 - q(12)), (us2 + q(3), r2 - q(12)), (us2 + q(3), r2), (us2 + L.w_seal, r2), (us2 + L.w_seal, rw + q(20)), (L.u_sh_end + q(40), rw + q(20)), (L.u_sh_end + q(40), ro - q(12)), (L.u_sh_end, ro - q(12)), (L.u_sh_end, i1 - q(.2)), (L.u_c2[1] + q(.5), i1 - q(.2))]; rrr = {1: q(12), 2: q(8), 8: q(20), 9: q(12)}
    RR = ring_holes(rev(rr, rrr), L.u_sh_end - 1, L.u_sh_end + q(41), 2 * (i1 + q(58)), rb2 + 2, nrr)
    R_.part('rear_retainer', 'Rear seal carrier, also keeps the outer ring', RR, lathe(rr, rrr, 'machined', n), material='S355J2+N', process='rolled ring and plate welded, stress relieved, turned', finish='machined', located='spigot in the shaft bore', held=f'{nrr} screws M{rb2}', access='goes over the nose before inner ring 2; screws from behind, past the nose flange, before the stator frame is on', parent='spin')
    R_.part('rear_retainer_screws', f'Screw M{rb2}, rear seal carrier', mesh=bolt_mesh(rb2, 0, nut=.63), qty=nrr, material='8.8 zinc flake', process='bought', located='seal carrier', held='thread in the shaft end', access='from behind, before the stator frame is on', parent='spin', step=False, mass=.85 * (rb2 / 30) ** 3, finish='galvanised',
            at=[R('x', 360 * j / nrr) @ T((L.u_sh_end + q(40)) * 1e-3, 0, (i1 + q(58)) * 1e-3) @ R('y', 90) for j in range(nrr)])
    # oil: two feeds along the nose bore into a gallery, twelve ways through the wall between the rows, a scavenge pipe at the lowest point outside each row
    of = Mesh(); rg_ = ri - q(45); uf_ = um - q(420)
    for a_ in (62, 118): p = lambda u, r, a=math.radians(a_): (u, -r * math.sin(a), r * math.cos(a)); tube_mesh([p(L.u_bed + q(900), rg_ - q(60)), p(L.u_bed + q(200), rg_), p(uf_, rg_)], q(30), 'galvanised', 10, of)
    ring = [(uf_, -rg_ * math.sin(t_), rg_ * math.cos(t_)) for t_ in np.linspace(0, 2 * math.pi, 61)]; tube_mesh(ring, q(30), 'galvanised', 8, of)
    for j in range(12): t_ = 2 * math.pi * j / 12; tube_mesh([(uf_, -r_ * math.sin(t_), r_ * math.cos(t_)) for r_ in (rg_, ri + q(2))], q(22), 'galvanised', 8, of)
    R_.part('oil_feed', 'Oil feed pipes and gallery inside the nose', mesh=of, material='1.4404 pipe 60.3 x 2.6', process='bent, welded, pickled', finish='galvanised', located='clips on the nose bore', held='clamps', access='from inside the nose', parent='drive', mass=95 * S ** 2, step=False)
    jet = Mesh()
    for j in range(12): t_ = 2 * math.pi * j / 12; tube_mesh([(uf_, -r_ * math.sin(t_), r_ * math.cos(t_)) for r_ in (rs + q(30), rs + q(75))], q(13), 'brass', 8, jet)
    R_.part('oil_jets', 'Oil jets between the rows, 12', mesh=jet, material='brass, 8 mm bore', dens='brass', process='turned', finish='brass', located='nose wall', held='thread, wired', access='through the inspection ports in the nose', parent='drive', mass=3.5 * S ** 3, step=False)
    sc = Mesh()
    for uu, low in ((uo[0], L.r_neck - q(38)), (uo[1], rw - q(38))):
        for y in (-ys, ys): tube_mesh([(uu, y, -(ri - q(90))), (uu, y, -(low - q(90))), (uu, y * .8, -low)], q(17), 'machined', 10, sc)
        tube_mesh([(uu, -q(80), -(low - q(4))), (uu, q(80), -(low - q(4)))], q(24), 'brass', 10, sc)
        tube_mesh([(uu, -q(70), -(ri - q(90))), (uu, q(70), -(ri - q(90)))], q(26), 'machined', 10, sc); tube_mesh([(uu, 0, -(ri - q(90))), (L.u_bed + q(600), 0, -(ri - q(90)))], q(26), 'machined', 10, sc)
    R_.part('oil_scavenge', 'Scavenge pipes with strainers, front and rear', mesh=sc, material='1.4404 pipe 33.7, bronze strainer', process='bent, welded', finish='machined', located='40 mm holes through the clamp ring and the nose wall', held='clips', access='front one from the hub side', parent='drive', mass=60 * S ** 2, step=False, note='must reach below the seal lip: a drain hole in the nose is higher than the lip at the bottom, so the seal would stand in oil')
    pool = Mesh(); lev = B.pcd / 2 - q(30); rim_ = im - q(1); u_a, u_b = L.u_c1[1] + q(1), L.u_c2[0] - q(1)
    oil_pool(pool, u_a, u_b, lev, rim_); R_.part('oil_pool', 'Oil held in the shaft between the rows', mesh=pool, material='PAO ISO VG 320', dens='oil', process='pumped in, filtered to 6 micrometres' , finish='oiled', located='lowest part of the turning shaft, held in by the inner rings of the seals', held='the small ends of the cups are the weir', access='sampled at the oil unit; drained through the scavenge pipe', parent='drive', step=False, kind='computed', extras=dict(liquid=True, note='the lowest rollers dip in it, so the bearing keeps an oil film for a while if the pump stops'), mass=pool_volume(u_b - u_a, lev, rim_) * .85e-6)
    p2 = Mesh(); lev2 = L.r_neck - q(98); oil_pool(p2, up + q(7), u0_ - q(40), lev2, L.r_neck - q(1)); R_.part('oil_pool_front', 'Oil in the front chamber', mesh=p2, material='PAO ISO VG 320', dens='oil', process='pumped in, filtered to 6 micrometres' , finish='oiled', located='lowest part of the front chamber', held='scavenge pipe keeps it below the seal lip', access='drained through the scavenge pipe or an inspection port', parent='drive', step=False, extras=dict(liquid=True, removable=True), mass=pool_volume(u0_ - up - q(47), lev2, L.r_neck) * .85e-6)
    # vibration and temperature pick-ups on the clamp ring and cone, where the loaded zone is
    se = Mesh()
    for a_ in (-24, 0, 24, 180):
        t_ = math.radians(a_); r_ = rs + q(40); c_ = lambda u, r, d=0.: (u, -r * math.sin(t_) + d * math.cos(t_), r * math.cos(t_) + d * math.sin(t_))
        tube_mesh([c_(us - q(34), r_), c_(us, r_)], q(15), 'machined', 12, se); tube_mesh([c_(us - q(34), r_), c_(us - q(60), r_ - q(30)), c_(us - q(50), ri + q(20)), c_(us + q(40), ri - q(15)), c_(us + q(500), ri - q(14))], q(4), 'cable', 6, se)
    R_.part('bearing_sensors', 'Accelerometers and PT100 on the clamp ring', mesh=se, qty=1, material='stainless body', process='bought', finish='machined', located='M8 thread', held='thread', access='from the hub side', parent='drive', mass=2.0, kind='assumed', step=False)
    # hub power and signals: pipe through the nose with slip ring
    R_.part('slipring_pipe', 'Service pipe and slip ring to the hub', None, tube_mesh([(L.u_hub - q(200), 0, 0), (L.u_bed + q(500), 0, 0)], q(110), 'galvanised', 16), material='S235 pipe, slip ring unit 400 V 125 A', process='bought', located='two spiders in the nose', held='clamps', access='from inside the nose', parent='drive', mass=380 * S ** 2, kind='assumed', finish='galvanised', note='catalogue class weight')
    sl = [(L.u_bed + q(100), 0), (L.u_bed + q(620), 0), (L.u_bed + q(620), q(210)), (L.u_bed + q(100), q(210))]
    R_.part('slipring', 'Slip ring body', rev(sl), lathe(sl, {2: q(20), 3: q(20)}, 'cast_paint', 32), material='aluminium housing', dens='aluminium', process='bought', located='pipe', held='flange', access='from the bedplate', parent='drive', mass=140 * S ** 2, kind='assumed', finish='cast_paint')


def roller_loads():
    """per roller loads around the ring, read from the curve the lamina model wrote (kN, every 360/Z degrees from the top)"""
    import re
    t = (ROOT / 'analysis/nacelle/bearings/roller_load.svg').read_text(); yy = [(float(a) - 4, int(b)) for a, b in re.findall(r'<text x="48.0?" y="([\d.]+)"[^>]*>(\d+)</text>', t)]; k = np.polyfit([a for a, _ in yy], [b for _, b in yy], 1)
    return [[max(0, round(float(np.polyval(k, float(p.split(',')[1]))) * S ** 2)) for p in P_.split()][:-1] for P_ in re.findall(r'<polyline points="([^"]+)"', t)]


def cage_speed():
    """outer ring turns, inner ring stands still. Pure rolling at mid length.
    Contact radii about the shaft axis: outer Ro, inner Ri. Cage speed / shaft speed = Ro / (Ro + Ri) for a roller of constant size at the mid plane."""
    if S: return rb('mb1_cage_speed_ratio'), rb('mb1_roller_spin_ratio')
    Ro = B.pcd / 2 + math.cos(B.al) * B.Dm / 2; Ri = B.pcd / 2 - math.cos(B.al) * B.Dm / 2
    cage = Ro / (Ro + Ri)                                                  # velocity of roller centre is half the outer raceway speed
    # spin about its own axis in the cage frame: surface speed at the inner contact = cage * Ri
    return cage, cage * Ri / (B.Dm / 2)


def oil_pool(m, u0, u1, lev, r):
    """flat topped pool in the bottom of a turning drum"""
    h = math.sqrt(r * r - lev * lev); a = math.asin(h / r); th = np.linspace(-a, a, 25); pts = [(r * math.sin(t), -r * math.cos(t)) for t in th]
    m.add([(u0, -h, -lev), (u1, -h, -lev), (u1, h, -lev), (u0, h, -lev)], [(0, 1, 2), (0, 2, 3)], 'oiled')
    n_ = len(pts); m.add([(u0, *p_) for p_ in pts] + [(u1, *p_) for p_ in pts], [t_ for i in range(n_ - 1) for t_ in ((i, i + 1, n_ + i + 1), (i, n_ + i + 1, n_ + i))], 'oiled')
    pts = [*pts, pts[0]][:n_]
    for u_, fl in ((u0, 1), (u1, 0)):
        V = [(u_, y, z) for y, z in pts] + [(u_, 0, -lev)]; k = n_; V = V[:k]; I = [(0, i, i + 1) for i in range(1, k - 1)]; m.add(V, [(a_, c_, b_) for a_, b_, c_ in I] if fl else I, 'oiled')


def pool_volume(l_, lev, r):
    h = math.sqrt(r * r - lev * lev); return (r * r * math.asin(h / r) - lev * h) * l_
