"""Pictures of support.glb. blender -b -noaudio -P look_blender.py -- OUTDIR SAMPLES view [view ...]"""
import bpy, sys, math, pathlib, mathutils
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H))
from layout import layout
a = sys.argv[sys.argv.index('--') + 1:]; out = pathlib.Path(a[0]).resolve(); out.mkdir(parents=True, exist_ok=True); L = layout(); tb, tt, ro = L['tb'], L['tt'], L['od'](L['tb']) / 2; zm = L['zmud']
V = dict(damper=((5, -15, tt - 7), (0, 0, tt - 6.6), 58, ['tower_shell']), tool=((2.9, 0.2, tb + 1.15), (ro - .15, 1.35, tb + .25), 38, ['platform_door', 'ladder']), growth=((ro * 2.6, -ro * 2.9, -4), (0, 0, -4.5), 45, []), door=((1.6, -ro - 3.4, tb + 4.2), (.1, -ro, tb + 3.0), 42, []), base_out=((ro * 1.7, -ro * 3.4, tb + 5), (0, 0, tb - .5), 45, ['tower_upper']), base_in=((1.8, -9.5, tb + 5.5), (-.4, 2, tb + .4), 50, ['tower_shell', 'door_leaf', 'tower_upper', 'door_stairs', 'platform_crane', 'external_railing', 'door_frame']),
 flange=((2.6, .8, tb + 1.0), (ro - .25, 1.2, tb), 45, ['platform_door', 'ladder']), top=((-6, -8.5, tt + 2.6), (0, 0, tt - 1.6), 45, ['tower_shell']), tp=((ro * 4.6, -ro * 5.0, 11), (0, 0, 5), 45, []), mud=((ro * 4.4, ro * 5.2, zm + 13), (0, 0, zm + 2), 45, []), whole=((230, -230, 70), (0, 0, 36), 45, []), section=((0, -26, tb + 1), (0, 0, tb - 2), 40, ['tower_shell', 'tower_upper']))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=str(H / 'support.glb')); sc = bpy.context.scene
e = bpy.data.objects.new('zup', None); sc.collection.objects.link(e); e.rotation_euler = (-math.pi / 2, 0, 0)
for o in list(sc.objects):
    if o.parent is None and o is not e: o.parent = e
def flat(n, c, r=.5):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = r; return m
COL = {'tensioner_cylinder': flat('blue', (.03, .12, .42)), 'marine_growth': flat('growth', (.055, .05, .025), .95), 'F0_pile_tp_paint_marks': flat('red', (.6, .02, .02)), 'F1_tower_base_paint_marks': flat('red2', (.6, .02, .02))}
yel = bpy.data.materials.new('yellow'); yel.use_nodes = True; b = yel.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.80, .46, .02, 1); b.inputs['Roughness'].default_value = .4
for o in sc.objects:
    if o.type == 'MESH' and o.name.split('.')[0] in ('tp_shell', 'tp_skirt', 'boat_landing', 'external_railing', 'platform_crane'): o.data.materials.clear(); o.data.materials.append(yel)
for o in sc.objects:
    if o.type == 'MESH' and o.name.split('.')[0] in COL: o.data.materials.clear(); o.data.materials.append(COL[o.name.split('.')[0]])
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.62, .72, .82, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .8
su = bpy.data.lights.new('sun', 'SUN'); su.energy = 3.2; su.angle = .02; so = bpy.data.objects.new('sun', su); so.rotation_euler = (math.radians(48), 0, math.radians(35)); sc.collection.objects.link(so)
cd = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cd); sc.collection.objects.link(co); sc.camera = co; cd.clip_start = .05; cd.clip_end = 2000
pt = bpy.data.lights.new('fill', 'POINT'); po = bpy.data.objects.new('fill', pt); sc.collection.objects.link(po); pt.shadow_soft_size = .4
sc.render.engine = 'CYCLES'; sc.cycles.samples = int(a[1]); sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4; sc.render.resolution_x, sc.render.resolution_y = 900, 585; sc.render.use_persistent_data = True; sc.render.threads_mode = 'FIXED'; sc.render.threads = 2; sc.view_settings.view_transform = 'AgX'
def anc(o):
    while o: yield o.name.split('.')[0]; o = o.parent
for v in a[2:] or V:
    cam, tgt, fov, hide = V[v]; hide = set(hide)
    for o in sc.objects:
        if o.type == 'MESH': o.hide_render = bool(set(anc(o)) & hide)
    co.location = cam; co.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(cam)).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fov); inside = v in ('damper', 'tool', 'flange', 'base_in', 'section', 'top'); po.location = mathutils.Vector(cam) + mathutils.Vector((0, 0, .6)); pt.energy = 900 if inside else 0
    if v in ('flange', 'tool'): pt.energy = 160
    sc.render.filepath = str(out / f'{v}.png'); bpy.ops.render.render(write_still=True)
