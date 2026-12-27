#!/usr/bin/env python
"""Shop drawings of the rotor, R-301 to R-306, each as SVG, PDF and DXF.   python drawings/rotor/sheets.py [301 302 ...]
Every size is read from cad/rotor (params.py, bearing.py, blade.py, the finished hub solid) and every strength figure from analysis/rotor, so a sheet cannot
say something the model does not. Only tolerances, roughness and notes are chosen here. A size that cannot be met is printed in red on the sheet it belongs to."""
import sys, os, json, math
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path[:0] = [str(ROOT / 'cad/rotor'), str(HERE)]
import numpy as np
from sheetkit import *
import params as P
from params import *
import params
J = lambda f: json.loads((ROOT / f).read_text())
val = lambda j, k: j[k]['value']
def poly(p): return SP(p).buffer(0)
def rect(a, b, c, d): return sbox(min(a, b), min(c, d), max(a, b), max(c, d))
GEN = '±0.5 up to 1000, ±1 above; angles ±0.1°'
w48, w64 = 5 if stud_d < 64 else 8, 5 if hub_d < 64 else 8
AF, NH, WOD = lambda d: THREADS[d][2], lambda d: THREADS[d][3], lambda d: THREADS[d][4]
# levels of the pitch bearing in the blade frame, z = 0 at the blade root plane, negative towards the hub
zt = -(plate_t + in_gap); z1 = zt - lip_h; z2 = z1 - roller_d; z3 = z2 - nose_h; z4 = z3 - roller_d; zb = z4 - lip_lo; zi1, zi0 = -plate_t, -plate_t - in_h; split = (z2 + z3) / 2 - nose_h * .25; ch = 4 * s
zn0 = zi0 - sleeve_l; gear_top = zi0 + r5(10 * s) + pinion_w; rs, ro_ = in_bcd / 2, out_bcd / 2


def stud_shape(d, r, z_out, z_in, la, lb, k=stud_waist):
    """turned stud in section, axis at radius r: thread la at the outer end, lb at the inner end, slim shank between"""
    w = d / 2 * k; g = 1 if z_in > z_out else -1; e = d / 2 - w; c = .08 * d; h = d / 2; L_ = abs(z_in - z_out)
    q = [(h - c, 0), (h, c), (h, la), (w, la + e), (w, L_ - lb - e), (h, L_ - lb), (h, L_ - c), (h - c, L_)]
    return poly([(r + x, z_out + g * y) for x, y in q] + [(r - x, z_out + g * y) for x, y in q[::-1]])
def thread_lines(vw, d, r, za, zb_, pitch=None):
    """thin lines at the root of the thread, ISO 6410"""
    k = d / 2 - .6134 * (pitch or THREADS[d][0])
    for q in (-1, 1): vw.line([(r + q * k, za), (r + q * k, zb_)], .3)


def inner_parts():
    arc_ = lambda q: [(out_body_ri - lip_fillet * (1 - math.sin(t_)), (z1 if q > 0 else z4) - q * lip_fillet * (1 - math.cos(t_))) for t_ in np.linspace(math.pi / 2, 0, 9)]
    body = poly([(gear_root / 2, gear_top), (gear_root / 2, zi1), (nose_ri - ch, zi1), (nose_ri, zi1 - ch), (nose_ri, z2), (nose_ro - ch, z2), (nose_ro, z2 - ch), (nose_ro, z3 + ch), (nose_ro - ch, z3), (nose_ri, z3), (nose_ri, zi0 + ch), (nose_ri - ch, zi0), (gear_root / 2, zi0)])
    gear = rect(gear_tip / 2, gear_root / 2, zi0, gear_top); up = poly([(out_ri, zt), (out_od / 2 - ch, zt), (out_od / 2, zt - ch), (out_od / 2, split), (out_body_ri, split), *arc_(1), (out_ri, z1)])
    lo = poly([(out_ri, zb), (out_ri, z4), *arc_(-1)[::-1], (out_body_ri, split), (out_od / 2, split), (out_od / 2, zb + ch), (out_od / 2 - ch, zb)]); hb = hole[stud_d] / 2; ho = hole[hub_d] / 2
    return dict(inner=body.difference(rect(rs - hb, rs + hb, zi0 - 1, zi1 + 1)), gear=gear, upper=up.difference(rect(ro_ - ho, ro_ + ho, split - 1, zt + 1)), lower=lo.difference(rect(ro_ - ho, ro_ + ho, zb - 1, split + 1)),
                nut_ring=rect(collar_ri, collar_ro, zn0, zi0).difference(rect(rs - hb, rs + hb, zn0 - 1, zi0 + 1)), plate=rect(plate_hole_r, root_od / 2 - 5 * s, zi1, 0).difference(rect(rs - hb, rs + hb, zi1 - 1, 1)),
                hub=hub_beside().intersection(rect(0, 9e3, zb - 900 * s, zb + 1)))
def rollers(vw, lw=.6):
    for zc in ((z1 + z2) / 2, (z3 + z4) / 2): vw.shape(rect(race_mid - roller_l / 2, race_mid + roller_l / 2, zc - roller_d / 2, zc + roller_d / 2), None, lw); vw.axis((race_mid - roller_l * .75, zc), (race_mid + roller_l * .75, zc))
    zc = (z2 + z3) / 2; vw.shape(rect(nose_ro, nose_ro + radial_d, zc - radial_d * .6, zc + radial_d * .6), None, lw); vw.axis((nose_ro + radial_d / 2, zc - radial_d), (nose_ro + radial_d / 2, zc + radial_d))
def stack(vw, d, r, z_seat, z_out, z_in, la, lb, g, h='h', lw=.8):
    """stud, washer and nut; g is the way from the seat to the nut"""
    ww = 5 if d < 64 else 8; vw.shape(rect(r - WOD(d) / 2, r + WOD(d) / 2, z_seat, z_seat + g * ww), None, lw); q = AF(d) * .578
    vw.shape(rect(r - q, r + q, z_seat + g * ww, z_seat + g * (ww + NH(d))), None, lw); [vw.line([(r + x * AF(d) * .289, z_seat + g * ww), (r + x * AF(d) * .289, z_seat + g * (ww + NH(d)))], .5) for x in (-1, 1)]
    st = stud_shape(d, r, z_out, z_in, la, lb); vw.shape(st, None, lw); zz = 1 if z_in > z_out else -1; thread_lines(vw, d, r, z_out, z_out + zz * la); thread_lines(vw, d, r, z_in - zz * lb, z_in); vw.axis((r, z_out - zz * 30), (r, z_in + zz * 30))
def tensioner(vw, d, r, z_seat, g, od=None):
    """the catalogue tool in thin chain lines, standing on the seat over the nut"""
    T = tool(d); a = (od or T['od']) / 2; h = T['height']; c = 4
    vw.shape(poly([(r - a, z_seat), (r + a, z_seat), (r + a, z_seat + g * (h - c)), (r + a - c, z_seat + g * h), (r - a + c, z_seat + g * h), (r - a, z_seat + g * (h - c))]), None, .55, fill=None, ls='phantom', layer='TEXT', c='#1d4f91')
def wall(z, n=2):
    """thickness of the blade wall at a distance from the root, mm: the thickest place round the ring and the thinnest"""
    import blade as bl
    q = bl.section(max(0, z) / bl.Lb); t = np.linalg.norm(q['C'][0] - q['C'][4], axis=1); return t.max(), t.min()
BL = '#1d4f91'
_cut = {}
def cut_solid(name, org, xd, zd, step=12):
    """Section through a finished solid (its STEP file) as flat shapes: origin, direction to the right and the direction one looks along, all in the part's own frame"""
    import build123d as bd
    from shapely.ops import unary_union
    if name not in _cut: _cut[name] = bd.import_step(str(ROOT / f'cad/rotor/step/{name}.step'))
    pl = bd.Plane(origin=tuple(org), x_dir=tuple(xd), z_dir=tuple(zd)); big = bd.Face.make_rect(40000, 40000, pl); fs = []
    for so in _cut[name].solids():
        q = so.intersect(big); q = [] if q is None else q if isinstance(q, (list, tuple)) else [q]
        fs += [fc for o in q for fc in o.faces()]
    def ring(w):
        P_ = []
        for e in w.order_edges():
            n = 1 if e.geom_type == bd.GeomType.LINE else max(3, int(e.length / (step * s))); P_ += [e.position_at(i / n) for i in range(n)]
        return [(float(v.X), float(v.Y)) for v in (pl.to_local_coords(p) for p in P_)]
    return unary_union([SP(ring(fc.outer_wire()), [ring(w) for w in fc.inner_wires()]).buffer(0) for fc in fs])
def hub_beside(k=0):
    """the casting cut square to the shaft through the axis of blade 1, in the blade frame: r to the right, z out along the blade from the root plane"""
    import hub as H
    _, R_ = H.blade_plane(0); return cut_solid('hub', R_ @ np.array([0, 0, root_R]), R_[:, 1], -R_[:, 0] * -1)


# ================================================================ R-302 root joint
def r302():
    Rj = J('analysis/rotor/root_joint.json'); T, Th = tool(stud_d), tool(hub_d); v = lambda k: val(Rj, k); pr = inner_parts()
    s_ = Sheet('R-302', 'root_joint', 'Blade root joint, tensioners in place'); k = 1 / (5 * s); K = lambda x: f'1:{num(x * s, 2)}'
    ztop = insert_len + 110 * s; zlow = zn0 - T['height'] - 60 * s
    V = View(s_, k, (rs, 0), (150, 330), clip=(gear_tip / 2 - 60 * s, zlow, out_od / 2 + 60 * s, ztop)); V.title(150, 566, 'SECTION A-A THROUGH ONE STUD', f'blade above, hub below, scale {K(5)}')
    V.shape(pr['hub'].intersection(rect(0, 1e5, zb, zlow + 10 * s)).difference(rect(ro_ - hub_d / 2 + 2, ro_ + hub_d / 2 - 2, zb + 1, zb - 2 * hub_d - 14 * s)), 'a'); V.shape(pr['lower'], 'b'); V.shape(pr['upper'], 'f'); V.shape(pr['inner'], 'a'); V.shape(pr['gear'], None); V.shape(pr['nut_ring'], 'd'); V.shape(pr['plate'], 'j'); rollers(V)
    # blade wall: the glass, tapering as the plies end, with the insert in the middle
    zz = np.linspace(0, ztop, 9); tk = [wall(z)[0] for z in zz]; rout = root_od / 2; glass = poly([(rout, z) for z in zz] + [(rout - t, z) for z, t in zip(zz[::-1], tk[::-1])]); a = insert_od / 2; L_ = insert_len
    ins = poly([(rs - a, 0), (rs + a, 0), (rs + a, L_ * .55), (rs + a * .72, L_), (rs - a * .72, L_), (rs - a, L_ * .55)]); bore = stud_d / 2; V.shape(glass.difference(ins), 'z'); V.shape(ins.difference(rect(rs - bore - 1, rs + bore + 1, 0, thread_start)).difference(rect(rs - bore, rs + bore, thread_start - 1, L_)), 'c')
    stack(V, stud_d, rs, zn0, zn0 - stud_out, thread_start + stud_engage, stud_out + .6 * stud_d, stud_engage + 8, -1); stack(V, hub_d, ro_, zt, zt + hub_stud_out, zb - 2 * hub_d, hub_stud_out + .6 * hub_d, 2 * hub_d, 1)
    tensioner(V, stud_d, rs, zn0, -1); tensioner(V, hub_d, ro_, zt, 1)
    x0, x1 = V.p((gear_tip / 2, 0))[0], V.p((out_od / 2, 0))[0]
    # radii, below
    y = V.p((0, zlow))[1]
    for r_, tx, dx in ((rs, f'Ø{num(in_bcd)}, {stud_n} x M{stud_d}', 0), (ro_, f'Ø{num(out_bcd)}, {hub_n} x M{hub_d}', 0)):
        X = V.p((r_, 0))[0]; s_.ln([(X, y + 8), (X, y - 6)], .3, view=V, layer='DIM', kind='ext'); s_.t(X, y - 9, tx, 8, view=V, layer='DIM')
    s_.t(V.p((rs, 0))[0], y - 13.4, f'on the inner ring, {num(math.pi * in_bcd / stud_n)} apart', MINPT, view=V, layer='DIM'); s_.t(V.p((ro_, 0))[0], y - 17.6, f'into the hub, {num(math.pi * out_bcd / hub_n)} apart', MINPT, view=V, layer='DIM')
    # stations on the left: running heights
    xl = x0 - 20; V.dv((gear_tip / 2, zi1), (gear_tip / 2, zi0), xl, n=1); V.dv((collar_ri, zi0), (collar_ri, zn0), xl); V.dv((rs, zn0), (rs, zn0 - stud_out), xl); V.dv((rs - T['od'] / 2, zn0), (rs - T['od'] / 2, zn0 - T['height']), xl - 12); V.dv((rs, 0), (rs, thread_start), xl, side='d'); V.dv((rs, 0), (rs - a * .72, L_), xl - 12); V.dv((plate_hole_r if False else gear_tip / 2 - 40, 0), (gear_tip / 2 - 40, zi1), xl - 12, side='d')
    xr = x1 + 14; V.dv((out_od / 2, zt), (out_od / 2, zb), xr); V.dv((ro_ + 60, zt), (ro_ + 60, zt + hub_stud_out), xr, side='u'); V.dv((ro_ + Th['od'] / 2, zt), (ro_ + Th['od'] / 2, zt + Th['height']), xr + 12); V.dv((ro_, zb), (ro_, zb - 2 * hub_d), xr)
    yt = V.p((0, ztop))[1] + 5; V.dh((rout, ztop), (rout - tk[-1], ztop), yt)
    # callouts
    lab = [((rs + a * .9, L_ * .35), (248, 470), 1), ((rs, thread_start * .5), (248, 440), 2), ((rout - 6, L_ * .8), (248, 500), 3), ((rs - 200 * s if False else gear_root / 2 + 60 * s, zi1 + 10 * s), (62, 352), 4), ((gear_root / 2 + 60 * s, (zi1 + gear_top) / 2), (62, 290), 5), ((ro_ - 60 * s, z1 + 60 * s), (262, 318), 6), ((ro_ - 60 * s, zb + 25 * s), (262, 262), 7), ((race_mid, (z1 + z2) / 2), (262, 302), 8),
           ((nose_ro + radial_d / 2, (z2 + z3) / 2), (262, 286), 9), ((collar_ri + 30 * s, (zi0 + zn0) / 2), (62, 236), 10), ((rs - 20, zn0 - 25), (62, 172), 11), ((ro_ + 30, zt + 30), (262, 336), 12), ((hub_open_r + 60 * s, zb - pad_h * .8), (262, 208), 13), ((rs - T['od'] / 2, zn0 - 200 * s), (62, 140), 14), ((ro_ + Th['od'] / 2, zt + 250 * s), (262, 400), 15)]
    for w, at_, n in lab: V.balloon(w, at_, n)
    parts = [('Insert', stud_n, '42CrMo4+QT', f'Ø{insert_od} x {L_}, bonded in the infusion'), ('Stud', stud_n, '10.9', f'R-304'), ('Blade root', 1, 'glass triax, epoxy', f'{num(root_lam)} thick'), ('Stiffener plate', 1, 'S355NL', f'{num(plate_t)} thick'), ('Inner ring with teeth', 1, '42CrMo4+QT', 'R-305'), ('Outer ring, blade side', 1, '42CrMo4+QT', 'R-305'), ('Outer ring, hub side', 1, '42CrMo4+QT', 'R-305'), ('Axial roller', 2 * axial_n, '100Cr6', f'Ø{num(roller_d)} x {num(roller_l)}'), ('Radial roller', radial_n, '100Cr6', f'Ø{num(radial_d)} x {num(radial_d * 1.2)}'), ('Nut ring', 1, '42CrMo4+QT', f'{num(collar_ro - collar_ri)} x {num(sleeve_l)}'),
             (f'Nut and washer M{stud_d}', stud_n, '10, 300 HV', 'ISO 4032, ISO 7089'), (f'Stud, nut, washer M{hub_d}', hub_n, '10.9', 'same form as R-304'), ('Hub casting', 1, 'EN-GJS-400-18-LT', 'R-303'), (f"Tensioner {T['name']}", '-', 'tool', f"Ø{num(T['od'])} x {num(T['height'])}, {T['pull_kN']} kN"), (f"Tensioner {Th['name']}", '-', 'tool', f"Ø{num(Th['od'])} x {num(Th['height'])}, {Th['pull_kN']} kN")]
    s_.table(560, 580, [8, 52, 12, 42, 150 - 0 - 0 - 0 - 0 + 7], [['', 'Part, per blade', 'Qty', 'Material', 'Size or sheet']] + [[i, *p] for i, p in enumerate(parts, 1)], 8, bold0=True)
    # view B: along the studs, tools at true size
    px = math.pi * in_bcd / stud_n; W = View(s_, 1 / (2 * s) if False else 1 / (2.5 * s), (0, rs), (395, 505), clip=(-2.6 * px, collar_ri - 30 * s, 2.6 * px, out_ri + 60 * s)); W.title(395, 566, 'SECTION B-B: LOOKING AT THE NUTS FROM INSIDE THE HUB', f'five of the {stud_n} nuts, two tools at work, scale {K(2.5)}')
    ring = lambda r0, r1: poly([(r1 * math.sin(t), r1 * math.cos(t)) for t in np.linspace(-.075, .075, 40)] + [(r0 * math.sin(t), r0 * math.cos(t)) for t in np.linspace(.075, -.075, 40)])
    W.shape(ring(hub_open_r, hub_open_r + 200 * s), 'a'); W.shape(ring(collar_ri, collar_ro), None); W.line([(rs * math.sin(t), rs * math.cos(t)) for t in np.linspace(-.07, .07, 40)], .45, 'centre', 'CENTRE')
    for i in (-2, -1, 0, 1, 2):
        t = 2 * math.pi * i / stud_n; c = (rs * math.sin(t), rs * math.cos(t)); W.circle(c, WOD(stud_d) / 2, .6); W.shape(poly([(c[0] + AF(stud_d) * .577 * math.cos(a_ + math.pi / 6 - t), c[1] + AF(stud_d) * .577 * math.sin(a_ + math.pi / 6 - t)) for a_ in np.arange(6) * math.pi / 3]), None, .8); W.circle(c, stud_d / 2, .8); W.circle(c, stud_d / 2 - .6134 * 5, .3)
        if i in (-1, 1): W.circle(c, T['od'] / 2, .9, 'phantom', 'TEXT', col=BL)
    c = lambda i: (rs * math.sin(2 * math.pi * i / stud_n), rs * math.cos(2 * math.pi * i / stud_n)); W.dh(c(0), c(1), 455, f'{num(px)} between studs, tool needs {T["spacing"]}')
    corner = AF(stud_d) * .577; free = px - T['od'] / 2 - WOD(stud_d) / 2; W.lead((c(1)[0] - T['od'] / 2 * .7, c(1)[1] - T['od'] / 2 * .72), (400, 446), f"tool Ø{num(T['od'])}: {num(free)} from the next washer, {num(px - T['od'] / 2 - corner)} from the next nut", size=8, c=BL)
    W.lead((c(-1)[0], c(-1)[1] + T['od'] / 2), (330, 552), f'{num(hub_open_r - rs - T["od"] / 2)} to the bore of the hub, Ø{num(2 * hub_open_r)}', c=BL)
    # view C at the plate
    Vc = View(s_, 1 / s if s >= .9 else 1 / s, (rs, 0), (400, 330), clip=(rs - 70 * s, zi1 - 40 * s, rs + 70 * s, thread_start + 40 * s)); Vc.title(400, 434, 'DETAIL C: WHERE THE STUD ENTERS THE BLADE', 'scale 1:1' if s == 1 else f'scale {K(1)}')
    Vc.shape(pr['inner'], 'a'); Vc.shape(pr['plate'], 'j'); Vc.shape(glass.difference(ins), 'z'); Vc.shape(ins.difference(rect(rs - bore - 1, rs + bore + 1, 0, thread_start)).difference(rect(rs - bore, rs + bore, thread_start - 1, L_)), 'c'); Vc.shape(stud_shape(stud_d, rs, zn0 - stud_out, thread_start + stud_engage, stud_out + .6 * stud_d, stud_engage + 8), None); thread_lines(Vc, stud_d, rs, thread_start - 6, thread_start + 60); Vc.axis((rs, zi1 - 40), (rs, thread_start + 40)); Vc.frame()
    X0 = Vc.p((rs - 70 * s, 0))[0]; X1 = Vc.p((rs + 70 * s, 0))[0]
    Vc.dv((rs - bore, 0), (rs - bore, thread_start), X0 - 5); Vc.dv((rs - 70 * s, 0), (rs - 70 * s, zi1), X0 - 5, side='d')
    Vc.lead((rs + stud_d / 2 * stud_waist, 25 * s), (X1 + 5, 372), f'shank Ø{num(stud_d * stud_waist)}, clear of the bore'); Vc.lead((rs + hole[stud_d] / 2, zi1 - 25 * s), (X1 + 5, 297), f'hole Ø{hole[stud_d]} in plate and ring'); Vc.lead((rs + a, 10 * s), (X1 + 5, 350), f'insert end flush with the glass, milled together')
    Yf = Vc.p((0, 0))[1]; s_.ln([Vc.p((rs + root_lam / 2 + 1, 0)), (X1 + 34, Yf)], .3, view=Vc, layer='DIM', kind='ext'); s_.datum((X1 + 8, Yf), (X1 + 8, Yf + 8), 'A', Vc); s_.gtol(X1 + 12, Yf + 8, ['flat', '0.3'], Vc); s_.rough(X1 + 31, Yf, '3.2', view=Vc); s_.gtol(X1 + 5, Yf - 9, ['par', '0.1', 'A'], Vc); s_.t(X1 + 26, Yf - 9, 'both faces of the plate', 8, 'left', view=Vc, layer='DIM'); s_.gtol(X1 + 5, Yf - 17, ['flat', '0.15'], Vc); s_.t(X1 + 26, Yf - 17, 'upper face of the ring', 8, 'left', view=Vc, layer='DIM')
    s_.t(X1 + 5, 382, 'Insert bores as set by the mould ring:', 8, 'left', view=Vc, layer='DIM'); s_.gtol(X1 + 58, 382, ['pos', f'Ø1.0', 'A', 'B'], Vc)
    # detail D: the nut end, tool on and tool lifted off
    sD = 4 * s; zl = z_lug - root_R; zf = z_hubface - pad_h - root_R; Vd = View(s_, 1 / sD, (rs, zn0), (358, 172), clip=(collar_ri - 20 * s, zn0 - T['height'] - 30 * s, brk_r1 + 130 * s, zf + 120 * s)); Vd.title(358, 246, 'DETAIL D: ROOM TO SET THE TOOL', f'nut end beside a drive bracket, scale {K(4)}')
    Vd.shape(pr['nut_ring'], 'd'); Vd.shape(pr['hub'], 'a'); rp = hub_open_r; stack(Vd, stud_d, rs, zn0, zn0 - stud_out, 0, stud_out + .6 * stud_d, stud_engage, -1); tensioner(Vd, stud_d, rs, zn0, -1)
    for p_ in ([(brk_r0, zf - 50 * s), (brk_r1, zf - 50 * s)], [(brk_r0, zf), (brk_r0, zf - 50 * s)], [(brk_r0, zf - 50 * s), (brk_r0, zl)], [(collar_ri - 20 * s, zl), (brk_r1 - 30 * s, zl)], [(collar_ri - 20 * s, zl - lug_t), (brk_r1 - 30 * s, zl - lug_t)], [(brk_r1 - 30 * s, zf - 50 * s), (brk_r1 - 30 * s, zl - lug_t)]): Vd.line(p_, .35, 'hidden', 'TEXT', BL)
    Xa, Xb = Vd.p((collar_ri, 0))[0] - 14, Vd.p((brk_r1 + 130 * s, 0))[0]; Vd.dv((rs - stud_d / 2, zn0), (rs - stud_d / 2, zn0 - stud_out), Xa); Vd.dv((rs - T['od'] / 2, zn0), (rs - T['od'] / 2, zn0 - T['height']), Xa - 10)
    yy = Vd.p((0, zn0))[1]; s_.gtol(Xb + 5, yy + 12, ['par', '0.05', 'C'], Vd); s_.t(Xb + 27, yy + 12, 'both faces of the nut ring', 8, 'left', view=Vd, layer='DIM'); s_.gtol(Xb + 5, yy + 4, ['perp', 'Ø0.2', 'C'], Vd); s_.t(Xb + 29, yy + 4, f'each hole Ø{hole[stud_d]}', 8, 'left', view=Vd, layer='DIM')
    s_.t(Xb + 5, yy - 4, 'C is the hub side face of the inner ring, R-305', 8, 'left', view=Vd, layer='DIM')
    Vd.lead((rs + T['od'] / 2, zn0 - 60 * s), (Xb + 5, yy - 24), f"stud end {T['out_min']} to {T['out_max']} above the seat", c=BL, width=60); Vd.lead((brk_r1 - 30 * s, zl - 20 * s), (Xb + 5, yy - 84), f"dashed: the bracket of a pitch drive stands {num(zl + 0 - (zn0 - T['height']))} too high for the tool. Turn the blade by {num(math.degrees(brk_y / rs) * 2, 0)} degrees and the nuts above it come free", c=BL, width=62); Vd.lead((hub_open_r, zf + 60 * s), (Xb + 5, yy - 60), f'bore of the hub Ø{num(2 * hub_open_r)}')
    # numbers
    f1 = lambda x, n=2: num(x, n); ok = lambda r, g=1.: 'holds' if r >= g else 'DOES NOT HOLD'
    rows = [['Check, worst stud', 'Reserve', 'Verdict'], [f"stays shut at {f1(v('M_ultimate_design'), 0)} MNm", f1(v('separation_reserve')), ok(v('separation_reserve'))], ['insert pull out, sector model', f1(v('pull_out_reserve')), ok(v('pull_out_reserve'))], ['25 years, IEC 61400-6 line for large bolts', f1(v('stud_reserve_iec_50')), ok(v('stud_reserve_iec_50'))], ['25 years, EN 1993-1-9 class 50', f1(v('stud_reserve_ec3_50')), ok(v('stud_reserve_ec3_50'))], ['25 years, class 71 without coating', f1(v('stud_reserve_gl_71')), ok(v('stud_reserve_gl_71'))]]
    y = s_.table(560, 474, [104, 24, 40], rows, 8, title='STRENGTH, from analysis/rotor/root_joint.json')
    y = s_.notes(560, y - 9, 'TIGHTENING', [f"Pull each stud to {f1(1.1 * v('preload'), 0)} kN and leave {f1(v('preload'), 0)} kN in it: 0.7 of the strength of a 10.9 bolt. The tool can give {T['pull_kN']} kN.", f'Two tools on neighbours but one, four sets a quarter turn apart. Go round four times: 30, 60, 100 and 100 percent.', 'Blade nuts are reached from inside the hub. Nuts that stand over a drive bracket come free when the blade is turned. The hub studs are reached from the blade side, before the spinner collar goes on.', 'Lift a tool on every stud again after 500 hours of running. We assume 12 percent of the pull is lost by then, and this check settles it.', 'Threads: molybdenum disulphide paste on nut and stud end, dry shank, zinc flake coat 10 µm.'], 172)
    y = s_.notes(560, y - 4, 'SETTING', ['Mill the blade root with the inserts in place, so that steel and glass are one face.', f'Plate, ring and nut ring are matched by a mark at the hole on the leading edge, which is also the zero of the pitch angle.', 'Clean both faces to bare metal, no paint and no grease between glass and plate.'], 172)
    op = [f"The studs miss the older line, EN 1993-1-9 class 50: damage {f1(v('stud_damage_ec3_50'))} in 25 years. They pass the line made for large bolts in the IEC 61400-6 amendment. A fatigue test of ten full size studs settles which line is right."] if v('stud_reserve_ec3_50') < 1 else []
    op += [f"{f1(free, 1)} mm between tool and washer is little. Order the tool before the ring is drilled."] if free < 5 else []
    if op: y = s_.notes(560, y - 4, 'OPEN POINTS', op, 172, c=RED, mark=True)
    s_.titleblock('See parts table', 'milled, drilled and bolted; tightened by hydraulic tensioner', f"studs and inserts {f1(v('steel_per_blade') / 1e3, 1)} t a blade", f'{K(5)}, details as marked', 'Ra 6.3', GEN); s_.save()


# ================================================================ R-303 hub casting
def r303():
    import hub as H
    W_ = J('analysis/rotor/hub_walls.json'); R_ = J('analysis/rotor/hub_runs.json'); fin = R_['p1_110'] if 'p1_110' in R_ else None; s_ = Sheet('R-303', 'hub_casting', 'Hub, casting and machining'); K = lambda x: f'1:{num(x * s, 1)}'; f1 = lambda x, n=2: num(x, n)
    V = View(s_, 1 / (20 * s), (0, 0), (262, 322)); V.title(250, 570, 'SECTION A-A ALONG THE SHAFT, THROUGH BLADE 1', f'wind from the left, shaft on the right, scale {K(20)}'); sec = cut_solid('hub', (0, 0, 0), (1, 0, 0), (0, -1, 0)); V.shape(sec, 'a', .9)
    ca, sa = math.cos(cone), math.sin(cone); bl_ = lambda x, z: (x * ca - z * sa, x * sa + z * ca)      # blade 1 leans into the wind
    pv = lambda q: V.p(q); Rm = '#7a3b00'; xf, xs = flange_x, flange_x - main_flange_t
    def machined(a, b): V.line([a, b], 2.2, c=Rm, front=True)
    for q in (-1, 1): machined(bl_(q * hub_open_r, z_hubface), bl_(q * out_od / 2, z_hubface)); machined(bl_(q * hub_open_r, z_hubface), bl_(q * hub_open_r, z_hubface - pad_h)); machined(bl_(q * brk_r0, z_hubface - pad_h), bl_(q * brk_r1, z_hubface - pad_h)); machined((xf, q * main_open_r), (xf, q * main_flange_od / 2)); machined((xs, q * main_open_r), (xs, q * (main_bcd / 2 + tool(main_d)['od'] / 2 + 6 * s))); machined((xf, q * main_open_r), (xs, q * main_open_r)); machined((-hub_front_x - 40 * s, q * manhole_r), (-hub_front_x - 40 * s, q * (manhole_r + rim_w)))
    V.axis((-hub_front_x - 260 * s, 0), (xf + 300 * s, 0)); V.axis(bl_(0, -300 * s), bl_(0, z_hubface + 330 * s)); V.axis((0, 420 * s), (0, z_hubface + 330 * s))
    # sizes along the shaft
    yb = V.p((0, -ball_R))[1] - 9; V.dh((-hub_front_x - 40 * s, -manhole_r), (0, 0), yb, f'{num(hub_front_x + 40 * s)}'); V.dh((0, 0), (xf, -main_open_r), yb, f'{num(xf)} ±0.5'); V.dh((xs, -main_open_r), (xf, -main_open_r), yb + 9, f'{num(main_flange_t)}', side='l')
    xr = V.p((xf, 0))[0] + 9; V.dv((xf, -main_open_r), (xf, main_open_r), xr, f'Ø{num(2 * main_open_r)} H9'); V.dv((xf, -main_bcd / 2), (xf, main_bcd / 2), xr + 9, f'Ø{num(main_bcd)}'); V.dv((xf, -main_flange_od / 2), (xf, main_flange_od / 2), xr + 18, f'Ø{num(main_flange_od)}')
    xl = V.p((-hub_front_x - 40 * s, 0))[0] - 6; V.dv((-hub_front_x - 40 * s, -manhole_r), (-hub_front_x - 40 * s, manhole_r), xl, f'Ø{num(2 * manhole_r)}')
    V.da((0, 0), bl_(0, z_hubface), f'{num(z_hubface)} ±0.5', off=0, at=.42); V.da(bl_(-hub_open_r, z_hubface), bl_(hub_open_r, z_hubface), f'Ø{num(2 * hub_open_r)} H9', off=9, at=.72); V.da(bl_(-out_bcd / 2, z_hubface), bl_(out_bcd / 2, z_hubface), f'Ø{num(out_bcd)}, {hub_n} x M{hub_d}', off=18, at=.7); V.da(bl_(-out_od / 2, z_hubface), bl_(out_od / 2, z_hubface), f'Ø{num(out_od)}', off=27, at=.68)
    c0 = V.p((0, z_hubface * .86)); s_.t(c0[0] + 7, c0[1], f'{num(math.degrees(cone), 1)}°', 8, 'left', view=V, layer='DIM')
    # walls
    th = lambda deg, dr=0: ((ball_R - dr) * math.cos(math.radians(deg)), (ball_R - dr) * math.sin(math.radians(deg))); x1 = xr + 27
    V.lead(th(-52), (x1 - 40, 112), f'outside a ball, R{num(round(ball_R))}'); V.lead(th(-118, hub_wall / 2), (80, 92), f'skin {num(hub_wall)} +6/-2', dot=True); V.lead(th(-39, (hub_wall + rear_t) / 2), (x1 - 30, 134), f'belt {num(hub_wall + rear_t)} +6/-2', dot=True)
    V.lead((xs, -(main_open_r + main_flange_od / 2) / 2), (x1 - 110, 206), 'nut seat, turned, see detail F', ha='right')
    # datums and frames at the shaft flange
    Y0 = V.p((0, main_flange_od / 2))[1]; s_.datum((V.p((xf, 0))[0], V.p((0, main_flange_od / 2 - 90 * s))[1]), (V.p((xf, 0))[0] + 8, V.p((0, main_flange_od / 2 - 90 * s))[1]), 'A', V); s_.gtol(x1 + 3, Y0 + 12, ['flat', '0.15'], V); s_.gtol(x1 + 3, Y0 + 5, ['perp', '0.10', 'B'], V); V.lead((xf, main_flange_od / 2 - 20 * s), (x1, Y0 + 20), 'shaft face', b=True); s_.rough(x1 + 34, Y0 + 9, '3.2', view=V)
    yB = V.p((0, main_open_r))[1]; s_.datum((V.p((xf - 170 * s, 0))[0], yB), (V.p((xf - 170 * s, 0))[0], yB - 9), 'B', V)
    y = V.p((0, -main_bcd / 2))[1]; V.lead((xf, -main_bcd / 2), (x1, y - 14), f'{main_n} x Ø{hole[main_d]} through'); s_.gtol(x1 + 4, y - 21, ['pos', 'Ø0.5', 'A', 'B'], V); s_.t(x1 + 4, y - 27, f'evenly spaced, {num(main_bcd * math.sin(math.pi / main_n))} apart, first hole', 8, 'left', view=V, layer='DIM'); s_.t(x1 + 4, y - 31, 'half a step from blade 1', 8, 'left', view=V, layer='DIM')
    # pad
    p = pv(bl_(-out_od / 2 + 20 * s, z_hubface)); V.lead(bl_(-out_od / 2 + 20 * s, z_hubface), (44, 548), 'three bearing pads', b=True); s_.gtol(76, 548, ['flat', '0.15'], V); s_.gtol(94, 548, ['ang', '0.30', 'A', 'B'], V); s_.gtol(48, 541, ['pos', 'Ø1.0', 'A', 'B'], V); s_.t(82, 541, 'axis of the bore', 8, 'left', view=V, layer='DIM'); s_.rough(126, 545, '3.2', view=V)
    s_.datum(pv(bl_(-hub_open_r - 120 * s, z_hubface)), tuple(np.array(pv(bl_(-hub_open_r - 120 * s, z_hubface))) + np.array([0, 8.])), 'C', V) if False else None
    V.lead((-hub_front_x - 40 * s, manhole_r + rim_w * .5), (24, 418), 'front face', b=True); s_.gtol(27, 411, ['par', '0.5', 'A'], V); s_.rough(50, 408, '6.3', view=V)
    # detail E, the pad
    kE = 8 * s; fr = cut_solid('hub', *(lambda R0: (R0 @ np.array([0, 0, root_R]), R0[:, 1], R0[:, 0]))(H.blade_plane(0)[1])); wx0, wx1, wz0, wz1 = hub_open_r - 60 * s, out_od / 2 + 170 * s, z_hubface - root_R - pad_h - 190 * s, z_hubface - root_R + 40 * s
    E = View(s_, 1 / kE, ((wx0 + wx1) / 2, (wz0 + wz1) / 2), (436, 536), clip=(wx0, wz0, wx1, wz1)); E.title(436, 570, 'DETAIL E: PAD', f'across the shaft, scale {K(8)}'); tp = hub_d / 2 - 2.5; dp = 2 * hub_d + 14 * s; zf = z_hubface - root_R; tb = brk_d / 2 - 1.8 * s
    E.shape(fr.difference(rect(ro_ - tp, ro_ + tp, zf - dp, zf + 9)).difference(rect(brk_r0 + 55 * s - tb, brk_r0 + 55 * s + tb, zf - pad_h - 9, zf - pad_h + 1.7 * brk_d)), 'a'); E.axis((ro_, zf + 30 * s), (ro_, zf - dp - 20 * s)); E.axis((brk_r0 + 55 * s, zf - pad_h - 25 * s), (brk_r0 + 55 * s, zf - pad_h + 1.7 * brk_d + 20 * s)); E.frame()
    ex = E.p((wx1, 0))[0] + 4; E.dv((ro_, zf), (ro_, zf - dp), ex + 4, f'{num(dp)}'); E.dv((wx0 + 60 * s, zf), (wx0 + 60 * s, zf - pad_h), E.p((wx0, 0))[0] - 4, f'{num(pad_h)} ±1'); E.lead((ro_ + tp, zf - 70 * s), (ex + 12, E.p((0, zf))[1] - 2), f'{hub_n} x M{hub_d}, {2 * hub_d} of thread'); s_.gtol(ex + 16, E.p((0, zf))[1] - 9, ['pos', 'Ø0.5', 'pad', 'bore'], E); E.lead((brk_r0 + 55 * s, zf - pad_h + 20 * s), (ex + 12, E.p((0, zf - pad_h))[1] - 8), f'{len(brk_bolts) * drive_n} x M{brk_d}, 63 deep, for the drive brackets', width=54)
    E.lead((out_od / 2 + 40 * s, zf - pad_h - 40 * s), (ex + 12, E.p((0, wz0))[1] + 1), f'cast, R{num(pad_fil)}')
    # detail F, the throat behind the shaft flange
    kF = 8 * s; fx0, fx1, fz0, fz1 = xs - 330 * s, xf + 30 * s, main_open_r - 60 * s, main_flange_od / 2 + 330 * s; F = View(s_, 1 / kF, ((fx0 + fx1) / 2, (fz0 + fz1) / 2), (622, 128), clip=(fx0, fz0, fx1, fz1)); F.title(622, 184, 'DETAIL F: THROAT BEHIND THE SHAFT FLANGE', f'every corner turned to the radius shown, scale {K(8)}'); hb = hole[main_d] / 2; sF = cut_solid('hub', (0, 0, 0), (1, 0, 0), (0, math.sin(math.pi / main_n) * -0 - 1, 0))
    F.shape(sF.difference(rect(xs - 5, xf + 5, main_bcd / 2 - hb, main_bcd / 2 + hb)), 'a'); F.axis((fx0, main_bcd / 2), (fx1, main_bcd / 2)); F.frame(); F.lead((xf - relief_r * .62, main_flange_od / 2 + relief_r * .2), (690, 150), f'R{num(relief_r)}, turned, Ra 3.2'); F.lead((xs + 20 * s, main_flange_od / 2 + 230 * s), (690, 170), 'as cast above here'); F.dh((xs, main_open_r), (xf, main_open_r), F.p((0, fz0))[1] - 5, f'{num(main_flange_t)} ±0.3')
    # view from the shaft side
    B = View(s_, 1 / (52 * s), (0, 0), (700, 474)); B.title(592, 566, 'VIEW B, FROM THE SHAFT SIDE', f'scale {K(52)}'); B.circle((0, 0), ball_R, 1.)
    for r_ in (main_flange_od / 2, main_open_r): B.circle((0, 0), r_, .9)
    B.circle((0, 0), main_bcd / 2, .4, 'centre')
    for i in range(main_n): a_ = 2 * math.pi * (i + .5) / main_n; B.circle((main_bcd / 2 * math.sin(a_), main_bcd / 2 * math.cos(a_)), hole[main_d] / 2, .5)
    for q in range(3):
        a_ = 2 * math.pi * q / 3; u = np.array([math.sin(a_), math.cos(a_)]); w = np.array([u[1], -u[0]]); h_ = z_hubface * ca; B.line([tuple(u * h_ + w * out_od / 2), tuple(u * h_ - w * out_od / 2)], 1.6, c=Rm); B.axis(tuple(u * 200 * s), tuple(u * (ball_R + 260 * s))); s_.t(*B.p(tuple(u * (ball_R + 420 * s))), f'{q + 1}', 9, b=True, view=B)
    s_.t(592, 548, '3 x 120° ±0.02°', 8, 'left', view=B, layer='DIM')
    # tables and notes, one wide column
    hs_ = cut_solid.__globals__['_cut']['hub'].volume * 7.1e-9; m_ = json.loads((ROOT / 'cad/rotor/masses.json').read_text())['hub_casting'] / 1e3
    rows = [['Region', 'Wall', 'Mass, t', 'Highest stress, MPa']] + [[o['region'], o['wall_mm'], num(o['mass_t']), num(o['peak_MPa'], 0)] for o in W_['regions']] if s == 1 else [['Region', 'Wall'], ['skin', num(hub_wall)], ['belt', num(hub_wall + rear_t)]]
    y = s_.table(560, 370, [66, 104, 26, 56] if s == 1 else [66, 60], rows, 8, title='WHERE THE IRON SITS, from analysis/rotor/hub_walls.json; limit 200 MPa')
    y = s_.notes(560, y - 8, 'FOUNDRY', ['Poured with the front opening up, sand cores for the ball held through the three blade openings and the shaft opening. Draft 1 in 50 on the outside. Cast sizes to ISO 8062-3 DCTG 13, machining allowance 12 on all brown faces.', 'EN-GJS-400-18-LT, EN 1563, at least 90 percent of the graphite as nodules of form V and VI. Two blocks cast on at the thickest place (shaft flange) and two on the belt: tensile test and three notch bars at -20 °C each.', f'Ultrasonic test to EN 12680-3: level 2 in the throat, the belt and within 300 of the pads, level 3 elsewhere. Magnetic particles on the throat, EN 1369, level 2. No welding anywhere.', 'Every cast edge R10 or more. No core seam within 200 of the throat: it works at 187 of 200 MPa.'], 262)
    y = s_.notes(560, y - 3, 'MACHINING', [f'First set-up on the front face: shaft face A, bore B, nut seat and throat in one clamping. Then turn the table for the three pads against A and B without lifting the hub.', f'Drill the {main_n} holes with the plate of the main shaft, the pads with the plate of the bearing ring. Holes in the pads start half a step from the shaft plane.', 'Zinc spray 80 µm on A and the pads, masked 3 around each hole; three coats of epoxy outside, one inside.', f'Mark at the front collar: melt number, mass, and an arrow at blade 1.'], 262)
    import spinner as Sp; Hh = J('analysis/rotor/hub_holes.json'); Nf = Hh['named_places']; rows = [['Place', 'Along the shaft from the hub centre', 'Off the line between two blades', 'Fatigue used beside a hole']] + [[w_, num(Sp.foot_x[k_]), f'±{num(Sp.foot_y[k_])}', num(Nf[f'spinner strut foot, {w_} (tapped M20)']['fatigue_use_at_the_rim'], 2)] for k_, w_ in enumerate(('front', 'rear'))]
    y = s_.table(560, y - 8, [30, 74, 74, 62], rows, 8, title=f'PADS FOR THE SPINNER FRAME: 12, spot face Ø{num(Sp.foot_d + 10 * s)} just clean, 6 x M20 on Ø{num(Sp.foot_c)}, 32 of thread, 38 deep')
    y = s_.notes(560, y - 8, 'NO OTHER HOLES', [f"The skin has no iron to spare. A plain hole lives 25 years at only {Hh['places_that_live_25_years']} of {Hh['places_asked']} places asked (analysis/rotor/hub_holes.csv). Ask before you drill, and never weld."], 262, c=RED, mark=True)
    s_.titleblock('EN-GJS-400-18-LT', 'sand cast in one piece, stress free by slow cooling in the mould, milled and drilled', f'{f1(m_, 1)} t undrilled, {f1(hs_, 1)} t finished', f'{K(20)}, details as marked', 'as cast, blasted', '±1 machined, DCTG 13 cast'); s_.save()


# ================================================================ R-304 root stud
def r304():
    from build import stud_len
    M = J('cad/rotor/masses.json'); d, L_ = stud_d, stud_len; la, lb = stud_out + .6 * d, stud_engage + 8; w = d * stud_waist; p = THREADS[d][0]; Rj = J('analysis/rotor/root_joint.json')
    s_ = Sheet('R-304', 'root_stud', f'Blade root stud M{d} x {num(L_)}', 'A3'); K = lambda x: f'1:{num(x * s, 2)}'; brk = 2 * (la + lb + 260 * s) if False else 0
    # the whole stud at 1:5 and both ends at 1:1 or 1:2
    V = View(s_, 1 / (4 * s) if False else 1 / (5 * s), (0, 0), (60, 262)); q = d / 2; e = q - w / 2; c = .08 * d; V.title(60 + L_ / 10 / s, 278, 'WHOLE STUD', f'scale {K(5)}')
    pr = [(0, q - c), (c, q), (la, q), (la + e, w / 2), (L_ - lb - e, w / 2), (L_ - lb, q), (L_ - c, q), (L_, q - c)]; body = poly(pr + [(x, -y) for x, y in pr[::-1]]); V.shape(body); V.axis((-20, 0), (L_ + 20, 0)); [V.line([(a, k * (q - .6134 * p)), (b, k * (q - .6134 * p))], .3) for a, b in ((0, la), (L_ - lb, L_)) for k in (-1, 1)]
    V.dh((0, 0), (L_, 0), 246, f'{num(L_)} ±1'); V.dh((la, 0), (L_ - lb, 0), 253, f'{num(L_ - la - lb)}')
    def end(cx, x0, x1, name, t_, n_, run, far):
        W = View(s_, 1 / s, ((x0 + x1) / 2, 0), (cx, 188), clip=(x0, -60 * s, x1, 60 * s)); W.title(cx, 232, name, 'scale 1:1' if s == 1 else f'scale {K(1)}'); W.shape(body, None, 1.); [W.line([(a, k * (q - .6134 * p)), (b, k * (q - .6134 * p))], .35) for a, b in ((0, la), (L_ - lb, L_)) for k in (-1, 1)]; W.axis((x0, 0), (x1, 0)); return W
    A = end(100, -6 * s, la + 45 * s, 'NUT END', la, 'A', 0, 1); B_ = end(300, L_ - lb - 50 * s, L_ + 6 * s, 'BLADE END', lb, 'B', 0, 1)
    y0 = 188 - q / s * 1.0 - 9; A.dh((0, -q + c), (la, -q), y0, f'{num(la)} +2/0 thread'); A.dh((la, -w / 2), (la + e, -w / 2), y0 - 7, f'{num(e)}', side='r')
    xa = A.p((-6 * s, 0))[0] - 5; A.dv((0, q - c), (0, -q + c), xa, f'M{d} x {num(p)} 6g'); A.lead((c / 2, q - c / 2), (34, 224), f'{num(c)} x 45°'); xb = A.p((la + 45 * s, 0))[0]; A.dv((la + 40 * s, w / 2), (la + 40 * s, -w / 2), xb + 5, f'Ø{num(w)} h11')
    B_.dh((L_ - lb, -q), (L_, -q + c), y0, f'{num(lb)} +2/0 thread'); xb = B_.p((L_ + 6 * s, 0))[0]; B_.dv((L_, q - c), (L_, -q + c), xb + 5, f'M{d} x {num(p)} 6g')
    s_.rough(*A.p((la + 28 * s, w / 2)), '1.6', view=A); s_.t(150, 224, 'shank turned, then rolled smooth', MINPT, 'left'); s_.rough(*A.p((la * .55, q)), '1.6', view=A)
    s_.datum(B_.p((L_ - lb - 20 * s, -w / 2)), (B_.p((L_ - lb - 20 * s, 0))[0], y0 - 2), 'A', B_); s_.gtol(B_.p((L_ - 40 * s, 0))[0], 224, ['coax', 'Ø0.2', 'A'], B_, ha='left'); s_.t(B_.p((L_ - 40 * s, 0))[0] - 2, 224, 'both threads', 8, 'right')
    A.lead((la + e * .5, w / 2 + e * .5), (124, 214) if False else (A.p((la + e, 0))[0] + 6, 214), 'R8 into the shank, no tool mark')
    y = s_.notes(16, 128, 'HOW IT IS MADE', [f'Bar 42CrMo4 to EN ISO 683-2, quenched and tempered to property class 10.9 of ISO 898-1. A stud this thick needs proof of strength at half radius.', 'Turn the shank after heat treatment, then roll both threads: rolling after heat treatment leaves the root of the thread in compression.', 'Zinc flake coat 10 µm, no acid pickling, no electroplating: hydrogen would crack a 10.9 stud.', 'Magnetic particle test of every stud, both threads and both run-outs. Stamp heat number and class on the nut end.'], 200, 7.6)
    f1 = lambda x, n=2: num(x, n); v = lambda k: val(Rj, k)
    s_.notes(16, y - 2, 'WHY IT LOOKS LIKE THIS', [f"The slim shank and the long free length ({f1(v('free_length'), 0)} mm) make the stud soft beside the rings, so it takes only {f1(100 * v('load_factor_sector_model'), 1)} percent of each gust. Preload {f1(v('preload'), 0)} kN.", f"Stress swing {f1(v('stud_stress_range'), 1)} MPa in the worst stud against {f1(v('stud_allowable_range_iec_50'), 1)} allowed (IEC 61400-6 line) and {f1(v('stud_allowable_range_ec3_50'), 1)} on the older Eurocode line, which it misses."], 200, 7.6)
    s_.titleblock('42CrMo4, class 10.9, zinc flake', 'turned, threads rolled after heat treatment', f"{f1(v('stud_mass'), 1)} kg, {3 * stud_n} off", f'{K(5)} and {K(1)}', 'Ra 3.2', '±0.5; angles ±1°', w=170); s_.save()


# ================================================================ R-305 pitch bearing
def r305():
    Bj = J('analysis/rotor/pitch_bearing.json'); Bs = J('analysis/rotor/bearing_section_final.json'); v = lambda k: val(Bj, k); pr = inner_parts(); f1 = lambda x, n=2: num(x, n)
    s_ = Sheet('R-305', 'pitch_bearing', 'Pitch bearing, three row roller, toothed inside'); K = lambda x: f'1:{num(x * s, 2)}'; k = 1 / (2 * s); cx = (gear_tip / 2 + out_od / 2) / 2; V = View(s_, k, (cx, (zt + zb) / 2), (215, 360)); V.title(215, 566, 'SECTION THROUGH BOTH RINGS', f'blade above, hub below, scale {K(2)}')
    R6 = 3 * s                                                             # relief groove where raceway and rib meet
    V.shape(pr['lower'], 'b'); V.shape(pr['upper'], 'f'); V.shape(pr['inner'], 'a'); V.shape(pr['gear'], None); rollers(V, .8)
    # cages and seals as they lie
    for zc in ((z1 + z2) / 2, (z3 + z4) / 2): V.shape(rect(race_mid - roller_l / 2 - 3 * s, race_mid - roller_l / 2, zc - roller_d * .32, zc + roller_d * .32), 'x', .5); V.shape(rect(race_mid + roller_l / 2, race_mid + roller_l / 2 + 4 * s, zc - roller_d * .32, zc + roller_d * .32), 'x', .5)
    for z_, q in ((zt, 1), (zb, -1)): V.shape(poly([(nose_ri, z_ + q), (out_ri + 14 * s, z_ + q), (out_ri + 14 * s, z_ + q * 10 * s), (nose_ri + 6 * s, z_ + q * 8 * s), (nose_ri, z_ + q * 4 * s)]), 'x', .5, fill='#dddddd')
    V.axis((rs, zi1 + 25 * s), (rs, zi0 - 25 * s)); V.axis((ro_, zt + 25 * s), (ro_, zb - 25 * s)); V.line([(out_body_ri, split), (out_od / 2, split)], 1.)
    X = lambda r: V.p((r, 0))[0]; Y = lambda z: V.p((0, z))[1]
    # hardened raceways as thick lines
    for z_ in (z1, z4): V.line([(race_mid - roller_l / 2 - 2 * s, z_), (race_mid + roller_l / 2 + 2 * s, z_)], 2.4, c='#7a3b00')
    for z_ in (z2, z3): V.line([(race_mid - roller_l / 2 - 2 * s, z_), (race_mid + roller_l / 2 + 2 * s, z_)], 2.4, c='#7a3b00')
    zc = (z2 + z3) / 2; [V.line([(r_, zc - radial_d * .65), (r_, zc + radial_d * .65)], 2.4, c='#7a3b00') for r_ in (nose_ro, nose_ro + radial_d)]
    # diameters: running radii below
    yb = Y(zi0) - 16
    for i, (r_, z_, tx) in enumerate(((gear_tip / 2, zi0, f'Ø{num(gear_tip)} tip'), (rs, zi0 - 25, f'Ø{num(in_bcd)}  {stud_n} x Ø{hole[stud_d]}'), (nose_ri, zi0, f'Ø{num(2 * nose_ri)}'), (out_ri, zb, f'Ø{num(2 * out_ri)}'), (race_mid, z4, f'Ø{num(2 * race_mid)} track'), (nose_ro, z3, f'Ø{num(2 * nose_ro)}'), (out_body_ri, z4, f'Ø{num(2 * out_body_ri)}'), (ro_, zb - 25, f'Ø{num(out_bcd)}  {hub_n} x Ø{hole[hub_d]}'), (out_od / 2, zb, f'Ø{num(out_od)}'))): pass
    V.ordinate([(gear_tip / 2, zi0), (gear_root / 2, zi0), (rs, zi0 - 28 * s), (nose_ri - .01, zi0), (out_ri, zb), (nose_ro, z3 + ch), (out_body_ri, z4), (ro_, zb - 28 * s), (out_od / 2 - .01, zb + ch)], Y(zb) - 22, 0, up=-1)
    s_.t(X(gear_tip / 2) - 4, Y(zb) - 22, 'radii', MINPT, 'right'); s_.t(X(cx), Y(zb) - 48, f'{stud_n} holes Ø{hole[stud_d]} on Ø{num(in_bcd)} in the inner ring; {hub_n} holes Ø{hole[hub_d]} on Ø{num(out_bcd)} in the outer rings', 8)
    xl = X(gear_tip / 2) - 14; V.dv((gear_tip / 2, zi1), (gear_tip / 2, zi0), xl, f'{num(in_h)} 0/-0.5'); V.dv((gear_tip / 2, gear_top), (gear_tip / 2, zi0), xl + 8 - 1, f'{num(pinion_w + r5(10 * s))}')
    xr = X(out_od / 2) + 12; V.dv((out_od / 2, zt), (out_od / 2, zb), xr + 27, f'{num(ring_h)} 0/-0.5')
    for a_, b_ in ((zt, z1), (z1, z4), (z4, zb)): V.dv((out_od / 2 if a_ != z1 else out_od / 2, a_), (out_od / 2, b_), xr + 9, f'{num(abs(a_ - b_))}' + (' +0.03/0' if a_ == z1 else ''))
    V.dv((out_od / 2, zt), (out_od / 2, split), xr + 18); V.dv((nose_ri, z2), (nose_ri, z3), X(nose_ri) - 14, f'{num(nose_h)} 0/-0.02')
    V.dv((nose_ri, zi1), (out_ri, zt), X(nose_ri) - 14 + 0, f'{num(in_gap)}', side='u')
    # datums and frames
    Yt = Y(zi1); s_.ln([(X(gear_root / 2), Yt), (X(gear_root / 2) - 34, Yt)], .3, view=V, layer='DIM', kind='ext'); s_.datum((X(gear_root / 2) - 14, Yt), (X(gear_root / 2) - 14, Yt + 8), 'A', V); s_.gtol(X(gear_root / 2) - 14 + 5, Yt + 8 + 7, ['flat', '0.15'], V); s_.rough(X(gear_root / 2) + 8, Yt, '3.2', view=V)
    Yo = Y(zb); s_.ln([(X(out_od / 2), Yo), (xr + 40, Yo)], .3, view=V, layer='DIM', kind='ext'); s_.datum((xr + 36, Yo), (xr + 36, Yo - 9), 'B', V); s_.gtol(xr + 41, Yo - 9, ['flat', '0.15'], V); s_.gtol(xr + 41, Yo - 16, ['par', '0.10', 'raceway'], V)
    al = [((race_mid + 20 * s, z1), (xr + 48, 432), [['run', '0.05', 'B'], ['flat', '0.05']], '0.4', 'raceways of the outer rings'), ((race_mid + 20 * s, z2), (xr + 48, 414), [['run', '0.05', 'A'], ['par', '0.03', 'A']], '0.4', 'raceways of the nose'), ((nose_ro, zc + 10 * s), (xr + 48, 372), [['circ', '0.10'], ['trun', '0.15', 'A']], '0.4', 'radial raceway')]
    for w, at_, fr, ra, tx in al:
        V.lead(w, at_, tx, b=True); x = at_[0] + 4
        for c in fr: x += s_.gtol(x, at_[1] - 7, c, V) + 3
        s_.rough(x + 4, at_[1] - 10, ra, view=V)
    V.lead((gear_tip / 2, (gear_top + zi0) / 2), (30, Y(zi0) - 20), 'teeth, see table', ha='left'); s_.gtol(30, Y(zi0) - 28, ['run', '0.40', 'A'], V)
    V.lead((ro_ + hole[hub_d] / 2, zt - 40 * s), (xr + 48, 462), f'{hub_n} x Ø{hole[hub_d]}'); s_.gtol(xr + 72, 462, ['pos', 'Ø0.5', 'B'], V); V.lead((rs - hole[stud_d] / 2, zi1 - 60 * s), (30, 500), f'{stud_n} x Ø{hole[stud_d]}'); s_.gtol(30, 492, ['pos', 'Ø0.5', 'A'], V)
    V.lead((out_body_ri - lip_fillet * .3, z1 - lip_fillet * .3), (xr + 48, 344), f'R{num(lip_fillet)} in both corners, ground', b=True); V.lead((out_ri + 7 * s, zt + 6 * s), (190, 545), 'seal, NBR'); V.lead((out_ri, z1 + 60 * s), (xr + 48, 490), 'lip ' + num(lip_h) + ' thick: it bends when the blade pulls')
    # raceway detail
    W = View(s_, 1 / s, (race_mid, z1), (300, 130), clip=(race_mid - 62 * s, z1 - 50 * s, race_mid + 62 * s, z1 + 35 * s)); W.title(300, 180, 'DETAIL: LOADED RACEWAY', f'scale {K(1)}'); W.shape(pr['upper'], 'f'); W.shape(pr['inner'], 'a'); hd = v('case_depth_specified'); W.shape(rect(race_mid - roller_l / 2 - 6 * s, race_mid + roller_l / 2 + 6 * s, z1, z1 + hd), 'x', .5, fill='#f3e3d2')
    rr = roller_d / 2; c_ = 4 * s; W.shape(poly([(race_mid - roller_l / 2, z1 - rr * 2), (race_mid + roller_l / 2, z1 - rr * 2), (race_mid + roller_l / 2, z1 - c_ * .4), (race_mid + roller_l / 2 - c_, z1), (race_mid - roller_l / 2 + c_, z1), (race_mid - roller_l / 2, z1 - c_ * .4)]), None, .9); W.frame(); W.axis((race_mid - 62 * s, z1 - rr), (race_mid + 62 * s, z1 - rr))
    XX = W.p((race_mid + 62 * s, 0))[0]; W.dv((race_mid + 60 * s, z1), (race_mid + 60 * s, z1 + hd), XX + 6, f'{num(hd)}'); W.lead((race_mid + 30 * s, z1 + hd * .5), (XX + 14, W.p((0, z1))[1] + 22), f'hardened to 58 HRC, {num(hd)} deep: needs {f1(v("case_depth_needed"), 1)}'); W.lead((race_mid + roller_l / 2 - 1.5 * s, z1 - 1 * s), (XX + 14, W.p((0, z1))[1] - 14), 'ends of the roller fall away 0.05 over 8 (log profile)', width=66)
    # tables
    rows = [['Gear', ''], ['Module', num(mod)], ['Teeth, ring and pinion', f'{gear_z} and {pinion_z}'], ['Pressure angle', '20°'], ['Pitch diameter', num(gear_pd)], ['Tip and root diameter', f'{num(gear_tip)} and {num(gear_root)}'], ['Width of the pinion', num(pinion_w)], ['Quality, ISO 1328', '10'], ['Tooth flanks', 'induction hardened 55 HRC, 3 deep'], ['Backlash, set at the high spot', '0.6 to 0.9']]
    y = s_.table(560, 566, [62, 70], rows, 8, title='TEETH'); fx = 1 / v('static_factor')
    rows = [['Rollers', 'Number', 'Size', 'Ends'], ['Axial, loaded row', axial_n, f'Ø{num(roller_d)} x {num(roller_l)}', 'crowned'], ['Axial, back row', axial_n, f'Ø{num(roller_d)} x {num(roller_l)}', 'crowned'], ['Radial', radial_n, f'Ø{num(radial_d)} x {num(1.2 * radial_d)}', 'crowned']]
    y = s_.table(560, y - 12, [52, 24, 44, 40], rows, 8, title='ROLLERS, 100Cr6, grade G2'); g = lambda k: Bs[k] if k in Bs else None
    rows = [['Check at 131 MNm, one roller of the worst place', ''], ['Pull on one roller', f"{f1(v('roller_load'), 0)} kN"], ['Contact pressure', f"{f1(v('roller_contact_stress'), 0)} MPa of 4000 allowed"], ['Static factor, level raceway', f"{f1(v('static_factor'))}, target 1.5 (NREL design guide DG03)"], ['Static factor with the computed tilt of the lips', f"{f1(Bs['static_factor'])}, below the target"], ['Friction against the drives, worst', f"{f1(v('friction_torque_ultimate'), 2)} MNm"]]
    y = s_.table(560, y - 12, [82, 90], rows, 8, title='STRENGTH, from analysis/rotor')
    y = s_.notes(560, y - 8, 'NOTES', ['Turn, drill and cut the teeth before hardening. Harden the raceways in one pass with a soft gap of 30 mm, and set that gap 90 degrees from the lead lag line, where the load is smallest.', 'Grind the raceways with the ring clamped flat, then grind the spacer land of the lower outer ring for a preload of 0.02 to 0.06 over both rows.', f"Grease: first fill 60 percent of the free room, then a pump on the hub feeds 16 points. The blade moves often by less than one roller pitch ({f1(v('angle_between_rollers'), 2)}°), so a full stroke of 5° every hour of running renews the film.", 'Mark the soft gap, the high spot of the teeth and the zero of the pitch angle on the outer face.'], 172)
    y = s_.notes(560, y - 3, 'OPEN POINTS', [f"With the lips tilted the static factor is {f1(Bs['static_factor'])}, not 1.5. A profile ground to the computed tilt, or rollers {num(roller_l * (1.5 / Bs['static_factor'] - 1), 0)} longer, would win it back by our sum. Waves in the clamped faces take another 5 percent (tolerances/rotor/flatness.csv). The bearing maker must run it with his own roller code."], 172, c=RED, mark=True)
    m = v('mass_bearing'); s_.titleblock('Rings 42CrMo4+QT, rollers 100Cr6, cages PA66', 'ring rolled, turned, drilled, teeth hobbed, raceways hardened and ground', f"{f1(v('mass_inner_ring') + v('mass_outer_ring') + v('mass_rollers'), 1)} t without plate and nut ring", f'{K(2)} and {K(1)}', 'Ra 6.3', GEN); s_.save()


# ================================================================ R-301 blade general arrangement
def closed(c): return poly(np.asarray(c)[:, ::-1]) if len(c) > 2 else None
def r301():
    import blade as bl, outfit as of; Lb = bl.Lb; T_ = J('tolerances/rotor/stacks.json'); Bc = J('analysis/rotor/blade_check.json'); s_ = Sheet('R-301', 'blade_arrangement', 'Blade, general arrangement'); k = 640 / Lb; K = f'1:{num(1 / k, 0)}'
    xs = np.r_[np.linspace(0, .1, 21), np.linspace(.1, .95, 60)[1:], np.linspace(.95, .999, 14)[1:]]; O = [bl.section(float(x))['C'][0] for x in xs]; zs = xs * Lb; e0, e1 = np.array([o[:, 1].min() for o in O]), np.array([o[:, 1].max() for o in O]); f0, f1 = np.array([o[:, 0].min() for o in O]), np.array([o[:, 0].max() for o in O])
    V = View(s_, k, (0, 0), (40, 505)); V.title(360, 566, 'SEEN FROM THE SUCTION SIDE', f'every section turned by its own twist, scale {K}'); V.shape(poly(np.r_[np.c_[zs, e0], np.c_[zs, e1][::-1]]), None, 1.); V.axis((-900, 0), (Lb + 2500, 0))
    W = View(s_, k, (0, 0), (40, 430)); W.title(360, 466, 'SEEN FROM THE LEADING EDGE', f'wind from below, tip bent {num(-bl.at("prebend_m", 1), 2)} m into the wind, scale {K}'); W.shape(poly(np.r_[np.c_[zs, f0], np.c_[zs, f1][::-1]]), None, 1.); W.axis((-2500, 0), (Lb + 2500, 0))
    def at_arc(x, u, i): q = bl.section(float(x)); a = q['arc'] + np.arange(len(q['arc'])) * 1e-9; return float(np.interp(u, a, q['C'][0][:, i]))
    xi = np.linspace(.012, .985, 80); cap = [[(x * Lb, at_arc(x, bl.arc_range('Spar_Cap_SS', x)[j_], 1)) for x in xi] for j_ in (0, 1)]; [V.line(c, .5, 'hidden') for c in cap]
    for w_, x0, x1 in (('web0', .1, .95), ('web1', .1, .95)): V.line([(x * Lb, at_arc(x, bl.anchor(w_, 'start_nd_arc', x), 1)) for x in np.linspace(x0, x1, 60)], .7, 'phantom', c=BL)
    for x in of.RECEPTORS: V.circle((x * Lb, at_arc(x, np.mean(bl.arc_range('Spar_Cap_SS', x)) + .12, 1)), 420, .8, fill='#b5651d')
    vx = np.linspace(*of.VG_X, 40); V.line([(x * Lb, at_arc(x, of.arc_at_chord(float(x), of.VG_CHORD), 1)) for x in vx], 1.6, c='#7a3b00'); lx = np.linspace(of.le_x0, .995, 40); V.line([(x * Lb, at_arc(x, of.arc_of_nose(x), 1)) for x in lx], 2.2, c='#2a7f3f')
    Yp = V.p((0, 0))[1]; V.lead((.22 * Lb, cap[1][18][1]), (230, 548), 'spar cap, carbon, 0.9 m wide, both sides'); V.lead((.5 * Lb, at_arc(.5, bl.anchor('web1', 'start_nd_arc', .5), 1)), (430, 548), 'two webs, 10% to 95% of the length'); V.lead((of.RECEPTORS[2] * Lb, at_arc(.75, np.mean(bl.arc_range('Spar_Cap_SS', .75)) + .12, 1)), (548, 548), f'lightning receptor, {2 * len(of.RECEPTORS)} pieces')
    V.lead((.12 * Lb, at_arc(.12, of.arc_at_chord(.12, of.VG_CHORD), 1)), (70, 549), f"vortex fins, {len(of.vg_stations())} pairs"); V.lead((.85 * Lb, at_arc(.85, of.arc_of_nose(.85), 1)), (560, 484), f'leading edge shell from {num(of.le_x0 * Lb / 1e3, 1)} m to the tip')
    W.dh((0, f0[0]), (Lb, f0[-1]), 398, f'{num(Lb)} ±40'); cg = J('analysis/support/results.json')['turning_gear']['cg_from_root_m'] * 1e3; W.dh((0, f0[0]), (cg, 0), 408, f'{num(cg, 0)}  centre of mass, computed'); V.dv((0, e0[0]), (0, e1[0]), 30, f'Ø{num(root_od)}'); W.dv((Lb, 0), (Lb, float(bl.at('prebend_m', 1)) * 1e3), 700, f'{num(abs(bl.at("prebend_m", 1)) * 1e3, 0)} ±60')
    # sections, all to one scale
    ks = 1 / 100 / s; st = (0., .1, .2, .25, .4, .6, .8, .95); x_ = 62
    for i, x in enumerate(st):
        q = bl.section(x); o = q['C'][0]; cx = 62 + 78 * i; w_ = View(s_, ks, (float(o[:, 1].mean()), float(o[:, 0].mean())), (cx, 340)); w_.shape(closed(o).difference(closed(q['C'][4])), None if i % 2 else None, .7, fill='#d9d9d9'); s_.t(cx, 380, f'{num(x * Lb / 1e3, 1)} m', 9, b=True); w_.axis((float(o[:, 1].min()) - 300, 0), (float(o[:, 1].max()) + 300, 0)); w_.axis((0, float(o[:, 0].min()) - 300), (0, float(o[:, 0].max()) + 300)) if abs(o[:, 0].mean()) < 3000 else None
    s_.t(360, 390, f'SECTIONS SEEN FROM THE ROOT, turned by the twist, scale 1:{num(100 * s, 0)}. Cross lines: pitch axis', 9, b=True)
    Pb = np.array([r_ for r_ in map(lambda l: [float(v_) for v_ in l.split(',')], (ROOT / 'analysis/rotor/blade_check.csv').read_text().split()[1:])]); rows = [['From the root, m', 'Chord', 'Twist, degrees', 'Bend into the wind', 'Thickness of the section', 'Mass, kg/m', 'Mass, published', 'Flapwise, of set A', 'of set B']]; Gp = np.array([[float(v_) for v_ in l.split(',')] for l in (ROOT / 'analysis/rotor/blade_gap.csv').read_text().split()[1:]])
    for x in (0, .05, .1, .15, .2, .25, .3, .4, .5, .6, .7, .8, .9): m = float(np.interp(x, Pb[:, 0], Pb[:, 1])); rows.append([num(x * Lb / 1e3, 2), num(bl.at('chord_m', x) * 1e3, 0), num(bl.at('twist_deg', x), 2), num(0. if x == 0 else -bl.at('prebend_m', x) * 1e3, 0), num(bl.at('chord_m', x) * 1e3 * bl.at('rthick', x), 0), num(m, 0), num(bl.at('mass_kg_m', x), 0), num(float(np.interp(x, Pb[:, 0], Pb[:, 5] / Pb[:, 6])), 2), num(float(np.interp(x, Gp[:, 0], Gp[:, 1] / Gp[:, 3])), 2)])
    s_.table(22, 292, [34, 24, 26, 32, 38, 26, 30, 34, 24], rows, 8, align='rrrrrrrrr', title='STATIONS (shape as published; mass and stiffness added up from our own layers)')
    wt = T_['bond_line']['after_weighing']; rows = [['What', 'Allowed', 'How it is checked'], ['Length', '±40', 'laser from the root face'], ['Chord, outer half', '±0.5%', 'templates every 10 m'], ['Shape of a section, outer half', '1.5 from the drawing', 'laser scan'], ['Twist, outer third', '±0.2°', 'laser scan against the zero line'], ['Zero line on the root', '±0.1°', 'scribed from the scan'], ['Bend of the tip', '±60', 'blade on two stands, own weight taken out'], ['Root face', 'flat 0.3', 'see R-302'], ['Mass moment within a set of three', f"{num(wt['blades_matched_within_pct'], 1)}%", 'two weighing frames, balance boxes']]
    s_.table(316, 292, [58, 40, 74], rows, 8, title='TOLERANCES')
    im = T_['imbalance']['worst_by_case']['the limit of the old rules: one blade up, one down']; y = s_.notes(316, 206, 'NOTES', [f"The angles matter more than they look. A set with one blade 0.3° up and one 0.3° down makes the nacelle nod {im['swing_from_end_to_end_mm']} mm from end to end every 8 seconds (tolerances/rotor/imbalance.csv).", 'Three blades leave the works as a set, weighed together. They are never swapped between turbines.', f"Lift only at the marks: the yoke grips 8 m each side of the centre of mass, on the caps (assumed, the maker of the yoke settles it). The root wears its round frame until the blade hangs before the hub.", f"Copper from every receptor to the root band: at most 0.05 ohm (assumed), measured after painting. Every carbon cap is tied to the copper each 9 m."], 172, 8)
    s_.notes(316, y - 3, 'TWO PUBLISHED BLADES', ['The reference gives the bending stiffness twice: set A in its ElastoDyn file, set B as a matrix in its yaml file. They differ by up to 24%, most near 15% of the length. This blade stays within 8% of B from 15% outwards and within 6% of A nearer the root (analysis/rotor/blade_gap.csv).'], 172)
    s_.titleblock('glass and carbon in epoxy, PET foam; layers on R-306', 'vacuum infused in two half moulds, glued', f"{num(Bc['blade_mass_kg'] / 1e3, 1)} t and {num(val(J('analysis/rotor/root_joint.json'), 'steel_per_blade') / 1e3, 1)} t of root steel", f'{K} and 1:{num(100 * s, 0)}', 'as moulded, gelcoat', 'as in the table'); s_.save()


# ================================================================ R-306 blade section and layup
LAY = dict(gelcoat=('#ffffff', None, 'Gelcoat'), triax_outer=('#c9d8c0', 'g', 'Glass, three directions, outside'), triax_inner=('#c9d8c0', 'h', 'Glass, three directions, inside'), cap=('#4a4a4a', None, 'Carbon planks'), foam=('#f5e7b2', None, 'Foam, PET 130 kg/m3'), glass=('#8fb58f', 'd', 'Glass, along the blade'), web_core=('#f5e7b2', None, 'Foam of the web'), web_skin=('#8fb58f', None, 'Glass, ±45, web skin'), web_foot=('#8fb58f', 'c', 'Web foot'), bond=('#e08a3c', None, 'Glue'), le_lip=('#8fb58f', 'c', 'Lip'))
def r306():
    import blade as bl; sys.path.insert(0, str(ROOT / 'analysis/rotor')); import blade_check as bc; Lb = bl.Lb; x0 = .25; T_ = J('tolerances/rotor/stacks.json'); s_ = Sheet('R-306', 'blade_layup', f'Blade section at {num(x0 * Lb / 1e3, 2)} m, layers')
    B_ = bc.bands(x0); th = -math.radians(bl.at('twist_deg', x0)); pb = bl.at('prebend_m', x0) * 1e3; R_ = np.array([[math.cos(th), math.sin(th)], [-math.sin(th), math.cos(th)]]); flat = lambda q: ((np.asarray(q) - [pb, 0]) @ R_.T)[:, ::-1]      # turned back to the chord line, chord to the right
    P_ = [(n_, SP(np.r_[flat(a), flat(b)[::-1]]).buffer(0)) for n_, a, b in B_]; q = bl.section(x0); o = flat(q['C'][0]); xm, ym = (o[:, 0].min() + o[:, 0].max()) / 2, (o[:, 1].min() + o[:, 1].max()) / 2
    def draw(W, hatch=True, lw=.5):
        for n_, g in P_: c, h_, _ = LAY[n_]; W.shape(g, h_ if hatch else None, lw, fill=c)
    ka = 1 / (12.5 * s); A = View(s_, ka, (xm, ym), (250, 470)); draw(A, False, .35); s_.t(250, 570, f'SECTION AT {num(x0 * Lb / 1e3, 2)} m, SEEN FROM THE ROOT', 10, b=True); s_.t(250, 565.4, f'drawn level; in the blade it is turned by {num(bl.at("twist_deg", x0), 2)}°. Scale 1:{num(12.5 * s, 1)}', 8)
    A.dh((o[:, 0].min(), 0), (o[:, 0].max(), 0), 380, f'{num(o[:, 0].max() - o[:, 0].min(), 0)} chord'); A.dv((0, o[:, 1].min()), (0, o[:, 1].max()), A.p((o[:, 0].max(), 0))[0] + 14, num(o[:, 1].max() - o[:, 1].min(), 0)); A.axis((0, o[:, 1].min() - 200), (0, o[:, 1].max() + 200)); s_.t(*(np.array(A.p((0, o[:, 1].max() + 200))) + [0, 3]), 'pitch axis', 8)
    # three details
    def mid(n_, k_=0): g = [p for m_, p in P_ if m_ == n_][k_]; return np.array(g.centroid.coords[0])
    caps = sorted([p for m_, p in P_ if m_ == 'cap'], key=lambda g: -g.centroid.y); ft = min((p for m_, p in P_ if m_ == 'web_foot'), key=lambda g: abs(g.centroid.y - caps[0].centroid.y) + abs(g.centroid.x - caps[0].centroid.x)); fx, fy = ft.centroid.coords[0]; le = o[np.argmin(o[:, 0])] if abs(o[:, 0].min()) < abs(o[:, 0].max()) else o[np.argmax(o[:, 0])]; te = o[0]
    det = []
    for i, (nm, c, k_, wx, wy, at_, sub) in enumerate((('A', (fx, fy), 1 / (2.5 * s), 250 * s, 185 * s, (120, 292), 'CAP, WEB FOOT AND GLUE'), ('B', le, 1 / (4 * s), 360 * s, 290 * s, (296, 292), 'LEADING EDGE'), ('C', te + np.sign(xm - te[0]) * np.array([290 * s, 0]), 1 / (4 * s), 360 * s, 290 * s, (456, 292), 'TRAILING EDGE'))):
        if nm == 'B': c = np.array(c) + np.array([np.sign(xm - c[0]) * 130 * s, 0])
        hw, hh = wx / 1., wy / 1.; W = View(s_, k_, c, at_, clip=(c[0] - hw * .72, c[1] - hh * .72, c[0] + hw * .72, c[1] + hh * .72)); draw(W); W.frame(); s_.t(at_[0], at_[1] + hh * .72 * k_ + 8.6, f'DETAIL {nm}: {sub}', 9, b=True); s_.t(at_[0], at_[1] + hh * .72 * k_ + 4, f'scale 1:{num(1 / k_, 1)}', 8); det.append((W, c)); A.line([(c[0] - hw * .72, c[1] - hh * .72), (c[0] + hw * .72, c[1] - hh * .72), (c[0] + hw * .72, c[1] + hh * .72), (c[0] - hw * .72, c[1] + hh * .72), (c[0] - hw * .72, c[1] - hh * .72)], .6, 'phantom', 'TEXT', c=BL, front=True); pt_ = A.p((c[0] + hw * .72, c[1] + hh * .72)); s_.t(pt_[0] + 3, pt_[1] + 1, nm, 10, b=True, c=BL)
    # what is what: numbers in the picture, names in the table
    W, c = det[0]; names = ['gelcoat', 'triax_outer', 'cap', 'triax_inner', 'bond', 'web_foot', 'web_skin', 'web_core']; bx = W.clip; xl = W.p((bx.bounds[0], 0))[0]; done = []
    for i, n_ in enumerate(names, 1):
        cand = [g.intersection(bx) for m_, g in P_ if m_ == n_]; cand = [g for g in cand if not g.is_empty]; g = max(cand, key=lambda g: g.area); pt = g.representative_point().coords[0] if n_ in ('bond', 'web_foot', 'web_skin', 'web_core') else (lambda h_: h_.centroid if not h_.is_empty else g.representative_point())(LineString([(bx.bounds[0] + (18 + 9 * i) * s, -1e5), (bx.bounds[0] + (18 + 9 * i) * s, 1e5)]).intersection(g)).coords[0]; W.balloon(pt, (xl - 8, 330 - 10.5 * i), i)
    for (W2, c2), who in ((det[1], (('le_lip', 9), ('glass', 10), ('bond', 5))), (det[2], (('foam', 11), ('glass', 10), ('bond', 5)))):
        b2 = W2.clip; yb = W2.p((0, b2.bounds[1]))[1]
        for j_, (n_, nr) in enumerate(who):
            cand = [g.intersection(b2) for m_, g in P_ if m_ == n_]; cand = [g for g in cand if not g.is_empty]
            if cand: g = max(cand, key=lambda g: g.area); W2.balloon(g.representative_point().coords[0], (W2.p0[0] - 30 + 30 * j_, yb - 8), nr)
    t = q['t']; L_ = lambda n_, x: bl.layer(n_, x); lw = lambda n_, w: bl.layer(w + n_, x0, w); rows = [['No', 'Layer, from outside in', 'Thick here', 'Material and how it is laid']]
    rows += [[1, 'Gelcoat', num(L_('UV_protection', x0), 2), 'polyurethane or epoxy gelcoat, sprayed in the mould'], [2, 'Glass, outside', num(L_('Shell_skin', x0), 2), 'triax 0, +45, -45 in the shares 50, 25, 25 (assumed); overlaps 80 long, never two above each other'], [3, 'Spar cap', num(t['cap_ss'], 1), f"carbon planks 5 x 150, six side by side, {num(t['cap_ss'] / 5, 0)} high, glass fleece between; all fibres along the blade within 0.5°"], [4, 'Glass, inside', num(L_('Shell_skin_inner', x0), 2), 'as 2'], [5, 'Glue', f"{num(bl.BOND_WEB, 0)} under the webs, {num(bl.BOND_TE, 0)} at the edges", 'epoxy paste; 3 is the least, 15 the most, over any metre'], [6, 'Web foot', num(bl.FOOT_T, 1), f'web skins turned out {num(bl.FOOT_W, 0)} each way'], [7, 'Web skin', num(lw('_skinLE', 'web0'), 1) + ' each side', 'glass ±45'], [8, 'Web foam', num(lw('_filler', 'web0'), 0), 'PET 130 kg/m3'], [9, 'Lip at the nose', '5', 'on the suction shell, the other half is glued on it'], [10, 'Edge glass', f"{num(t['le_glass'], 1)} nose, {num(t['te_glass_ss'], 1)} tail", 'glass, fibres along the blade'], [11, 'Shell foam', f"{num(t['foam_te_ss'], 0)}", 'bevelled 1 in 5 at every step']]
    s_.table(548, 566, [10, 42, 52, 170], rows, 8, title=f'LAYERS AT {num(x0 * Lb / 1e3, 2)} m', align='clll')
    X = (0, .02, .05, .1, .15, .2, .25, .3, .4, .5, .6, .7, .8, .9, .95); rows = [['m from root'] + [num(x * Lb / 1e3, 1) for x in X]]
    for nm, f in (('Glass outside', lambda x: L_('Shell_skin', x)), ('Glass inside', lambda x: L_('Shell_skin_inner', x)), ('Spar cap', lambda x: bl.section(x)['t']['cap_ss']), ('planks high', lambda x: math.ceil(bl.section(x)['t']['cap_ss'] / 5 - .02)), ('Nose glass', lambda x: bl.section(x)['t']['le_glass']), ('Tail glass', lambda x: bl.section(x)['t']['te_glass_ss']), ('Foam behind cap', lambda x: bl.section(x)['t']['foam_te_ss']), ('Foam before cap', lambda x: bl.section(x)['t']['foam_le_ss'])): rows.append([nm] + [num(float(f(float(x))), 1 if 'high' not in nm else 0) for x in X])
    s_.table(22, 176, [38] + [19.5] * len(X), rows, 8, align='l' + 'r' * len(X), title='THICKNESS ALONG THE BLADE (published layup; the plank count is ours)')
    gl = {q_['bond_line_mm']: q_ for q_ in T_['bond_line']['rows']}; y = s_.notes(370, 176, 'NOTES', ['Planks end one by one: each end is ground 1 in 100 and stands at least 300 from the next. A blunt end peels.', 'A wrinkle in the cap steeper than 1 in 30 is cut out. Every metre of cap is scanned by ultrasound.', f"Glue thicker than drawn costs: 5 more in all lines is {num(gl[15]['against_the_drawing_kg'], 0)} kg a blade and, unweighed, a push of {num(gl[15]['push_once_a_turn_kN'], 0)} kN once a turn.", 'Close the mould once dry with putty and measure it before any glue is mixed.', 'Slope 1 in 100, wrinkle limit 1 in 30 and overlap 80 are assumed; coupons with these faults settle them.'], 170, 8)
    y = s_.notes(560, 392, 'WHY IT LOOKS LIKE THIS', ['The two caps carry the flapwise bending, 0.9 m of carbon on each side, as far apart as the airfoil allows.', 'The webs hold the caps apart and carry the shear. Their feet stand on glue, so the glue is a structural part of the blade that nobody can see.', 'The foam does no pulling. It keeps the thin glass from buckling between cap and edges.', 'Nose and tail glass carry the blade when it swings through its own weight, once a turn, 84 million times in 25 years.'], 262, 8)
    s_.titleblock('glass 57%, carbon planks 60% fibre, epoxy, PET foam', 'vacuum infused; planks pulled through a die; webs glued in', f"{num(float(np.interp(x0, bc.xs, [r_[1] for r_ in bc.rows])), 0)} kg for each metre here", f'1:{num(12.5 * s, 1)}, 1:{num(2.5 * s, 1)}, 1:{num(4 * s, 1)}', 'as moulded', 'layers ±5%, glue 3 to 15'); s_.save()


SHEETS = {k[1:]: f for k, f in list(globals().items()) if k[0] == 'r' and k[1:].isdigit()}
if __name__ == '__main__':
    for k in (sys.argv[1:] or SHEETS): SHEETS[k]()
