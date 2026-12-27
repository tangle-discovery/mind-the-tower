#!/usr/bin/env python3
"""Write the machine out so that somebody else can use it.
  python machine/export.py                    parts list, one STEP a subsystem, one STEP and one GLB of the whole machine; about two minutes
  python machine/export.py list               only machine/parts.csv       (also: step, whole, glb)       --names tower hub       --tol 0.05: thin the STEP too
Needs build/machine/*.npz (python machine/assemble.py --no-check) and build/machine/weight.json (python machine/weigh.py).
  machine/parts.csv            every kind of part: count, material, process, mass, size, what it does, where its solid is. In the repository
  build/export/<name>.step     AP242, tessellated solids: the triangles as they are, no thinning unless --tol asks for it. A part stands once in the file and is placed as often as it is used
  build/export/machine.step    all of it in one tree: machine, subsystem, part
  build/export/machine.glb     the same tree for a viewer, thinned: --glb-tol 2 means no surface moved more than 2 mm, or a fiftieth of the part's own length when that is less
All files stand in the world frame: z up from still water, millimetres (the GLB: metres, y up). They are over 20 MB, so they are written by this command and not kept in the repository."""
import argparse, collections, csv, json, math, pathlib, struct, sys, time
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; IN, OUT = ROOT / 'build/machine', ROOT / 'build/export'; sys.path.insert(0, str(HERE))
import layout
from manifold3d import Manifold, Mesh
from view import COL
rigid = lambda m: abs(np.linalg.det(m[:3, :3]) - 1) < 1e-4 and np.abs(m[:3, :3] @ m[:3, :3].T - np.eye(3)).max() < 1e-4
def parts(n):
    """every solid of a subsystem with its places in the world. A place that mirrors or stretches is worked into the solid, because STEP only knows turning and moving"""
    d = np.load(IN / f'{n}.npz')
    for k, name in enumerate(d['names']):
        v = d['V'][d['voff'][k]:d['voff'][k + 1]].astype(float); f = d['F'][d['foff'][k]:d['foff'][k + 1]].astype(np.int64); at = d['AT'][d['aoff'][k]:d['aoff'][k + 1]]; ok = np.array([rigid(m) for m in at]); base = dict(sub=n, k=k, name=str(name), mat=str(d['mats'][k]), why=str(d['why'][k]), how=str(d['how'][k]))
        if ok.any(): yield dict(base, V=v, F=f, at=at[ok])
        for j, m in enumerate(at[~ok]): o = m[:3, 3]; m4 = np.eye(4); m4[:3, 3] = o; yield dict(base, name=f'{name}_shaped_{j}', V=v @ m[:3, :3].T, F=f if np.linalg.det(m[:3, :3]) > 0 else f[:, ::-1], at=m4[None])
def thin(p, tol):
    """fewer triangles, every surface within tol of where it was (manifold3d simplify)"""
    if not tol or len(p['F']) < 40: return p['V'], p['F']
    s = Manifold(Mesh(vert_properties=p['V'].astype(np.float32), tri_verts=p['F'].astype(np.uint32))).simplify(float(tol)).to_mesh(); f = np.asarray(s.tri_verts).astype(np.int64)
    return (np.asarray(s.vert_properties)[:, :3].astype(float), f) if len(f) else (p['V'], p['F'])

class Step:
    """a small AP242 writer: products, tessellated solids, placed copies, one colour a material"""
    def __init__(s, path, title):
        s.f = open(path, 'w', buffering=1 << 20); s.n = 0; s.col = {}; s.styled = []; e = s.e
        s.f.write(f"ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('{title}, tessellated solids, millimetres'),'2;1');\nFILE_NAME('{pathlib.Path(path).name}','{time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime())}',(''),(''),'machine/export.py','','');\nFILE_SCHEMA(('AP242_MANAGED_MODEL_BASED_3D_ENGINEERING_MIM_LF {{ 1 0 10303 442 1 1 4 }}'));\nENDSEC;\nDATA;\n")
        ac = e("APPLICATION_CONTEXT('managed model based 3d engineering')"); e(f"APPLICATION_PROTOCOL_DEFINITION('international standard','ap242_managed_model_based_3d_engineering',2014,{ac})"); s.pc = e(f"PRODUCT_CONTEXT('',{ac},'mechanical')"); s.dc = e(f"PRODUCT_DEFINITION_CONTEXT('part definition',{ac},'design')")
        l = e('(LENGTH_UNIT()NAMED_UNIT(*)SI_UNIT(.MILLI.,.METRE.))'); a = e('(NAMED_UNIT(*)PLANE_ANGLE_UNIT()SI_UNIT($,.RADIAN.))'); w = e('(NAMED_UNIT(*)SI_UNIT($,.STERADIAN.)SOLID_ANGLE_UNIT())'); u = e(f"UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(0.01),{l},'distance_accuracy_value','')")
        s.ctx = e(f"(GEOMETRIC_REPRESENTATION_CONTEXT(3)GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT(({u}))GLOBAL_UNIT_ASSIGNED_CONTEXT(({l},{a},{w}))REPRESENTATION_CONTEXT('',''))"); s.zero = s.place(np.eye(4))
    def e(s, t): s.n += 1; s.f.write(f'#{s.n}={t};\n'); return f'#{s.n}'
    def place(s, m):
        def r(v): return ','.join(x if '.' in x or 'e' in x else x + '.' for x in (f'{y:.9g}' for y in np.round(v, 9) + 0.0)).replace('e', 'E')
        a, b, c = s.e(f"CARTESIAN_POINT('',({r(np.round(m[:3, 3], 4))}))"), s.e(f"DIRECTION('',({r(m[:3, 2])}))"), s.e(f"DIRECTION('',({r(m[:3, 0])}))"); return s.e(f"AXIS2_PLACEMENT_3D('',{a},{b},{c})")
    def product(s, name, words=''):
        c = lambda t: t.replace("'", "''").encode('ascii', 'replace').decode(); p = s.e(f"PRODUCT('{c(name)}','{c(name)}','{c(words)}',({s.pc}))"); s.e(f"PRODUCT_RELATED_PRODUCT_CATEGORY('part',$,({p}))"); d = s.e(f"PRODUCT_DEFINITION('design','',{s.e(f'PRODUCT_DEFINITION_FORMATION({chr(39) * 2},{chr(39) * 2},{p})')},{s.dc})"); return d, s.e(f"PRODUCT_DEFINITION_SHAPE('','',{d})")
    def colour(s, mat):
        if mat not in s.col: c = [x / 255 for x in COL.get(mat, (180, 180, 180))]; q = s.e(f"COLOUR_RGB('{mat}',{c[0]:.4f},{c[1]:.4f},{c[2]:.4f})"); q = s.e(f"FILL_AREA_STYLE('',({s.e(f'FILL_AREA_STYLE_COLOUR({chr(39) * 2},{q})')}))"); q = s.e(f"SURFACE_SIDE_STYLE('',({s.e(f'SURFACE_STYLE_FILL_AREA({q})')}))"); s.col[mat] = s.e(f'PRESENTATION_STYLE_ASSIGNMENT(({s.e(f"SURFACE_STYLE_USAGE(.BOTH.,{q})")}))')
        return s.col[mat]
    def solid(s, name, words, mat, V, F):
        """a part of its own: product, coordinates, triangles, colour. Returns what an assembly needs to place it"""
        pd, ps = s.product(name, words); xyz = ','.join('(%.2f,%.2f,%.2f)' % tuple(t) for t in V.tolist()).replace('.00', '.').replace('-0.,', '0.,'); tri = ','.join('(%d,%d,%d)' % tuple(t) for t in (F + 1).tolist())
        c = s.e(f"COORDINATES_LIST('',{len(V)},({xyz}))"); t = s.e(f"TRIANGULATED_FACE('',{c},{len(V)},(),$,(),({tri}))"); b = s.e(f"TESSELLATED_SOLID('{name}',({t}),$)"); s.styled.append(s.e(f"STYLED_ITEM('',({s.colour(mat)}),{b})")); r = s.e(f"TESSELLATED_SHAPE_REPRESENTATION('',({s.zero},{b}),{s.ctx})"); s.e(f'SHAPE_DEFINITION_REPRESENTATION({ps},{r})'); return pd, r
    def assembly(s, name, words, kids):
        """kids: [((pd, rep), places)]"""
        pd, ps = s.product(name, words); W = [(pr, m, s.place(m) if m is not None else s.zero) for pr, at in kids for m in at]; r = s.e(f"SHAPE_REPRESENTATION('',({','.join(dict.fromkeys([s.zero] + [w[2] for w in W]))}),{s.ctx})"); s.e(f'SHAPE_DEFINITION_REPRESENTATION({ps},{r})')
        for i, ((d, q), m, a) in enumerate(W):
            u = s.e(f"NEXT_ASSEMBLY_USAGE_OCCURRENCE('{i + 1}','','',{pd},{d},$)"); x = s.e(f"PRODUCT_DEFINITION_SHAPE('','',{u})"); t = s.e(f"ITEM_DEFINED_TRANSFORMATION('','',{s.zero},{a})"); s.e(f"CONTEXT_DEPENDENT_SHAPE_REPRESENTATION({s.e(f'(REPRESENTATION_RELATIONSHIP({chr(39) * 2},{chr(39) * 2},{q},{r})REPRESENTATION_RELATIONSHIP_WITH_TRANSFORMATION({t})SHAPE_REPRESENTATION_RELATIONSHIP())')},{x})")
        return pd, r
    def close(s): s.e(f"MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION('',({','.join(s.styled)}),{s.ctx})"); s.f.write('ENDSEC;\nEND-ISO-10303-21;\n'); s.f.close()
def step(names, path, tol, title):
    """names -> one file. One name: the parts hang on the top; several: a level for every subsystem"""
    S = Step(path, title); tops, solids, places, tri = [], 0, 0, 0
    for n in names:
        kids = []
        for p in parts(n): V, F = thin(p, tol); kids.append((S.solid(f"{n}.{p['name']}.{p['k']}", (p['why'] + ('. Made: ' + p['how'] if p['how'] else ''))[:240], p['mat'], V, F), p['at'])); solids += 1; places += len(p['at']); tri += len(F)
        tops.append((S.assembly(n, '', kids), [None]))
    if len(names) > 1: S.assembly('wind_turbine', title, tops)
    S.close(); return solids, places, tri

def glb(names, path, tol):
    """the whole machine for a viewer: each part's mesh once, a node for every place"""
    J = dict(asset=dict(version='2.0', generator='machine/export.py'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name='wind_turbine', rotation=[-math.sqrt(.5), 0, 0, math.sqrt(.5)], scale=[.001] * 3, children=[])], meshes=[], materials=[], accessors=[], bufferViews=[], buffers=[]); B, size, mats, before, after = [], 0, {}, 0, 0
    def put(a, target, typ, comp, **k):
        nonlocal size; b = a.tobytes(); b += b'\0' * (-len(b) % 4); J['bufferViews'].append(dict(buffer=0, byteOffset=size, byteLength=a.nbytes, target=target)); J['accessors'].append(dict(bufferView=len(J['bufferViews']) - 1, componentType=comp, count=a.size if typ == 'SCALAR' else len(a), type=typ, **k)); B.append(b); size += len(b); return len(J['accessors']) - 1
    worst = 0
    for n in names:
        top = dict(name=n, children=[]); J['nodes'].append(top); J['nodes'][0]['children'].append(len(J['nodes']) - 1)
        for p in parts(n):
            L = float(np.linalg.norm(np.ptp(p['V'], axis=0))); t = min(tol, L / 50); V, F = thin(p, t); worst = max(worst, t); before += len(p['F']); after += len(F); v = V.astype(np.float32); m = p['mat']
            if m not in mats: c = [(x / 255) ** 2.2 for x in COL.get(m, (180, 180, 180))]; metal = m in ('machined', 'ground', 'turned', 'stainless', 'copper', 'galvanised', 'bolt_zinc', 'bolt_black', 'brass'); mats[m] = len(J['materials']); J['materials'].append(dict(name=m, pbrMetallicRoughness=dict(baseColorFactor=[round(x, 4) for x in c] + [1], metallicFactor=.7 if metal else 0, roughnessFactor=.4 if metal else .7)))
            a = put(v, 34962, 'VEC3', 5126, min=v.min(0).tolist(), max=v.max(0).tolist()); i = put(F.astype(np.uint16 if len(v) < 65535 else np.uint32).ravel(), 34963, 'SCALAR', 5123 if len(v) < 65535 else 5125); J['meshes'].append(dict(name=p['name'], primitives=[dict(attributes=dict(POSITION=a), indices=i, material=mats[m])]))
            for q in p['at']: top['children'].append(len(J['nodes'])); J['nodes'].append(dict(name=p['name'], mesh=len(J['meshes']) - 1, translation=[round(float(x), 2) for x in q[:3, 3]], **({} if np.allclose(q[:3, :3], np.eye(3)) else dict(rotation=quat(q[:3, :3])))))
    J['buffers'] = [dict(byteLength=size)]; j = json.dumps(J, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + size) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', size, 0x004E4942)); [f.write(b) for b in B]
    return before, after, worst, len(J['meshes']), len(J['nodes']) - len(names) - 1
def quat(R):
    from scipy.spatial.transform import Rotation; return [round(float(x), 6) for x in Rotation.from_matrix(R).as_quat()]

def table(names):
    """machine/parts.csv: a row for every kind of part"""
    f = IN / 'weight.json'
    if not f.exists(): sys.exit('weigh first: python machine/weigh.py')
    W = json.loads(f.read_text())['parts']; K = collections.OrderedDict(); box = {}
    for n in names:
        d = np.load(IN / f'{n}.npz')
        for k, name in enumerate(d['names']): b = np.sort(np.ptp(d['V'][d['voff'][k]:d['voff'][k + 1]], axis=0))[::-1]; key = (n, str(name)); box[key] = max(box.get(key, (0, 0, 0)), tuple(float(x) for x in b))
    for r in W:
        if r['sub'] in names: K.setdefault((r['sub'], r['part']), []).append(r)
    for (n, name), L in K.items(): 
        if (n, name) not in box: sys.exit(f'{n}.{name} was weighed but is not in the build: run python machine/weigh.py again')
    gone = [k for k in box if k not in K]
    if gone: sys.exit(f'{len(gone)} kinds are not weighed yet, for example {gone[0]}: run python machine/weigh.py again')
    with open(HERE / 'parts.csv', 'w', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n'); w.writerow('subsystem,part,count,shapes,material,process,mass_each_kg,mass_together_kg,density_kg_m3,density_is,largest_box_mm,what_it_does,file'.split(','))
        for (n, name), L in K.items():
            c = sum(r['count'] for r in L); t = sum(r['sum_kg'] for r in L); big = max(L, key=lambda r: r['sum_kg']); one = sorted(r['kg'] for r in L); g = lambda x: f'{x:.4g}' if x < 1e4 else f'{x:.0f}'; b = box[n, name]
            w.writerow([n, name, c, len(L), big['mat'], next((r['how'] for r in L if r.get('how')), 'not on file'), g(one[0]) if one[-1] / max(one[0], 1e-9) < 1.02 else f'{g(one[0])} to {g(one[-1])}', g(t), round(big['rho']), big['rho_kind'], ' x '.join(f'{x:.0f}' for x in b), next((r['why'] for r in L if r.get('why')), 'not on file'), f'machine/parts/{n}.py'])
    why = sum(any(r.get('why') for r in L) for L in K.values()); return len(K), sum(r['count'] for r in W if r['sub'] in names), why, sum(any(r.get('how') for r in L) for L in K.values())
def index(**new):
    """machine/EXPORT.md: what was written, how big it is, and what a reader of somebody else found in it (machine/read_step.py)"""
    f = OUT / 'index.json'; J = json.loads(f.read_text()) if f.exists() else {}; J.update(new); f.write_text(json.dumps(J, indent=1)); read = json.loads((OUT / 'read.json').read_text()) if (OUT / 'read.json').exists() else {}
    L = ['# What the machine can be taken away as', '', 'Made by `python machine/export.py`; do not edit. The files are too big for the repository, so they are not in it: the command writes them to `build/export/` in a few minutes, after `python machine/assemble.py --no-check` and `python machine/weigh.py`. In the repository: `machine/parts.csv`, every kind of part with count, material, process, mass, size and what it does. One part on its own, with drawing and reason: `./lift.sh tower.joint_stud`.', '', 'STEP is AP242 with tessellated solids: triangles, not smooth surfaces. Every part stands in the file once and is placed as often as it is used, screws too. Millimetres, world frame, z up from still water. The GLB is in metres, y up.', '', '| File | Different solids | Pieces | Triangles written | Size, MB | Opened by a reader that is not ours |', '|---|---|---|---|---|---|']
    for k, q in J.items(): d = read.get(k); L.append(f"| {k} | {q['solids']:,} | {q['places']:,} | {q['triangles']:,} | {q['bytes'] / 1e6:.1f} | " + (q.get('note') or ('not opened yet' if not d or d.get('bytes') != q['bytes'] else ('yes, same pieces, triangles and box' if d['ok'] else 'opened, but it differs: ' + d['words']))) + ' |')
    L += ['', 'The reader is Open CASCADE, through build123d: `python machine/read_step.py build/export/tower.step` counts pieces and triangles in it and compares them with the build.', '']; (HERE / 'EXPORT.md').write_text('\n'.join(L))
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('what', nargs='*', help='list step whole glb'); p.add_argument('--names', nargs='+'); p.add_argument('--tol', type=float, default=0); p.add_argument('--glb-tol', type=float, default=2.0); o = p.parse_args(); what = o.what or ['list', 'step', 'whole', 'glb']
    names = o.names or [n for n in layout.CREW if (IN / f'{n}.npz').exists()]; OUT.mkdir(parents=True, exist_ok=True); t = time.time(); mb = lambda f: f'{f.stat().st_size / 1e6:.1f} MB'; say = lambda *a: print(*a, f'{time.time() - t:.0f} s', flush=True)
    if 'list' in what: k, c, y, h = table(names); say(f'machine/parts.csv: {k:,} kinds, {c:,} pieces; {y:,} kinds say what they do, {h:,} say how they are made;')
    if 'step' in what:
        for n in names: f = OUT / f'{n}.step'; a, b, c = step([n], f, o.tol, f'{n} of the 15 MW reference turbine'); index(**{f.name: dict(solids=a, places=b, triangles=c, bytes=f.stat().st_size)}); say(f'{f.relative_to(ROOT)}: {a:,} solids in {b:,} places, {c:,} triangles, {mb(f)};')
    if 'whole' in what: f = OUT / 'machine.step'; a, b, c = step(names, f, o.tol, '15 MW reference turbine, every part'); index(**{f.name: dict(solids=a, places=b, triangles=c, bytes=f.stat().st_size)}); say(f'{f.relative_to(ROOT)}: {a:,} solids in {b:,} places, {c:,} triangles, {mb(f)};')
    if 'glb' in what: f = OUT / 'machine.glb'; a, b, w, k, c = glb(names, f, o.glb_tol); index(**{f.name: dict(solids=k, places=c, triangles=b, bytes=f.stat().st_size, note=f'thinned from {a:,}: no surface moved more than {w:g} mm, or a fiftieth of the part when that is less')}); say(f'{f.relative_to(ROOT)}: {b:,} of {a:,} triangles kept, no surface moved more than {w:g} mm, {mb(f)};')
if __name__ == '__main__': main()
