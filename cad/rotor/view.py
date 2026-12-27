"""Look at parts: python view.py out.png file.step|file.glb [cut]  Several camera angles in one picture."""
import sys, numpy as np, pyvista as pv
pv.OFF_SCREEN = True
def show(items, out, views=((1, -1, .6), (-1, -1, .5), (0, -1, 0.02), (.3, .5, -1)), clip=None, size=(1700, 1250), zoom=1.25):
    p = pv.Plotter(off_screen=True, shape=(2, 2), window_size=size) if len(views) == 4 else pv.Plotter(off_screen=True, window_size=size)
    for i, v in enumerate(views):
        if len(views) == 4: p.subplot(i // 2, i % 2)
        for V, N, F, c, m, r in items:
            pd = pv.PolyData(np.asarray(V, float), np.hstack([np.full((len(F), 1), 3), F]).astype(np.int64)); pd.point_data['Normals'] = N; pd.point_data.active_normals_name = 'Normals'
            if clip: pd = pd.clip(normal=clip[0], origin=clip[1])
            if pd.n_cells: p.add_mesh(pd, color=c, smooth_shading=False, pbr=False, specular=.4 if m else .1, ambient=.25)
        p.set_background('#dfe4e8'); p.view_vector(v, (0, 0, 1) if abs(v[2]) < .9 else (0, 1, 0)); p.camera.zoom(zoom)
    p.screenshot(out); p.close()
def glb_items(path, only=None, skip=()):
    import json, struct
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); B = b[28 + n:]
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; t = {5126: '<f4', 5123: '<u2', 5125: '<u4'}[a['componentType']]; k = {'VEC3': 3, 'SCALAR': 1}[a['type']]
        return np.frombuffer(B, t, a['count'] * k, v['byteOffset']).reshape(-1, k)
    out = {}
    def walk(i, M, name):
        o = j['nodes'][i]; M = M @ (np.array(o['matrix']).reshape(4, 4).T if 'matrix' in o else np.eye(4)); nm = name + '/' + o['name']
        if 'mesh' in o and (only is None or any(q in nm for q in only)) and not any(q in nm for q in skip):
            for p in j['meshes'][o['mesh']]['primitives']:
                V = acc(p['attributes']['POSITION']) @ M[:3, :3].T + M[:3, 3]; N = acc(p['attributes']['NORMAL']) @ M[:3, :3].T; F = acc(p['indices']).reshape(-1, 3); out.setdefault(p['material'], []).append((V, N, F))
        for c in o.get('children', []): walk(c, M, nm)
    for r in j['scenes'][0]['nodes']: walk(r, np.eye(4), '')
    res = []
    for m, L in out.items():
        base = np.cumsum([0] + [len(v) for v, _, _ in L[:-1]]); q = j['materials'][m]['pbrMetallicRoughness']
        res.append((np.vstack([v for v, _, _ in L]), np.vstack([n for _, n, _ in L]), np.vstack([f + b0 for (_, _, f), b0 in zip(L, base)]).astype(np.int64), q['baseColorFactor'][:3], q['metallicFactor'], q['roughnessFactor']))
    return res
def stand(items, out, spots, size=(1700, 1250)):
    """Perspective pictures from where a person would stand: spots = [(eye, target, field of view), ...] in metres."""
    n = len(spots); sh = (1, 1) if n == 1 else (1, 2) if n == 2 else (2, 2); p = pv.Plotter(off_screen=True, shape=sh, window_size=size, lighting='none')
    for i, (e, t, fov) in enumerate(spots):
        p.subplot(i // sh[1], i % sh[1])
        for V, N, F, c, m, r in items:
            pd = pv.PolyData(np.asarray(V, float), np.hstack([np.full((len(F), 1), 3), F]).astype(np.int64)); pd.point_data['Normals'] = N; pd.point_data.active_normals_name = 'Normals'; p.add_mesh(pd, color=c, smooth_shading=True, specular=.5 if m else .12, specular_power=25, ambient=.18, diffuse=.8)
        e, t = np.array(e, float), np.array(t, float); d = t - e
        for off, k in (((0, 0, .9), .42), ((.6, .7, -.2), .16), ((-.8, -.5, .4), .14)): p.add_light(pv.Light(position=e + np.array(off), focal_point=t, intensity=k))
        p.set_background('#1b2026'); p.camera.position = e; p.camera.focal_point = t; p.camera.up = (0, 0, 1) if abs(d[2]) < .9 * np.linalg.norm(d) else (1, 0, 0); p.camera.view_angle = fov; p.camera.clipping_range = (.05, 60)
    p.screenshot(out); p.close()
if __name__ == '__main__':
    src = sys.argv[2]
    if src.endswith('.glb'): it = glb_items(src)
    else:
        import build123d as bd; from lib import mesh
        it = [(*mesh(bd.import_step(src), 8, .3), (.7, .72, .74), 0, .5)]
    show(it, sys.argv[1], clip=((0, 1, 0), (0, 0, 0)) if len(sys.argv) > 3 else None)
