#!/usr/bin/env python
"""Looks at the GLB: python render.py nacelle.glb out.png --eye x,y,z --at x,y,z [--hide a,b] [--only a,b] [--cut] [--turn deg]"""
import sys, json, struct, argparse, math
import numpy as np, pyvista as pv
ap = argparse.ArgumentParser(); ap.add_argument('glb'); ap.add_argument('png'); ap.add_argument('--eye', default='-22,-20,14'); ap.add_argument('--at', default='-1,0,4.5'); ap.add_argument('--hide', default=''); ap.add_argument('--only', default=''); ap.add_argument('--fov', type=float, default=35); ap.add_argument('--size', default='1400,900'); ap.add_argument('--clip', default='', help='nx,ny,nz,d keeps n.x < d'); A = ap.parse_args()
f = open(A.glb, 'rb').read(); n = struct.unpack('<I', f[12:16])[0]; J = json.loads(f[20:20 + n]); B = f[28 + n:]
def acc(i):
    a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; dt = {5126: '<f4', 5123: '<u2', 5125: '<u4', 5120: 'i1'}[a['componentType']]; k = {'VEC3': 3, 'SCALAR': 1}[a['type']]
    st = v.get('byteStride'); r = np.frombuffer(B, dt, a['count'] * (k if not st else st // np.dtype(dt).itemsize), v['byteOffset'] + a.get('byteOffset', 0))
    return r.reshape(a['count'], -1)[:, :k]
from scipy.spatial.transform import Rotation
G = {}; hide = [h for h in A.hide.split(',') if h]; only = [h for h in A.only.split(',') if h]
def walk(i, M):
    g = J['nodes'][i]; m = np.eye(4)
    if 'rotation' in g: m[:3, :3] = Rotation.from_quat(g['rotation']).as_matrix()
    if 'translation' in g: m[:3, 3] = g['translation']
    M = M @ m
    if 'mesh' in g:
        k = J['meshes'][g['mesh']]['name']
        if not any(k.startswith(h) or (h[0] == '*' and k.endswith(h[1:])) for h in hide) and (not only or any(k.startswith(h) for h in only)): G.setdefault(g['mesh'], []).append(M)
    for c in g.get('children', []): walk(c, M)
for r in J['scenes'][0]['nodes']: walk(r, np.eye(4))
w, h = map(int, A.size.split(',')); pl = pv.Plotter(off_screen=True, window_size=(w, h)); pl.set_background('#20262c', top='#5b6873')
by = {}
for mi, Ms in G.items():
    for p in J['meshes'][mi]['primitives']:
        V, N, I = acc(p['attributes']['POSITION']).astype(float), acc(p['attributes']['NORMAL']).astype(float) / 127, acc(p['indices']).reshape(-1, 3).astype(int)
        for M in Ms: by.setdefault(p['material'], []).append((V @ M[:3, :3].T + M[:3, 3], N @ M[:3, :3].T, I))
for m, L in by.items():
    k = np.cumsum([0] + [len(v) for v, _, _ in L]); V = np.vstack([v for v, _, _ in L]); I = np.vstack([i + a for (_, _, i), a in zip(L, k)]); pd = pv.PolyData(V, np.c_[np.full(len(I), 3), I].ravel()); pd.point_data['N'] = np.vstack([x for _, x, _ in L]); pd.point_data.active_normals_name = 'N'
    if A.clip: c = list(map(float, A.clip.split(','))); nn = np.array(c[:3]); pd = pd.clip(normal=nn, origin=nn * c[3] / (nn @ nn), invert=True)
    q = J['materials'][m]['pbrMetallicRoughness']; col = np.array(q['baseColorFactor'][:3]) ** (1 / 2.2)
    pl.add_mesh(pd, color=col, smooth_shading=True, specular=.5 * q['metallicFactor'] + .1, specular_power=8 + 40 * (1 - q['roughnessFactor']), ambient=.22, diffuse=.85, split_sharp_edges=False)
e, a = [list(map(float, x.split(','))) for x in (A.eye, A.at)]
pl.camera_position = [e, a, (0, 0, 1)]; pl.camera.view_angle = A.fov; pl.camera.clipping_range = (.05, 200); pl.enable_ssao(radius=.6) if False else None; pl.enable_anti_aliasing('ssaa'); pl.screenshot(A.png)
