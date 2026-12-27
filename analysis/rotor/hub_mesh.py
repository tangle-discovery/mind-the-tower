"""Mesh one sixth of the hub with its share of bearing ring and shaft stub, then mirror and turn it: every seam matches by construction.
usage: hub_mesh.py WALL WEB SIZE_mm TAG     writes ~/fe/hm_TAG.npz (nodes, second order tetrahedra, material, loaded faces)
"""
import sys, json, math, time, os
from pathlib import Path
R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R / 'cad/rotor'))
import numpy as np, gmsh, build123d as bd
from params import *
import hub as H, bearing as Bg
from lib import *
wall, web, h, tag = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]; W = Path.home() / 'fe'; W.mkdir(exist_ok=True); T0 = time.time(); say = lambda *a: print(f'{time.time() - T0:6.1f}', *a, flush=True)
import hashlib; key = hashlib.md5(((R / 'cad/rotor/hub.py').read_text() + str((wall, web)) + json.dumps({k: v for k, v in summary().items() if k in (R / 'cad/rotor/hub.py').read_text()}, sort_keys=True)).encode()).hexdigest()[:10]; f = str(W / f'third_{key}.step'); jf = Path(f + '.json')
LIGHT = json.loads(os.environ.get('LIGHT', '{}'))                          # {"pad": 35, "floor": 14}: the reference's own sphere instead of our casting
if LIGHT: f = str(W / f'light_{tag}.step'); jf = Path(f + '.json')
if not jf.exists(): third, info = H.light(wall, **LIGHT) if LIGHT else H.build(wall, web, only_third=True); bd.export_step(third, f); jf.write_text(json.dumps(dict(mass=3 * third.volume * 7.1e-9, info=info)))
mass, info = json.loads(jf.read_text()).values(); say('third', round(mass, 1), 't', info)
gmsh.initialize(); G_ = gmsh.option.setNumber; G_('General.Terminal', 0); G_('General.NumThreads', int(os.environ.get('NT', '4'))); O = gmsh.model.occ
iron = [q for q in O.importShapes(f) if q[0] == 3]; iron, _ = O.intersect(iron, [(3, O.addBox(-9e3 * s, 0, -9e3 * s, 18e3 * s, 9e3 * s, 18e3 * s))]); z = lambda q: root_R + q
_, Rk = H.blade_plane(0)
def rev(pr, axis, a0, a1, tf=None):
    if axis == 'z': p = [O.addPoint(r, 0, q) for r, q in pr]
    else: p = [O.addPoint(q, r * math.sin(a0), r * math.cos(a0)) for r, q in pr]
    l = [O.addLine(p[i], p[(i + 1) % len(p)]) for i in range(len(p))]; s_ = O.addPlaneSurface([O.addCurveLoop(l)])
    if axis == 'z': out = [q for q in O.revolve([(2, s_)], 0, 0, 0, 0, 0, 1, math.pi) if q[0] == 3]
    else: out = [q for q in O.revolve([(2, s_)], 0, 0, 0, 1, 0, 0, a1 - a0) if q[0] == 3]
    return out
pr = [(out_ri, z(Bg.zb)), (out_od / 2, z(Bg.zb)), (out_od / 2, z(Bg.zt)), (out_ri, z(Bg.zt)), (out_ri, z(Bg.z1)), (out_body_ri, z(Bg.z1)), (out_body_ri, z(Bg.z4)), (out_ri, z(Bg.z4))]
rg = rev(pr, 'z', 0, 0); O.rotate(rg, 0, 0, 0, 0, 1, 0, -cone)
r_f, ro, ri, tf = 2390 * s, 1960 * s, 1840 * s, 200 * s                     # the shaft of cad/nacelle/drive.py: flange 4780 across and 200 thick, a cone into a barrel of 3920 outside and 3680 at the bearing seat. Before 04:50 a stub of 3600 stood here, which bent the hub flange more than the real shaft does
st = rev([(ri, flange_x), (r_f, flange_x), (r_f, flange_x + tf), (ro + 150 * s, flange_x + tf), (ro, flange_x + tf + 150 * s), (ro, flange_x + 1000 * s), (ri, flange_x + 1000 * s)], 'x', math.pi / 3, 2 * math.pi / 3)
O.rotate(st, 0, 0, 0, 1, 0, 0, 0); A = iron + rg + st; _, mp = O.fragment(A[:1], A[1:]); O.synchronize(); say('joined')
vols = {'iron': [q[1] for q in mp[0]], 'steel': [q[1] for m in mp[1:] for q in m]}
G_('Mesh.MeshSizeMax', h); G_('Mesh.MeshSizeMin', h * .3 if LIGHT else h * .22); G_('Mesh.MeshSizeFromCurvature', 14); G_('Mesh.MeshSizeExtendFromBoundary', 1); G_('Mesh.Algorithm', 6); G_('Mesh.Algorithm3D', int(os.environ.get('ALG', '10')))
gmsh.model.mesh.generate(3); G_('Mesh.SecondOrderLinear', 1); gmsh.model.mesh.setOrder(2); say('meshed')
tg, xyz, _ = gmsh.model.mesh.getNodes(); X = xyz.reshape(-1, 3); ix = np.zeros(int(tg.max()) + 1, int); ix[tg.astype(int)] = np.arange(len(tg)); T, mat = [], []
for i, k in enumerate(('iron', 'steel')):
    for v in vols[k]: _, _, en = gmsh.model.mesh.getElements(3, v); e = ix[en[0].astype(int).reshape(-1, 10)]; T.append(e); mat += [i] * len(e)
T, mat = np.vstack(T), np.array(mat); u = np.unique(T); re_ = np.full(len(X), -1); re_[u] = np.arange(len(u)); X, T = X[u], re_[T]
# six copies: the piece and its mirror image, each turned to the three blades
c120, s120 = math.cos(2 * math.pi / 3), math.sin(2 * math.pi / 3); tw = np.array([[1, 0, 0], [0, c120, -s120], [0, s120, c120]]); X[np.abs(X[:, 1]) < 1e-4, 1] = 0; mir = X * [1, -1, 1]; Tm = T[:, [0, 2, 1, 3, 6, 5, 4, 7, 9, 8]]
XX = np.vstack([q @ np.linalg.matrix_power(tw, k).T for k in range(3) for q in (X, mir)]); TT = np.vstack([q + (2 * k + i) * len(X) for k in range(3) for i, q in enumerate((T, Tm))]); from scipy.spatial import cKDTree; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
P_ = cKDTree(XX).query_pairs(.02, output_type='ndarray'); nc, par = connected_components(coo_matrix((np.ones(len(P_)), (P_[:, 0], P_[:, 1])), (len(XX), len(XX))), directed=False)
first = np.full(nc, -1); first[par[::-1]] = np.arange(len(XX))[::-1]; XX, TT = XX[first], par[TT]
v = np.einsum('ij,ij->i', np.cross(XX[TT[:, 1]] - XX[TT[:, 0]], XX[TT[:, 2]] - XX[TT[:, 0]]), XX[TT[:, 3]] - XX[TT[:, 0]]) / 6; bad = np.where(v <= 0)[0]
if len(bad): say('flipped or flat elements', len(bad), 'smallest', v.min(), 'at', XX[TT[bad[:6]], :].mean(1).round().tolist())
assert (v > 0).all(), 'flipped elements'
np.savez(W / f'hm_{tag}.npz', X=XX, T=TT, mat=np.tile(mat, 6)); json.dump(dict(wall=wall, web=web, size=h, mass_t=mass, nodes=len(XX), elements=len(TT), merged=int(len(P_)), info=info), open(W / f'hm_{tag}.json', 'w')); say('nodes', len(XX), 'elements', len(TT), 'merged', len(P_), 'iron check t', v[np.tile(mat, 6) == 0].sum() * 7.1e-9)
