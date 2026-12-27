#!/usr/bin/env python
"""One bolt slice of a ring joint in CalculiX: two flanges in contact, one preloaded stud, shell pulled in steps. Half slice by symmetry, upper ring only: the joint plane is a mirror.
python segment.py JOINT N_ELEM_THICKNESS  (F0_pile_tp or F1_tower_base; 4 or 6) writes curve_<joint>_<design>_<n>.csv (shell pull per bolt, bolt force, stud bending), with the geometry it was run for in the first line, and prints it beside the hand curves."""
import sys, subprocess, pathlib, csv, re
from concurrent.futures import ThreadPoolExecutor
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent))
from common import *
import flange as FL
J = sys.argv[1] if len(sys.argv) > 1 else 'F1_tower_base'; nt = int(sys.argv[2]) if len(sys.argv) > 2 else 6; W = H / f'run_{J}_{DESIGN}_{nt}'; W.mkdir(exist_ok=True)
L = layout(); f = next(x for x in L['flanges'] if x['id'] == J); q = FL.seg(f); b = f['lo']['bolt']; FV = FL.held(q)
# plan of the half slice, flat (radius 5 m, slice 190 mm wide: sag 0.9 mm). x from bolt axis towards the shell, y half pitch, z up. Upper half only: the joint plane is a mirror, a rigid frictionless floor that can open.
c2 = q['c'] / 2; rh = q['dh'] / 2; rw = q['wod'] / 2; a, bi, t, tf = q['to_shell'], q['to_edge'], q['t'], q['tf']; Hs = 600.0
import gmsh
gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0); o = gmsh.model.occ
fl = o.addBox(-bi, 0, 0, bi + a + t / 2, c2, tf); sh = o.addBox(a - t / 2, 0, tf, t, c2, Hs); hole = o.addCylinder(0, 0, -1, 0, 0, tf + 2, rh); r = 16.0
pf = [o.addPoint(a - t / 2 - r, 0, tf), o.addPoint(a - t / 2, 0, tf), o.addPoint(a - t / 2, 0, tf + r)]; lf_ = [o.addLine(pf[i], pf[(i + 1) % 3]) for i in range(3)]; pr = o.extrude([(2, o.addPlaneSurface([o.addCurveLoop(lf_)]))], 0, c2, 0); fil = [e for e in pr if e[0] == 3]  # weld toe radius drawn as a 45 degree flat
fu, _ = o.fuse([(3, fl)], [(3, sh)] + fil); fu, _ = o.cut(fu, [(3, hole)])
wash = o.addCylinder(0, 0, tf, 0, 0, q['wt'] + q['m'], rw, -1, math.pi); wh = o.addCylinder(0, 0, tf - 1, 0, 0, q['wt'] + q['m'] + 2, q['d'] / 2, -1, math.pi)
o.cut([(3, wash)], [(3, wh)]); wash = [e for e in o.getEntities(3) if e not in fu]
rod = o.addCylinder(0, 0, 0, 0, 0, tf + q['wt'] + q['m'], q['d'] / 2, -1, math.pi); fr, m = o.fragment(fu, wash + [(3, rod)]); o.synchronize(); vols = gmsh.model.getEntities(3)
size = tf / nt; gmsh.option.setNumber('Mesh.MeshSizeMax', size); gmsh.option.setNumber('Mesh.MeshSizeMin', 6); gmsh.option.setNumber('Mesh.MeshSizeFromCurvature', 20)
fd = gmsh.model.mesh.field; fd.add('Box', 1); [fd.setNumber(1, k, v) for k, v in dict(VIn=size, VOut=size * 2.2, XMin=-bi, XMax=a + t, YMin=0, YMax=c2, ZMin=-1, ZMax=tf + 3 * r, Thickness=150).items()]; fd.setAsBackgroundMesh(1)
gmsh.option.setNumber('Mesh.ElementOrder', 2); gmsh.model.mesh.generate(3); gmsh.model.mesh.optimize('HighOrder') if False else None
tag, xyz, _ = gmsh.model.mesh.getNodes(); X = np.zeros((int(max(tag)) + 1, 3)); X[tag.astype(int)] = xyz.reshape(-1, 3); vol = {}
for d_, v in vols: _, et, en = gmsh.model.mesh.getElements(3, v); vol[v] = (et[0], en[0].reshape(-1, 10)); 
com = {v: o.getCenterOfMass(3, v) for _, v in vols}; mass = {v: o.getMass(3, v) for _, v in vols}; gmsh.finalize()
rodv = [v for v in vol if abs(com[v][0]) < 2 and abs(mass[v] - math.pi / 8 * q['d'] ** 2 * (tf + q['wt'] + q['m'])) < 1e-2 * mass[v]] or [min(vol, key=lambda v: abs(com[v][0]))]
perm = [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]; els = np.vstack([vol[v][1][:, perm] for v in vol]).astype(int); eid = np.concatenate([vol[v][0] for v in vol]).astype(int); isrod = np.concatenate([[v in rodv] * len(vol[v][0]) for v in vol])
rn = np.unique(els[isrod]); on = lambda n, ax, val: n[abs(X[n, ax] - val) < 1e-4]; alln = np.unique(els); body = np.unique(els[~isrod]); foot = on(body, 2, 0); top = on(alln, 2, tf + Hs); sym = np.unique(np.concatenate([on(alln, 1, 0), on(alln, 1, c2)])); rod0 = on(rn, 2, 0)
Er = 205e3 * q['As'] / (math.pi / 4 * q['d'] ** 2) if False else 205e3
def sf(nodes, sel):  # element faces lying on a plane
    S = set(nodes.tolist()); out = []; faces = {1: (0, 1, 2), 2: (0, 3, 1), 3: (1, 3, 2), 4: (2, 3, 0)}
    for e, nn in zip(eid[sel], els[sel]):
        for k, fc in faces.items():
            if all(nn[i] in S for i in fc): out.append((e, k))
    return out
top_f = sf(top, ~isrod); foot_f = sf(foot, ~isrod); nmax = int(alln.max()); emax = int(eid.max())
# floor: spring-only contact by gap elements is fussy; use a stiff thin rigid plate of C3D8 as master
zp = -20.0; pl = [(-bi - 30, -20, 0), (a + t, -20, 0), (a + t, c2 + 20, 0), (-bi - 30, c2 + 20, 0)]; floor = [(nmax + i + 1, *p[:2], z) for i, (p, z) in enumerate([(p, zp) for p in pl] + [(p, 0.0) for p in pl])]
nl = lambda s_: '\n'.join(', '.join(str(int(v)) for v in s_[i:i + 12]) for i in range(0, len(s_), 12)); steps = [0, .15, .3, .45, .6, .75, .9, 1.05]
ZII = 1.05 * FL.strength(q)[0]; area = t * c2; ref = nmax + 20
inp = ['*NODE, NSET=NALL'] + [f'{n}, {X[n, 0]:.6f}, {X[n, 1]:.6f}, {X[n, 2]:.6f}' for n in alln] + [f'{n}, {x}, {y}, {z}' for n, x, y, z in floor] + ['*ELEMENT, TYPE=C3D10, ELSET=BODY'] + [f"{e}, {', '.join(map(str, nn))}" for e, nn in zip(eid[~isrod], els[~isrod])] + ['*ELEMENT, TYPE=C3D10, ELSET=ROD'] + [f"{e}, {', '.join(map(str, nn))}" for e, nn in zip(eid[isrod], els[isrod])] + ['*ELEMENT, TYPE=C3D8, ELSET=FLOOR', f"{emax + 1}, {', '.join(str(p[0]) for p in floor)}",
 '*NSET, NSET=ROD0', nl(rod0), '*NSET, NSET=SYM', nl(sym), '*NSET, NSET=TOP', nl(top), '*NSET, NSET=FLOORN', nl([p[0] for p in floor]), '*MATERIAL, NAME=STEEL', '*ELASTIC', '205000., 0.3', '*SOLID SECTION, ELSET=BODY, MATERIAL=STEEL', '', '*SOLID SECTION, ELSET=ROD, MATERIAL=STEEL', '', '*SOLID SECTION, ELSET=FLOOR, MATERIAL=STEEL', '',
 '*SURFACE, NAME=FOOT'] + [f'{e}, S{k}' for e, k in foot_f] + ['*SURFACE, NAME=PLATE', f'{emax + 1}, S2', '*SURFACE INTERACTION, NAME=INT', '*SURFACE BEHAVIOR, PRESSURE-OVERCLOSURE=LINEAR', '5.e5, 1.e-3, 0.', '*CONTACT PAIR, INTERACTION=INT, TYPE=SURFACE TO SURFACE', 'FOOT, PLATE', '*BOUNDARY', 'SYM, 2, 2', 'FLOORN, 1, 3', 'TOP, 1, 1']
# preload: pull the cut face of the stud down through the mirror plane until it carries FV with no shell load; the size of that pull comes from two trial steps
def deck(u0, loads): 
    s_ = list(inp)
    for i, p in enumerate(loads): s_ += ['*STEP, NLGEOM=NO, INC=60', '*STATIC', '1., 1., 1e-4, 1.', '*BOUNDARY', f'ROD0, 3, 3, {-u0:.6f}', '*BOUNDARY', 'ROD0, 1, 1, 0.', '*DLOAD'] + [f'{e}, P{k}, {-p / area:.6f}' for e, k in top_f] + ['*NODE PRINT, NSET=ROD0, TOTALS=YES', 'RF', '*NODE PRINT, NSET=TOP', 'U', '*END STEP']
    return '\n'.join(s_) + '\n'
BEND = {}
def run(name, u0, loads):
    new = deck(u0, loads); old = W / f'{name}.inp'; done = old.exists() and old.read_text() == new and 'total force' in ((W / f'{name}.dat').read_text() if (W / f'{name}.dat').exists() else ''); old.write_text(new); r = None if done else subprocess.run(['ccx', name], cwd=W, capture_output=True, text=True, timeout=1500); t_ = (W / f'{name}.dat').read_text(); v = [float(x.split()[2]) for x in re.findall(r'total force.*?ROD0.*?\n\s*\n([^\n]+)', t_)]
    if v and len(loads) == 1: v = v[-1:]  # the solver may add a tiny closing increment
    if len(v) != len(loads): print(name, len(v), r.stdout[-400:]); raise SystemExit('segment: solver stopped early')
    blk = re.findall(r'forces \(fx,fy,fz\) for set ROD0 and time[^\n]*\n\s*\n((?:\s*\d+\s+[-\d.E+]+\s+[-\d.E+]+\s+[-\d.E+]+\n)+)', t_)[-1]; M = sum(-2 * float(l.split()[3]) * X[int(l.split()[0]), 0] for l in blk.strip().split('\n')); BEND[name] = M  # N mm about the stud axis, whole stud
    return [-2 * x for x in v]
if __name__ == '__main__':
    import time; T = time.time(); u = .30; k = run('trial', u, [0.0])[0] / u; u = FV / k; ex = ThreadPoolExecutor(3); Fb = [v[0] for v in ex.map(lambda i: run(f'pull{i}', u, [steps[i] * ZII / 2]), range(len(steps)))]  # no friction, so each load stands alone and runs by itself
    Z = np.array(steps) * ZII; old = FL.scurve(q, FV, Z)[0]; Fn, Mn = FL.seidel(q, FV, 0.0, 0, 30); new = Fn(Z)
    with open(H / f'curve_{J}_{DESIGN}_{nt}.csv', 'w', newline='') as fh:
        fh.write('#' + json.dumps({k: round(float(q[k]), 3) for k in ('d', 't', 'to_shell', 'to_edge', 'tf', 'c')} | dict(preload_kN=round(Fb[0] / 1e3, 1), elements=len(els), nodes=len(alln))) + '\n'); w = csv.writer(fh); w.writerow(['shell_pull_kN', 'bolt_fe_kN', 'stud_bending_fe_kNm']); w.writerows([[round(x / 1e3, 1), round(y / 1e3, 1), round(BEND[f'pull{i}'] / 1e6, 3)] for i, (x, y) in enumerate(zip(Z, Fb))])
    print(f'{J} {len(els)} elements, {len(alln)} nodes, {time.time() - T:.0f} s; preload {Fb[0] / 1e3:.0f} kN wanted {FV / 1e3:.0f}'); [print(f'pull {x / 1e3:7.0f} kN  extra bolt force: solver {(y - Fb[0]) / 1e3:6.0f}  Seidel {(n_ - FV) / 1e3:6.0f}  2005 {(o_ - FV) / 1e3:6.0f} kN; stud bending solver {BEND[f"pull{i}"] / 1e6:6.3f}, Seidel {float(Mn(x)) / 1e6:6.3f} kNm') for i, (x, y, n_, o_) in enumerate(zip(Z, Fb, new, old))]
