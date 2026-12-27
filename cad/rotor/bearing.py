"""Pitch bearing, plate and drives. Blade frame: z = 0 at the blade root plane, the hub lies at negative z."""
import math
import numpy as np, build123d as bd
from params import *
from lib import *
zt = -(plate_t + in_gap)                          # top of the outer ring
z1 = zt - lip_h; z2 = z1 - roller_d; z3 = z2 - nose_h; z4 = z3 - roller_d; zb = z4 - lip_lo      # race levels, blade side to hub side
zi_top, zi_bot = -plate_t, -plate_t - in_h
gear_top = zi_bot + r5(10 * s) + pinion_w
ch = 4 * s

def tooth_ring(z0, z1_, ro):
    """Internal teeth, 20 degree involute flanks drawn as straight lines through tip, pitch and root points."""
    pts = []; p = 2 * math.pi / gear_z; rp = gear_pd / 2
    half = lambda r: (math.pi * mod / 4 - (rp - r) * math.tan(math.radians(20)) * 1.0) / r      # half tooth angle: an internal tooth thins towards the bore
    for i in range(gear_z):
        a = i * p
        for r, q in ((gear_root / 2, -1), (gear_tip / 2, -1), (gear_tip / 2, 1), (gear_root / 2, 1)):
            t = a + q * half(r); pts.append(bd.Vector(r * math.cos(t), r * math.sin(t), z0))
    f = bd.Face(bd.Wire.make_circle(ro, bd.Plane((0, 0, z0))), [bd.Wire.make_polygon(pts, close=True)])
    return bd.Solid.extrude(f, bd.Vector(0, 0, z1_ - z0))
def inner_ring(holes=False):
    r0, r1, r2 = gear_root / 2, nose_ri, nose_ro
    body = turned([(r0, gear_top), (r0, zi_top), (r1 - ch, zi_top), (r1, zi_top - ch), (r1, z2), (r2 - ch, z2), (r2, z2 - ch), (r2, z3 + ch), (r2 - ch, z3), (r1, z3), (r1, zi_bot + ch), (r1 - ch, zi_bot), (r0 + 30 * s, zi_bot), (r0 + 30 * s, gear_top)])
    b = one(body + tooth_ring(zi_bot, gear_top, r0 + 30 * s))
    return drill(b, in_bcd, stud_n, hole[stud_d], zi_bot, zi_top) if holes else b
def drill(sol, bcd, n, d, z0, z1_, off=.5):
    return one(sol.cut(*[cyl(d / 2, z0 - 2, z1_ + 2, bcd / 2 * math.cos(2 * math.pi * (i + off) / n), bcd / 2 * math.sin(2 * math.pi * (i + off) / n)) for i in range(n)]))
split = (z2 + z3) / 2 - nose_h * .25              # outer ring is split so the nose can go in; the joint sits off the radial race
def outer_ring(part, holes=False, plain=False):
    ri, rb, ro = out_ri, out_body_ri, out_od / 2
    # the corner where the lip bends: analysis/rotor/bearing_section.py counts on this radius. plain: a bevel, for the page
    f, k = lip_fillet, lip_fillet * (1 - math.sqrt(.5))
    up = [(rb, z1 - f)] + [(rb - k, z1 - k, 1)] * (not plain) + [(rb - f, z1)]
    dn = [(rb - f, z4)] + [(rb - k, z4 + k, 1)] * (not plain) + [(rb, z4 + f)]
    if part == 'upper': pr = [(ri, zt), (ro - ch, zt), (ro, zt - ch), (ro, split), (rb, split), *up, (ri, z1)]
    else: pr = [(ri, zb), (ri, z4), *dn, (rb, split), (ro, split), (ro, zb + ch), (ro - ch, zb)]
    b = turned(pr); lo, hi = (split, zt) if part == 'upper' else (zb, split)
    return drill(b, out_bcd, hub_n, hole[hub_d], lo, hi) if holes else b
def roller(d, l): c = d * .04; return turned([(0, -l / 2), (d / 2 - c, -l / 2), (d / 2, -l / 2 + c), (d / 2, l / 2 - c), (d / 2 - c, l / 2), (0, l / 2)])
def cage(n_cut, z, thick, half):
    """One segment of roller cage, turned polyamide, pockets drawn as gaps between bars."""
    pa = 2 * math.pi / axial_n; ri, ro = race_mid - roller_l / 2 - 1 * s, race_mid + roller_l / 2 + 3 * s
    out = tube(ro, ri, z - half, z + half)
    return out
def nut_ring(holes=False):
    """One deep ring under the inner ring, in place of loose sleeves: it doubles the depth that keeps the inner ring from rolling and lengthens the studs."""
    z0, z1_ = zi_bot - sleeve_l, zi_bot; b = turned([(collar_ri + ch, z0), (collar_ro - ch, z0), (collar_ro, z0 + ch), (collar_ro, z1_ - ch), (collar_ro - ch, z1_), (collar_ri + ch, z1_), (collar_ri, z1_ - ch), (collar_ri, z0 + ch)])
    return drill(b, in_bcd, stud_n, hole[stud_d], z0, z1_) if holes else b
def plate():
    b = tube(root_od / 2 - 5 * s, plate_hole_r, -plate_t, 0)
    return b
def seal(top=True):
    z = zt + 1 if top else zb - 1; q = 1 if top else -1
    return turned([(nose_ri, z), (out_ri + 14 * s, z), (out_ri + 14 * s, z + q * 9 * s), (nose_ri + 6 * s, z + q * 7 * s), (nose_ri, z + q * 3 * s)])

# drive, built on its own axis: z in the blade frame, the axis itself at x = y = 0
zl = z_lug - root_R; zu = zl - lug_t - boss_h              # top and underside of the shelf that carries the drive
def pinion():
    rp = pinion_pd / 2; pts = []; p = 2 * math.pi / pinion_z
    prof = [(rp - 1.05 * mod, .30), (rp - .1 * mod, .255), (rp + .55 * mod, .175), (rp + 1.1 * mod, .10)]       # involute flank by four points, profile shift +0.1
    for i in range(pinion_z):
        a = i * p + p / 2
        for r, h in prof: pts.append((r, a - h * p))
        for r, h in prof[::-1]: pts.append((r, a + h * p))
    f = bd.Face(bd.Wire.make_polygon([bd.Vector(r * math.cos(t), r * math.sin(t), zi_bot + 10 * s) for r, t in pts], close=True))
    return one(bd.Solid.extrude(f, bd.Vector(0, 0, pinion_w)) + cyl(rp * .55, zi_bot + 10 * s - 60 * s, zi_bot + pinion_w + 25 * s))
def gearbox():
    f = drive_flange_r; r = f * .70; g = 6 * s
    ztop = zi_bot - 45 * s; z = [zu]; z += [zu - 50 * s]
    pr = [(0, ztop), (r * .80, ztop), (r * .88, ztop - 20 * s), (r * .98, zl + 40 * s), (r * .98, zu), (f, zu), (f, zu - 50 * s), (r * 1.12, zu - 62 * s)]
    q = zu - 62 * s
    for rr, h in ((1.12, 190), (1.02, 150), (.86, 130)):                                          # three planetary stages, each ring gear is its own housing
        pr += [(r * rr, q), (r * rr, q - h * s), (r * rr + 14 * s, q - h * s), (r * rr + 14 * s, q - (h + 24) * s)]; q -= (h + 24) * s
    pr += [(r * .72, q), (r * .72, q - 70 * s), (0, q - 70 * s)]
    return turned(pr), q - 70 * s
def motor(z0):
    r = 165 * s; L = 430 * s; b = cyl(r, z0 - L, z0)
    fins = [bd.Solid.make_box(2.0 * (r + 22 * s), 5 * s, L * .8, bd.Plane((-(r + 22 * s), y, z0 - L * .9))) for y in np.linspace(-r * .75, r * .75, 9)]
    b = b.fuse(*fins); b = b + cyl(r * 1.08, z0 - L - 190 * s, z0 - L - 6 * s) + turned([(0, z0), (r * 1.25, z0), (r * 1.25, z0 - 22 * s), (0, z0 - 22 * s)])
    return one(b + bd.Solid.make_box(150 * s, 210 * s, 190 * s, bd.Plane((r * .8, -105 * s, z0 - L * .75))))
def bracket(holes=True):
    """Welded steel bracket for one pitch drive, in the drive's own frame (x points outwards along the blade radius): a flange under the pad ring, two side plates, a back plate and the shelf."""
    c = pinion_cr; zp = z_hubface - pad_h - root_R; tf_, tw = 50 * s, 30 * s; a, b_ = brk_r0 - c, brk_r1 - c; w = drive_flange_r + 45 * s; bx = lambda x0, x1, y0, y1, z0, z1_: bd.Solid.make_box(x1 - x0, y1 - y0, z1_ - z0, bd.Plane((x0, y0, z0)))
    side = lambda y: bd.Solid.extrude(bd.Face(bd.Wire.make_polygon([bd.Vector(x, y, z) for x, z in ((a, zp - tf_), (b_, zp - tf_), (b_, zu - 200 * s), (a, zu - 200 * s), (-100 * s, zu - 20 * s), (-100 * s, zu), (a, zu))], close=True)), bd.Vector(0, tw, 0))
    fl = one(bx(a - 60 * s, b_ + 60 * s, -brk_y, brk_y, zp - tf_, zp).cut(cyl(brk_r0, zp - tf_ - 5, zp + 5, -c, 0)).intersect(cyl(brk_r1, zp - tf_ - 5, zp + 5, -c, 0))); b_ -= 30 * s      # a piece of a ring, so it keeps off the pad's fillet
    r = fl.fuse(side(-w), side(w - tw), bx(b_ - tw, b_, -w + tw, w - tw, zu, zp - tf_), bx(0, b_, -w, w, zu, zl), cyl(w, zu, zl))
    r = one(r.cut(cyl(drive_flange_r * .72, zu - 5, zl + 5), *([cyl(hole[brk_d] / 2, zp - tf_ - 5, zp + 5, r_ - c, y_) for r_, y_ in brk_bolts] + [cyl(13 * s, zu - 5, zl + 5, drive_flange_r * .88 * math.cos(q), drive_flange_r * .88 * math.sin(q)) for q in np.arange(20) * math.pi / 10] if holes else [])))
    return r
