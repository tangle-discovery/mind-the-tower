#!/usr/bin/env python
"""Builds the nacelle: STEP per part, assembly STEP, DXF, GLB for the page, parts.csv and masses.
  python cad/nacelle/build.py [--fast] [--out DIR]     --fast skips STEP and STL"""
import sys, time, csv, argparse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
ap = argparse.ArgumentParser(); ap.add_argument('--fast', action='store_true'); ap.add_argument('--out', default=str(Path(__file__).resolve().parent)); A = ap.parse_args()
from layout import *
import drive, gen, bed, house
t0 = time.time(); R_ = Reg(); out = Path(A.out); out.mkdir(parents=True, exist_ok=True)
R_.node('nacelle', None, extras=dict(yaws_about='local z', origin='yaw axis at the tower top flange, x downwind, z up', tower_top_m=G['tower_top_m']))
R_.node('drive', 'nacelle', M_DRIVE, extras=dict(tilt_deg=L.tilt, note='local x is the shaft axis, downwind positive'))
R_.node('spin', 'drive', extras=dict(turns_about='local x', note='everything that turns with the hub; looking downwind the rotor turns clockwise, that is by a positive angle about +x'))

# parts a stranger would print, with a scale that fits a 220 mm bed
PRINT = dict(bedplate=(40, 'the elbow'), mb1_cage=(2, 'one cage segment'), mb1_roller=(2, 'one roller'), slot_wedge=(2, 'one wedge'), stator_core=(10, 'one stator segment'), stator_coil=(10, 'one coil'), yaw_pinion=(4, 'the pinion'), nose=(20, 'the nose'), main_shaft=(25, 'the shaft'), clamp_ring=(20, 'the clamp ring'))


def assembly():
    """nacelle.step in the tower top frame: every part that has a solid, placed where it sits; copies share one shape. The lamination stack and the magnet row stand in it as one solid each; their own STEP files show every packet and block"""
    from OCP.gp import gp_Trsf; kids = []; chain = {n['name']: n for n in R_.nodes}
    def world(n):
        M = np.asarray(n['M'], float); q_ = n['parent']
        while q_: M = np.asarray(chain[q_]['M'], float) @ M; q_ = chain[q_]['parent']
        return M
    done = {}
    for n in R_.nodes:
        i = n['extras'].get('part'); p = R_.parts.get(i)
        if not p or not p.get('brep') or n['name'].endswith('_window') or not p['qty']: continue
        if i not in done: done[i] = import_brep(str(ROOT / 'build/brep' / f'{i}.brep'))
        M = world(n); t = gp_Trsf(); m = M[:3, :3]; t.SetValues(*[float(x) for r_ in range(3) for x in (*m[r_], M[r_, 3] * 1e3)]); c = done[i].moved(Location(t)); c.label = n['name']; kids.append(c)
    t1 = time.time(); top = Compound(label='nacelle', children=kids); print(f'assembly put together {time.time() - t1:.0f} s', flush=True); export_step(top, str(out / 'nacelle.step'), write_pcurves=False); print(f'written {time.time() - t1:.0f} s', flush=True); b = top.bounding_box(optimal=False); print(f"nacelle.step {(out / 'nacelle.step').stat().st_size / 1e6:.1f} MB, {len(kids)} pieces of {len(done)} kinds, x {b.min.X / 1e3:.1f} to {b.max.X / 1e3:.1f} m, z {b.min.Z / 1e3:.1f} to {b.max.Z / 1e3:.1f} m")


def work(name):
    """one area in its own process: meshes and part rows come back, STEP files are written there"""
    t = time.time(); import hashlib, pickle; uses = dict(drive=['drive'], gen=['gen'], bed=['bed', 'gen'], house=['house', 'gen', 'bed'])[name]
    files = [HERE / f'{x}.py' for x in ['core', 'layout', *uses]] + [HERE / 'design.json', DERIVED, ROOT / 'analysis/nacelle/bearings/results.json', ROOT / 'analysis/nacelle/bearings/roller_load.svg', ROOT / 'analysis/nacelle/generator/results.json']
    h = hashlib.sha1(b''.join(f.read_bytes() for f in files)).hexdigest()[:14]; cf = ROOT / 'build' / f'nacelle_{name}_{h}.pkl'
    if A.fast and cf.exists(): print(f'{name:6s} unchanged, taken from build/'); return pickle.loads(cf.read_bytes())
    r = Reg(); {'drive': drive, 'gen': gen, 'bed': bed, 'house': house}[name].build(r); t1 = time.time()
    if not A.fast:
        sd = out / 'step'; sd.mkdir(exist_ok=True)
        for p in r.parts.values():
            if p['shape'] is None: continue
            sh = p['shape'] if not isinstance(p['shape'], (list, tuple, ShapeList)) else Compound(children=list(p['shape'])); export_step(sh, str(sd / f"{p['id']}.step"), write_pcurves=False); bd = ROOT / 'build/brep'; bd.mkdir(exist_ok=True, parents=True); export_brep(p.get('simple') or sh, str(bd / f"{p['id']}.brep")); p['brep'] = True
            if p['id'] in PRINT:                                                 # models to print, scaled down, millimetres
                k, what = PRINT[p['id']]; ld = out / 'stl'; ld.mkdir(exist_ok=True); export_stl(scale(sh, 1 / k), str(ld / f"{p['id']}_1to{k}.stl"), tolerance=.03, angular_tolerance=.25)
    for p in r.parts.values(): p['shape'] = p['simple'] = None
    if S == 1: [old.unlink() for old in (ROOT / 'build').glob(f'nacelle_{name}_*.pkl')]
    cf.parent.mkdir(exist_ok=True); cf.write_bytes(pickle.dumps(r))
    print(f'{name:6s} built {t1 - t:5.1f} s, step {time.time() - t1:5.1f} s', flush=True); return r


from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
with ProcessPoolExecutor(4, mp_context=mp.get_context('fork')) as ex:
    for r in ex.map(work, ('drive', 'gen', 'bed', 'house')):
        R_.parts.update(r.parts); R_.nodes += r.nodes; R_.meshes.update(r.meshes)
g = R_.glb(out / 'nacelle.glb', dict(frame='metres, z up, x downwind, origin on the yaw axis at the tower top', scale=S, rotor_diameter_m=G['rotor_diameter_m']))
print(f"glb {g['bytes'] / 1e6:.2f} MB  unique {g['unique']}  drawn {g['drawn']}  nodes {g['nodes']}")
P_ = R_.parts
empty = [f"{p['id']}: {k}" for p in P_.values() for k in ('material', 'process', 'located_by', 'held_by', 'access') if not str(p[k]).strip()]
if empty: raise SystemExit('a part has no answer for: ' + ', '.join(empty))
with open(out / 'parts.csv', 'w', newline='') as f:
    w = csv.writer(f); k = ['id', 'name', 'qty', 'mass_kg', 'material', 'process', 'located_by', 'held_by', 'access', 'reference_mass_kg', 'kind', 'note']; w.writerow(k)
    for p in P_.values(): w.writerow([p['id'], p['name'], p['qty'], f"{p['mass_kg']:.4g}", *[p[x] if p[x] is not None else '' for x in k[4:9]], '' if p['reference_mass_kg'] is None else round(p['reference_mass_kg'], 1), p['kind'], p['note']])
top = sorted(g['per_part'].items(), key=lambda x: -x[1])
print('triangles:', ', '.join(f'{k} {v}' for k, v in top[:18]))
print('masses t :', ', '.join(f"{p['id']} {p['mass_kg'] * p['qty'] / 1e3:.1f}" for p in sorted(P_.values(), key=lambda p: -p['mass_kg'] * p['qty'])[:36]))
print(f"total {R_.mass() / 1e3:.1f} t; {time.time() - t0:.0f} s")
if not A.fast: assembly()
