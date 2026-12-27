#!/usr/bin/env python
"""Counts open edges in every mesh of a GLB. Points closer than 0.02 mm count as one. python closed.py nacelle.glb"""
import sys, json, struct, numpy as np
def load(path):
    f = open(path, 'rb').read(); n = struct.unpack('<I', f[12:16])[0]; J = json.loads(f[20:20 + n]); B = f[28 + n:]
    def acc(i):
        a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; dt = {5126: '<f4', 5123: '<u2', 5125: '<u4', 5120: 'i1'}[a['componentType']]; k = {'VEC3': 3, 'SCALAR': 1}[a['type']]
        return np.frombuffer(B, dt, a['count'] * k, v['byteOffset']).reshape(a['count'], k)
    return J, acc
def open_edges(tris):
    """tris: (n, 3, 3) in metres -> number of edges not shared by exactly two (or an even number of) triangles"""
    P = tris.reshape(-1, 3); q = np.round(P / 2e-5).astype(np.int64); _, inv = np.unique(q, axis=0, return_inverse=True)
    from scipy.spatial import cKDTree
    I = inv.reshape(-1, 3); I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2])]; e = np.sort(np.vstack([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]]), 1); _, c = np.unique(e, axis=0, return_counts=True); return int((c % 2 == 1).sum())
if __name__ == '__main__':
    J, acc = load(sys.argv[1]); bad = {}
    for m in J['meshes']:
        T = np.vstack([acc(p['attributes']['POSITION'])[acc(p['indices']).reshape(-1)].reshape(-1, 3, 3) for p in m['primitives']]); n = open_edges(T.astype(float))
        if n: bad[m['name']] = n
    print(f"{len(J['meshes'])} meshes, {len(bad)} open:", bad)
