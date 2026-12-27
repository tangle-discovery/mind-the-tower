"""STEP files: one per part (its own frame, millimetres), the lofted blade with every layer as a solid, and rotor.step in the hub frame.
python cad/rotor/solids.py            all of them, four at a time
python cad/rotor/solids.py blade hub  only these; the words assembly and stl do only that
"""
import sys, time, math, json, copy
from concurrent.futures import ProcessPoolExecutor, as_completed
import numpy as np, build123d as bd
from build import *
import blade as bl, bearing as Bg, hw
OUT = HERE / 'step'
def spl(P, z, par=None): return bd.Edge.make_spline([bd.Vector(float(x), float(y), float(z)) for x, y in P], parameters=par)
def tidy(sts):
    """Points that fall together (two layers meet there) are dropped at every station alike, and all stations share one set of curve parameters: the lofted surface then keeps the knots of one curve, not of forty."""
    out = []
    for side in (0, 1):
        A = np.array([q[side] for q in sts]); 
        if A.shape[1] < 3 or np.ptp(A[0], axis=0).max() < 1e-6: out.append((A, None)); continue
        L_ = np.linalg.norm(np.diff(A, axis=1), axis=2); C_ = np.c_[np.zeros(len(A)), np.cumsum(L_, 1)]; C_ /= C_[:, -1:]; keep = [0]                # crowded points make one shared set of parameters ripple
        for i in range(1, A.shape[1] - 1):
            if (C_[:, i] - C_[:, keep[-1]]).min() > .004 and (1 - C_[:, i]).min() > .004: keep.append(i)
        A = A[:, keep + [A.shape[1] - 1]]
        d = np.linalg.norm(np.diff(A, axis=1), axis=2); u = np.c_[np.zeros(len(A)), np.cumsum(d, 1)]; out.append((A, (u / u[:, -1:]).mean(0)))
    return out
def band(sts, zs):
    """A solid layer: at each station a closed loop of curve a, end, curve b, end; lofted along the span."""
    W = []; (A, pa), (B_, pb) = tidy(sts)
    for a, b, z in zip(A, B_, zs):
        v = lambda p: bd.Vector(float(p[0]), float(p[1]), float(z))
        side = lambda q, par, back=False: bd.Edge.make_line(v(q[-1] if back else q[0]), v(q[0] if back else q[-1])) if len(q) < 3 else spl(q[::-1], z, list(1 - par[::-1])) if back else spl(q, z, list(par))
        if np.ptp(a, axis=0).max() < 1e-6: e = [bd.Edge.make_line(v(a[0]), v(b[0])), side(b, pb), bd.Edge.make_line(v(b[-1]), v(a[0]))]       # a resin fillet: three sides
        else: e = [side(a, pa), bd.Edge.make_line(v(a[-1]), v(b[-1])), side(b, pb, True), bd.Edge.make_line(v(b[0]), v(a[0]))]
        W.append(bd.Wire(e))
    r = bd.Solid.make_loft(W, ruled=len(zs) == 2)
    if not r.is_valid: r = r.fix()
    if not r.is_valid: r = bd.Solid.make_loft(W, ruled=True)
    return r if r.is_valid else r.fix()
def resample(a, b, n=37):
    """A skin runs smoothly under all the other layers, so it takes its own even points, finer at both edges, instead of the layer borders."""
    c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))]; c /= c[-1]; w = np.linspace(0, 1, n); w = .5 * w + .5 * (1 - np.cos(math.pi * w)) / 2; f = lambda q: np.c_[np.interp(w, c, q[:, 0]), np.interp(w, c, q[:, 1])]; return f(a), f(b)
def thin(ix, n):
    """At most n points of a run, ends kept."""
    return ix if len(ix) <= n else ix[np.unique(np.round(np.linspace(0, len(ix) - 1, n)).astype(int))]
def layers(z0, z1, n, webs=True, bonds=True, window=None):
    """Named solids between two spans. The same section() that draws the page and weighs the blade."""
    out = []; z = np.linspace(z0, z1, n) if n < 12 else z0 + (z1 - z0) * (np.r_[0, np.cumsum(np.interp(np.linspace(0, 1, n - 1), [0, .1, .3, .85, 1], [.55, .8, 1.2, 1.1, .35]))]); z = z if n < 12 else z0 + (z - z0) * (z1 - z0) / (z[-1] - z0)
    S = [bl.section(q / bl.Lb) for q in z]; arc = S[0]['arc']; h = len(arc) // 2; own = S[0]['own']
    runs = [('ss', np.arange(0, h + 1)), ('ps', np.arange(h, len(arc)))] if window is None else [('ss', np.where(arc <= window[0])[0]), ('ps', np.where(arc >= window[1])[0])]
    for j, nm in ((1, 'triax_outer'), (3, 'triax_inner')):                                       # the gelcoat, half a millimetre, rides on the outer skin
        for side, ix in runs: thk = np.min([np.linalg.norm(q['C'][0 if j == 1 else j][ix] - q['C'][j + 1][ix], axis=1) for q in S], 0); good = np.where(thk > .45)[0]; ix = ix[good[0]:good[-1] + 1]; d_ = np.linalg.norm(np.diff(S[0]['C'][j][ix], axis=0), axis=1); ix = ix[np.r_[True, d_ > 1.]]; out.append((f'{nm}_{side}', nm, [resample(q['C'][0 if j == 1 else j][ix], q['C'][j + 1][ix]) for q in S], z))
    for k in bl.ORDER:
        ix = np.where(own == k)[0]
        if window is not None: ix = ix[(arc[ix] <= window[0]) | (arc[ix] >= window[1])]
        t = np.array([q['t'][k] for q in S]); on = np.where(t > 1.0 * max(s, .5))[0]
        if len(ix) < 3 or len(on) < 2: continue
        on = np.arange(on[0], on[-1] + 1); out.append((k, 'cap' if k.startswith('cap') else 'foam' if k.startswith('foam') else 'glass', [(S[i]['C'][2][ix], S[i]['C'][3][ix]) for i in on], z[on]))
    if webs:
        zi = np.array([q for q in z if .10 * bl.Lb <= q <= .95 * bl.Lb]) if n > 11 else z; zi = zi if n < 12 else np.r_[.10 * bl.Lb, zi[1:-1], .95 * bl.Lb]
        for w in ('web0', 'web1'):
            L_ = [bl.web(q / bl.Lb, w) for q in zi]
            for i, (nm, *_) in enumerate(L_[0]):
                if n > 11 and not bonds and nm == 'bond' and i % 9 > 6: continue
                out.append((f'{w}_{nm}_{i}', nm, [(q[i][2], q[i][3]) for q in L_], zi))
    if bonds and webs:
        for fn, tag in ((bl.te_bond, 'te'), (bl.le_joint, 'le')):
            L_ = [fn(q / bl.Lb) for q in zi]
            for i, (nm, *_) in enumerate(L_[0]): out.append((f'{tag}_{nm}_{i}', nm, [(q[i][2], q[i][3]) for q in L_], zi))
    return out
def laminate(z0, z1, n, **k):
    kids = []
    for nm, mat, sts, zs in layers(z0, z1, n, **k):
        try: b = band(sts, zs); assert b.volume > 0
        except Exception as e: print('   layer', nm, 'did not loft:', str(e)[:80], flush=True); continue
        b.label = nm; b.color = bd.Color(*COLOR[FIN[mat]][:3]); kids.append(b)
    return bd.Compound(label='blade', children=kids)
def drilled_hub():
    """The casting with its holes: tapped for the outer ring, clear for the shaft, 20 a drive. Drilled as one third, then joined, so the seams stay clean."""
    import hub as H
    h, _ = H.build(only_third=True); L_ = bd.Plane.location.fget(H.blade_plane(0)[0]); dp = 2 * hub_d + 14 * s; tap = cyl(hub_d / 2 - 2.5, z_hubface - dp, z_hubface + 5); zp = z_hubface - pad_h
    T = [L_ * (bd.Pos(out_bcd / 2 * math.cos(a), out_bcd / 2 * math.sin(a), 0) * tap) for a in (2 * math.pi * (i + .5) / hub_n for i in range(hub_n))]
    if hub_kind == 'ball':                                                  # tapped from below for the drive brackets
        T += [L_ * (bd.Rot(0, 0, math.degrees(a)) * cyl(brk_d / 2 - 1.8 * s, zp - 5, zp + 1.7 * brk_d, r_, y_)) for a in drive_angles for r_, y_ in brk_bolts]
    else: d24 = cyl(max(4, 10.5 * s), z_lug - web_t - boss_h - 5, z_lug + 5); T += [L_ * (bd.Pos(pinion_cr * math.cos(a) + drive_flange_r * .88 * math.cos(b), pinion_cr * math.sin(a) + drive_flange_r * .88 * math.sin(b), 0) * d24) for a in drive_angles for b in np.arange(20) * math.pi / 10]
    r = bd.Solid.make_cylinder(hole[main_d] / 2, main_flange_t + 40 * s, bd.Plane((flange_x - main_flange_t - 20 * s, 0, 0), z_dir=(1, 0, 0)))
    T += [bd.Pos(0, main_bcd / 2 * math.sin(a), main_bcd / 2 * math.cos(a)) * r for a in (2 * math.pi * (i + .5) / main_n for i in range(-main_n // 6, main_n // 6))]
    import spinner as SP                                                    # twelve pads for the feet of the spinner frame: spot faced, six blind M20 each
    for a in [q for i, (q, _, _) in enumerate(SP.struts()) if i % 2 == 0 and abs(math.atan2(-q[1], q[2])) < math.pi / 3]:
        n_ = a / np.linalg.norm(a); pl = bd.Plane(tuple(a - n_ * 2 * s), z_dir=tuple(n_)); T.append(bd.Solid.make_cylinder(SP.foot_d / 2 + 5 * s, 30 * s, pl)); sd = SP.foot_bolt * max(s, .5)
        T += [bd.Plane.location.fget(pl) * cyl(sd * .4375, -38 * s, 1, SP.foot_c / 2 * math.cos(b), SP.foot_c / 2 * math.sin(b)) for b in np.arange(6) * math.pi / 3]
    v0 = h.volume; d = H.wash(one(h.cut(*T))); assert d.is_valid and .97 * v0 < d.volume < v0, 'hub: drilling broke the casting'
    for tol in (None, .01, .05, .2):
        q = one(d.fuse(d.rotate(bd.Axis.X, 120), d.rotate(bd.Axis.X, 240), tol=tol))
        if q.is_valid and len(q.solids()) == 1 and abs(q.volume / d.volume / 3 - 1) < 1e-3: return q
    raise RuntimeError('hub: the drilled sectors do not join')
def cover():
    x0 = -hub_front_x - 40 * s; return bd.Compound([turned([(350, x0 - 14), (manhole_r + 110 * s, x0 - 14), (manhole_r + 110 * s, x0), (350, x0)], 'x'), turned([(0, x0 - 34), (385, x0 - 34), (400, x0 - 20), (400, x0 - 14), (0, x0 - 14)], 'x')])
def plate_drilled(): return Bg.drill(Bg.plate(), in_bcd, stud_n, hole[stud_d], -plate_t, 0)
def cut_insert():
    """The insert with its free bore, thread bore at the tapping size and the ring grooves the glass locks into."""
    b = insert(); r = insert_od / 2; b = b - cyl(stud_d / 2 + 1, -1, thread_start); g = [tube(r + 1, r - 1.6 * max(s, .5), z, z + 7 * s) for z in np.arange(90 * s, insert_len * .52, 21 * s)]; return one(b.cut(*g))
main_out = round((tool(main_d)['out_min'] + tool(main_d)['out_max']) / 2); main_L = main_out + main_flange_t + 1.5 * main_d
def spinner_all():
    """Six panels and the nose cap as they are bolted together."""
    import spinner as S; a, b = S.panel(0), S.panel(1); return bd.Compound([S.turn(q, 120 * k) for k in range(3) for q in (a, b)] + [S.nose_cap()])
PARTS = {'hub': drilled_hub, 'hub_front_cover': cover, 'pitch_bearing_inner': lambda: Bg.inner_ring(True), 'pitch_bearing_outer_upper': lambda: Bg.outer_ring('upper', True), 'pitch_bearing_outer_lower': lambda: Bg.outer_ring('lower', True),
         'pitch_roller_axial': lambda: Bg.roller(roller_d, roller_l), 'pitch_roller_radial': lambda: Bg.roller(radial_d, radial_d * 1.2), 'pitch_seal': Bg.seal, 'pitch_drive_bracket': Bg.bracket, 'stiffener_plate': plate_drilled,
         'blade_stud': lambda: hw.stud(stud_d, stud_len, stud_out + .6 * stud_d, stud_engage + 8), 'pitch_bearing_nut_ring': lambda: Bg.nut_ring(True), 'root_insert': cut_insert, 'nut': lambda: hw.nut(stud_d), 'washer': lambda: hw.washer(stud_d),
         'hub_stud': lambda: hw.stud(hub_d, hub_stud_out + ring_h + 2 * hub_d + 10, hub_stud_out + .6 * hub_d, 2 * hub_d), 'hub_nut': lambda: hw.nut(hub_d), 'hub_washer': lambda: hw.washer(hub_d), 'main_shaft_bolt': lambda: hw.stud(main_d, main_L, main_out + .6 * main_d, 1.5 * main_d), 'pitch_gearbox': lambda: Bg.gearbox()[0], 'pitch_motor': lambda: Bg.motor(Bg.gearbox()[1]), 'pitch_pinion': Bg.pinion,
         'spinner': spinner_all, 'spinner_panel': lambda: __import__('spinner').panel(), 'spinner_hatch': lambda: __import__('spinner').hatch(), 'spinner_frame': lambda: __import__('spinner').frame(), 'spinner_mount': lambda: __import__('spinner').mount(), 'spinner_collar': lambda: __import__('spinner').collar(),
         'blade': lambda: laminate(0, .985 * bl.Lb, 46, bonds=False), 'blade_segment_25': lambda: laminate(.235 * bl.Lb, .235 * bl.Lb + 3000 * s, 3), 'blade_root_cutaway': lambda: laminate(0, 3000 * s, 3, webs=False, window=(.36, .64))}
def trim(f):
    """Points in millimetres with nine decimals instead of fifteen digits, so the file gets smaller. With seven the hub's seams opened and a reader called it not valid."""
    import re
    num = lambda m: m.group(1) + ','.join((lambda v: (f'{v:.9f}'.rstrip('0') if v else '0.'))(float(q)) for q in m.group(2).split(',')) + '))'
    t = Path(f).read_text(errors='replace'); t = re.sub(r"(CARTESIAN_POINT\('[^']*',\()([-0-9.,Ee+ \n]+)\)\)", num, t); Path(f).write_text(t)
def assembly():
    """rotor.step in the hub frame: every repeated part is stored once and referred to. One blade set (blade, bearing, studs, drives) is stored once and used three times."""
    from OCP.TopoDS import TopoDS_Compound; from OCP.BRep import BRep_Builder; from OCP.TopLoc import TopLoc_Location; from OCP.gp import gp_Trsf
    from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ShapeTool; from OCP.TDocStd import TDocStd_Document; from OCP.TCollection import TCollection_ExtendedString; from OCP.XCAFApp import XCAFApp_Application; from OCP.STEPCAFControl import STEPCAFControl_Writer; from OCP.STEPControl import STEPControl_AsIs; from OCP.TDataStd import TDataStd_Name; from OCP.Interface import Interface_Static
    import hub as H
    def loc(M=np.eye(4)):
        q = gp_Trsf(); q.SetValues(*[float(v) for v in np.asarray(M)[:3].reshape(-1)]); return TopLoc_Location(q)
    names = []
    def group(label, items):
        c = TopoDS_Compound(); b = BRep_Builder(); b.MakeCompound(c)
        for sh, M in items: b.Add(c, sh.Moved(loc(M), False))
        names.append((c, label)); return c
    rd = lambda n: (lambda q: (names.extend([(k.wrapped, k.label) for k in getattr(q, 'children', ()) if k.label]), names.append((q.wrapped, n)), q.wrapped)[2])(bd.import_step(str(OUT / f'{n}.step')))
    lift = lambda z, flip=False: M4(rot('x', math.pi) if flip else np.eye(3), (0, 0, z)); ringof = lambda sh, n, r, off=.5: [(sh, M4(rot('z', a), (r * math.cos(a), r * math.sin(a), 0))) for a in (2 * math.pi * (i + off) / n for i in range(n))]
    P = {n: rd(n) for n in PARTS if n not in ('blade_segment_25', 'blade_root_cutaway', 'spinner_panel')}; w = 5 if stud_d < 64 else 8; wh = 5 if hub_d < 64 else 8; wm = 5 if main_d < 64 else 8; zs = z_in_bot - sleeve_l - root_R
    bolt = group('blade_stud_set', [(P['blade_stud'], lift(zs - stud_out)), (P['washer'], lift(zs - w)), (P['nut'], lift(zs - w, True)), (P['root_insert'], lift(0))])
    hb = group('hub_stud_set', [(P['hub_stud'], lift(Bg.zt + hub_stud_out, True)), (P['hub_washer'], lift(Bg.zt)), (P['hub_nut'], lift(Bg.zt + wh))])
    rol = []
    for z, sh, n, r, ax in ((Bg.z1 - roller_d / 2, 'pitch_roller_axial', axial_n, race_mid, 1), (Bg.z4 + roller_d / 2, 'pitch_roller_axial', axial_n, race_mid, 1), ((Bg.z2 + Bg.z3) / 2, 'pitch_roller_radial', radial_n, nose_ro + radial_d / 2, 0)):
        for i in range(n): a = 2 * math.pi * (i + .5) / n; rol.append((P[sh], M4(rot('z', a) @ (rot('y', math.pi / 2) if ax else np.eye(3)), (r * math.cos(a), r * math.sin(a), z))))
    drive = group('pitch_drive', [(P['pitch_gearbox'], np.eye(4)), (P['pitch_motor'], np.eye(4)), (P['pitch_pinion'], np.eye(4)), (P['pitch_drive_bracket'], np.eye(4))]); I = np.eye(4)
    one_blade = group('blade_set', [(P[n], I) for n in ('blade', 'pitch_bearing_inner', 'pitch_bearing_outer_upper', 'pitch_bearing_outer_lower', 'pitch_bearing_nut_ring', 'pitch_seal', 'stiffener_plate', 'spinner_collar')] + [(group('blade_studs', ringof(bolt, stud_n, in_bcd / 2)), I), (group('hub_studs', ringof(hb, hub_n, out_bcd / 2)), I), (group('pitch_rollers', rol), I)] + [(drive, M4(rot('z', a), (pinion_cr * math.cos(a), pinion_cr * math.sin(a), 0))) for a in drive_angles])
    top = [(P[n], I) for n in ('hub', 'hub_front_cover', 'spinner', 'spinner_hatch', 'spinner_frame')] + [(P['spinner_mount'], M) for M in __import__('spinner').mount_places()]
    ms = group('main_shaft_bolt_set', [(P['main_shaft_bolt'], lift(-main_out)), (P['hub_washer'], lift(-wm)), (P['hub_nut'], lift(-wm, True))]) if main_d == hub_d else P['main_shaft_bolt']
    top += [(ms, M4(rot('x', a) @ rot('y', math.pi / 2), (flange_x - main_flange_t, -main_bcd / 2 * math.sin(a), main_bcd / 2 * math.cos(a)))) for a in (2 * math.pi * (i + .5) / main_n for i in range(main_n))]
    for k in range(3): _, R = H.blade_plane(k); top.append((one_blade, M4(R, R @ np.array([0, 0, root_R]))))
    top = group('rotor', top); app = XCAFApp_Application.GetApplication_s(); doc = TDocStd_Document(TCollection_ExtendedString('XmlOcaf')); app.InitDocument(doc); st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()); XCAFDoc_ShapeTool.SetAutoNaming_s(False); st.AddShape(top, True)
    for sh, n in names:
        lab = st.FindShape(sh, False)
        if not lab.IsNull(): TDataStd_Name.Set_s(lab, TCollection_ExtendedString(n))
    wr = STEPCAFControl_Writer(); wr.SetNameMode(True); Interface_Static.SetCVal_s('write.step.unit', 'MM'); Interface_Static.SetIVal_s('write.surfacecurve.mode', 0); wr.Transfer(doc, STEPControl_AsIs); f = HERE / 'rotor.step'; wr.Write(str(f)); trim(f); return f.stat().st_size / 1e6
PRINT = {'hub': (40, 'the casting, front opening down'), 'spinner': (40, 'slips over the hub, nose up'), 'pitch_bearing_inner': (40, 'three of them, teeth inside'), 'pitch_bearing_outer_upper': (40, 'three of them'), 'pitch_bearing_outer_lower': (40, 'three of them'), 'stiffener_plate': (40, 'three of them'), 'pitch_drive_bracket': (10, 'on its bolted face'), 'pitch_pinion': (5, 'teeth up'), 'root_insert': (5, 'the threaded steel carrot glued into the blade root'), 'blade_stud': (5, 'lying down'), 'nut': (2, 'M48')}
def stl(name):
    """A printable, closed mesh at 1 to k, laid at z = 0. Fine enough that no flat is wider than 0.05 mm off the true curve on the print."""
    import trimesh
    k, what = PRINT[name]; d = HERE / 'stl'; d.mkdir(exist_ok=True); p = bd.scale(__import__('spinner').shell_spin() if name == 'spinner' else bd.import_step(str(OUT / f'{name}.step')), 1 / k * s ** 0); f = d / f'{name}_1to{k}.stl'; bd.export_stl(p, str(f), tolerance=.05, angular_tolerance=.3)
    m = trimesh.load(f); turn = {'hub': ('y', -90), 'spinner': ('y', 90), 'pitch_drive_bracket': ('x', 180), 'blade_stud': ('y', 90)}.get(name)
    if turn: m.apply_transform(M4(rot(turn[0], math.radians(turn[1]))))
    m.merge_vertices(digits_vertex=3); m.update_faces(m.nondegenerate_faces()); m.apply_translation([0, 0, -m.bounds[0][2]]); m.export(f); return f'{f.name:40s}{"closed" if m.is_watertight else "NOT CLOSED"}  {" x ".join(f"{q:.0f}" for q in m.extents)} mm  {f.stat().st_size / 1e6:.1f} MB  {what}'
def export(name):
    t = time.time(); p = PARTS[name](); 
    if not isinstance(p, bd.Compound) or not p.label: p.label = name
    OUT.mkdir(exist_ok=True); f = OUT / f'{name}.step'; bd.export_step(p, str(f), write_pcurves=False); trim(f); ok = all(q.is_valid for q in bd.import_step(str(f)).solids())      # judged by what a reader gets back from the file
   
    return name, len(p.solids()), ok, p.volume, f.stat().st_size / 1e6, time.time() - t
if __name__ == '__main__':
    todo = [q for q in sys.argv[1:] if q not in ('assembly', 'stl')] or (list(PARTS) if len(sys.argv) < 2 else []); bad = []; cached_hub()
    with ProcessPoolExecutor(4) as ex:
        for f in as_completed([ex.submit(export, n) for n in todo]):
            n, k, ok, vol, mb, dt = f.result(); print(f'{n:28s}{k:4d} solids {"valid" if ok else "NOT VALID"}  {vol / 1e9:9.4f} m3  {mb:6.2f} MB  {dt:5.1f} s', flush=True)
            if not ok: bad.append(n)
            if mb > 20: bad.append(n + ' is over 20 MB')
    if len(sys.argv) < 2 or 'stl' in sys.argv:
        with ProcessPoolExecutor(4) as ex:
            for q in ex.map(stl, PRINT): print(q, flush=True); bad += [q.split()[0]] if 'NOT CLOSED' in q else []
    if len(sys.argv) < 2 or 'assembly' in sys.argv:
        mb = assembly(); print(f'rotor.step {mb:.1f} MB'); bad += ['rotor.step is over 20 MB'] if mb > 20 else []
    if bad: raise SystemExit('faults: ' + ', '.join(bad))
