"""Blender side of the picture maker: loads build/look/<view>.npz (made by prep.py), dresses it, lights it, renders it.

    nice -n 5 blender -b -t 3 -P machine/look/scene.py -- <view> [w=900] [s=48] [out=renders/x.png] [any key of the view, such as lens=50]
"""
import json, math, pathlib, sys, time
import bpy, numpy as np
from mathutils import Matrix, Vector
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent.parent; sys.path.insert(0, str(HERE))
import materials, sets
T0 = time.time()
def say(*a): print(f'[look {time.time() - T0:6.1f}s]', *a, flush=True)


def spread(o, M, home):
    """one solid at many places: a cloud of points that carries it, so that 100,000 pieces are 13,000 objects to Blender and still 100,000 to the picture"""
    g = bpy.data.node_groups.get('places')
    if not g:
        g = bpy.data.node_groups.new('places', 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Part', in_out='INPUT', socket_type='NodeSocketObject'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N = lambda t: g.nodes.new(t); i, q, info, r, put = N('NodeGroupInput'), N('NodeGroupOutput'), N('GeometryNodeObjectInfo'), N('GeometryNodeInputNamedAttribute'), N('GeometryNodeInstanceOnPoints')
        info.transform_space = 'ORIGINAL'; info.inputs['As Instance'].default_value = True; r.data_type = 'QUATERNION'; r.inputs['Name'].default_value = 'turn'; L = g.links.new; L(i.outputs[1], info.inputs['Object']); L(i.outputs[0], put.inputs['Points']); L(info.outputs['Geometry'], put.inputs['Instance']); L(next(x for x in r.outputs if x.enabled), put.inputs['Rotation']); L(put.outputs[0], q.inputs[0])
    m = bpy.data.meshes.new(o.name + ' places'); m.vertices.add(len(M)); m.vertices.foreach_set('co', M[:, :3, 3].astype(np.float32).ravel()); a = m.attributes.new('turn', 'QUATERNION', 'POINT'); a.data.foreach_set('value', np.array([Matrix(x[:3, :3].tolist()).to_quaternion() for x in M], np.float32).ravel()); p = bpy.data.objects.new(o.name + ' places', m); p.color = o.color; d = p.modifiers.new('places', 'NODES'); d.node_group = g; d[g.interface.items_tree['Part'].identifier] = o; home.objects.link(p)


def load(path):
    """the machine: linked meshes in metres, one collection for each subsystem"""
    z = np.load(path); info = json.loads(str(z['info'])); mesh, inst, m4 = z['mesh'], z['inst'], z['m4']; V, F, C, H = z['v'], z['f'], z['cut'], z['hose']; made = []; v0 = f0 = h0 = 0; col = {}; materials.DATUM = info.get('datum', 0.)
    if 'stain' in z and z['stain'].size:          # the runs on the cover, drawn by prep.py below its real joints and screws
        S = z['stain']; im = bpy.data.images.new('stain', S.shape[1], S.shape[0], alpha=False); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(np.concatenate([S, np.full(S.shape[:2] + (1,), 255, np.uint8)], -1).astype(np.float32).ravel() / 255); im.update(); im.pack()
    for i, (nv, nf, mat, rnd, rad, size, along) in enumerate(mesh):
        nv, nf, mat = int(nv), int(nf), info['mats'][int(mat)]; v, f, c = V[v0:v0 + nv], F[f0:f0 + nf], C[f0:f0 + nf]; v0 += nv; f0 += nf; m = bpy.data.meshes.new(f'{mat}_{i}')
        m.vertices.add(nv); m.vertices.foreach_set('co', v.ravel()); m.loops.add(nf * 3); m.loops.foreach_set('vertex_index', f.ravel()); m.polygons.add(nf); m.polygons.foreach_set('loop_start', np.arange(nf, dtype=np.int32) * 3); m.polygons.foreach_set('material_index', c.astype(np.int32)); m.update(calc_edges=True)
        m.set_sharp_from_angle(angle=math.radians(33)); m.materials.append(materials.get(mat))
        if c.any(): m.materials.append(materials.get(materials.SECTION.get(mat, mat)))
        if along: a = m.attributes.new('home' if along == 2 else 'hose', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', H[h0:h0 + nv].ravel()); h0 += nv
        made.append((m, (rad, rnd, size, 1)))
    for u in info['subs']: col[u] = bpy.data.collections.new(u)
    count = {}; first = np.r_[0, np.flatnonzero(np.diff(inst[:, 0])) + 1, len(inst)] if len(inst) else [0]
    for a, b in zip(first, first[1:]):          # the places of one solid stand together in the file
        i, k, u = inst[a]; m, c = made[i]; M = m4[a:b]; count[k] = count.get(k, 0) + 1; name = f"{info['names'][k]}.{count[k]}"; o = bpy.data.objects.new(name, m); o.color = c
        if b - a >= 6 and (np.linalg.det(M[:, :3, :3]) > 0).all(): spread(o, M, col[info['subs'][u]]); continue
        for j, x in enumerate(M): p = o if not j else bpy.data.objects.new(f'{name}.{j}', m); p.matrix_world = Matrix(x.tolist()); p.color = c; col[info['subs'][u]].objects.link(p)
    for u in col.values(): bpy.context.scene.collection.children.link(u)          # last: a linked collection is walked again for every new object
    say(f'{len(mesh)} solids, {len(inst)} pieces, {len(F):,} triangles, {len(info["mats"])} materials'); return info


def camera(at, to, lens=50, fstop=None, focus=None, shift=(0, 0), roll=0):
    """a real camera: full frame, lens in mm, places in metres. The near clip never cuts the machine"""
    c = bpy.data.cameras.new('camera'); o = bpy.data.objects.new('camera', c); bpy.context.scene.collection.objects.link(o); d = Vector(to) - Vector(at); q = d.to_track_quat('-Z', 'Y'); o.matrix_world = Matrix.Translation(at) @ q.to_matrix().to_4x4() @ Matrix.Rotation(math.radians(roll), 4, 'Z')
    c.lens, c.sensor_width, c.clip_start, c.clip_end, c.shift_x, c.shift_y = lens, 36, .02, 60000, *shift
    if fstop: c.dof.use_dof = True; c.dof.aperture_fstop = fstop; c.dof.focus_distance = (Vector(focus) - Vector(at)).dot(d.normalized()) if focus is not None else d.length; c.dof.aperture_blades = 7
    bpy.context.scene.camera = o; return o


def settings(w, h, samples, threads=3, exposure=0., look='AgX - Medium High Contrast', bounces=6):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.adaptive_min_samples = min(16, samples); c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'ACCURATE'
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces, c.volume_bounces = bounces, 3, 4, 6, 12, 0; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6; c.sample_clamp_direct = 0; c.blur_glossy = .6; c.use_light_tree = True; c.seed = 7
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100; s.render.threads_mode, s.render.threads = 'FIXED', threads; s.render.use_persistent_data = False; s.view_settings.view_transform = 'AgX'; s.view_settings.look = look; s.view_settings.exposure = exposure; s.render.film_transparent = False; s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_depth = '8'; c.filter_width = 1.3


def main():
    a = sys.argv[sys.argv.index('--') + 1:]; view = a[0]; kv = dict(x.split('=', 1) for x in a[1:] if '=' in x); kv = {k: (json.loads(v) if v[:1] in '[-0123456789' else v) for k, v in kv.items()}
    bpy.ops.wm.read_factory_settings(use_empty=True); import views; k = {**views.get(view), **kv}; w = int(k.get('w', 900)); h = int(k.get('h', w / k.get('ratio', 1.5)))
    materials.FINE = bool(k.get('fine', 1)); materials.RIM = k.get('rim', 0.); materials.FLOORS = tuple(k.get('floors', ((.62, -4.2, 9.6, 5.), (4.19, -4.2, 9.6, 5.)) if k['set'] == 'hall' else ()))          # layout.N.floor and N.deck in metres
    if k.get('clay'): import ast; col = next(q.value for q in ast.parse((HERE.parent / 'view.py').read_text()).body if isinstance(q, ast.Assign) and q.targets[0].id == 'COL'); materials.CLAY = {q.arg: ast.literal_eval(q.value) for q in col.keywords}
    info = load(ROOT / k.get('file', f'build/look/{view}.npz')); getattr(sets, k['set'])(k); say('dressed'); M = Matrix(info.get('cam') or np.eye(4).tolist()); w3 = lambda p: tuple(M @ Vector(p)) if p is not None else None
    camera(w3(k['at']), w3(k['to']), k.get('lens', 50), k.get('fstop'), w3(k.get('focus')), k.get('shift', (0, 0))); settings(w, h, int(k.get('s', 48)), int(k.get('t', 3)), k.get('exposure', 0.), k.get('look', 'AgX - Medium High Contrast'))
    out = ROOT / k.get('out', f'renders/{view}.png'); out.parent.mkdir(parents=True, exist_ok=True); sets.finish(k); bpy.context.scene.render.filepath = str(out)
    if k.get('crop'): r = bpy.context.scene.render; r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = k['crop']          # a piece of the picture: left, right, bottom, top, 0 to 1
    if k.get('blend'): bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / k['blend']), compress=True)
    bpy.ops.render.render(write_still=True); say('wrote', out)

if __name__ == '__main__': main()
