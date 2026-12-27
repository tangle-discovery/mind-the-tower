"""The hub casting, EN-GJS-400-18-LT. Rotor frame: origin at the hub centre, x downwind along the shaft, blade 1 up."""
import math
import numpy as np, build123d as bd
from params import *
import params as P
from lib import *

def blade_plane(k, z=0):
    """Plane whose z axis is the coned pitch axis of blade k (0, 1, 2), x towards the suction side, y towards the trailing edge."""
    R = rot('x', 2 * math.pi * k / 3) @ rot('y', -cone)
    return bd.Plane(origin=tuple(R @ np.array([0, 0, z])), x_dir=tuple(R[:, 0]), z_dir=tuple(R[:, 2])), R
def shell(dr, xf, xr, yz):
    """Two half ellipsoids that share the equator, turned about x."""
    n = 24; a = np.linspace(0, math.pi, 2 * n + 1)
    f = bd.Edge.make_spline([bd.Vector(-xf * math.cos(t), 0, yz * math.sin(t)) for t in a[:n + 1]], tangents=[bd.Vector(0, 0, 1), bd.Vector(1, 0, 0)])
    r = bd.Edge.make_spline([bd.Vector(-xr * math.cos(t), 0, yz * math.sin(t)) for t in a[n:]], tangents=[bd.Vector(1, 0, 0), bd.Vector(0, 0, -1)])
    ax = bd.Edge.make_line(bd.Vector(xr, 0, 0), bd.Vector(-xf, 0, 0))
    return bd.Solid.revolve(bd.Face(bd.Wire([f, r, ax])), 360, bd.Axis.X)
def place(sol, k): return bd.Plane.location.fget(blade_plane(k)[0]) * sol

def neck_edges(e):
    """The saddle curves where a blade neck leaves the shell: long, and spread out in all three directions (the shell's own seams are flat)."""
    if e.geom_type == bd.GeomType.CIRCLE or e.length < 1500 * s: return False
    q = e.bounding_box().size; return min(q.X, max(q.Y, 0), max(q.Z, 0)) > 60 * s
def fillet(sol, r, pick, label):
    ed = [e for e in sol.edges() if pick(e)]
    for q in (r, r * .8, r * .6, r * .4):
        try:
            out = one(sol.fillet(q, ed))
            if out.is_valid: 
                if q != r: print(f'hub: {label} fillet fell back from {r:.0f} to {q:.0f} mm')
                return out, q
        except Exception: pass
    raise RuntimeError(f'hub: no fillet possible at {label}')

def wash(sol):
    """Write a solid to STEP and read it back: this straightens the kernel's own leftovers, which otherwise make the next join lose a piece without a word."""
    import tempfile, os
    with tempfile.TemporaryDirectory() as q: f = os.path.join(q, 'a.step'); bd.export_step(sol, f); return one(bd.import_step(f))
def build(wall=None, web=None, only_third=False):
    """One third of the casting, blade 1's, turned twice and joined: a third of the blending work and exact symmetry."""
    if hub_kind == 'ball': return ball(only_third)
    w = wall or hub_wall; zf = z_hubface; ri = hub_neck_r - neck_wall - 10 * s; zu = z_lug - (web or web_t); big = 6000 * s
    behind = lambda x: turned([(0, x), (big, x), (big, 7000 * s), (0, 7000 * s)], 'x')
    wedge = bd.Solid.extrude(bd.Face(bd.Wire.make_polygon([bd.Vector(-big, 0, 0)] + [bd.Vector(-big, 2 * big * math.sin(q), 2 * big * math.cos(q)) for q in np.radians([-60, -30, 0, 30, 60])], close=True)), bd.Vector(3 * big, 0, 0))
    xe = 3450 * s; re = hub_yz * math.sqrt(1 - (xe / hub_rear_x) ** 2) - 30 * s
    # outside: shell, neck, and the shaft flange on a cone tangent to the shell
    out = one(shell(0, hub_front_x, hub_rear_x, hub_yz) + place(cyl(hub_neck_r, 0, hub_yz), 0))
    out, r1 = fillet(out, neck_fil_out, neck_edges, 'neck to shell, outside')
    out = out - place(cyl(hub_neck_r * 1.3, zf, 2 * hub_yz), 0)
    out = out + turned([(0, 2000 * s), (re, 2000 * s), (re, xe), (main_flange_od / 2 + cone_up, flange_x - 190 * s), (main_flange_od / 2, flange_x - 90 * s), (main_flange_od / 2, flange_x), (0, flange_x)], 'x')
    rc = manhole_r + rim_w + .9 * rim_d; xc = -(hub_front_x - w / 2) * math.sqrt(1 - (rc / (hub_yz - w / 2)) ** 2)      # the collar runs out into the middle of the shell wall on a cone, no sharp inside corner
    rim = turned([(manhole_r - 5 * s, -hub_front_x - 40 * s), (manhole_r + rim_w, -hub_front_x - 40 * s), (manhole_r + rim_w + 60 * s, -(hub_front_x - w / 2) * math.sqrt(1 - ((manhole_r + rim_w + 60 * s) / (hub_yz - w / 2)) ** 2)), (rc, xc), (manhole_r + rim_w * .55, -hub_front_x + rim_d), (manhole_r - 5 * s, -hub_front_x + rim_d)], 'x')
    out = one(out - behind(flange_x))
    # the nuts of the shaft joint need a flat seat: a turned ring inside the flange, with a 30 mm chamfer into the wall
    seat = main_bcd / 2 + tool(main_d)['od'] / 2 + 6 * s; Rs = seat_fil; xs = flange_x - main_flange_t                 # the tool stands on the seat, so the flat reaches past the tool and not only past the nut; a turned radius leads into the wall
    nut_seat = turned([(main_open_r - 5 * s, xs - 500 * s), (seat + Rs, xs - 500 * s), (seat + Rs, xs - Rs), (seat + Rs * (1 - math.sqrt(.5)) + Rs * (2 * math.sqrt(.5) - 1), xs - Rs * (1 - math.sqrt(.5)), 'arc'), (seat, xs), (main_open_r - 5 * s, xs)], 'x')
    # inside: the core. Above the underside of the diaphragm the iron stays; a fillet all round it lets the iron feed and takes the sharp corner away
    inn = one(shell(0, hub_front_x - w - front_extra, hub_rear_x - w - rear_extra, hub_yz - w) + place(cyl(ri, 0, hub_yz), 0))
    inn, r2 = fillet(inn, neck_fil_in, neck_edges, 'neck to shell, inside')
    inn = one(inn - place(cyl(4200 * s, zu, zf + 1500 * s), 0)); _, Rk = blade_plane(0)
    rim_edge = lambda e: all(abs((np.array(tuple(e.position_at(q))) @ Rk)[2] - zu) < .5 for q in (0, .3, .6, 1))
    inn, r3 = fillet(inn, web_fillet, rim_edge, 'under the diaphragm')
    inn = inn - behind(flange_x - main_flange_t)
    # then the bearing pocket, the way through the diaphragm, the drive holes, the shaft opening and the man hole
    rp = max(hub_open_r, hub_neck_r - pocket_wall); zp = zf - hub_neck_h1 * .75; g = rp - hub_open_r                 # full iron only as deep as the studs are tapped, then the core opens out behind it
    cuts = [place(turned([(0, zf + 10), (hub_open_r, zf + 10), (hub_open_r, zp)] + ([(rp, zp - g)] if g > 1 else []) + [(rp, z_lug + 120 * s), (rp - 35 * s, z_lug + 35 * s), (rp - 120 * s, z_lug), (web_hole_r, z_lug), (web_hole_r, zu - 10), (0, zu - 10)]), 0)]
    cuts += [place(cyl(drive_flange_r * .72, zu - 60 * s, z_lug + 60 * s, pinion_cr * math.cos(a), pinion_cr * math.sin(a)), 0) for a in drive_angles]
    cuts += [nut_seat, turned([(0, 2000 * s), (main_open_r, 2000 * s), (main_open_r, flange_x + 10), (0, flange_x + 10)], 'x'), turned([(0, -hub_front_x - 500 * s), (manhole_r, -hub_front_x - 500 * s), (manhole_r, -hub_front_x + 900 * s), (0, -hub_front_x + 900 * s)], 'x')]
    third = wash(one(one((out & wedge) - one(inn)).cut(*cuts))); v0 = third.volume; rw = one(rim & wedge)                     # cut first, then the collar, then its bore: the other order loses the collar
    third = wash(one(one(third.fuse(rw)).cut(cuts[-1]))); assert third.volume > v0 + .2 * rw.volume, 'hub: the collar round the front opening was lost in the join'
    if boss_h > 0:                                                         # a round boss under the floor at each drive hole, with a cone at its foot
        rb = drive_flange_r * 1.03; ri_ = drive_flange_r * .72; bo = [place(bd.Pos(pinion_cr * math.cos(a), pinion_cr * math.sin(a), 0) * turned([(ri_, zu - boss_h), (rb, zu - boss_h), (rb + boss_h * .8, zu + 1), (rb + boss_h * .8, zu + 20 * s), (ri_, zu + 20 * s)]), 0) for a in drive_angles]
        v1 = third.volume; third = wash(one(third.fuse(*bo))); assert third.volume > v1 + 2 * math.pi * (rb ** 2 - ri_ ** 2) * boss_h, 'hub: the drive bosses were lost in the join'
    if bead_h > 0:                                                         # a bead under the floor round its opening: the floor works as a ring in bending and is hottest at this edge
        v1 = third.volume; r0 = web_hole_r; bd_ = place(turned([(r0, zu - bead_h), (r0 + bead_w, zu - bead_h), (r0 + bead_w + bead_h * .5, zu + 1), (r0 + bead_w + bead_h * .5, zu + 20 * s), (r0, zu + 20 * s)]), 0)
        third = wash(one(third.fuse(bd_))); assert third.volume > v1 + math.pi * ((r0 + bead_w) ** 2 - r0 ** 2) * bead_h * .9, 'hub: the bead round the floor opening was lost in the join'
    assert third.is_valid and len(third.solids()) == 1, 'hub sector broke'
    _, Rk = blade_plane(0); iron = lambda p, turn_=False: third.is_inside(bd.Vector(*(Rk @ np.array(p) if turn_ else np.array(p))), 1e-3)      # the kernel can drop a piece and still call the rest valid, so feel for each piece
    for nme, ok in (('front collar', iron((-hub_front_x + rim_d * .5, 3, manhole_r + rim_w * .3))), ('shaft flange', iron((flange_x - main_flange_t * .5, 3, main_bcd / 2))), ('bearing pad', iron((3, out_bcd / 2, zf - 60 * s), True)), ('drive floor', iron((3, web_hole_r + 60 * s, z_lug - (web or web_t) / 2), True)), ('front opening is open', not iron((-hub_front_x, 3, manhole_r * .9)))): assert ok, f'hub: {nme} is missing from the casting'
    if only_third: return third, dict(fillet_out=r1, fillet_in=r2, fillet_web=r3)
    for tol in (None, .01, .05, .2):                                           # joining at the seam planes: loosen the tolerance only if the kernel needs it
        hub = one(third.fuse(third.rotate(bd.Axis.X, 120), third.rotate(bd.Axis.X, 240), tol=tol))
        if hub.is_valid and len(hub.solids()) == 1 and abs(hub.volume / third.volume / 3 - 1) < 1e-3: break
    else: raise RuntimeError('hub: the three sectors do not join into one valid solid')
    return hub, dict(fillet_out=r1, fillet_in=r2, fillet_web=r3, seam_tolerance=tol)
def fil(Ri, plane, Rf, sg=1):
    """Blend of radius Rf between a flat ring face at height `plane` and the inside of a ball of radius Ri: points on the flat, middle of the arc, on the ball. A tenth of a millimetre of overlap keeps the kernel off exact tangency."""
    q = Ri - Rf + .3; zc = plane - Rf; rc = math.sqrt(q * q - zc * zc); a = (rc, plane); u = np.array([rc, zc]) / q; c = np.array([rc, zc]); b = c + u * Rf; m = np.array([0, 1.]) + u; m = c + Rf * m / np.linalg.norm(m); return a, (m[0], m[1], 'arc'), tuple(b), tuple(c + u * (Rf + 60 * s))
def ball(only_third=False, info={}):
    """The hub as one ball: its skin runs straight through the corner of every blade pad and of the shaft flange, so there are no necks. The rings are flat inside flanges, blended into the ball. All blends are turned, because a ball looks the same from every axis."""
    turnx = lambda pr: turned(pr, 'x').rotate(bd.Axis.X, 180)              # the kernel's own seam goes to the far side, out of blade 1's third
    Ro, Ri = ball_R, ball_R - hub_wall; zf, zp = z_hubface, z_hubface - pad_h; xs = flange_x - main_flange_t; big = 6000 * s
    # outside the shaft flange the skin is turned away with a radius, which leaves more than 80 mm in front of the generator's bolts on their 4620 circle; the flange inside is thick, because the skin's bending goes through the throat between this radius and the nut seat
    rf, rl, xc, ph = main_flange_od / 2, relief_r, flange_x - 10 * s, math.radians(70); e0 = (rf + rl * (1 - math.cos(ph)), xc - rl * math.sin(ph)); xk = xs - knuckle; seat = main_bcd / 2 + tool(main_d)['od'] / 2 + 6 * s; r4 = 40 * s
    wedge = bd.Solid.extrude(bd.Face(bd.Wire.make_polygon([bd.Vector(-big, 0, 0)] + [bd.Vector(-big, 2 * big * math.sin(q), 2 * big * math.cos(q)) for q in np.radians([-60, -30, 0, 30, 60])], close=True)), bd.Vector(3 * big, 0, 0))
    ring_ = lambda a, m, b, c, top, r0: [(r0, a[1]), a, m, b, c, (c[0] + 200 * s, top), (r0, top)]      # flat, arc, out through the skin, back over the top
    pad = place(turned(ring_(*fil(Ri, zp, pad_fil), 1.2 * Ro, hub_open_r - 40 * s)), 0); a_, m_, b_, c_ = fil(Ri - rear_t, xk if knuckle > 70 * s else xs, flange_fil)
    fl = turnx(ring_(a_, m_, b_, c_, 1.2 * Ro, main_open_r - 40 * s)) if knuckle < 71 * s else turnx([(main_open_r - 40 * s, xs), (seat, xs), (seat + r4 * math.sqrt(.5), xs - r4 * (1 - math.sqrt(.5)), 'arc'), (seat + r4, xs - r4), (seat + r4, xk + 30 * s), (seat + r4 + 30 * s * (1 - math.sqrt(.5)), xk + 30 * s * (1 - math.sqrt(.5)), 'arc'), (seat + r4 + 30 * s, xk), a_, m_, b_, c_, (c_[0] + 200 * s, 1.2 * Ro), (main_open_r - 40 * s, 1.2 * Ro)])
    globe = lambda r: turnx([(0, -r), (r, 0, 'arc'), (0, r)])         # its poles lie on the shaft axis, where both openings take them away
    core = globe(Ri)
    if band_t > 0:                                                          # the skin is thicker next to the pads, in a belt that fades out
        q0, q1 = math.asin(min(.99, fil(Ri, zp, pad_fil)[2][0] / Ri)), 0; q1 = q0 + band_w / Ri; p = lambda a, r: (r * math.sin(a), r * math.cos(a)); Rb = Ri - band_t
        core = core - place(turned([p(q0 - .06, Rb), (*p((q0 + q1) / 2 - .03, Rb), 'arc'), p(q1, Rb), p(q1 + 4 * band_t / Ri, Ri + 5), p(q1 + 4 * band_t / Ri, 2 * Ri), p(q0 - .06, 2 * Ri)]), 0)
    if rear_t > 0:                                                          # and thicker all round between the pads and the shaft flange, where each blade's push reaches the shaft by bending the skin
        p = lambda a, r: (r * math.sin(a), r * math.cos(a)); q1, Rb, q2 = math.radians(rear_deg), Ri - rear_t, math.radians(rear_deg) + belt_run * rear_t / Ri
        core = core - turnx([(0, Rb), (*p(q1 / 2, Rb), 'arc'), p(q1, Rb), p(q2, Ri + 5), p(q2, 2 * Ri), (0, 2 * Ri)])
    xf = -math.sqrt(Ro ** 2 - (manhole_r + rim_w) ** 2); rim = turnx([(manhole_r - 40 * s, xf - 200 * s), (manhole_r + rim_w + rim_d * .5, xf - 200 * s), (manhole_r + rim_w + rim_d * .9, -math.sqrt(Ri ** 2 - (manhole_r + rim_w + rim_d * .9) ** 2) - 5), (manhole_r + rim_w, xf + rim_d), (manhole_r - 40 * s, xf + rim_d)])
    core = one(one(core.cut(pad)).cut(fl)); core = one(core.cut(rim)); body = one(one(globe(Ro) & wedge).cut(core))
    cuts = [place(cyl(big, zf, 2 * Ro), 0), place(cyl(hub_open_r, 0, 2 * Ro), 0), turnx([(0, flange_x), (big, flange_x), (big, 2 * Ro), (0, 2 * Ro)]), turnx([(0, 1000 * s), (main_open_r, 1000 * s), (main_open_r, 2 * Ro), (0, 2 * Ro)]),
            turnx([(rf, xc), (rf + rl * (1 - math.cos(ph / 2)), xc - rl * math.sin(ph / 2), 'arc'), (e0[0], e0[1]), (e0[0] + 1500 * s * math.sin(ph), e0[1] - 1500 * s * math.cos(ph)), (big, e0[1] - 1500 * s * math.cos(ph)), (big, 2 * Ro), (rf, 2 * Ro)]), turnx([(0, -2 * Ro), (manhole_r, -2 * Ro), (manhole_r, -1000 * s), (0, -1000 * s)]), turnx([(0, -2 * Ro), (big, -2 * Ro), (big, xf), (0, xf)])]
    third = wash(one(body.cut(*cuts))); assert third.is_valid and len(third.solids()) == 1, 'hub: the ball sector broke'
    _, Rk = blade_plane(0); iron = lambda p, turn_=False: third.is_inside(bd.Vector(*(Rk @ np.array(p) if turn_ else np.array(p))), 1e-3)
    for nme, ok in (('front collar', iron((xf + rim_d * .5, 3, manhole_r + rim_w * .3))), ('shaft flange', iron((flange_x - main_flange_t * .5, 3, main_bcd / 2))), ('bearing pad', iron((3, out_bcd / 2, zf - 60 * s), True)), ('skin', iron((3, (Ro - hub_wall / 2) * math.sin(1.0), (Ro - hub_wall / 2) * math.cos(1.0)))), ('inside is open', not iron((3, 0, 1500 * s)))): assert ok, f'hub: {nme} is missing from the casting'
    inf = dict(kind='ball', outside_radius=round(Ro), wall=hub_wall, pad=pad_h, front_face=round(xf))
    if only_third: return third, inf
    for tol in (None, .01, .05, .2):
        hub = one(third.fuse(third.rotate(bd.Axis.X, 120), third.rotate(bd.Axis.X, 240), tol=tol))
        if hub.is_valid and len(hub.solids()) == 1 and abs(hub.volume / third.volume / 3 - 1) < 1e-3: return hub, dict(inf, seam_tolerance=tol)
    raise RuntimeError('hub: the three sectors do not join into one valid solid')
def light(t, pad, floor=0, hole_r=1800, fl=75.7):
    """The reference's own hub, one third: a 7.94 m sphere with wall t, a flat shaft flange, and the iron its formula leaves over the blade mouths used for necks, pads and, if asked, floors. Only for analysis/rotor/hub_mass.md."""
    big = 6000 * s; R = root_R; ro = main_flange_od / 2; xf = flange_x; r = hub_neck_r
    sect = lambda e: bd.Solid.extrude(bd.Face(bd.Wire.make_polygon([bd.Vector(-big, 0, 0)] + [bd.Vector(-big, 2 * big * math.sin(q), 2 * big * math.cos(q)) for q in np.radians([-60 - e, -30, 0, 30, 60 + e])], close=True)), bd.Vector(3 * big, 0, 0))
    top = lambda z: place(cyl(2 * r, z, 3 * r), 0)
    out = one(one(shell(0, R, R, R) + place(cyl(r, 0, R), 0)) - top(z_hubface)); inn = one(one(shell(0, R - t, R - t, R - t) + place(cyl(r - t, 0, R - t), 0)) - top(z_hubface - pad))
    b = one(one(one(out - inn) & sect(0)) - place(cyl(hub_open_r, z_hubface - 2 * pad, z_hubface + 5), 0)); b = wash(one(b - turned([(0, xf - fl), (3 * r, xf - fl), (3 * r, 3 * r), (0, 3 * r)], 'x')))
    b = one(b.fuse(one(turned([(main_open_r, xf - fl), (ro, xf - fl), (ro, xf), (main_open_r, xf)], 'x') & sect(0)))); b = one(b - turned([(0, -2 * R), (manhole_r, -2 * R), (manhole_r, 0), (0, 0)], 'x'))
    if floor: zf_ = 2950 * s; b = one(wash(b).fuse(one(place(tube(r - t * .4, hole_r, zf_ - floor, zf_), 0) & sect(0))))
    b = wash(b); assert b.is_valid and len(b.solids()) == 1, 'light hub broke'
    return b, dict(kind='reference sphere', pad=pad, floor=floor)
if __name__ == '__main__':
    import time; t = time.time(); h, i = build(); print(i, 'valid', h.is_valid, 'solids', len(h.solids()), 'mass t', h.volume * 7.1e-9, 'time', time.time() - t)
    V, N, F = mesh(h, 6, .3); print('triangles', len(F)); bd.export_step(h, '/tmp/hub.step')
