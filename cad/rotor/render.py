"""blender -b -P render.py -- in.glb out.png [cx cy cz  tx ty tz  lens] [only=a,b] [skip=c,d] [size=1400x1000] [spp=48]
A quick honest look at a GLB in a grey studio, Cycles on the processor."""
import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; kv = dict(q.split('=', 1) for q in a if '=' in q); n = [float(q) for q in a[2:] if '=' not in q]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
# the importer turns y-up into z-up; our file is z up already, so turn it back
roots = [o for o in bpy.context.scene.objects if o.parent is None]; e = bpy.data.objects.new('turn', None); bpy.context.scene.collection.objects.link(e)
for o in roots: o.parent = e
e.rotation_euler = (-math.pi / 2, 0, 0); bpy.context.view_layer.update()
def path(o): return (path(o.parent) if o.parent else '') + '/' + o.name
for o in list(bpy.context.scene.objects):
    if o.type != 'MESH': continue
    q = path(o)
    if ('only' in kv and not any(k in q for k in kv['only'].split(','))) or any(k in q for k in kv.get('skip', '~').split(',')): o.hide_render = True
W, H = map(int, kv.get('size', '1400x1000').split('x')); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = int(kv.get('spp', 48)); sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'AgX'; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.62, .68, .75, 1); w.node_tree.nodes['Background'].inputs[1].default_value = float(kv.get('sky', .7))
C = Vector(n[:3]) if len(n) >= 6 else Vector((-14, -12, 7)); T = Vector(n[3:6]) if len(n) >= 6 else Vector((0, 0, 0)); d = (T - C).length
cam = bpy.data.cameras.new('c'); cam.lens = n[6] if len(n) > 6 else 40; cam.clip_start = .01; co = bpy.data.objects.new('c', cam); co.location = C; co.rotation_euler = (T - C).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(co); sc.camera = co
def lamp(loc, e, size): l = bpy.data.lights.new('l', 'AREA'); l.energy = e; l.size = size; o = bpy.data.objects.new('l', l); o.location = loc; o.rotation_euler = (T - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o)
R = (C - T).normalized(); side = R.cross(Vector((0, 0, 1))).normalized()
lamp(T + (R * .8 + side * .9 + Vector((0, 0, .9))) * d, 60 * d * d, d * .5); lamp(T + (R * .5 - side * 1.1 + Vector((0, 0, .1))) * d, 16 * d * d, d * .6)
if 'inside' in kv: l = bpy.data.lights.new('p', 'POINT'); l.energy = float(kv['inside']); l.shadow_soft_size = .2; o = bpy.data.objects.new('p', l); o.location = C + Vector((0, 0, .3)); sc.collection.objects.link(o)
sc.render.filepath = a[1]; bpy.ops.render.render(write_still=True)
