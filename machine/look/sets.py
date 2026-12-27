"""Where the machine stands and what lights it: bench (small pieces) and the hall in three lights. The sea has a file of its own, sea.py."""
import math
import bpy
from mathutils import Matrix, Vector
import materials
from materials import Tree, rgb


def link(name, data, m=None): o = bpy.data.objects.new(name, data); o.matrix_world = m or Matrix(); bpy.context.scene.collection.objects.link(o); return o
def soft(name, at, to, w, h, watt, colour=(1, 1, 1), spread=180, camera=False):
    """a soft box: w x h metres at `at`, looking at `to`; watt for each square metre, so that a bigger box is a softer and stronger one"""
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y, l.energy, l.color, l.spread = w, h, watt * w * h, colour, math.radians(spread); q = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y'); o = link(name, l, Matrix.Translation(at) @ q.to_matrix().to_4x4()); o.visible_camera = camera; return o
def world(build):
    w = bpy.data.worlds.new('world'); bpy.context.scene.world = w; w.use_nodes = True; t = Tree.__new__(Tree); t.nt = w.node_tree; t.nt.nodes.clear(); t.k = 0; s = build(t); o = t.nt.nodes.new('ShaderNodeOutputWorld'); t.nt.links.new(s.s, o.inputs[0]); return w
def slab(name, x, y, z, w, d, mat, turn=None):
    m = bpy.data.meshes.new(name); m.from_pydata([(-w / 2, -d / 2, 0), (w / 2, -d / 2, 0), (w / 2, d / 2, 0), (-w / 2, d / 2, 0)], [], [(0, 1, 2, 3)]); m.materials.append(mat); o = link(name, m, Matrix.Translation((x, y, z)) @ (turn or Matrix())); o.color = (0, 0, max(w, d), 1); return o


def bench(k):
    """a dark bench top under one big window light: the light the parts will have in the hall, scaled down"""
    t = Tree('bench'); n = t.noise(t.p, 14, 6, .7); m = t.finish(t.bsdf(t.mix(n, rgb(26, 27, 29), rgb(44, 45, 47)), .42 + n * .2, 0., t.bump(t.noise(t.p, 260, 3) * 1e-4, t.n))); slab('bench', 0, 0, 0, 14, 14, m)
    world(lambda t: t.node('Background', 0, {0: (.55, .62, .72, 1), 1: .05}))
    soft('window', (-2.6, .9, 2.2), (0, 0, 0), 2.6, 1.6, 26, (.90, .95, 1.)); soft('tube', (.4, 2.5, 1.5), (0, 0, .1), 3.2, .22, 90, (1, .97, .92)); soft('fill', (2.8, -1.4, 1.9), (0, 0, 0), 1.6, 1.6, 6, (1, .95, .88))


def finish(k):
    """lamps of one view alone: lamps=[(at, to, width, height, watt for each square metre, colour)], metres in the scene's own frame"""
    for i, (at, to, w, h, watt, *c) in enumerate(k.get('lamps', ())): soft(f'lamp_{i}', at, to, w, h, watt, *c)


def plain(k):
    """a floor without end and nothing else, for the machine pulled apart: one long soft light over the whole line, a big window behind the camera's left shoulder, a cold edge from behind"""
    f, (x0, x1) = k.get('floor', -13.), k.get('line', (-48, 25)); m, w = (x0 + x1) / 2, x1 - x0; slab('floor', m, 100, f, 1400, 1400, own('hall_floor')); world(lambda t: t.node('Background', 0, {0: (.50, .60, .74, 1), 1: k.get('air', .10)}))
    soft('roof', (m, -4, 42), (m, 0, 0), w + 10, 16, 39, (.96, .98, 1.), 120); soft('window', (m - 34, -62, 34), (m, 0, 3), 62, 22, 44, (.84, .92, 1.)); soft('low', (m + 40, -48, 6), (m, 0, 3), 26, 12, 16, (1., .90, .78)); soft('rim', (m, 46, 24), (m, 0, 6), w, 8, 40, (.80, .90, 1.))


# ================================================================== the hall
class Shop:
    """plain things for the background, all of real size: metres, the machine's own frame"""
    def __init__(s): s.lots, s.runs = {}, {}
    def box(s, x, y, z, w, d, h, mat, r=.006, turn=0.):
        """standing on z, middle at x, y"""
        c, q = math.cos(math.radians(turn)), math.sin(math.radians(turn)); V, F, _ = s.lots.setdefault((mat, r), ([], [], 0)); n = len(V)
        V += [(x + a * w / 2 * c - b * d / 2 * q, y + a * w / 2 * q + b * d / 2 * c, z + e * h) for e in (0, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; F += [tuple(n + i for i in f) for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
    def bar(s, a, b, w, mat, h=None, r=.004):
        """square or flat bar from a to b"""
        a, b = Vector(a), Vector(b); d = (b - a).normalized(); u = Vector((0, 0, 1)) if abs(d.z) < .95 else Vector((1, 0, 0)); x = d.cross(u).normalized() * w / 2; y = x.cross(d).normalized() * (h or w) / 2; V, F, _ = s.lots.setdefault((mat, r), ([], [], 0)); n = len(V)
        V += [tuple(p + i * x + j * y) for p in (a, b) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; F += [tuple(n + i for i in f) for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
    def beam(s, a, b, h, w, mat, t=.02):
        """a rolled I beam lying between two points"""
        a, b = Vector(a), Vector(b)
        if abs((b - a).normalized().z) > .9:
            for e in (1, -1): s.bar(a + Vector((e * h / 2, 0, 0)), b + Vector((e * h / 2, 0, 0)), w, mat, t)
            s.bar(a, b, t, mat, h)
        else:
            for e in (1, -1): s.bar(a + Vector((0, 0, e * h / 2)), b + Vector((0, 0, e * h / 2)), w, mat, t)
            s.bar(a, b, t, mat, h)
    def tube(s, pts, d, mat): """round tube or rope through points"""; s.runs.setdefault((mat, d), []).append(pts)
    def turn(s, prof, at, mat, axis='z', n=28, squash=(1, 1)):
        """turned thing: (r, z) from the bottom up, closed on the axis by itself"""
        V, F, _ = s.lots.setdefault((mat, .0015), ([], [], 0)); b = len(V); k = len(prof)
        for i in range(n):
            a = 2 * math.pi * i / n
            for r, z in prof: q = (r * math.cos(a) * squash[0], r * math.sin(a) * squash[1], z); q = q if axis == 'z' else (q[2], q[0], q[1]) if axis == 'x' else (q[1], q[2], q[0]); V.append(tuple(u + v for u, v in zip(q, at)))
        F += [(b + i * k + j, b + (i + 1) % n * k + j, b + (i + 1) % n * k + j + 1, b + i * k + j + 1) for i in range(n) for j in range(k - 1)]
    def build(s):
        for (mat, d), runs in s.runs.items():
            c = bpy.data.curves.new(f'{mat}_{d}', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = d / 2; c.bevel_resolution = 3; c.use_fill_caps = True
            for pts in runs:
                q = c.splines.new('POLY'); q.points.add(len(pts) - 1)
                for a, b in zip(q.points, pts): a.co = (*b, 1)
            c.materials.append(own(mat)); link(f'{mat}_{d}', c).color = (.002, 0, 1, 1)
        for (mat, r), (V, F, _) in s.lots.items(): m = bpy.data.meshes.new(mat + '_shop'); m.from_pydata(V, [], F); m.materials.append(own(mat)); m.shade_smooth(); m.set_sharp_from_angle(angle=math.radians(35)); link(mat + '_shop', m).color = (r, 0, 1, 1)


def own(name):
    """materials of the hall itself"""
    m = bpy.data.materials.get(name)
    if m: return m
    if name not in OWN: return materials.get(name)
    t = Tree(name); return t.finish(OWN[name](t))
def hall_floor(t):
    """sealed concrete, trowelled smooth: saw cuts every six metres, a dull shine with soft reflections, dark tracks only in the driving lane and where feet go to and fro"""
    p = t.pos; x, y, z = t.xyz(p); a = t.noise(p, .16, 3, .5); b = t.noise(p, 1.1, 3, .5); c = t.mix(a * .7 + b * .3, rgb(68, 71, 73), rgb(90, 92, 93)); j = t.math('MINIMUM', t.abs(t.frac(x / 6 + .23) - .5), t.abs(t.frac(y / 6 + .31) - .5)); j = t.step(j, .0008, .0016, 1., 0.)
    lane = t.step(t.abs(y + 12.6), .9, 2.2, 1., 0.); wheel = t.step(t.abs(t.abs(y + 12.6 + t.noise(t.scale(p, (.08, 0, 0)), 1, 1) * .8) - .95), .10, .34, 1., 0.) * t.step(t.noise(t.scale(p, (.25, 3., 1)), 1, 2), .30, .62); feet = t.step(t.vec('LENGTH', t.vec('SUBTRACT', p, (3.2, -7.6, FLOOR)), out=1), 1., 6.5, 1., 0.) * t.step(b, .35, .7)
    c = t.mix(wheel * .34 + lane * .06, c, rgb(38, 38, 39)); c = t.mix(feet * .20, c, rgb(56, 54, 50)); c = t.mix(j, c, rgb(18, 18, 18)); r = .17 + a * .10 + wheel * .10 + feet * .12
    return t.bsdf(c, r, 0., t.bump(t.noise(p, 1.6, 2) * 3e-4 - j * 4e-3, t.n, 1.), Coat_Weight=.35, Coat_Roughness=.10)
def hall_wall(t):
    """trapezoid sheet, ribs every 250 mm, a joint every six metres"""
    x, y, z = t.xyz(t.pos); u = t.frac((x + y) * 4); h = t.step(t.abs(u - .5), .16, .26); c = t.mix(t.noise(t.pos, .4, 4), rgb(150, 156, 160), rgb(176, 181, 183)); c = t.mix(t.math('LESS_THAN', z, t.node('Value') * 0. + (FLOOR + 3.1)), c, rgb(74, 82, 90)); j = t.step(t.abs(t.frac(z / 5.2) - .5), .0, .004, 1., 0.); c = t.mix(j, c, rgb(12, 12, 14)); return t.bsdf(c, .42, 0., t.bump(h * .045, t.n, 1.))
def line_yellow(t): w = t.step(t.noise(t.pos, 5, 6, .75), .36, .52); return t.blend(w, t.node('BsdfTransparent'), t.bsdf(rgb(196, 146, 24), .5, 0., t.n))
def tape(t): x, y, z = t.xyz(t.pos); k = t.math('GREATER_THAN', t.frac((x + y + z) / .24), .5); return t.bsdf(t.mix(k, rgb(20, 20, 20), rgb(222, 170, 20)), .45, 0., t.n)
def glow(col, power): return lambda t: t.node('Emission', 0, {0: col, 1: power})
def dusk(t):
    """what one sees through the high windows and the open door: the last light over water"""
    x, y, z = t.xyz(t.pos); c = t.mix(t.step(z, -2.6, 22.), (.36, .42, .50, 1), (.13, .22, .38, 1)); return t.node('Emission', 0, {0: c, 1: .8})
OWN = dict(hall_floor=hall_floor, hall_wall=hall_wall, line_yellow=line_yellow, tape=tape, dusk=dusk, highbay=glow((1., .95, .88, 1), 26.), concrete=lambda t: t.bsdf(t.mix(t.noise(t.p, 3, 7, .7), rgb(96, 96, 93), rgb(150, 149, 144)), .85, 0., t.bump(t.noise(t.p, 60, 5, .7) * 6e-4)), black_roof=lambda t: t.bsdf(rgb(64, 68, 72), .6, 0., t.n), wall_steel=lambda t: t.bsdf(rgb(168, 172, 173), .42, 0., t.n), alu=lambda t: t.bsdf(t.scale(rgb(196, 199, 201), .9 + t.noise(t.p, 7, 4) * .15), .36, .9, t.n), helmet=lambda t: t.bsdf(rgb(206, 60, 24), .22, 0., t.n, Coat_Weight=.6, Coat_Roughness=.08), boot=lambda t: t.bsdf(t.mix(t.noise(t.p, 40, 4), rgb(58, 42, 30), rgb(96, 72, 50)), .62, 0., t.bump(t.noise(t.p, 220, 3) * 6e-4, t.n)), strap_yellow=lambda t: materials.canvas(t, rgb(206, 158, 24)), strap_black=lambda t: materials.canvas(t, rgb(34, 34, 36)), glove=lambda t: t.bsdf(t.mix(t.noise(t.p, 60, 4), rgb(150, 128, 92), rgb(196, 176, 138)), .9, 0., t.bump(t.noise(t.p, 160, 3) * 2e-3, t.n)), frame_blue=lambda t: materials.paint(t, rgb(20, 30, 56), .36, wear=.8, grime=.8), curtain=lambda t: t.bsdf(rgb(9, 9, 10), .9, 0., t.n))
FLOOR = -2.75


def stair_tower(s, x, y, f, top, turn=1):
    """aluminium access tower on wheels, 2.6 x 1.4 m, three flights inside, a platform with rails at the shell's edge"""
    L, W = 2.6, 1.4; xs, ys = (x - L / 2, x + L / 2), (y - W / 2, y + W / 2); deck = top - .05; n = max(2, round((deck - f - .3) / 2.0)); rise = (deck - f - .3) / n
    for a in xs:
        for b in ys: s.tube([(a, b, f + .22), (a, b, top + 1.1)], .051, 'alu'); s.turn([(.0, -.025), (.10, -.025), (.10, .025), (0., .025)], (a, b, f + .10), 'plastic_black', 'y'); s.box(a, b, f + .12, .07, .05, .12, 'galvanised')
    for a in xs:
        for i in range(int((top + 1.1 - f - .3) / .5) + 1): s.tube([(a, ys[0], f + .3 + i * .5), (a, ys[1], f + .3 + i * .5)], .034, 'alu')
    for b in ys:
        for i in range(n): z0 = f + .3 + i * rise; s.tube([(xs[0], b, z0), (xs[1], b, z0 + rise)] if (i + (b > y)) % 2 else [(xs[1], b, z0), (xs[0], b, z0 + rise)], .034, 'alu'); s.tube([(xs[0], b, z0), (xs[1], b, z0)], .042, 'alu')
    for i in range(n):          # the flights, one on each half of the width, up and down in turn
        z0 = f + .3 + i * rise; yy = y + (.33 if i % 2 else -.33); e = 1 if i % 2 else -1; A, B = (x - e * .95, z0), (x + e * .95, z0 + rise)
        for g in (-.29, .29): s.bar((A[0], yy + g, A[1]), (B[0], yy + g, B[1]), .025, 'alu', .13); s.tube([(A[0], yy + g, A[1] + .9), (B[0], yy + g, B[1] + .9)], .034, 'alu')
        m = int(rise / .21); [s.box(A[0] + (B[0] - A[0]) * (j + .5) / m, yy, A[1] + rise * (j + .5) / m, .23, .56, .03, 'alu_tread') for j in range(m)]; s.box(x + e * 1.12, y, z0 + rise - .03, .36, W - .1, .04, 'alu_tread')
    s.box(x, y, deck, L - .06, W - .06, .045, 'alu_tread'); [s.bar((xs[0], b, deck + .12), (xs[1], b, deck + .12), .02, 'alu', .15) for b in ys[:1]]
    for h in (.55, 1.08): s.tube([(xs[0], ys[0], top + h), (xs[1], ys[0], top + h)], .042, 'alu')
    for a in xs: s.tube([(a, ys[0], f + .35), (a + (.9 if a > x else -.9), ys[0] - .75, f + .03)], .04, 'alu')
    return (x + .55, ys[0], top + 1.08)
def left_behind(s, p):
    """a helmet and a pair of gloves on the rail"""
    x, y, z = p; dome = [(.142, 0), (.150, .005), (.140, .012), (.134, .05), (.115, .095), (.080, .128), (.040, .143), (0, .147)]; s.turn(dome, (x, y - .01, z + .012), 'helmet', squash=(1.0, .82)); s.box(x + .15, y - .01, z + .010, .09, .17, .008, 'helmet'); s.box(x, y - .01, z + .05, .24, .022, .112, 'helmet', .004)
    for i, dx in enumerate((-.34, -.47)):
        s.box(x + dx, y - .034, z - .10, .095, .022, .13, 'glove', .009, 4 * i); s.box(x + dx, y + .034, z - .055, .10, .022, .085, 'glove', .009); s.box(x + dx, y, z + .016, .10, .088, .02, 'glove', .009); [s.box(x + dx - .036 + j * .024, y - .036, z - .19 + (j % 3) * .012, .021, .02, .10, 'glove', .009) for j in range(4)]
def trolley(s, x, y, f, a, mat='paint_blue'):
    """tool trolley: seven drawers, a rubber top with what was used last"""
    c, q = math.cos(math.radians(a)), math.sin(math.radians(a)); P = lambda u, v: (x + u * c - v * q, y + u * q + v * c)
    s.box(x, y, f + .14, .76, .46, .78, mat, .006, a); s.box(x, y, f + .92, .80, .50, .035, 'rubber', .008, a)
    for i, (z, h) in enumerate(((.17, .17), (.355, .13), (.50, .085), (.60, .085), (.70, .085), (.80, .085))): u = P(0, -.234); s.box(*u, f + z, .70, .012, h - .012, mat, .003, a); u = P(0, -.247); s.box(*u, f + z + h - .035, .62, .014, .014, 'aluminium', .003, a)
    for u in (-.31, .31):
        for v in (-.17, .17): s.turn([(0, -.02), (.06, -.02), (.06, .02), (0, .02)], (*P(u, v), f + .06), 'rubber', 'y')
    for u, v, w, d, h, m, t in ((-.2, .05, .26, .03, .02, 'stainless', 20), (.02, -.05, .32, .035, .022, 'stainless', -12), (.22, .06, .1, .16, .06, 'paint_red', 30), (-.28, -.12, .07, .07, .14, 'plastic_yellow', 0)): s.box(*P(u, v), f + .955, w, d, h, m, .003, a + t)
def boots(s, x, y, f, a):
    """a pair of safety boots, taken off by the stair"""
    c, q = math.cos(math.radians(a)), math.sin(math.radians(a)); P = lambda u, v: (x + u * c - v * q, y + u * q + v * c)
    for v, da in ((-.075, 5), (.075, -9)):
        s.box(*P(.02, v), f, .295, .10, .028, 'rubber', .012, a + da); s.box(*P(.055, v), f + .026, .215, .092, .062, 'boot', .03, a + da); s.box(*P(-.07, v), f + .026, .115, .088, .19, 'boot', .03, a + da); s.box(*P(-.02, v), f + .07, .13, .080, .07, 'boot', .03, a + da); u = P(-.07, v); s.turn([(.048, 0), (.056, .004), (.056, .024), (.046, .03), (.036, .016), (0, .004)], (u[0], u[1], f + .205), 'rubber', squash=(1.05, .85))
        [s.tube([(*P(.035 - i * .018, v - .03), f + .098 + i * .016), (*P(.035 - i * .018, v + .03), f + .098 + i * .016)], .005, 'canvas') for i in range(4)]
def flask(s, x, y, z): s.turn([(0, 0), (.036, 0), (.038, .004), (.038, .19), (.030, .215), (.030, .222), (.033, .224), (.033, .275), (.029, .285), (0, .285)], (x, y, z), 'stainless'); s.turn([(0, 0), (.030, 0), (.034, .07), (.031, .07), (.028, .006), (0, .006)], (x + .11, y + .05, z), 'helmet')
def wrench(s, x, y, z, a, l=1.05): c, q = math.cos(math.radians(a)), math.sin(math.radians(a)); P = lambda u: (x + u * c, y + u * q, z + .025); s.tube([P(-l / 2 + .16), P(l / 2)], .026, 'steel_worn'); s.tube([P(-l / 2), P(-l / 2 + .20)], .037, 'rubber'); s.tube([P(-l / 2 + .22), P(-l / 2 + .34)], .033, 'aluminium'); s.turn([(0, -.03), (.032, -.03), (.036, -.02), (.036, .02), (.032, .03), (0, .03)], P(l / 2 + .02), 'steel_worn'); s.turn([(0, -.075), (.027, -.075), (.027, -.03), (0, -.03)], P(l / 2 + .02), 'bolt_black')
def harness(s, p):
    """a safety harness hung over the rail: shoulder straps, chest and leg loops, a lanyard with its hook"""
    x, y, z = p; strap = lambda pts, m='strap_yellow', w=.044: [s.bar(a, b, w, m, .003, .0008) for a, b in zip(pts, pts[1:])]
    for e in (-1, 1): strap([(x + e * .05, y + .05, z - .34), (x + e * .045, y + .028, z - .05), (x + e * .045, y, z + .024), (x + e * .05, y - .028, z - .05), (x + e * .10, y - .034, z - .34), (x + e * .07, y - .036, z - .52)]); strap([(x + e * .07, y - .036, z - .52), (x + e * .16, y - .05, z - .68), (x + e * .13, y - .045, z - .86), (x + e * .04, y - .036, z - .80), (x + e * .05, y - .034, z - .56)], 'strap_black')
    strap([(x - .09, y - .036, z - .30), (x + .09, y - .036, z - .30)], 'strap_black'); strap([(x - .12, y - .040, z - .54), (x + .12, y - .040, z - .54)], 'strap_black'); s.tube([(x + .03 * math.cos(a), y - .046, z - .20 + .03 * math.sin(a)) for a in [i * .3 for i in range(22)]], .007, 'steel_worn'); s.tube([(x + .02, y - .05, z - .22), (x + .20, y - .06, z - .55), (x + .26, y - .06, z - .95), (x + .30, y - .055, z - .62)], .013, 'canvas'); s.box(x + .30, y - .055, z - .66, .05, .016, .11, 'aluminium', .004)
def bicycle(s, x, y, f, a, mat='paint_green'):
    """the hall's own bicycle, 28 inch, with a basket, on its stand"""
    c, q = math.cos(math.radians(a)), math.sin(math.radians(a)); lean = .06; P = lambda u, z, v=0.: (x + u * c - (v + z * lean) * q, y + u * q + (v + z * lean) * c, f + z); R = .345; ring = lambda u, r, n=36: [P(u + r * math.cos(i * 2 * math.pi / n), R + r * math.sin(i * 2 * math.pi / n)) for i in range(n + 1)]
    for u in (-.54, .54):
        s.tube(ring(u, R - .019), .038, 'rubber'); s.tube(ring(u, R - .045), .018, 'aluminium'); s.tube([P(u, R, -.05), P(u, R, .05)], .045, 'steel_worn'); [s.tube([P(u, R, .02 * (-1) ** i), P(u + (R - .05) * math.cos(i * math.pi / 14), R + (R - .05) * math.sin(i * math.pi / 14))], .0026, 'stainless') for i in range(28)]
        s.tube([P(u + (R + .022) * math.cos(t), R + (R + .022) * math.sin(t)) for t in [math.radians(g) for g in range(20 if u < 0 else 35, 185 if u < 0 else 165, 12)]], .030, 'paint_dark')
    B, S, H, H2 = (-.10, .29), (-.24, .80), (.36, .86), (.39, .74); T = lambda m, *p, d=.030: s.tube([P(*k) for k in p], d, m)
    T(mat, B, S); T(mat, S, H); T(mat, B, H2, d=.034); T(mat, H, H2, d=.038); [T(mat, (-.54, R, e), (-.12, .29, e * .6), d=.018) for e in (-.055, .055)]; [T(mat, (-.54, R, e), (-.235, .77, e * .3), d=.015) for e in (-.055, .055)]; [T(mat, H2, (.42, .66, e), (.54, R, e), d=.020) for e in (-.05, .05)]
    T('stainless', S, (-.265, .93), d=.026); T('stainless', H, (.34, .98), d=.024); s.tube([P(.16, 1.0, -.29), P(.27, 1.03, -.24), P(.35, .99, -.08), P(.35, .99, .08), P(.27, 1.03, .24), P(.16, 1.0, .29)], .022, 'stainless'); [s.tube([P(.17, 1.0, e * .285), P(.28, 1.032, e * .235)], .034, 'rubber') for e in (-1, 1)]; o = P(-.29, .935); s.box(o[0], o[1], o[2], .27, .17, .055, 'rubber', .024, a)
    T('steel_worn', (-.10, .29, -.07), (-.10, .29, .07), d=.03); T('steel_worn', (-.10, .29, .07), (-.02, .14, .08), d=.016); T('steel_worn', (-.10, .29, -.07), (-.18, .44, -.08), d=.016); [s.box(*P(u, z - .01, v), .09, .07, .02, 'rubber', .004, a) for u, z, v in ((-.02, .14, .13), (-.18, .44, -.13))]; s.tube([P(-.10 + .09 * math.cos(i * .35), .29 + .09 * math.sin(i * .35), .055) for i in range(19)], .008, 'steel_worn'); T('paint_dark', (-.50, .34, .062), (-.08, .30, .062), d=.05)
    T('steel_worn', (-.42, .31, .06), (-.46, .02, .16), d=.016); T(mat, (-.30, .70), (-.72, .72), d=.012); T(mat, (-.54, R, .06), (-.68, .71, .05), d=.010)
    for z in (.76, .86, .97): s.tube([P(.50, z, -.17), P(.74, z, -.17), P(.74, z, .17), P(.50, z, .17), P(.50, z, -.17)], .005, 'steel_worn')
    [s.tube([P(u, .74, v), P(u, .97, v)], .003, 'steel_worn') for u in (.50, .56, .62, .68, .74) for v in (-.17, .17)]; [s.tube([P(u, .74, -.17), P(u, .74, .17)], .003, 'steel_worn') for u in (.50, .54, .58, .62, .66, .70, .74)]
def cable_drum(s, x, y, f, d, w): s.turn([(0, -w / 2), (d / 2, -w / 2), (d / 2, -w / 2 + .05), (d * .42, -w / 2 + .05), (d * .42, w / 2 - .05), (d / 2, w / 2 - .05), (d / 2, w / 2), (0, w / 2)], (x, y, f + d / 2), 'wood', 'y'); s.turn([(d * .423, -w / 2 + .06), (d * .435, -w / 4), (d * .428, 0), (d * .436, w / 4), (d * .423, w / 2 - .06)], (x, y, f + d / 2), 'cable_black', 'y')
def rack(s, x, y, f, n, seed):
    """pallet rack against the wall, half full"""
    import random; r = random.Random(seed)
    for i in range(n + 1): [s.bar((x + i * 2.8, y + e, f), (x + i * 2.8, y + e, f + 5.6), .09, 'paint_blue') for e in (-.5, .5)]
    for i in range(n):
        for z in (.0, 1.8, 3.5, 5.2):
            if z: [s.bar((x + i * 2.8, y + e, f + z), (x + i * 2.8 + 2.8, y + e, f + z), .05, 'paint_orange', .13) for e in (-.5, .5)]
            for j in range(3):
                if r.random() < .72: h = r.uniform(.4, 1.25); s.box(x + i * 2.8 + .5 + j * .9, y, f + z + .07, .8, .95, .13, 'wood'); s.box(x + i * 2.8 + .5 + j * .9, y, f + z + .2, r.uniform(.55, .8), .85, h, r.choice(('wood', 'paint_grey', 'plastic_grey', 'paint_dark', 'plastic_blue', 'gelcoat', 'galvanised')), .01, r.uniform(-4, 4))


def hall(k):
    """an assembly hall at dusk. key 'hero': one long soft window from the side, a cold rim from behind, dark roof. 'cut': the window stands behind the camera so that the sawn faces shine. 'room': seen from inside the nacelle"""
    s, key, f = Shop(), k.get('key', 'hero'), k.get('floor', FLOOR); x0, x1, y0, y1, top = *k.get('walls', (-46, 40, -42, 46)), k.get('top', 23)
    slab('floor', 0, 0, f, 220, 220, own('hall_floor')); s.box(0, y1 + .2, f, x1 - x0 + 60, .3, top - f, 'hall_wall'); s.box(x0 - .2, 0, f, .3, y1 - y0 + 60, top - f, 'hall_wall'); s.box(0, 0, top, 240, 240, .2, 'black_roof')
    for x in range(-60, 60, 8):
        s.beam((x, y1 - .5, f), (x, y1 - .5, top), .7, .35, 'wall_steel'); s.box(x + 4, y1 - .05, 15.2, 6.2, .1, 2.6, 'dusk'); s.beam((x, y0, top - 1), (x, y1, top - 1), 1.3, .4, 'wall_steel')
        for z in (4.2, 11.): s.beam((x, y1 - .35, z), (x + 8, y1 - .35, z), .3, .2, 'wall_steel', .012)
        s.tube([(x, y1 - .7, 10.6), (x + 8, y1 - .7, 4.6)], .11, 'wall_steel')
        for y in range(-36, 44, 9): s.tube([(x, y, top - .5), (x + 4, y, top - 1.9), (x + 8, y, top - .5)], .12, 'wall_steel')
    for y in range(-40, 47, 8): s.beam((x0 + .5, y, f), (x0 + .5, y, top), .7, .35, 'wall_steel'); [s.beam((x0 + .35, y, z), (x0 + .35, y + 8, z), .3, .2, 'wall_steel', .012) for z in (4.2, 11., 17.5)]; s.tube([(x0 + .7, y, 17.), (x0 + .7, y + 8, 11.4)], .11, 'wall_steel')
    s.box(x0 + .1, 14, f, .12, 11, 11, 'dusk'); [s.box(x0 + .16, 14, f + 1.8 * i, .1, 11, .10, 'wall_steel') for i in range(7)]; s.box(x0 + .2, 14, f + 6.4, .12, 11, 4.6, 'hall_wall')          # the tall door, half up
    for z, d, m in ((6.2, .22, 'galvanised'), (6.6, .16, 'paint_yellow'), (6.95, .11, 'paint_red'), (7.3, .16, 'galvanised'), (12.6, .75, 'galvanised')):
        s.tube([(x0 + 1.1, y0, z), (x0 + 1.1, y1 - 1.3, z), (60, y1 - 1.3, z)], d, m)
        if d < .5: [s.box(x, y1 - 1.25, z - d / 2 - .05, .08, .5, .04, 'wall_steel') for x in range(-44, 40, 4)]
    for y in (6, 22, 38): s.tube([(x0 + 1.1, y, 6.6), (x0 + 1.1, y, 0), (x0 + 1.1, y, -.8)], .09, 'paint_yellow'); s.box(x0 + .9, y + 1.2, f + 1., .35, .8, 1.3, 'paint_grey')
    for x in range(-40, 40, 8): s.box(x + 1.6, y1 - .9, f + 1.1, .7, .3, 1.1, 'paint_grey'); s.box(x + 2.6, y1 - .85, f + 1.3, .4, .2, .5, 'paint_red')
    # crane rails, and the crane at rest over the far bay with the slings still on its hook
    s.beam((-60, y1 - 1.9, 18.4), (60, y1 - 1.9, 18.4), 1.1, .5, 'paint_yellow'); s.beam((x0 + 1.6, y0, 18.4), (x0 + 1.6, y1, 18.4), .6, .4, 'wall_steel'); cx = k.get('crane', -8)
    for e in (-1.7, 1.7): s.beam((cx + e, y0, 19.6), (cx + e, y1 - 1.9, 19.6), 1.9, .8, 'paint_yellow')
    cy = 13; s.box(cx, cy, 20.6, 4.4, 2.6, 1.1, 'paint_dark'); s.box(cx, cy - .2, 21.7, 1.6, 1.2, .8, 'paint_grey'); hz = 10.2; [s.tube([(cx + a, cy + b, 20.6), (cx + a * .6, cy + b * .5, hz + 1.)], .022, 'steel_worn') for a in (-.42, -.2, .2, .42) for b in (-.3, .3)]; s.box(cx, cy, hz + .35, .95, .42, .75, 'paint_yellow', .03); s.box(cx, cy, hz + .1, .3, .3, .3, 'paint_dark', .02)
    s.tube([(cx + .21 * math.sin(a), cy, hz - .22 - .21 * math.cos(a)) for a in [math.radians(q) for q in range(-200, 100, 12)]], .10, 'paint_dark')
    for a, l in ((-.35, 4.6), (-.12, 5.1), (.14, 4.8), (.38, 4.3)): s.tube([(cx + a * .3 * (1 - (2 * i / 12 - 1) ** 2) * 2.6 + a * .15, cy + (.12 + .5 * abs(a)) * math.sin(math.pi * i / 6), hz - .42 - l / 2 * (1 - abs(1 - i / 6))) for i in range(13)], .055, 'canvas')
    for x in range(-40, 41, 10):
        for y in (-14, 4, 22, 38): s.box(x, y, top - 2.3, 1.5, .34, .10, 'paint_dark'); s.box(x, y, top - 2.33, 1.42, .28, .03, 'highbay')
    # the transport frame under the yaw ring, on blocks
    if k.get('stand', True):
        for ox, oy in [(0, 0)] + [tuple(a[1][:2]) for a in k.get('also', ())]:
            for q in (-2.35, 2.35): s.beam((ox - 5.8, oy + q, f + 1.55), (ox + 5.8, oy + q, f + 1.55), .95, .5, 'frame_blue', .04); s.beam((ox + q, oy - 5.2, f + 1.55), (ox + q, oy + 5.2, f + 1.55), .95, .5, 'frame_blue', .04)
            for x in (-5.2, 5.2):
                for y in (-2.35, 2.35): s.box(ox + x, oy + y, f, 1.5, 1.5, .62, 'concrete', .02); s.box(ox + x, oy + y, f + .62, 1.1, 1.1, .46, 'frame_blue')
        import mathutils
        me = bpy.data.meshes.new('ring'); n = 96; R = [(3.35, 2.05), (3.35, 2.63), (2.7, 2.63), (2.7, 2.05)]; me.from_pydata([(r * math.cos(i * 2 * math.pi / n), r * math.sin(i * 2 * math.pi / n), f + z) for i in range(n) for r, z in R], [], [(i * 4 + j, (i + 1) % n * 4 + j, (i + 1) % n * 4 + (j + 1) % 4, i * 4 + (j + 1) % 4) for i in range(n) for j in range(4)]); me.materials.append(own('frame_blue')); o = link('stand_ring', me); o.color = (.006, 1, 6, 1)
    # what stands about in a hall
    rack(s, -30, y1 - 2.6, f, 5, 3); rack(s, 8, y1 - 2.6, f, 4, 5); cable_drum(s, 21, 39, f, 1.6, 1.0); cable_drum(s, 23.2, 38.4, f, 1.6, 1.0); cable_drum(s, -36.5, 24, f, 2.0, 1.2)
    if k.get('near', key == 'hero'):
        q = stair_tower(s, *k.get('tower', (1.6, -6.35)), f, 4.45); left_behind(s, q); harness(s, (q[0] - 1.25, q[1], q[2])); trolley(s, 5.6, -7.6, f, 14); wrench(s, 5.62, -7.52, f + .955, 9); flask(s, 5.34, -7.55, f + .955); boots(s, .05, -7.75, f, 70); bicycle(s, -1.9, -8.6, f, 158); trolley(s, -5.4, -8.2, f, -20, 'paint_red'); trolley(s, 16, 11, f, 80)
        s.box(9.4, -8.4, f, 1.2, .8, .14, 'wood', .004, 9); s.box(9.4, -8.4, f + .14, 1.0, .7, .55, 'wood', .008, 9); s.box(9.35, -8.4, f + .69, .5, .4, .22, 'plastic_grey', .01, 20); s.box(-9.5, -7.6, f, 1.2, .8, .14, 'wood', .004, -14); [s.turn([(0, 0), (.29, 0), (.29, .3), (.297, .31), (.29, .32), (.29, .6), (.297, .61), (.29, .62), (.29, .88), (.27, .88), (.27, .865), (0, .865)], (-9.75 + .62 * i, -7.55 - .15 * i, f + .14), m) for i, m in enumerate(('paint_blue', 'paint_dark'))]
        s.tube([(7.2 + 3.4 * math.sin(a * .9) * (1 - a / 14), -8.9 - .55 * math.cos(a * 1.7) - a * .1, f + .012) for a in [i * .16 for i in range(80)]], .022, 'cable_orange'); s.tube([(-6 + i * .35, -7.0 - .5 * math.sin(i * .5), f + .015) for i in range(26)], .028, 'cable_black')
        for i, (x, y) in enumerate(((-12, 16), (-10.6, 16.3), (-11.2, 17.6), (13, 13.5))): s.box(x, y, f, 1.2, .8, .14, 'wood', .004, 11 * i); s.box(x, y, f + .14, 1.05, .75, (.8, .5, 1.1, .9)[i], ('wood', 'gelcoat', 'paint_grey', 'galvanised')[i], .01, 11 * i + 3)
        for x, y in ((11.6, 12.6), (-15, 13.6)): [s.tube([(x + .5 * math.cos(a), y + .5 * math.sin(a), f), (x, y, f + 1.1), (x, y, f + 2.1)], .03, 'paint_yellow') for a in (0, 2.1, 4.2)]; s.box(x, y, f + 2.1, .5, .16, .34, 'paint_dark', .01, 40); s.box(x + .06, y - .07, f + 2.14, .4, .02, .26, 'highbay', .002, 40)
    for y in (-9.2, 12.4): s.box(-3, y, f + .002, 44, .12, .001, 'line_yellow')
    for x in (-25, 19): s.box(x, 1.6, f + .002, .12, 21.6, .001, 'line_yellow')
    P = [(x, -8.4) for x in range(-22, 19, 4)] + [(17.6, y) for y in range(-5, 13, 4)]
    for x, y in P: s.box(x, y, f, .32, .32, .03, 'plastic_black'); s.box(x, y, f, .06, .06, 1., 'plastic_black')
    for (a, b), (c, d) in zip(P, P[1:]): m = ((a + c) / 2, (b + d) / 2, f + .86); s.bar((a, b, f + .95), m, .004, 'tape', .06, 0); s.bar(m, (c, d, f + .95), .004, 'tape', .06, 0)
    # trestles for the lifted roof
    if 'move' in k:
        for x in (-2, 4, 10):
            for y in (19.6, 28.4): s.beam((x - .9, y, f + .5), (x + .9, y, f + .5), .3, .2, 'frame_blue'); [s.bar((x + e * .8, y + g * .4, f), (x + e * .6, y, f + .4), .09, 'frame_blue') for e in (1, -1) for g in (1, -1)]
    s.build()
    world(lambda t: t.node('Background', 0, {0: (.62, .72, .86, 1), 1: k.get('air', .16)}))
    cold, warm = (.80, .90, 1.), (1., .90, .78)
    # long lamps along the walls: the hall reads, one clear step under the machine
    for x in (-34, -12, 10, 32): soft('wash', (x, y1 - 6, 20.5), (x, y1, 6), 18, .5, 210 * k.get('wash', .5), (1., .97, .92), 150)
    for y in (-26, -6, 14, 34): soft('wash', (x0 + 6, y, 20.5), (x0, y, 6), 18, .5, 210 * k.get('wash', .5), (.94, .97, 1.), 150).rotation_euler.rotate_axis('Z', math.pi / 2)
    if key == 'hero': soft('window', (-9, -31, 20.5), (1, 0, 3), 15, 4.5, 420, cold); soft('roof', (4, 2, 20.5), (1, 0, 2), 15, 3, 70, (.92, .96, 1.), 90); soft('rim', (-34, 24, 13), (0, 0, 4), 14, 5, 70, cold); soft('warm', (34, 14, 6), (4, 0, 3), 9, 5, 18, warm)
    if key == 'cut': soft('window', (-22, -36, 16), (-4, 0, 3), 30, 12, 70, cold); soft('roof', (0, 2, 21), (-3, 0, 2), 30, 4, 45, (.92, .96, 1.)); soft('low', (18, -30, 2), (-2, 0, 3), 12, 6, 26, warm); soft('rim', (-30, 26, 15), (0, 0, 4), 14, 6, 60, cold)
    if key == 'room': soft('roof', (2, -6, 20), (1, 0, 2), 26, 9, 95, cold); soft('rear', (26, -8, 9), (3, 0, 3), 8, 6, 40, warm); soft('rim', (-34, 24, 15), (0, 0, 4), 16, 6, 60, cold)
