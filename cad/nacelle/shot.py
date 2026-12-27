"""Blender picture of the GLB (Cycles on the CPU).
  blender -b -noaudio -P cad/nacelle/shot.py -- nacelle.glb out.png --eye=-20,-18,12 --at=-1,0,4.5 [--hide=cover,x] [--only=a] [--samples=24] [--clip=nx,ny,nz,d] [--turn=deg]"""
import bpy, sys, math, argparse, mathutils
ap = argparse.ArgumentParser(); ap.add_argument('glb'); ap.add_argument('png'); ap.add_argument('--eye', default='-20,-18,12'); ap.add_argument('--at', default='-1,0,4.5'); ap.add_argument('--hide', default=''); ap.add_argument('--only', default=''); ap.add_argument('--samples', type=int, default=20)
ap.add_argument('--size', default='1200x800'); ap.add_argument('--lens', type=float, default=35); ap.add_argument('--turn', type=float, default=0); ap.add_argument('--clip', default=''); ap.add_argument('--lamp', default=''); ap.add_argument('--threads', type=int, default=3)
A = ap.parse_args(sys.argv[sys.argv.index('--') + 1:]); v = lambda s: tuple(map(float, s.split(',')))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=A.glb)
# the importer turns y up into z up; our file is z up already, so turn it back
root = [o for o in bpy.data.objects if o.parent is None]
for o in root: o.rotation_mode = 'XYZ'; o.matrix_world = mathutils.Matrix.Rotation(-math.pi / 2, 4, 'X') @ o.matrix_world
hide = [h for h in A.hide.split(',') if h]; only = [h for h in A.only.split(',') if h]
for o in bpy.data.objects:
    if o.type == 'MESH':
        k = o.name
        if any(k.startswith(h) for h in hide) or (only and not any(k.startswith(h) for h in only)): o.hide_render = True
if A.turn:
    o = bpy.data.objects['spin']; o.rotation_mode = 'XYZ'; o.rotation_euler.x += math.radians(A.turn)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = A.samples; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; sc.render.threads_mode = 'FIXED'; sc.render.threads = A.threads
w, h = map(int, A.size.split('x')); sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.filepath = A.png; sc.view_settings.view_transform = 'AgX'
wo = bpy.data.worlds.new('w'); sc.world = wo; wo.use_nodes = True; nt = wo.node_tree; bg = nt.nodes['Background']; sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'NISHITA'; sky.sun_elevation = math.radians(28); sky.sun_rotation = math.radians(215); sky.sun_intensity = .35; nt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .22
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; cam.lens = A.lens; cam.clip_start = .005; cam.clip_end = 500
e, a = mathutils.Vector(v(A.eye)), mathutils.Vector(v(A.at)); co.location = e; co.rotation_euler = (a - e).to_track_quat('-Z', 'Y').to_euler()
if A.lamp:
    for s in A.lamp.split('/'):
        *p, pw = v(s); L = bpy.data.lights.new('l', 'AREA'); L.energy = pw; L.size = 1.2; lo = bpy.data.objects.new('l', L); lo.location = p; sc.collection.objects.link(lo); lo.rotation_euler = (a - lo.location).to_track_quat('-Z', 'Y').to_euler()
if A.clip:
    # cut through everything: a boolean per object is slow, so a holdout by camera clip plane is replaced by a bisect
    import bmesh; *n, d = v(A.clip); n = mathutils.Vector(n)
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.hide_render: continue
        M = o.matrix_world; bb = [M @ mathutils.Vector(c) for c in o.bound_box]; s = [n.dot(c) - d for c in bb]
        if min(s) >= 0: o.hide_render = True; continue
        if max(s) <= 0: continue
        o.data = o.data.copy(); bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(M); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=n * d / n.length_squared, plane_no=n, clear_outer=True)
        bm.transform(M.inverted()); bm.to_mesh(o.data); bm.free()
bpy.ops.render.render(write_still=True)
