"""Does any part inside the hub run into another? Reads rotor.glb, takes blade 1 and the common parts, samples corners, edge middles and face middles of one part and asks how deep they lie in the other.
python cad/rotor/clash.py [depth_mm]     writes clash.json, ends with an error if something is deeper than the limit (4 mm: the page meshes are coarse, a chord of a circle cuts that much)."""
import sys, re, json, itertools
from pathlib import Path
import numpy as np, trimesh, pyvista as pv
from vtkmodules.vtkFiltersCore import vtkImplicitPolyDataDistance
from vtkmodules.util.numpy_support import numpy_to_vtk, vtk_to_numpy
HERE = Path(__file__).parent; LIM = float(sys.argv[1]) if len(sys.argv) > 1 else 4.0
# only closed bodies can be asked "how deep am I inside you"; pipes and rungs are asked how deep they lie in the others, never the other way round
WATCH = {'hub': 1, 'hub_rungs': 0, 'hub_cable_loom': 0, 'hub_cabinet': 1, 'grease_pump': 0, 'grease_lines': 0, 'pitch_drive_bracket': 0, 'pitch_gearbox': 1, 'pitch_motor': 1, 'pitch_pinion': 1, 'pitch_bearing_nut_ring': 1, 'pitch_bearing_inner': 1, 'pitch_bearing_outer_lower': 1, 'pitch_bearing_outer_upper': 1, 'stiffener_plate': 1, 'blade_hatch': 0, 'main_shaft_bolt': 1, 'hub_front_cover': 1, 'spinner_frame': 0, 'spinner_mount': 0, 'spinner': 1, 'spinner_hatch': 0}
ALLOWED = {('spinner_mount', 'spinner'): 'the rubber pad is pressed on the shell', ('spinner_mount', 'spinner_frame'): 'the shoe is clamped on the hoop', ('spinner', 'spinner'): 'panels bolted flange to flange', ('spinner_hatch', 'spinner'): 'the lid lies on the nose', ('spinner_frame', 'hub'): 'the feet stand on the casting', ('pitch_pinion', 'pitch_gearbox'): 'the pinion shaft runs in the gearbox', ('pitch_motor', 'pitch_gearbox'): 'spigot', ('pitch_drive_bracket', 'pitch_gearbox'): 'the gearbox stands through its hole in the shelf', ('main_shaft_bolt', 'hub'): 'stud in its hole; the page mesh has no holes', ('hub_rungs', 'hub'): 'rung feet are welded to studs in the wall', ('hub_cabinet', 'hub'): 'rubber feet on a curved wall', ('grease_lines', 'hub'): 'the hose ends in its drilled way', ('grease_lines', 'grease_pump'): 'hose connection', ('blade_hatch', 'stiffener_plate'): 'hinge', ('pitch_pinion', 'pitch_bearing_inner'): 'teeth in mesh', ('hub_front_cover', 'hub'): 'bolted on'}
def main():
    sc = trimesh.load(HERE / 'rotor.glb', process=False); parts = {}
    for n in sc.graph.nodes_geometry:
        T, g = sc.graph[n]; key = next((k for k in sorted(WATCH, key=len, reverse=True) if n == k or n.startswith(k + '_')), None)
        if key is None or n.startswith('hub_stud') or (re.search(r'_[23](_|$)', n) and not n.startswith(('hub_', 'main_'))): continue        # blade 1 stands for all three
        m = sc.geometry[g].copy(); m.apply_transform(T); parts.setdefault(n, (key, m))
    names = list(parts); print(len(names), 'parts watched'); box = {n: parts[n][1].bounds for n in names}; dist = {}; found = []
    def field(n):
        if n not in dist: m = parts[n][1]; m.merge_vertices(merge_norm=True, merge_tex=True); trimesh.repair.fix_normals(m, multibody=True); f = vtkImplicitPolyDataDistance(); f.SetInput(pv.wrap(trimesh.Trimesh(m.vertices, m.faces, process=False))); dist[n] = f
        return dist[n]
    for a, b in itertools.combinations(names, 2):
        ka, kb = parts[a][0], parts[b][0]
        if (box[a][0] > box[b][1]).any() or (box[b][0] > box[a][1]).any(): continue
        if (ka, kb) in ALLOWED or (kb, ka) in ALLOWED: continue
        for p, q in ((a, b), (b, a)):
            if not WATCH[parts[q][0]]: continue
            m = parts[p][1]; tri = m.vertices[m.faces]; P = np.vstack([m.vertices, tri.mean(1), *(tri[:, [i, (i + 1) % 3]].mean(1) for i in range(3))]); P = P[((P > box[q][0]) & (P < box[q][1])).all(1)]
            if not len(P): continue
            out = numpy_to_vtk(np.zeros(len(P))); field(q).FunctionValue(numpy_to_vtk(P.copy()), out); d = vtk_to_numpy(out); i = int(np.argmin(d))
            if d[i] * 1000 < -LIM: found.append(dict(part=p, runs_into=q, depth_mm=round(-1000 * float(d[i]), 1), at_m=[round(float(x), 2) for x in P[i]]))
    found.sort(key=lambda o: -o['depth_mm']); (HERE / 'clash.json').write_text(json.dumps(dict(parts=len(names), limit_mm=LIM, touching_on_purpose={' + '.join(k): w for k, w in ALLOWED.items()}, clashes=found), indent=1))
    for o in found[:40]: print(o)
    print(len(found), 'clashes')
    return len(found)
if __name__ == '__main__': raise SystemExit(1 if main() else 0)
