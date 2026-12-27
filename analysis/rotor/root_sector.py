"""One stud pitch of the blade root joint in CalculiX: glass, bonded insert, stud, nut, plate, inner ring. Preload, then blade pull in steps until it opens.
Half a pitch by symmetry. Contact between insert end, plate and ring; everything threaded or glued is one mesh.
usage: root_sector.py SIZE_mm [tag]      writes ~/fe/root_TAG.*, prints a summary and leaves root_sector_TAG.json beside this file
"""
import sys, json, math, subprocess, os
from pathlib import Path
R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R / 'cad/rotor'))
import numpy as np, gmsh
from params import *
import bearing as Bg
h = float(sys.argv[1]); tag = sys.argv[2] if len(sys.argv) > 2 else f'h{h:g}'; W = Path.home() / 'fe'; W.mkdir(exist_ok=True)
d, n, bcd = stud_d, stud_n, in_bcd; half = math.pi / n; Lz = 2.6 * insert_len; rb = bcd / 2
gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0); gmsh.option.setNumber('General.NumThreads', 6); O = gmsh.model.occ
def ring(ri, ro, z0, z1):
    p = [O.addPoint(r, 0, z) for r, z in ((ri, z0), (ro, z0), (ro, z1), (ri, z1))]; l = [O.addLine(p[i], p[(i + 1) % 4]) for i in range(4)]; s_ = O.addPlaneSurface([O.addCurveLoop(l)])
    return [q for q in O.revolve([(2, s_)], 0, 0, 0, 0, 0, 1, half) if q[0] == 3][0]
def turn(pr):                                        # turned about the stud axis, whole, then halved by the symmetry plane
    p = [O.addPoint(rb + r, 0, z) for r, z in pr]; l = [O.addLine(p[i], p[(i + 1) % len(p)]) for i in range(len(p))]; s_ = O.addPlaneSurface([O.addCurveLoop(l)])
    return [q for q in O.revolve([(2, s_)], rb, 0, 0, 0, 0, 1, math.pi) if q[0] == 3][0]
r0 = d / 2; rs = stud_waist / 2 * d; rz = lambda z: z - root_R
zi1, zi0 = -plate_t, -plate_t - in_h - sleeve_l; zrb = -plate_t - in_h      # zi0 is the seat of the washer: ring underside, or the end of the sleeve
w_t = 5; nh = THREADS[d][3]; zth = insert_len - 20 * s; eng = stud_engage; hr = hole[d] / 2
Lam = ring(rb - root_lam / 2, rb + root_lam / 2, 0, Lz)
ins_out = [(0, 0), (insert_od / 2, 0), (insert_od / 2, insert_len * .55), (insert_od / 2 * .72, insert_len), (0, insert_len)]
Ins_full = turn(ins_out)
z_eng0 = thread_start
Bore = turn([(0, 0), (r0 + 1, 0), (r0 + 1, z_eng0), (r0, z_eng0), (r0, z_eng0 + eng), (r0 + 1, z_eng0 + eng), (r0 + 1, insert_len - 25), (0, insert_len - 25)])
Stud = turn([(0, zi0 - w_t - nh - 6), (r0, zi0 - w_t - nh - 6), (r0, zi0 - w_t + 8), (rs, zi0 - w_t + 18), (rs, z_eng0 - 12), (r0, z_eng0 - 2), (r0, z_eng0 + eng), (0, z_eng0 + eng)])
Nut = turn([(r0, zi0 - w_t - nh), (THREADS[d][2] / 2 * 1.04, zi0 - w_t - nh), (THREADS[d][2] / 2 * 1.04, zi0 - w_t), (THREADS[d][4] / 2, zi0 - w_t), (THREADS[d][4] / 2, zi0), (hr, zi0), (hr, zi0 - w_t), (r0, zi0 - w_t)])
Sl = [turn([(hr, zi0), (THREADS[d][4] / 2, zi0), (THREADS[d][4] / 2, zrb), (hr, zrb)])] if sleeve_l > 0 and not collar_w else []
Plate = ring(plate_hole_r, rb + root_lam / 2 - 5 * s, -plate_t, 0)
Body = ring(gear_root / 2, nose_ri, zrb, zi1); Nose = ring(nose_ri, nose_ro, Bg.z3, Bg.z2); 
zh_ = (zi0 if collar_w else zrb) - 1; Hole1 = turn([(0, zh_), (hr, zh_), (hr, zi1 + 1), (0, zi1 + 1)]); Hole2 = turn([(0, -plate_t - 1), (hr, -plate_t - 1), (hr, 1), (0, 1)])
Rg, _ = O.fuse([Body], [Nose] + ([ring(collar_ri, collar_ro, zi0, zrb)] if collar_w and sleeve_l else [])); Rg, _ = O.cut(Rg, [Hole1]); Pl, _ = O.cut([Plate], [Hole2]); Lm, _ = O.cut([Lam], [Ins_full], removeTool=False); In, _ = O.cut([Ins_full], [Bore])
bond = os.environ.get('BOND', '1') == '1'             # plate and ring locked by friction under the preload (checked in root_post), or free to slide
O.synchronize(); A = Lm + In + [Stud] + [Nut] + Rg + (Pl if bond else []) + Sl
_, mp = O.fragment([A[0]], A[1:]); O.synchronize()
names = ['glass', 'insert', 'stud', 'nut', 'ring'] + (['plate'] if bond else []) + (['sleeve'] if Sl else []); vol = {k: [v[1] for v in m] for k, m in zip(names, mp)}
if not bond: vol['plate'] = [Pl[0][1]]
seen = set()
for k in vol: vol[k] = [v for v in vol[k] if not (v in seen or seen.add(v))]
f = gmsh.model.mesh.field; f.add('Cylinder', 1); f.setNumber(1, 'Radius', insert_od * .62); f.setNumber(1, 'VIn', h); f.setNumber(1, 'VOut', 3.6 * h); f.setNumber(1, 'XCenter', rb); f.setNumber(1, 'ZCenter', (zi0 - 60 + insert_len + 40) / 2); f.setNumber(1, 'ZAxis', (insert_len + 100 - zi0) / 2); f.setNumber(1, 'YAxis', 0); f.setNumber(1, 'XAxis', 0); f.setAsBackgroundMesh(1)
for o in ('MeshSizeExtendFromBoundary', 'MeshSizeFromPoints', 'MeshSizeFromCurvature'): gmsh.option.setNumber('Mesh.' + o, 0)
gmsh.option.setNumber('Mesh.Algorithm3D', 10); gmsh.model.mesh.generate(3); gmsh.option.setNumber('Mesh.SecondOrderLinear', 1); gmsh.model.mesh.setOrder(2)
tg, xyz, _ = gmsh.model.mesh.getNodes(); order = np.argsort(tg); tg, X = tg[order], xyz.reshape(-1, 3)[order]; ix = {int(t): i for i, t in enumerate(tg)}
mats = {}; txt = ['*NODE, NSET=NALL'] + [f'{int(t)}, {x:.6f}, {y:.6f}, {z:.6f}' for t, (x, y, z) in zip(tg, X)]; EL = {}
perm = [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]
for k, vs in vol.items():
    txt.append(f'*ELEMENT, TYPE=C3D10, ELSET={k.upper()}'); EL[k] = []
    for v in vs:
        _, et, en = gmsh.model.mesh.getElements(3, v)
        for e, q in zip(et[0], en[0].reshape(-1, 10)[:, perm]): txt.append(f'{int(e)}, ' + ', '.join(str(int(a)) for a in q)); EL[k].append((int(e), q))
def faces(k, test):
    out = []; F = ((0, 1, 2), (0, 3, 1), (1, 3, 2), (2, 3, 0))
    for e, q in EL[k]:
        for i, t in enumerate(F):
            if all(test(X[ix[int(q[a])]]) for a in t): out.append((e, i + 1))
    return out
def surf(name, fs): txt.append(f'*SURFACE, NAME={name}, TYPE=ELEMENT'); txt.extend(f'{e}, S{i}' for e, i in fs); return len(fs)
near = lambda v: (lambda p: abs(p[2] - v) < 1e-3)
c = [surf('TOPR', faces('ring', near(zi1))), surf('BOTP', faces('plate', near(-plate_t))), surf('TOPP', faces('plate', near(0))), surf('ENDB', faces('glass', near(0)) + faces('insert', near(0))), surf('PULL', faces('glass', near(Lz))), surf('RACE', faces('ring', near(Bg.z2)))]      # the roller row pushes evenly on the raceway, so the ring may roll; FLAT=1 holds it flat, as every run before 04:10 did
used = {int(a) for k in EL for _, q in EL[k] for a in q}
sA = [t for t, p in zip(tg, X) if abs(p[1]) < 1e-3 and int(t) in used]; nb = np.array([-math.sin(half), math.cos(half), 0]); sB = [t for t, p in zip(tg, X) if abs(p @ nb) < 1e-3 and int(t) in used]
FLAT = os.environ.get('FLAT') == '1'; hold = [t for t, p in zip(tg, X) if abs(p[2] - Bg.z2) < 1e-3 and p[0] ** 2 + p[1] ** 2 > (race_mid - roller_l / 2) ** 2 and int(t) in used]
wr = lambda name, L_: txt.extend([f'*NSET, NSET={name}'] + [', '.join(str(int(q)) for q in L_[i:i + 12]) for i in range(0, len(L_), 12)])
hold = hold if FLAT else [min(hold, key=lambda q: abs(math.hypot(X[ix[int(q)]][0], X[ix[int(q)]][1]) - race_mid))]; wr('SA', sA); wr('SB', sB); wr('HOLD', hold); wr('PLR', [t for t, p in zip(tg, X) if int(t) in {int(a) for _, q in EL['plate'] for a in q} and abs(p[0] - rb) < 60 * s and abs(p[2] + plate_t / 2) < 30 * s][:1])
M = json.loads((R / 'reference/iea15.json').read_text())['materials']['glass_triax']; g_ = lambda k: M[[q for q in M if q.startswith(k)][0]]
E1, E2, E3 = g_('Young Modulus E_1'), g_('Young Modulus E_2'), g_('Young Modulus E_3'); G12, G13, G23 = g_('Shear Modulus G_12'), g_('Shear Modulus G_13'), g_('Shear Modulus G_23'); v12, v13, v23 = .3, .3, .3
a = math.pi / 4 * (2 * rs) ** 2; eps0 = stud_preload / (210e3 * a); ls = (z_eng0 - 7) - (zi0 - w_t + 13)
# the glass axes: 1 along the span (z), 2 round the hoop (y), 3 through the wall (x). Engineering constants are written in the turned frame x=z, y=y
txt += ['*ORIENTATION, NAME=LAY, SYSTEM=RECTANGULAR', '0., 0., 1., 0., 1., 0.', '*MATERIAL, NAME=ST', '*ELASTIC', '210000., 0.3', '*MATERIAL, NAME=SH', '*ELASTIC', '210000., 0.3', '*EXPANSION, TYPE=ORTHO', '0., 0., 1.E-3', '*MATERIAL, NAME=GL', '*ELASTIC, TYPE=ENGINEERING CONSTANTS', f'{E1}, {E2}, {E3}, {v12}, {v13}, {v23}, {G12}, {G13}', f'{G23}, 293.']
for k in ('insert', 'nut', 'ring', 'plate') + (('sleeve',) if Sl else ()): txt.append(f'*SOLID SECTION, ELSET={k.upper()}, MATERIAL=ST')
txt += ['*SOLID SECTION, ELSET=STUD, MATERIAL=SH', '*SOLID SECTION, ELSET=GLASS, MATERIAL=GL, ORIENTATION=LAY', '*SURFACE INTERACTION, NAME=CI', '*SURFACE BEHAVIOR, PRESSURE-OVERCLOSURE=LINEAR', '1.E6, 1.', '*CONTACT PAIR, INTERACTION=CI, TYPE=NODE TO SURFACE', 'BOTP, TOPR', '*CONTACT PAIR, INTERACTION=CI, TYPE=NODE TO SURFACE', 'ENDB, TOPP', '*TRANSFORM, NSET=SB, TYPE=R', f'{math.cos(half)}, {math.sin(half)}, 0., {-math.sin(half)}, {math.cos(half)}, 0.', '*INITIAL CONDITIONS, TYPE=TEMPERATURE', 'NALL, 0.', '*BOUNDARY', 'SA, 2, 2, 0.', 'SB, 2, 2, 0.', 'HOLD, 3, 3, 0.'] + (['PLR, 1, 1, 0.'] if not bond else []) 
wr('NST', sorted({int(a_) for _, q in EL['stud'] for a_ in q}))
Atop = half * ((rb + root_lam / 2) ** 2 - (rb - root_lam / 2) ** 2) / 2; Fu = json.loads((R / 'analysis/rotor/root_joint.json').read_text())['stud_line_load_ultimate']['value'] * 1e3
cal = float(os.environ.get('PRE', '1.14')); dT = -eps0 * cal / 1e-3; steps = [0, .25, .5, 1.0, 1.3]
for i, q in enumerate(steps):
    txt += ['*STEP, INC=60', '*STATIC', '1., 1.'] + (['*TEMPERATURE', f'NST, {dT:.6f}'] if i == 0 else []) + ([ '*DLOAD', f'PULL, P, {-q * Fu / 2 / Atop:.6f}'] if False else ['*DSLOAD', f'PULL, P, {-q * Fu / 2 / Atop:.6f}'] + ([] if FLAT else [f'RACE, P, {q * Fu / 2 / (half * (nose_ro ** 2 - nose_ri ** 2) / 2):.6f}']) if i else []) + ['*NODE FILE, NSET=NALL', 'U', '*EL FILE', 'S', '*END STEP']
if bond: j = txt.index('BOTP, TOPR'); del txt[j - 1:j + 1]
job = W / f'root_{tag}'; Path(str(job) + '.inp').write_text('\n'.join(txt) + '\n'); np.savez(str(job) + '_mesh.npz', tg=tg, X=X, stud=[q for _, q in EL['stud']], steps=steps)
json.dump(dict(h=h, nodes=len(used), faces=c, Fu=Fu, half=half, rb=rb, rs=rs, zi0=zi0, z_eng0=z_eng0, eng=eng, Lz=Lz, a=a, dT=dT, plate_t=plate_t, sleeve_l=sleeve_l, insert_len=insert_len, stud_n=stud_n, waist=stud_waist, in_h=in_h, collar_w=(collar_ro - collar_ri) if collar_w else 0, raceway='held flat' if FLAT else 'free to roll'), open(str(job) + '_info.json', 'w')); print('nodes', len(used), 'contact faces', c, 'elements', {k: len(v) for k, v in EL.items()})
