"""Every material name of kit.MATERIALS as a Cycles node tree, at true scale (all lengths in metres).

How a surface finds its place: look/prep.py turns every unique solid into a frame of its own, z along the axis of a round part or along the longest
side of any other, so `Object` coordinates carry the texture and nothing swims. The object colour carries three numbers for each piece:
red = edge radius in metres, green = 1 if the part is round, blue = its size in metres. Object Info Random shifts the pattern from piece to piece.

    import materials; m = materials.get('cast_paint_white')     # makes it the first time
    materials.haze(1 / 9000, sky, sun)                          # aerial perspective for the pictures at sea; 0 switches it off
"""
import math
from functools import cached_property
import bpy

FLOORS = ()      # (height, x from, x to, half width) of the floors people stand on, metres: what is within reach of a hand or a boot gets worn (scene.py sets it for the nacelle)
RIM = 0.         # width in metres of the red-oxide line round every sawn face of iron and steel, so that the thickness of a wall reads from afar (view key: rim)
DATUM = 0.       # world height in metres of the scene's own zero: 0 at sea, the tower's top in the hall
RINGS = (15., 41., 67., 106., 144.4)      # where water stops on the tower's skin: platform and flanges, layout.W.flanges, metres over the sea
FINE = True      # rounded edges and worn corners cost a third of the time; from thirty metres away nobody sees them, so far views switch them off


def rgb(r, g, b):
    f = lambda c: c / 255 / 12.92 if c / 255 <= .04045 else ((c / 255 + .055) / 1.055) ** 2.4
    return (f(r), f(g), f(b), 1.)


class X:
    """a socket one can calculate with"""
    __slots__ = 't', 's'
    def __init__(a, t, s): a.t, a.s = t, s
    def __add__(a, b): return a.t.math('ADD', a, b)
    def __sub__(a, b): return a.t.math('SUBTRACT', a, b)
    def __rsub__(a, b): return a.t.math('SUBTRACT', b, a)
    def __mul__(a, b): return a.t.math('MULTIPLY', a, b)
    def __truediv__(a, b): return a.t.math('DIVIDE', a, b)
    def __pow__(a, b): return a.t.math('POWER', a, b)
    __radd__, __rmul__ = __add__, __mul__


class Tree:
    def __init__(t, name, group=False):
        if group: t.nt = bpy.data.node_groups.new(name, 'ShaderNodeTree')
        else: t.mat = bpy.data.materials.new(name); t.mat.use_nodes = True; t.nt = t.mat.node_tree; t.nt.nodes.clear()
        t.k = 0
    # ---- the four verbs
    def node(t, kind, out=0, _in=None, **kw):
        n = t.nt.nodes.new('ShaderNode' + kind); n.location = (t.k // 12 * 220, -(t.k % 12) * 160); t.k += 1; n.hide = True
        for a, v in kw.items(): setattr(n, a, v)
        for a, v in (_in or {}).items(): t.put(n.inputs[a], v)
        return X(t, n.outputs[out])
    def put(t, sock, v):
        if isinstance(v, X): t.nt.links.new(v.s, sock)
        elif v is not None:
            if hasattr(v, '__len__') and hasattr(sock.default_value, '__len__'): v = tuple(v)[:len(sock.default_value)]
            sock.default_value = v
    def math(t, op, a, b=None, c=None, clamp=False): return t.node('Math', 0, {i: v for i, v in enumerate((a, b, c)) if v is not None}, operation=op, use_clamp=clamp)
    def vec(t, op, a, b=None, out=0): return t.node('VectorMath', out, {i: v for i, v in enumerate((a, b)) if v is not None}, operation=op)
    # ---- small words
    def xyz(t, v):
        n = t.node('SeparateXYZ', 0, {0: v}).s.node; return [X(t, o) for o in n.outputs]
    def join(t, x=0., y=0., z=0.): return t.node('CombineXYZ', 0, {0: x, 1: y, 2: z})
    def scale(t, v, k): return t.vec('MULTIPLY', v, k) if hasattr(k, '__len__') else t.node('VectorMath', 0, {0: v, 'Scale': k}, operation='SCALE')
    def dot(t, a, b): return t.vec('DOT_PRODUCT', a, b, 1)
    def step(t, x, lo, hi, a=0., b=1.): return t.node('MapRange', 0, {0: x, 1: lo, 2: hi, 3: a, 4: b}, interpolation_type='SMOOTHSTEP')
    def mix(t, f, a, b):
        n = t.node('Mix', 0, None, data_type='RGBA').s.node; t.put(n.inputs[0], f); t.put(n.inputs[6], a); t.put(n.inputs[7], b); return X(t, n.outputs[2])
    def lerp(t, f, a, b):
        n = t.node('Mix', 0, None, data_type='FLOAT').s.node; t.put(n.inputs[0], f); t.put(n.inputs[2], a); t.put(n.inputs[3], b); return X(t, n.outputs[0])
    def tint(t, c, k): return t.vec('SCALE', c) if k is None else t.scale(c, k)
    def noise(t, v, per_m, detail=2., rough=.5, out='Fac'): return t.node('TexNoise', out, {'Vector': v, 'Scale': per_m, 'Detail': detail, 'Roughness': rough})
    def line(t, u, per_m, detail=2., rough=.5): return t.node('TexNoise', 'Fac', {'W': u, 'Scale': per_m, 'Detail': detail, 'Roughness': rough}, noise_dimensions='1D')
    def cells(t, v, per_m, out='Distance', feature='F1', rand=1.): return t.node('TexVoronoi', out, {'Vector': v, 'Scale': per_m, 'Randomness': rand}, feature=feature)
    def sin(t, x): return t.math('SINE', x)
    def frac(t, x): return t.math('FRACT', x)
    def abs(t, x): return t.math('ABSOLUTE', x)
    # ---- where we are on the part
    @cached_property
    def _info(t): return t.node('ObjectInfo').s.node
    @cached_property
    def rnd(t): return X(t, t._info.outputs['Random'])
    @cached_property
    def _col(t): return t.xyz(X(t, t._info.outputs['Color']))
    radius = property(lambda t: t._col[0]); round = property(lambda t: t._col[1]); size = property(lambda t: t._col[2])
    @cached_property
    def p0(t): return t.node('TexCoord', 'Object')
    @cached_property
    def p(t): return t.vec('ADD', t.p0, t.scale(t.join(37.7, 19.3, 27.1), t.rnd))
    @cached_property
    def _geo(t): return t.node('NewGeometry').s.node
    n = property(lambda t: X(t, t._geo.outputs['Normal'])); pos = property(lambda t: X(t, t._geo.outputs['Position']))
    @cached_property
    def n0(t): return t.node('VectorTransform', 0, {0: X(t, t._geo.outputs['True Normal'])}, vector_type='NORMAL', convert_from='WORLD', convert_to='OBJECT')
    @cached_property
    def up(t): return t.xyz(t.n)[2]
    @cached_property
    def bev(t): return t.n if not FINE else t.node('Bevel', 0, {'Radius': t.radius}, samples=4)
    @cached_property
    def ao(t): return t.node('AmbientOcclusion', 'AO', {'Distance': .11 if FINE else .25}, samples=4 if FINE else 2)
    @cached_property
    def edge(t):
        """1 on a sharp outside corner, 0 on the flat"""
        if not FINE: return t.node('Value') * 0.
        return t.step(1 - t.dot(t.bev, t.n), .02, .22) * t.step(t.ao, .55, .9)
    @cached_property
    def corner(t): return (1 - t.ao) ** 1.4
    @cached_property
    def reach(t):
        """1 where a hand, a hip or a tool bag passes: half a metre to 1.8 over a floor; a little at boot height"""
        if not FLOORS: return None
        x, y, z = t.xyz(t.pos); m = None
        for f, x0, x1, w in FLOORS: b = t.step(z, f + .35, f + .8) * t.step(z, f + 1.6, f + 2.1, 1., 0.) + t.step(z, f + .05, f + .3, .8, 0.) * t.math('GREATER_THAN', z, f - .02); b = b * t.math('GREATER_THAN', x, x0) * t.math('LESS_THAN', x, x1) * t.math('LESS_THAN', t.abs(y), w); m = b if m is None else t.math('MAXIMUM', m, b)
        return m
    def used(t, c, r, amount=1., dark=None, metal=False):
        """what a year of work leaves: greasy hands and rubbed patches within reach, dust on top, runs below pipes and brackets. Returns colour and roughness"""
        p = t.p; dark = dark or DIRT; low = t.noise(p, 2.1, 6, .72); x, y, z = t.xyz(t.pos); run = t.noise(t.join(x * 9, y * 9, z * .55), 1, 5, .7)
        if t.reach is not None: h = t.step(low * .6 + run * .4, .36, .74) * t.reach * (.40 * amount); c = t.mix(h, c, dark); r = r + h * (-.10 if not metal else .22)
        drip = t.step(run, .50, .80) * t.step(t.ao, .35, .95, 1., .06) * (.30 * amount); c = t.mix(drip, c, t.scale(dark, .8)); under = t.step(t.up, -.75, -.15, .16 * amount, 0.); c = t.mix(under, c, dark)
        dust = t.step(t.up, .62, .95) * (.10 + t.step(low, .25, .80) * .14) * amount; c = t.mix(dust, c, rgb(128, 122, 112)); return c, r + dust * .35
    @cached_property
    def uv(t):
        """flat coordinates (a, b, 0) on whichever side of the part we look at"""
        x, y, z = t.xyz(t.p0); nx, ny, nz = [t.abs(c) for c in t.xyz(t.n0)]; gx = t.math('GREATER_THAN', nx, t.math('MAXIMUM', ny, nz)); gz = t.math('GREATER_THAN', nz, ny); gz = gz * (1 - gx)
        return t.join(t.lerp(gx, x, y), t.lerp(gz, z, y), 0.)
    @cached_property
    def rings(t):
        """distance across the tool marks of a turned part: along the axis on a cylinder, outwards on a face"""
        x, y, z = t.xyz(t.p0); r = t.math('SQRT', x * x + y * y); return t.lerp(t.step(t.abs(t.xyz(t.n0)[2]), .35, .8), z, r)
    @cached_property
    def arcs(t):
        """the same for a face milled flat: arcs of a 200 mm cutter, one pass beside the other"""
        a, b, _ = t.xyz(t.uv); b = (t.frac(b / .17 + t.rnd) - .5) * .17; return a - t.math('SQRT', .0101 - b * b)
    @cached_property
    def near(t): return t.step(t.node('CameraData', 'View Distance'), 3., 14., 1., .12)
    @cached_property
    def lay(t): return t.lerp(t.round, t.arcs, t.rings)
    @cached_property
    def across(t):
        """world direction across the tool marks: the highlight spreads that way"""
        x, y, z = t.xyz(t.p0); c = t.vec('CROSS_PRODUCT', t.n0, t.join(0. - y, x, 0.)); f = t.join(.02, .03, 1.); n = t.node('Mix', 0, None, data_type='VECTOR').s.node
        t.put(n.inputs[0], t.round); t.put(n.inputs[4], f); t.put(n.inputs[5], t.vec('NORMALIZE', c)); return t.node('VectorTransform', 0, {0: X(t, n.outputs[1])}, vector_type='VECTOR', convert_from='OBJECT', convert_to='WORLD')
    # ---- the end
    def bump(t, h, normal=None, k=None): return t.node('Bump', 0, {'Strength': 1. if k is None else k, 'Distance': 1., 'Height': h, 'Normal': normal or t.bev})
    def bsdf(t, base, rough, metal=0., normal=None, **more):
        return t.node('BsdfPrincipled', 0, {'Base Color': base, 'Roughness': rough, 'Metallic': metal, 'Normal': normal or t.bev, **{k.replace('_', ' '): v for k, v in more.items()}})
    def blend(t, f, a, b): return t.node('MixShader', 0, {0: f, 1: a, 2: b})
    def finish(t, shader):
        h = t.nt.nodes.new('ShaderNodeGroup'); h.node_tree = _haze(); t.nt.links.new(shader.s, h.inputs[0]); o = t.nt.nodes.new('ShaderNodeOutputMaterial'); o.location = (t.k // 12 * 220 + 400, 0); h.location = (o.location[0] - 200, 0); t.nt.links.new(h.outputs[0], o.inputs[0]); return t.mat


def _haze():
    """air between the camera and the thing: a mix towards the colour of the sky by distance, seen by camera rays only, so it costs no noise"""
    if 'look_haze' in bpy.data.node_groups: return bpy.data.node_groups['look_haze']
    t = Tree('look_haze', group=True); g = t.nt; g.interface.new_socket('Shader', in_out='INPUT', socket_type='NodeSocketShader'); g.interface.new_socket('Shader', in_out='OUTPUT', socket_type='NodeSocketShader')
    i, o = g.nodes.new('NodeGroupInput'), g.nodes.new('NodeGroupOutput'); k = t.node('Value'); k.s.node.name = 'density'; k.s.default_value = 0
    d = t.node('CameraData', 'View Distance'); cam = t.node('LightPath', 'Is Camera Ray'); z = t.xyz(t.node('NewGeometry', 'Position'))[2]
    thin = t.step(z, 0., 420., 1., .55); f = (1 - t.math('EXPONENT', 0. - d * k * thin)) * cam
    c = t.node('RGB'); c.s.node.name = 'colour'; e = t.node('Emission', 0, {0: c, 1: 1.}); m = t.blend(f, X(t, i.outputs[0]), e); g.links.new(m.s, o.inputs[0]); return g
def haze(per_m, colour=(.7, .75, .8, 1)): g = _haze(); g.nodes['density'].outputs[0].default_value = per_m; g.nodes['colour'].outputs[0].default_value = tuple(colour[:3]) + (1,)


# ================================================================== families
STEEL, DIRT, RUST = rgb(150, 150, 148), rgb(58, 50, 41), rgb(98, 50, 24)

def paint(t, col, rough=.33, peel=1., wear=.5, grime=.5, cast=0., under=STEEL, streak=0., tone=.05):
    p = t.p; cloud = t.noise(p, 1.7, 4, .6); c = t.scale(col, 1 - tone + (cloud * 1.4 + t.rnd * .6) * tone); fine = t.noise(p, 130, 3, .6); h = t.noise(p, 330, 1) * (peel * 1.4e-5) + t.noise(p, 38, 1) * (peel * 3e-5)
    if cast:
        pit = t.cells(p, 62); some = t.step(t.noise(p, 11, 2), .5, .66); h = h + t.noise(p, 8.5, 2, .45) * (cast * 1.6e-3) + t.noise(p, 34, 2) * (cast * 4.5e-4) + t.noise(p, 620, 2, .7) * (cast * 4.5e-5) + t.step(pit, .02, .26) * some * (cast * 3.2e-4)
        q = t.scale(p, (26, 26, 1.3)); run = t.step(t.noise(q, 1, 1), .63, .74); h = h + run * (cast * 1.6e-4)
    if streak:
        s = t.noise(t.scale(t.pos, (5.5, 5.5, .16)), 1, 4, .65); c = t.mix(t.step(s, .48, .78) * streak, c, t.scale(col, .62))
    if wear:
        zone = t.step(t.noise(p, 5, 2), .62 - .3 * wear, .8 - .2 * wear); e = t.step(t.edge * (.55 + fine * .9), .48, .62) * zone; halo = t.step(t.edge * (.6 + fine * .9), .28, .5) * zone
        c = t.mix(halo * .5, c, t.scale(col, .7)); c = t.mix(e, c, under); h = h - e * 9e-5
    else: e = 0.
    d = t.math('MINIMUM', t.corner * (.35 + fine * 1.1) * grime * 1.5, .8); c = t.mix(d, c, DIRT); r = t.lerp(d, rough - .05 + t.noise(p, 3.1, 4, .65) * .12, .75); r = t.lerp(e, r, .36) if wear else r
    if grime: c, r = t.used(c, r, grime * 1.7)
    return t.bsdf(c, r, e, t.bump(h, None, t.lerp(t.near, 1. if cast else .4, 1.)), Coat_Weight=.12, Coat_Roughness=.12)

def metal(t, f0, rough, lay=0., aniso=0., grain=0., smear=.10, oil=0., patches=0., dark=None, wear=0., bright=None, grime=.5, tone=.06, stretch=0., rings=.12):
    p = t.p; cloud = t.noise(p, 2.6, 4, .6); c = t.scale(f0, 1 - tone + (cloud + t.rnd) * tone); h = 0.; r = rough - smear / 2 + t.noise(p, 9, 5, .65) * smear
    if lay:
        u = t.lay; n1, n2 = t.line(u, 900, 2, .6), t.line(u, 60, 4, .75); h = (n1 * 4e-6 + n2 * 9e-6) * lay; n3 = t.line(u, 21, 3, .7); c = t.scale(c, 1 - rings + (n2 + n3) * rings); r = r + (n3 - .5) * .10
    if stretch: s = t.noise(t.scale(p, (260, 260, 3.)), 1, 3, .6); h = h + s * (stretch * 1.4e-5); c = t.scale(c, .9 + s * .2)
    if grain: h = h + t.noise(p, 420, 3, .7) * (grain * 6e-5) + t.noise(p, 26, 2) * (grain * 1.5e-4)
    if patches: q = t.step(t.noise(p, 4.5, 6, .68), .5, .64) * patches; c = t.mix(q, c, dark); r = r + q * .18
    if wear: e = t.step(t.edge * (.6 + t.noise(p, 160, 3) * .8), .35, .7) * wear; c = t.mix(e, c, bright or STEEL); r = t.lerp(e, r, .24)
    d = t.math('MINIMUM', t.corner * grime, .8); c = t.mix(d, c, t.scale(DIRT, .5)); r = r + d * .2; c, r = t.used(c, r, grime * 1.2, t.scale(DIRT, .6), True); k = {'Coat_Weight': oil, 'Coat_Roughness': .14} if oil else {}
    if aniso: k |= {'Anisotropic': aniso, 'Tangent': t.across}
    return t.bsdf(c, r, 1., t.bump(h, None, t.near) if isinstance(h, X) else None, **k)

def plain(t, col, rough=.4, grain=.3, grime=.4, tone=.05, bloom=0., **k):
    """moulded plastic, rubber and the like"""
    p = t.p; c = t.scale(col, 1 - tone + (t.noise(p, 5, 3) + t.rnd) * tone); h = t.noise(p, 700, 2) * (grain * 2.5e-5); d = t.math('MINIMUM', t.corner * grime, .7); c = t.mix(d, c, DIRT); r = rough - .04 + t.noise(p, 14, 4, .6) * .1
    if bloom: b = t.step(t.noise(p, 7, 5, .7), .42, .75) * bloom; c = t.mix(b, c, rgb(120, 118, 114)); r = r + b * .3
    if grime: c, r = t.used(c, r, grime * 1.2)
    return t.bsdf(c, r, 0., t.bump(h, None, t.near), **k)

def jacket(t, col, rough=.42, print_=0., **k):
    """hose or cable: a printed line runs along it. hose = (metres along, turn 0..1) from prep.py"""
    a = t.node('Attribute', 'Vector', attribute_name='hose'); s, w, _ = t.xyz(a); p = t.p; c = t.scale(col, .92 + t.rnd * .14); scuff = t.step(t.noise(t.scale(p, (1, 1, 1)), 22, 5, .7), .56, .74); c = t.mix(scuff * .22, c, rgb(128, 124, 118))
    if print_:
        glyph = t.math('GREATER_THAN', t.node('TexWhiteNoise', 'Value', {'W': t.math('FLOOR', s * 210)}, noise_dimensions='1D'), .38) * t.math('LESS_THAN', t.abs(t.frac(s * 210) - .5), .34); word = t.math('LESS_THAN', t.frac(s / .62), .55); mid = t.math('LESS_THAN', t.abs(w - .25), .035); hole = t.math('GREATER_THAN', t.noise(t.join(s * 520, w * 60, 0.), 1, 0), .43); c = t.mix(glyph * word * mid * hole * print_, c, rgb(205, 204, 196))
    d = t.math('MINIMUM', t.corner * .5, .6); c = t.mix(d, c, DIRT); return t.bsdf(c, rough - .05 + scuff * .16, 0., t.bump(t.noise(p, 480, 2) * 1.6e-5 + t.noise(p, 45, 1) * 6e-5), **k)

def weave(t, u, w):
    """plain weave of flat tows of width w: (height 0..1, which way the tow on top runs)"""
    a, b, _ = t.xyz(u); a, b = a / w, b / w; odd = t.math('MODULO', t.math('FLOOR', a) + t.math('FLOOR', b) + 4000, 2.); fa, fb = t.sin(t.frac(a) * math.pi), t.sin(t.frac(b) * math.pi); return t.lerp(odd, t.math('SQRT', fa) * (.55 + fb * .45), t.math('SQRT', fb) * (.55 + fa * .45)), odd


# ================================================================== one function for each name that needs its own
def galvanised(t):
    p = t.p; w = t.vec('ADD', p, t.scale(t.noise(p, 45, 2, out='Color'), .009)); cell = t.cells(w, 78, 'Color'); v = t.xyz(cell); wash = t.noise(p, 3.3, 5, .65); c = t.mix(v[0], rgb(140, 144, 147), rgb(182, 186, 188)); c = t.mix(t.step(wash, .5, .75) * .45, c, rgb(166, 168, 168)); d = t.math('MINIMUM', t.corner * .6, .7); c = t.mix(d, c, rgb(74, 70, 64)); c, _ = t.used(c, .4, .9, rgb(52, 46, 40), True)
    n = t.vec('NORMALIZE', t.vec('ADD', t.bev, t.scale(t.vec('SUBTRACT', cell, (.5, .5, .5)), .10))); return t.bsdf(c, t.lerp(v[1], .34, .52) + t.step(wash, .5, .8) * .12, .82, t.bump(t.noise(p, 60, 2) * 7e-5, n))
def steel_hot(t):
    p = t.p; f = t.noise(p, 3, 3) + (t.noise(p, 40, 3) - .5) * .25; r = t.node('ValToRGB', 0, {0: f}); e = r.s.node.color_ramp.elements; e[0].position, e[0].color, e[1].position, e[1].color = .3, rgb(160, 160, 158), .72, rgb(70, 92, 122)
    for x, c in ((.46, rgb(176, 158, 122)), (.57, rgb(140, 112, 96)), (.64, rgb(104, 92, 110))): e.new(x).color = c
    return t.bsdf(r, .3 + t.noise(p, 12, 4) * .1, 1., t.bump(t.line(t.lay, 700, 2) * 4e-6))
def steel_worn(t):
    p = t.p; s = t.noise(t.scale(p, (900, 30, 30)), 1, 2) + t.noise(t.scale(p, (30, 40, 1000)), 1, 2); q = t.step(t.noise(p, 8, 4), .35, .7); return t.bsdf(t.mix(q, rgb(182, 181, 178), rgb(198, 198, 196)), t.lerp(q, .27, .15), 1., t.bump(s * 5e-6))
def weld(t, painted=None):
    p = t.p; n = t.noise(p, 30, 4); h = t.bump(t.noise(p, 260, 3) * 9e-5 + t.noise(p, 70, 1) * 1.6e-4)
    if painted: return t.bsdf(t.mix(t.math('MINIMUM', t.corner * .5, .6), painted, DIRT), .38, 0., h, Coat_Weight=.1)
    c = t.mix(t.step(n, .4, .7), rgb(122, 122, 122), rgb(86, 82, 80)); c = t.mix(t.step(t.noise(p, 9, 3), .56, .7) * .6, c, rgb(112, 86, 62)); return t.bsdf(c, .34 + n * .14, .9, h)
def rust(t):
    p = t.p; n = t.noise(p, 14, 6, .7); return t.bsdf(t.mix(t.step(n, .35, .68), rgb(66, 34, 20), rgb(122, 72, 42)), .88, 0., t.bump(t.noise(p, 300, 5, .7) * 3e-4))
def alu_tread(t):
    """five-bar tread, 5 bars of 24 mm turned a quarter from square to square"""
    a, b, _ = t.xyz(t.uv); a, b = (a + b) * .7071 / .034, (b - a) * .7071 / .034; odd = t.math('MODULO', t.math('FLOOR', a) + t.math('FLOOR', b) + 9000, 2.); fa, fb = t.frac(a) - .5, t.frac(b) - .5; u, v = t.lerp(odd, fa, fb), t.lerp(odd, fb, fa); k = t.math('FLOOR', u * 5 + .5) / 5
    x = (u - k) * 11; y = v * (2.15 + t.abs(k) * 1.3); bar = t.step(x * x + y * y, .25, 1.35, 1., 0.); scuff = t.step(t.noise(t.p, 6, 5, .7), .4, .7); c = t.mix(scuff * .6, rgb(178, 180, 182), rgb(150, 150, 148)); c = t.mix(bar * scuff, c, rgb(206, 207, 208)); c = t.mix(t.math('MINIMUM', t.corner, .7) * .6, c, DIRT); wet = t.step(t.noise(t.p, 1.3, 6, .7), .58, .66); c = t.mix(wet * .55, c, rgb(40, 34, 28))
    return t.bsdf(c, .40 - wet * .14 - bar * .12 + t.noise(t.p, 11, 4) * .1, 1., t.bump(bar * 1.3e-3))
def lamination(t):
    x, y, z = t.xyz(t.p0); s = t.math('FLOOR', z * 2000); v = t.node('TexWhiteNoise', 'Value', {'W': s}, noise_dimensions='1D'); b = t.line(z, 46, 4, .8); groove = t.math('LESS_THAN', t.abs(t.frac(z * 2000) - .5), .42); c = t.mix(v * .5 + b * .5, rgb(70, 72, 78), rgb(138, 140, 146)); c = t.mix(t.step(t.noise(t.p, 6, 5, .7), .58, .75) * .55, c, rgb(96, 66, 48))
    c = t.mix(t.math('MINIMUM', t.corner * .5, .6), c, rgb(30, 24, 20)); return t.bsdf(c, .40 + v * .16, .85, t.bump(groove * 2.5e-5 + b * 6e-5), Coat_Weight=.25, Coat_Roughness=.3)
def mica_tape(t):
    """tape wound half over half: a step every 12 mm along the bar"""
    x, y, z = t.xyz(t.p0); w = t.frac((z + (x + y) * .35) / .012); c = t.mix(t.noise(t.p, 16, 5, .7), rgb(112, 70, 30), rgb(168, 118, 58)); c = t.mix(t.step(w, .0, .12, .45, 0.), c, rgb(64, 38, 18)); fib = t.noise(t.scale(t.p, (900, 900, 200)), 1, 2)
    return t.bsdf(t.mix(t.math('MINIMUM', t.corner * .6, .7), c, rgb(28, 18, 10)), .36, 0., t.bump(w * 2.2e-4 + fib * 2e-5), Coat_Weight=.6, Coat_Roughness=.16)
def hose_braided(t):
    a = t.node('Attribute', 'Vector', attribute_name='hose'); s, w, _ = t.xyz(a); u, v = s / .009 + w * 12, s / .009 - w * 12; odd = t.math('MODULO', t.math('FLOOR', u) + t.math('FLOOR', v) + 8000, 2.); f = t.lerp(odd, t.frac(u), t.frac(v)); g = t.lerp(odd, t.frac(v), t.frac(u)); wire = t.abs(t.sin(f * 6 * math.pi)); h = wire * .3 + t.sin(g * math.pi)
    c = t.mix(h * .5, rgb(58, 58, 60), rgb(176, 176, 174)); return t.bsdf(c, .32, .95, t.bump(h * 2.4e-4))
def braid_flat(t, lo, hi):
    a, b, _ = t.xyz(t.uv); u, v = (a + b) / .004, (a - b) / .004; h = t.abs(t.sin(u * math.pi)) * t.abs(t.sin(v * math.pi)); return t.bsdf(t.mix(h, lo, hi), .38, .95, t.bump(h * 3e-4))
def clear(t, col, rough=.05, ior=1.49, scratch=.3):
    b = t.bsdf(col, rough + t.step(t.noise(t.p, 25, 5, .7), .5, .8) * .05 * scratch, 0., None, Transmission_Weight=1., IOR=ior); s = t.node('BsdfTransparent', 0, {0: t.scale(col, .92)}); lp = t.node('LightPath').s.node; f = t.math('MAXIMUM', X(t, lp.outputs['Is Shadow Ray']), X(t, lp.outputs['Is Diffuse Ray'])); return t.blend(f, b, s)
def foil(t):
    p = t.p; h = t.cells(t.vec('ADD', p, t.scale(t.noise(p, 20, 2, out='Color'), .02)), 34) * 1.6e-3 + t.noise(p, 90, 3) * 6e-4; return t.bsdf(rgb(214, 215, 216), .2, 1., t.bump(h))
def runs(t):
    """0..1 where a run of dirt hangs below a joint, a screw or a louvre of the cover: the map that prep.py draws from the real parts"""
    a = t.node('Attribute', 'Vector', attribute_name='home'); x, y, z = t.xyz(a); c = t.node('TexImage', 0, {0: t.join((x + 6.) / 16.4, (z + .9) / 11.6, 0.)}, image=bpy.data.images['stain'], extension='CLIP').s; side = t.node('TexImage', 0, {0: t.join((y + 6.) / 16.4, (z + .9) / 11.6, 0.)}, image=bpy.data.images['stain'], extension='CLIP').s
    split = lambda q: [X(t, o) for o in t.node('SeparateColor', 0, {0: X(t, q)}).s.node.outputs]; r, g, _ = split(c); b = split(side)[2]; rear = t.step(t.abs(t.xyz(t.n)[0]), .6, .75); here = t.math('GREATER_THAN', t.vec('LENGTH', a, out=1), .01); return t.lerp(rear, t.lerp(t.math('GREATER_THAN', y, 0.), r, g), b) * here
def below_rings(t, col, rough):
    """the tower: grey runs and a little rust below every flange and platform, half a metre to four metres long"""
    x, y, z = t.xyz(t.pos); z = z + DATUM; d = None
    for r in RINGS: q = t.math('SUBTRACT', r, z); q = q + t.math('LESS_THAN', q, 0.) * 1e4; d = q if d is None else t.math('MINIMUM', d, q)
    k = t.noise(t.join(x * 13, y * 13, d + z), 1, 3, .7); w = t.noise(t.join(x * .8, y * .8, d + z), 1, 3, .6); l = t.step(k, .46, .76) * t.step(w, .25, .7) * 4. + .15; f = t.math('MAXIMUM', 1 - d / l, 0.) ** 1.3; c = t.mix(f * t.step(k, .44, .66) * .55, col, rgb(112, 110, 102)); red = t.step(t.noise(t.join(x * 9, y * 9, d + z + 7.), 1, 2, .6), .66, .74); return t.mix(f * red * .55, c, rgb(134, 84, 50)), rough
def tower_paint(t):
    p = t.p; c = t.scale(rgb(202, 205, 203), .95 + t.noise(p, .7, 5, .6) * .07 + t.rnd * .02); c, r = below_rings(t, c, .36); s = t.noise(t.scale(t.pos, (5.5, 5.5, .16)), 1, 4, .65); c = t.mix(t.step(s, .52, .80) * .14, c, rgb(128, 128, 122)); c = t.mix(t.math('MINIMUM', t.corner * .5, .7), c, DIRT); return t.bsdf(c, r - .04 + t.noise(p, 3.1, 4, .65) * .12, 0., t.bump(t.noise(p, 330, 1) * 1.4e-5 + t.noise(p, 38, 1) * 3e-5), Coat_Weight=.12, Coat_Roughness=.12)
def gelcoat(t, col, dirt=.5, streak=0.):
    p = t.p; h = t.noise(p, 2.3, 1) * 4.5e-4 + t.noise(p, 11, 1) * 4.5e-5; g, _ = weave(t, t.uv, .009); h = h + g * 8e-7; c = t.scale(col, .955 + t.noise(p, .9, 4, .6) * .05 + t.rnd * .02)
    if streak: c = t.mix(t.step(t.noise(t.scale(t.pos, (4, 4, .22)), 1, 4, .7), .5, .8) * streak, c, t.scale(col, .55))
    wet = 0.
    if streak and 'stain' in bpy.data.images: wet = runs(t); c = t.mix(wet * (.50 + t.noise(p, 3, 4) * .3), c, rgb(104, 99, 88))
    c = t.mix(t.math('MINIMUM', t.corner * dirt, .7), c, DIRT); return t.bsdf(c, wet * .22 + .20 + t.step(t.noise(p, 2.2, 5, .65), .4, .75) * .13, 0., t.bump(h), Coat_Weight=.5, Coat_Roughness=.06)
def laminate(t):
    g, odd = weave(t, t.uv, .006); p = t.p; wet = t.noise(p, 3.5, 4, .6); c = t.mix(odd, rgb(150, 152, 104), rgb(174, 172, 122)); c = t.mix(g * .5, t.scale(c, .5), c); c = t.mix(t.step(wet, .4, .7) * .5, c, rgb(186, 164, 96)); bub = t.step(t.cells(p, 420), .10, .16, 1., 0.) * t.step(t.noise(p, 20, 2), .55, .7); c = t.mix(bub * .6, c, rgb(214, 212, 190))
    c = t.mix(t.math('MINIMUM', t.corner * .5, .7), c, rgb(60, 52, 30)); return t.bsdf(c, .42, 0., t.bump(g * 1.6e-4 + t.noise(p, 30, 2) * 2e-4), Coat_Weight=.35, Coat_Roughness=.22, Subsurface_Weight=.12, Subsurface_Radius=(.004, .004, .002), Subsurface_Scale=1.)
def carbon(t):
    p = t.p; f = t.noise(t.scale(p, (1500, 1500, 5)), 1, 3, .6); b = t.noise(t.scale(p, (120, 120, .6)), 1, 3); c = t.mix(f * .6 + b * .4, rgb(14, 14, 16), rgb(58, 58, 62)); return t.bsdf(c, .36, .35, t.bump(f * 1.6e-5), Anisotropic=.6, Tangent=t.across, Coat_Weight=.2, Coat_Roughness=.25)
def foam_core(t):
    p = t.p; v = t.cells(p, 1300); b = t.step(t.frac(t.xyz(t.uv)[0] / .03), .0, .04, .35, 0.); c = t.mix(t.step(v, .1, .6), rgb(150, 122, 62), rgb(212, 186, 118)); c = t.scale(c, .9 + t.noise(p, 4, 3) * .2); c = t.mix(b, c, rgb(120, 96, 48)); return t.bsdf(c, .92, 0., t.bump(v * -2.5e-4))
def balsa(t):
    p = t.p; blk = t.cells(p, 22, 'Color', rand=.55); v = t.xyz(blk)[0]; ring_ = t.noise(t.vec('ADD', p, t.scale(blk, 3.)), 60, 2); c = t.mix(v * .6 + ring_ * .4, rgb(182, 148, 100), rgb(224, 198, 152)); return t.bsdf(c, .85, 0., t.bump(t.cells(p, 1500) * -1.5e-4))
def grease(t):
    p = t.p; n = t.noise(p, 22, 4, .6); c = t.mix(t.step(n, .35, .68), rgb(120, 66, 12), rgb(24, 14, 7)); return t.bsdf(c, .20, 0., t.bump(t.noise(p, 55, 3, .55) * 3e-3 + t.noise(t.scale(p, (400, 30, 30)), 1, 2) * 2.5e-4), Coat_Weight=1., Coat_Roughness=.05, Subsurface_Weight=.25, Subsurface_Radius=(.006, .003, .001), Subsurface_Scale=1.)
def oil(t): return t.bsdf(rgb(40, 24, 8), .06, 0., t.bump(t.noise(t.p, 12, 2) * 3e-4), Coat_Weight=1., Coat_Roughness=.02)
def rope(t):
    a = t.node('Attribute', 'Vector', attribute_name='hose'); s, w, _ = t.xyz(a); f = t.frac(s / .03 + w * 3); h = t.math('SQRT', t.sin(f * math.pi)); fib = t.noise(t.scale(t.p, 900), 1, 2); c = t.mix(h, rgb(70, 66, 58), rgb(188, 180, 160)); return t.bsdf(t.scale(c, .85 + fib * .3), .85, 0., t.bump(h * 2e-3 + fib * 2e-4), Sheen_Weight=.3)
def canvas(t, col=rgb(196, 78, 24)): g, odd = weave(t, t.uv, .0016); c = t.scale(col, .8 + t.noise(t.p, 12, 5, .7) * .4); return t.bsdf(t.mix(g, t.scale(col, .4), c), .82, 0., t.bump(g * 2.5e-4), Sheen_Weight=.4)
def wood(t):
    p = t.p; n = t.vec('ADD', t.scale(p, (1, 1, .06)), t.scale(t.noise(p, 1.3, 2, out='Color'), .05)); g = t.noise(n, 55, 5, .7); f = t.noise(t.scale(p, (700, 700, 9)), 1, 3); c = t.mix(g, rgb(92, 70, 48), rgb(164, 134, 96)); c = t.mix(f * .5, c, rgb(98, 88, 76)); return t.bsdf(t.mix(t.math('MINIMUM', t.corner, .7) * .6, c, DIRT), .8, 0., t.bump(g * 5e-4 + f * 3e-4))
def rock(t): p = t.p; n = t.noise(p, 3.5, 8, .65); c = t.mix(n, rgb(58, 60, 58), rgb(134, 132, 122)); return t.bsdf(t.mix(t.step(t.noise(p, 1.4, 5), .5, .7) * .5, c, rgb(56, 64, 42)), .85, 0., t.bump(n * .06 + t.noise(p, 40, 4) * 4e-3))
def sand(t): p = t.p; x, y, z = t.xyz(p); r = t.sin((x + t.noise(p, 1.1, 3) * 1.2) * 34); return t.bsdf(t.scale(rgb(150, 136, 106), .7 + t.noise(p, .4, 6, .65) * .6), .9, 0., t.bump(r * 9e-3 + t.noise(p, 300, 3) * 1e-3 + t.noise(p, 2, 4) * .05))
def marine_growth(t): p = t.p; n = t.noise(p, 16, 6, .7); v = t.cells(p, 38); c = t.mix(t.step(n, .35, .65), rgb(24, 26, 16), rgb(70, 74, 34)); c = t.mix(t.step(t.noise(p, 5, 3), .55, .7) * .7, c, rgb(52, 42, 38)); return t.bsdf(c, .5, 0., t.bump(v * -.016 + n * .012), Coat_Weight=.4, Coat_Roughness=.2)
def alu_pleat(t): p = t.p; return t.bsdf(t.scale(rgb(216, 210, 192), .8 + t.noise(p, 9, 4) * .3), .9, 0., t.bump(t.abs(t.frac(t.xyz(t.uv)[0] / .008) - .5) * 6e-3))
LAMP = 105.      # a real batten is fifty to a hundred times as bright as the wall behind it
def lamp(t, col, power, cover=.5):
    """a lit cover: brighter where one looks straight in, so that it reads as a lamp and not as a white hole"""
    f = t.dot(t.n, X(t, t._geo.outputs['Incoming'])); e = t.node('Emission', 0, {0: col, 1: t.step(t.abs(f), 0., 1., power * cover, power)}); return e
def screen(t):
    g = t.node('TexCoord', 'Generated'); x, y, z = t.xyz(g); row = t.math('FLOOR', y * 14); v = t.node('TexWhiteNoise', 'Value', {'Vector': t.join(t.math('FLOOR', z * 26), row, t.rnd * 90)}, noise_dimensions='3D'); on = t.math('GREATER_THAN', v, .62) * t.math('LESS_THAN', t.abs(t.frac(y * 14) - .5), .28) * t.math('LESS_THAN', t.abs(z - .5), .43); c = t.mix(on, rgb(12, 26, 36), rgb(150, 205, 220)); return t.bsdf(rgb(8, 10, 12), .1, 0., None, Emission_Color=c, Emission_Strength=1.6)
def label(t, col, ink=rgb(24, 24, 24), rows=7, metal_=0., rough=.38):
    """a sticker: a border, a block and rows of small print. Generated coordinates: y across, z along"""
    g = t.node('TexCoord', 'Generated'); x, y, z = t.xyz(g); a, b = t.abs(z - .5), t.abs(y - .5); rim = t.math('GREATER_THAN', t.math('MAXIMUM', a, b), .455) * t.math('LESS_THAN', t.math('MAXIMUM', a, b), .48); r = t.math('FLOOR', y * rows); w = t.node('TexWhiteNoise', 'Value', {'Vector': t.join(t.math('FLOOR', z * 46), r, t.rnd * 77)}); txt = t.math('GREATER_THAN', w, .28) * t.math('LESS_THAN', t.abs(t.frac(y * rows) - .5), .24) * t.math('LESS_THAN', b, .40) * t.math('GREATER_THAN', z, .36) * t.math('LESS_THAN', z, .9)
    blk = t.math('LESS_THAN', t.abs(z - .2), .10) * t.math('LESS_THAN', b, .3); i = t.math('MAXIMUM', rim, t.math('MAXIMUM', txt, blk)); face = t.step(t.abs(t.xyz(t.n0)[0]), .7, .9); c = t.mix(i * face * .92, col, ink); c = t.mix(t.math('MINIMUM', t.corner * .4, .5), c, DIRT); return t.bsdf(c, rough, metal_, t.bump(i * -4e-5) if metal_ else None, Coat_Weight=.2)
def sand_cast(t, col):
    """two coats of paint over the skin the sand left: grain one can feel, shallow dents, runs of paint and of bolt oil on the upright faces"""
    p = t.p; grain = t.noise(p, 210, 3, .75); lump = t.noise(p, 26, 4, .6); dent = t.noise(p, 5.5, 2, .5); pit = t.step(t.cells(p, 95), .03, .30) * t.step(t.noise(p, 14, 2), .48, .62)
    x, y, z = t.xyz(t.pos); side = t.step(t.abs(t.up), .30, .75, 1., 0.); q = t.join(x * 16., y * 16., z * .8); run = t.step(t.noise(q, 1, 2, .55), .635, .69) * side; oil = t.step(t.noise(t.join(x * 7. + 9., y * 7., z * .45), 1, 4, .62), .635, .75) * side
    h = grain * 5e-4 + lump * 2.4e-3 + dent * 5e-3 + pit * 5e-4 + run * 1.1e-3; c = t.scale(col, .90 + t.noise(p, 1.3, 4) * .12 + run * .05); c = t.mix((1 - t.step(grain, .30, .55)) * .22, c, t.scale(col, .55)); c = t.mix(oil * .6, c, rgb(92, 78, 58)); d = t.math('MINIMUM', t.corner * (.5 + lump) * 1.1, .75); c = t.mix(d, c, DIRT); r = .40 + grain * .16 - run * .12 - oil * .10; c, r = t.used(c, r, .8)
    return t.bsdf(c, r, 0., t.bump(h, None, t.lerp(t.near, .8, 1.)), Coat_Weight=.08, Coat_Roughness=.2)


def cut(t, f0, rough=.27, grain=0., metal_=1.):
    """the clean face of a section: one light pass of a big cutter"""
    a, b, _ = t.xyz(t.uv); u = t.arcs; n2 = t.line(u, 60, 4, .75); lane = t.node('TexWhiteNoise', 'Value', {'W': t.math('FLOOR', b / .17 + t.rnd)}, noise_dimensions='1D'); c = t.scale(f0, .74 + n2 * .20 + lane * .10 + t.rnd * .20)          # every pass of the cutter and every part a tone of its own, so that neighbours part
    if grain: c = t.mix(t.step(t.cells(t.p, 900), .1, .22, 1., 0.) * grain, c, rgb(60, 60, 60))
    e = t.step(1 - t.dot(t.bev, t.n), .02, .2); c = t.mix(e * .4, c, rgb(235, 235, 233)); m_ = metal_
    if RIM and metal_ and f0[0] < .75: b = t.node('Bevel', 0, {'Radius': RIM}, samples=8); q = t.step(1 - t.dot(b, t.n), .004, .05); c = t.mix(q, t.scale(c, .80), rgb(150, 38, 20)); m_ = metal_ * (1 - q); rough = t.lerp(q, rough, .55)
    return t.bsdf(c, rough + (t.line(u, 21, 3) - .5) * .06, m_, t.bump(t.line(u, 900, 2) * 3e-6 + n2 * 5e-6, None, t.near), Anisotropic=.35, Tangent=t.across)


WHITE, G35, G40, G16, YEL, ORA, RED, BLU, GRN = rgb(226, 229, 227), rgb(196, 201, 198), rgb(150, 155, 158), rgb(52, 57, 61), rgb(236, 172, 10), rgb(206, 78, 14), rgb(168, 30, 20), rgb(22, 42, 82), rgb(34, 112, 82)
MAT = {
 'cast_paint_white': lambda t: paint(t, rgb(208, 208, 202), .36, 1.4, .35, .6, cast=1.), 'cast_paint_hub': lambda t: sand_cast(t, rgb(202, 202, 195)), 'cap_grey': lambda t: t.bsdf(t.mix(t.step(t.noise(t.p, 40, 4), .45, .75) * .5, t.scale(rgb(104, 108, 110), .82 + t.rnd * .36), DIRT), .46 + t.noise(t.p, 60, 3) * .15, 0., t.n), 'cast_paint_grey': lambda t: paint(t, rgb(178, 182, 180), .38, 1.4, .4, .6, cast=1.), 'cast_raw': lambda t: metal(t, rgb(84, 78, 72), .56, grain=4., smear=.2, patches=.7, dark=rgb(58, 40, 30), tone=.2),
 'machined': lambda t: metal(t, rgb(186, 187, 186), .27, lay=1., aniso=.55, wear=.4, bright=rgb(220, 220, 218)), 'ground': lambda t: metal(t, rgb(196, 198, 200), .23, lay=.10, aniso=.55, smear=.03, oil=.45, tone=.025, grime=.35), 'turned': lambda t: metal(t, rgb(176, 177, 176), .30, lay=1.8, aniso=.6, oil=.10, rings=.30, smear=.05),
 'steel_plate': lambda t: metal(t, rgb(104, 110, 118), .42, grain=.5, smear=.2, patches=.55, dark=rgb(74, 74, 78), wear=.7, stretch=.5, tone=.14), 'steel_hot': steel_hot, 'steel_worn': steel_worn, 'galvanised': galvanised, 'stainless': lambda t: metal(t, rgb(186, 185, 182), .36, grain=.25, smear=.12, patches=.15, dark=rgb(150, 146, 138), stretch=.5),
 'bolt_black': lambda t: metal(t, rgb(66, 65, 63), .50, grain=.3, oil=.12, wear=.8, bright=rgb(150, 148, 144), tone=.18), 'bolt_zinc': lambda t: metal(t, rgb(132, 135, 138), .56, grain=.6, smear=.12, wear=.3, tone=.10), 'weld': weld, 'rust': rust, 'primer_red': lambda t: paint(t, rgb(112, 46, 34), .7, .6, .5),
 'paint_white': lambda t: paint(t, WHITE, .30, wear=.4), 'paint_tower': tower_paint, 'paint_grey': lambda t: paint(t, G40, .36), 'paint_dark': lambda t: paint(t, G16, .38), 'paint_yellow': lambda t: paint(t, YEL, .34, wear=.7), 'paint_orange': lambda t: paint(t, ORA, .34, wear=.6), 'paint_red': lambda t: paint(t, RED, .34), 'paint_blue': lambda t: paint(t, BLU, .28, wear=.4), 'paint_green': lambda t: paint(t, GRN, .36),
 'paint_deck': lambda t: metal_deck(t), 'antifouling': lambda t: paint(t, rgb(96, 38, 32), .75, 2., 0., .3, streak=.4), 'marking_red': lambda t: plain(t, rgb(190, 34, 22), .45), 'marking_white': lambda t: plain(t, rgb(226, 226, 220), .55),
 'copper': lambda t: metal(t, (.88, .50, .36, 1), .27, stretch=.6, patches=.5, dark=rgb(112, 58, 38), smear=.14), 'copper_enamel': lambda t: metal(t, rgb(120, 46, 26), .30, oil=.8, stretch=.4, tone=.16), 'copper_tinned': lambda t: braid_flat(t, rgb(80, 78, 74), rgb(204, 202, 196)), 'brass': lambda t: metal(t, (.80, .60, .27, 1), .26, lay=.6, aniso=.3, patches=.3, dark=rgb(120, 88, 44)), 'bronze': lambda t: metal(t, (.62, .40, .20, 1), .28, lay=.9, aniso=.45, patches=.35, dark=rgb(98, 64, 36)), 'aluminium': lambda t: metal(t, rgb(206, 208, 210), .30, lay=1., aniso=.5), 'alu_fin': lambda t: metal(t, rgb(196, 199, 202), .38, stretch=.3), 'alu_tread': alu_tread,
 'lamination': lamination, 'magnet': lambda t: metal(t, rgb(188, 182, 170), .20, grain=.12, smear=.12, wear=.2, tone=.10), 'mica_tape': mica_tape, 'resin': lambda t: plain(t, rgb(132, 66, 16), .16, .2, Coat_Weight=.6, Coat_Roughness=.05, Subsurface_Weight=.3, Subsurface_Radius=(.012, .005, .001), Subsurface_Scale=1.), 'busbar_red': lambda t: plain(t, rgb(148, 24, 18), .32, .5), 'porcelain': lambda t: plain(t, rgb(74, 30, 16), .08, .1, Coat_Weight=1., Coat_Roughness=.03), 'silicone_grey': lambda t: plain(t, rgb(128, 132, 136), .5, .3),
 'rubber': lambda t: plain(t, rgb(30, 30, 31), .58, 1.2, bloom=.18), 'hose_black': lambda t: jacket(t, rgb(24, 24, 25), .40, 1.), 'hose_braided': hose_braided, 'cable_black': lambda t: jacket(t, rgb(27, 27, 29), .46, .7), 'cable_grey': lambda t: jacket(t, rgb(128, 131, 134), .46, .5), 'cable_orange': lambda t: jacket(t, rgb(200, 88, 26), .44, .5), 'cable_blue': lambda t: jacket(t, rgb(34, 72, 124), .44, .5), 'cable_red': lambda t: jacket(t, rgb(146, 28, 22), .42, .7),
 'plastic_black': lambda t: plain(t, rgb(28, 28, 30), .42, 1.), 'plastic_white': lambda t: plain(t, rgb(222, 222, 216), .38, .6), 'plastic_grey': lambda t: plain(t, rgb(146, 150, 152), .42, .8), 'plastic_red': lambda t: plain(t, rgb(178, 24, 18), .28, .3), 'plastic_yellow': lambda t: plain(t, rgb(230, 176, 22), .36, .6), 'plastic_blue': lambda t: plain(t, rgb(24, 66, 128), .36, .6),
 'polycarbonate': lambda t: clear(t, rgb(236, 242, 244)), 'glass': lambda t: clear(t, rgb(240, 247, 245), .01, 1.5, .1), 'insulation': lambda t: plain(t, rgb(33, 33, 34), .82, 5., bloom=.25), 'foil': foil, 'filter_paper': alu_pleat,
 'gelcoat': lambda t: gelcoat(t, rgb(226, 231, 232), streak=.14), 'gelcoat_red': lambda t: gelcoat(t, rgb(158, 26, 22)), 'laminate': laminate, 'carbon': carbon, 'foam_core': foam_core, 'balsa': balsa, 'adhesive': lambda t: plain(t, rgb(124, 140, 118), .5, 1.5), 'edge_tape': lambda t: plain(t, rgb(206, 210, 208), .34, .2, Coat_Weight=.3),
 'lamp': lambda t: lamp(t, (1., .90, .76, 1), LAMP), 'lamp_red': lambda t: lamp(t, (1., .05, .03, 1), 9.), 'lamp_green': lambda t: lamp(t, (.08, 1., .30, 1), 5.), 'screen': screen, 'label_white': lambda t: label(t, rgb(224, 224, 218)), 'label_yellow': lambda t: label(t, rgb(236, 184, 20), rows=5), 'data_plate': lambda t: label(t, rgb(178, 178, 174), rgb(40, 40, 42), 9, 1., .34),
 'grease': grease, 'oil': oil, 'rope': rope, 'canvas': canvas, 'wood': wood, 'rock': rock, 'sand': sand, 'marine_growth': marine_growth, 'zinc_anode': lambda t: metal(t, rgb(142, 144, 142), .62, grain=5., smear=.2, tone=.2),
 # not in the kit: faces of a section, and the same part in other company
 'cabinet': lambda t: paint(t, rgb(186, 188, 183), .42, 2.2, .5, .7), 'steel_primed': lambda t: paint(t, rgb(112, 118, 122), .5, 1., .8, .9), 'cut_iron': lambda t: cut(t, rgb(140, 140, 136), .36, grain=.6), 'cut_steel': lambda t: cut(t, rgb(178, 181, 184), .28), 'cut_bearing': lambda t: cut(t, rgb(214, 218, 224), .19), 'cut_alu': lambda t: cut(t, rgb(214, 216, 218), .27), 'cut_copper': lambda t: cut(t, (.86, .47, .33, 1), .27), 'cut_bronze': lambda t: cut(t, (.62, .40, .20, 1), .28), 'cut_plastic': lambda t: cut(t, rgb(74, 75, 78), .5, 0., 0.), 'weld_white': lambda t: weld(t, WHITE), 'weld_tower': lambda t: weld(t, rgb(202, 205, 203)), 'weld_grey': lambda t: weld(t, G35), 'weld_yellow': lambda t: weld(t, YEL)}

def metal_deck(t):
    p = t.p; walk = t.step(t.noise(p, .9, 4, .6), .45, .7); c = t.mix(walk * .5, rgb(92, 97, 100), rgb(118, 120, 119)); g = t.noise(p, 520, 3, .7); e = t.step(t.edge * (.6 + t.noise(p, 130, 3) * .8), .4, .6); c = t.mix(e, c, STEEL); c = t.mix(t.math('MINIMUM', t.corner, .8) * .7, c, DIRT); c, _ = t.used(c, .7, 1.2, rgb(34, 30, 26)); return t.bsdf(t.scale(c, .8 + g * .4), .72, e, t.bump(g * 7e-4))
def cable_earth(t):
    a = t.node('Attribute', 'Vector', attribute_name='hose'); s, w, _ = t.xyz(a); c = t.mix(t.math('LESS_THAN', t.abs(w - .5), .16), rgb(40, 118, 52), rgb(226, 196, 32)); return t.bsdf(t.mix(t.math('MINIMUM', t.corner * .5, .6), c, DIRT), .42)
MAT['cable_earth'] = cable_earth

CASTS, PAINTS = ('cast_paint_white', 'cast_paint_hub', 'cast_paint_grey', 'cast_raw'), [k for k in MAT if k.startswith('paint_')] + ['cabinet', 'steel_primed']
SECTION = {'ground': 'cut_bearing', 'turned': 'cut_bearing', **{k: 'cut_iron' for k in CASTS}, **{k: 'cut_steel' for k in PAINTS + ['machined', 'steel_plate', 'steel_hot', 'steel_worn', 'galvanised', 'stainless', 'bolt_black', 'bolt_zinc', 'weld', 'rust', 'primer_red', 'antifouling', 'magnet', 'data_plate', 'hose_braided']}, 'copper': 'cut_copper', 'copper_enamel': 'cut_copper', 'copper_tinned': 'cut_copper', 'cable_black': 'cut_copper', 'cable_red': 'cut_copper', 'cable_orange': 'cut_copper', 'cable_earth': 'cut_copper', 'brass': 'cut_bronze', 'bronze': 'cut_bronze', 'aluminium': 'cut_alu', 'alu_fin': 'cut_alu', 'alu_tread': 'cut_alu', 'zinc_anode': 'cut_alu', 'gelcoat': 'laminate', 'gelcoat_red': 'laminate', 'edge_tape': 'laminate', 'plastic_black': 'cut_plastic'}
# What a hose or cable needs: coordinates along it. prep.py gives them to these.
ALONG = ('hose_black', 'hose_braided', 'cable_black', 'cable_grey', 'cable_orange', 'cable_blue', 'cable_red', 'cable_earth', 'rope')

CLAY = False      # plain colours for finding a camera: quick
def get(name):
    m = bpy.data.materials.get(name)
    if m: return m
    if CLAY and not name.startswith(('lamp', 'glass', 'poly')): t = Tree(name); c = CLAY.get(name, (150, 150, 150)); return t.finish(t.bsdf(rgb(*c), .45, 0., t.n))
    t = Tree(name); return t.finish(MAT[name](t))
