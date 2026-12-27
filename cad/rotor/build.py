"""Builds the rotor: STEP per part, area assembly, STL, DXF and rotor.glb for the page.
python cad/rotor/build.py          everything
python cad/rotor/build.py glb      only the page model (fast)
"""
import sys, time, json, math
from concurrent.futures import ProcessPoolExecutor
import numpy as np, build123d as bd
from params import *
import params as P
from lib import *
HERE = Path(__file__).resolve().parent; T0 = time.time()
say = lambda *a: print(f'{time.time() - T0:6.1f} s', *a, flush=True)
FIN = {'gelcoat': 'laminate_gelcoat', 'triax_outer': 'laminate_bare', 'triax_inner': 'laminate_bare', 'cap': 'carbon', 'foam': 'foam', 'glass': 'laminate_bare', 'web_core': 'foam', 'web_skin': 'laminate_bare', 'web_foot': 'laminate_bare', 'bond': 'bond', 'le_lip': 'laminate_bare', 'conductor': 'cable'}
MAT = {'gelcoat': ('polyurethane gelcoat', 'sprayed in the mould'), 'triax_outer': ('glass triax, epoxy', 'vacuum infused'), 'triax_inner': ('glass triax, epoxy', 'vacuum infused'), 'cap': ('carbon UD', 'pultruded planks, infused into the shell'), 'foam': ('PET foam 130 kg/m3', 'cut, grooved, infused'), 'glass': ('glass UD, epoxy', 'vacuum infused'), 'web_core': ('PET foam', 'infused with the web'), 'web_skin': ('glass biax +-45, epoxy', 'vacuum infused'), 'web_foot': ('glass biax +-45, epoxy', 'infused with the web'), 'bond': ('epoxy or MMA structural adhesive', 'bonded, 10 mm nominal'), 'le_lip': ('glass biax, epoxy', 'hand laid'), 'conductor': ('tinned copper 95 mm2', 'clipped to the forward web')}

def cached_hub():
    """The casting takes half a minute to blend, so keep it until its source or its numbers change."""
    import hashlib, hub
    k = hashlib.md5(((HERE / 'hub.py').read_text() + json.dumps({a: b for a, b in summary().items() if a in (HERE / 'hub.py').read_text()}, sort_keys=True)).encode()).hexdigest()[:10]; f = ROOT / f'build/hub_{k}.step'
    if not f.exists(): f.parent.mkdir(exist_ok=True); bd.export_step(hub.build()[0], str(f))
    return bd.import_step(str(f)).solids()[0]
def job(name):
    """Tessellated solids for the page, in parallel."""
    import hub, bearing as b, hw, spinner
    q = {'hub': lambda: mesh(cached_hub(), 16 * s, .5), 'inner_ring': lambda: mesh(b.inner_ring(), 4 * s, .16), 'outer_upper': lambda: mesh(b.outer_ring('upper', plain=True), 6 * s, .13), 'outer_lower': lambda: mesh(b.outer_ring('lower', plain=True), 6 * s, .13),
         'outer_upper_cut': lambda: mesh(sector(b.outer_ring('upper', plain=True)), 6 * s, .13), 'outer_lower_cut': lambda: mesh(sector(b.outer_ring('lower', plain=True)), 6 * s, .13),
         'plate': lambda: mesh(b.plate(), 6 * s, .13), 'nut_ring': lambda: mesh(b.nut_ring(), 6 * s, .13), 'seal': lambda: mesh(b.seal(), 4 * s, .16), 'pinion': lambda: mesh(b.pinion(), 2, .4), 'gearbox': lambda: mesh(b.gearbox()[0], 4 * s, .35), 'bracket': lambda: mesh(b.bracket(False), 4 * s, .35), 'bracket_bolt': lambda: (lambda zf: cat(rod(THREADS[brk_d][2] / 2 / math.cos(math.pi / 6), zf - .63 * brk_d, zf, 6, (True, False), False), rod(brk_d / 2, zf, zf + 50 * s + 1.5 * brk_d, 6, (False, True))))(z_hubface - pad_h - root_R - 50 * s), 'motor': lambda: mesh(b.motor(b.gearbox()[1]), 3 * s, .5),
         'roller': lambda: mesh(b.roller(roller_d, roller_l), 2, .7), 'radial': lambda: mesh(b.roller(radial_d, radial_d * 1.2), 2, .8), 'spinner_panel': lambda: mesh(spinner.panel(), 24 * s, .45), 'spinner_cap': lambda: mesh(spinner.nose_cap(), 24 * s, .5), 'spinner_hatch': lambda: mesh(spinner.hatch(), 20 * s, .7), 'spinner_frame': spinner.page_frame, 'spinner_mount': spinner.page_mount, 'spinner_mount_head': spinner.page_mount_head, 'spinner_seam': spinner.page_seam, 'collar': lambda: mesh(spinner.collar(), 6 * s, .16),
         'stud_blade': lambda: (page_set(stud_d, z_in_bot - sleeve_l - root_R, -1, stud_len, (True, True))), 'stud_hub': lambda: page_set(hub_d, b.zt, 1, hub_stud_out + ring_h + 2 * hub_d, (False, True)), 'insert': lambda: mesh(insert(), 2, .5), 'stud_main': lambda: moved(page_set(main_d, 0, -1, stud_out_main + main_flange_t + main_d, (True, False)), M4(rot('y', math.pi / 2), (flange_x - main_flange_t, 0, 0)))}
    import interior as it
    q.update({'front_cover': it.front_cover, 'loom': it.cables, 'rungs': it.rungs, 'cabinet': it.cabinet, 'blade_hatch': it.blade_hatch, 'grease': it.grease})
    return name, q[name]()
CUT = (math.radians(196), math.radians(232))      # the opened part of blade 1's outer ring, on the upwind side
def sector(sol):
    r = out_od; a, b_ = CUT; m = (a + b_) / 2; pts = [(0, 0)] + [(r * math.cos(q), r * math.sin(q)) for q in (a, m, b_)]
    return one(sol - bd.Solid.extrude(bd.Face(bd.Wire.make_polygon([bd.Vector(x, y, -3 * ring_h) for x, y in pts], close=True)), bd.Vector(0, 0, 6 * ring_h)))
stud_len = stud_out + sleeve_l + in_h + plate_t + thread_start + stud_engage
def page_set(d, z, sg, L, ends):
    """The same stud, washer and nut with few triangles: 850 of them are on screen at once. sg: which way the nut looks."""
    T = THREADS[d]; w = 5 if d < 64 else 8; o = round(T[3] + 5 + d) if d < 64 else round(T[3] + 8 + d); q = lambda a, b_: (min(z + sg * a, z + sg * b_), max(z + sg * a, z + sg * b_))
    top = (sg < 0, sg > 0); r0, r1 = q(o, o - L); return cat(rod(d / 2, r0, r1, 8, ends), rod(T[2] / 2 / math.cos(math.pi / 6), *q(w, w + T[3]), 6, top, False), rod(T[4] / 2, *q(0, w), 10, top))
def stud_set(d, L, zbot):
    """Stud, washer and nut as they sit: nut under the inner ring, thread up in the blade insert."""
    import hw
    up = bd.Pos(0, 0, zbot - stud_out); w = 5 if d < 64 else 8
    return bd.Compound([up * hw.stud(d, L, stud_out + d * .6, stud_engage + 8), bd.Pos(0, 0, zbot - w) * hw.washer(d), bd.Pos(0, 0, zbot - w) * (bd.Rot(180, 0, 0) * hw.nut(d))])
def hub_set():
    import hw, bearing as b
    d = hub_d; w = 5 if d < 64 else 8; L = hub_stud_out + ring_h + 2 * d + 10
    return bd.Compound([bd.Pos(0, 0, b.zt + hub_stud_out) * (bd.Rot(180, 0, 0) * hw.stud(d, L, hub_stud_out + d * .6, 2 * d)), bd.Pos(0, 0, b.zt) * hw.washer(d), bd.Pos(0, 0, b.zt + w) * hw.nut(d)])
def insert():
    d, L = insert_od, insert_len; b = turned([(stud_d / 2, 0), (d / 2, 0), (d / 2, L * .55), (d / 2 * .72, L), (stud_d / 2, L)]); return b
def main_set():
    """Hub to main shaft bolt, seen from inside the hub: axis along x, nut on the hub flange inside face."""
    import hw
    d = main_d; w = 8; x0 = flange_x - main_flange_t; L = stud_out_main + main_flange_t + 1.5 * d
    g = bd.Compound([bd.Pos(0, 0, -stud_out_main) * hw.stud(d, L, stud_out_main + d * .6, 1.5 * d), bd.Pos(0, 0, -w) * hw.washer(d), bd.Pos(0, 0, -w) * (bd.Rot(180, 0, 0) * hw.nut(d))])
    return bd.Pos(x0, 0, 0) * (bd.Rot(0, 90, 0) * g)
stud_out_main = round((tool(main_d)['out_min'] + tool(main_d)['out_max']) / 2)
JOBS = ['hub', 'inner_ring', 'outer_upper', 'outer_lower', 'outer_upper_cut', 'outer_lower_cut', 'plate', 'nut_ring', 'seal', 'pinion', 'gearbox', 'motor', 'roller', 'radial', 'spinner_panel', 'spinner_cap', 'spinner_hatch', 'spinner_frame', 'spinner_mount', 'spinner_mount_head', 'spinner_seam', 'collar', 'stud_blade', 'stud_hub', 'insert', 'stud_main', 'front_cover', 'loom', 'rungs', 'cabinet', 'blade_hatch', 'grease', 'bracket', 'bracket_bolt']

def glb(path):
    import bearing as b, blade as bl
    with ProcessPoolExecutor(8) as ex: M = dict(ex.map(job, JOBS))
    say('meshes ready'); g = Glb(); ex_ = lambda m, p, f, **k: dict(material=m, process=p, finish=f, **k); st = '42CrMo4+QT'
    root = g.node('rotor'); hb = g.node('hub', root, g.geo('hub', M['hub'], 'cast_paint'), extras=ex_('EN-GJS-400-18-LT', 'sand cast, pads machined', 'cast_paint'))
    grp = g.node('main_shaft_bolts', root); k = g.geo('main_shaft_bolt', M['stud_main'], 'galvanised')
    for i in range(main_n): a = 2 * math.pi * (i + .5) / main_n; g.node(f'main_shaft_bolt_{i + 1}', grp, k, M4(rot('x', a), rot('x', a) @ np.array([0, 0, main_bcd / 2])))
    import spinner as SP; gel = ex_('glass skins on PET foam', 'vacuum infused, trimmed', 'laminate_gelcoat'); sg = g.node('spinner', root, extras=dict(gel, count='six panels and a nose cap')); V_, N_, F_ = M['spinner_panel']; mir = (V_ * [1, -1, 1], N_ * [1, -1, 1], F_[:, ::-1])
    for k in range(6): g.node(f'spinner_{k + 1}', sg, g.geo('spinner_panel_' + 'ab'[k % 2], mir if k % 2 else M['spinner_panel'], 'laminate_gelcoat'), M4(rot('x', math.radians(120 * (k // 2)))), extras=gel)
    g.node('spinner_7', sg, g.geo('spinner_nose_cap', M['spinner_cap'], 'laminate_gelcoat'), extras=dict(gel, what='nose cap')); g.node('spinner_hatch', root, g.geo('spinner_hatch', M['spinner_hatch'], 'laminate_gelcoat'), extras=ex_('glass laminate', 'vacuum infused', 'laminate_gelcoat', opens=f'{2 * SP.hatch_r:.0f} mm, the way out to the blades'))
    g.node('spinner_frame', root, g.geo('spinner_frame', M['spinner_frame'], 'galvanised'), extras=ex_('S355J2H, zinc coated', 'tube, rolled, clamped; struts on pins', 'galvanised'))
    sm = g.node('spinner_mounts', root, extras=ex_('steel shoe, natural rubber', 'bought', 'rubber', count=sum(SP.mounts))); k = g.geo('spinner_mount', M['spinner_mount'], 'rubber'); kh = g.geo('spinner_mount_screw', M['spinner_mount_head'], 'galvanised')
    for i, m_ in enumerate(SP.mount_places()): n_ = g.node(f'spinner_mount_{i + 1}', sm, k, m_); g.node(f'spinner_mount_head_{i + 1}', n_, kh)
    ss = g.node('spinner_seam_screws', root, extras=ex_('8.8, zinc flake', 'bought', 'galvanised', count=SP.seam_screws())); k = g.geo('spinner_seam_screw', M['spinner_seam'], 'galvanised')
    for i, m_ in enumerate(SP.seam_places()): g.node(f'spinner_seam_screw_{i + 1}', ss, k, m_)
    segs = {'blade_root_cutaway': bl.segment(0, 3600 * s, 4, (1300 * s, 700 * s, 700 * s, 0), webs=False), 'blade_segment_25': bl.segment(.235 * bl.Lb, .235 * bl.Lb + 4500 * s, 4, (1100 * s, 800 * s, 400 * s, 0))}
    import interior as it
    hi = g.node('hub_interior', root); A = ex_
    g.node('hub_front_cover', hi, g.geo('front_cover', M['front_cover'], 'galvanised'), extras=A('S355J2, zinc coated', 'plate, laser cut, welded', 'galvanised', opens='hatch 700 mm'))
    g.node('hub_cable_loom', hi, g.geo('loom', M['loom'], 'cable'), extras=A('copper, halogen free sheath', 'bought', 'cable'))
    for b_ in range(3):
        az = math.pi / 3 * (1 + 2 * b_); g.node(f'hub_rungs_{b_ + 1}', hi, g.geo('rungs', M['rungs'], 'galvanised'), M4(rot('x', az)), extras=A('S235, zinc coated', 'bar, bent, welded to pads', 'galvanised'))
        for nm, x_, da in ((f'hub_cabinet_drive_{b_ + 1}', 500 * it.sc + 170 * it.sc - 220 * s, 11.5 + 40 * (it.sc - s if it.sc > s else 0)), (f'hub_cabinet_capacitor_{b_ + 1}', 500 * it.sc + 170 * it.sc - 220 * s, -11.5 - 40 * (it.sc - s if it.sc > s else 0))):
            g.node(nm, hi, g.geo('cabinet_' + ('a' if da > 0 else 'b'), it.on_wall(M['cabinet'], x_, math.radians(da)), 'cast_paint'), M4(rot('x', az)), extras=A('sheet steel, painted', 'folded, welded', 'cast_paint', holds='pitch converter' if da > 0 else 'capacitors that feather the blade when the grid is gone'))
    for kb in range(3):
        R = rot('x', 2 * math.pi * kb / 3) @ rot('y', -cone); n = kb + 1
        fr = g.node(f'blade_{n}', root, m=M4(R, R @ np.array([0, 0, root_R])), extras={'note': 'blade frame: origin at the blade root plane, z along the pitch axis'})
        fx = g.node(f'pitch_fixed_{n}', fr); pt = g.node(f'pitch_{n}', fr, extras={'turns': 'rotate about local z by minus the pitch angle (feather is negative z)'})
        c = '_cut' if n == 1 else ''
        for q in ('upper', 'lower'): g.node(f'pitch_bearing_outer_{q}_{n}', fx, g.geo(f'outer_{q}{c}', M[f'outer_{q}{c}'], 'machined'), extras=ex_(st, 'ring rolled, turned, raceways induction hardened', 'machined'))
        g.node(f'pitch_bearing_inner_{n}', pt, g.geo('inner_ring', M['inner_ring'], 'machined'), extras=ex_(st, 'ring rolled, turned, gear cut, raceways induction hardened and ground', 'machined'))
        g.node(f'pitch_bearing_seal_{n}', pt, g.geo('seal', M['seal'], 'rubber'), extras=ex_('NBR', 'extruded, joined', 'rubber'))
        g.node(f'pitch_bearing_nut_ring_{n}', pt, g.geo('nut_ring', M['nut_ring'], 'machined'), extras=ex_('42CrMo4+QT', 'ring rolled, turned, drilled', 'machined'))
        g.node(f'stiffener_plate_{n}', pt, g.geo('plate', M['plate'], 'cast_paint'), extras=ex_('S355NL', 'plate, flame cut, both faces milled', 'cast_paint'))
        g.node(f'spinner_collar_{n}', fx, g.geo('collar', M['collar'], 'rubber'), extras=ex_('EPDM brush seal on a glass ring', 'bonded', 'rubber'))
        for nm, mm, cnt, bcd, par in (('blade_stud', 'stud_blade', stud_n, in_bcd, pt), ('hub_stud', 'stud_hub', hub_n, out_bcd, fx)):
            gg = g.node(f'{nm}s_{n}', par, extras=ex_('42CrMo4 10.9', 'turned, threads rolled after heat treatment, zinc flake', 'galvanised', count=cnt, thread=f'M{stud_d}'))
            for i in range(cnt):
                a = 2 * math.pi * (i + .5) / cnt
                if n == 1 and nm == 'hub_stud' and CUT[0] - .01 < a < CUT[1] + .01: continue
                g.node(f'{nm}_{n}_{i + 1}', gg, g.geo(nm, M[mm], 'galvanised'), M4(rot('z', a), (bcd / 2 * math.cos(a), bcd / 2 * math.sin(a), 0)))
        g.node(f'blade_hatch_{n}', pt, g.geo('blade_hatch', M['blade_hatch'], 'galvanised'), extras=ex_('S355J2, zinc coated', 'plate, laser cut', 'galvanised'))
        g.node(f'grease_pump_{n}', fx, g.geo('grease_pump', M['grease'][0], 'cast_paint'), extras=ex_('bought unit', 'bought', 'cast_paint')); g.node(f'grease_lines_{n}', fx, g.geo('grease_lines', M['grease'][1], 'rubber'), extras=ex_('hydraulic hose DN6', 'bought', 'rubber'))
        for j, a in enumerate(drive_angles):
            d = g.node(f'pitch_drive_{n}_{j + 1}', fx, m=M4(rot('z', a), (pinion_cr * math.cos(a), pinion_cr * math.sin(a), 0)))
            g.node(f'pitch_gearbox_{n}_{j + 1}', d, g.geo('gearbox', M['gearbox'], 'cast_paint'), extras=ex_('EN-GJS-500-7 housing, 18CrNiMo7-6 gears', 'cast, machined', 'cast_paint'))
            g.node(f'pitch_drive_bracket_{n}_{j + 1}', d, g.geo('bracket', M['bracket'], 'cast_paint'), extras=ex_('S355J2', 'plate, laser cut, welded, both pads milled', 'cast_paint'))
            gb = g.node(f'drive_bracket_bolts_{n}_{j + 1}', d, extras=ex_('10.9, zinc flake', 'bought', 'galvanised', count=len(brk_bolts), thread=f'M{brk_d}'))
            for i, (r_, y_) in enumerate(brk_bolts): g.node(f'drive_bracket_bolt_{n}_{j + 1}_{i + 1}', gb, g.geo('bracket_bolt', M['bracket_bolt'], 'galvanised'), m=M4(np.eye(3), (r_ - pinion_cr, y_, 0)))
            g.node(f'pitch_motor_{n}_{j + 1}', d, g.geo('motor', M['motor'], 'cast_paint'), extras=ex_('cast iron frame', 'bought', 'cast_paint'))
            g.node(f'pitch_pinion_{n}_{j + 1}', d, g.geo('pinion', M['pinion'], 'oiled'), extras=ex_('18CrNiMo7-6', 'hobbed, case hardened, ground', 'oiled', turns=f'rotate about local z by pitch angle times {gear_z / pinion_z:.4f}, same way as the ring'))
        if n == 1:
            gg = g.node('pitch_rollers_1', fx, extras=ex_('100Cr6', 'turned, hardened, ground', 'ground'))
            for z, nm, cnt, rr in ((b.z1 - roller_d / 2, 'roller', axial_n, race_mid), (b.z4 + roller_d / 2, 'roller', axial_n, race_mid), ((b.z2 + b.z3) / 2, 'radial', radial_n, nose_ro + radial_d / 2)):
                for i in range(cnt):
                    a = 2 * math.pi * (i + .5) / cnt
                    if not CUT[0] - .03 < a < CUT[1] + .03: continue
                    Q = rot('z', a) @ (rot('y', math.pi / 2) if nm == 'roller' else np.eye(3)); g.node(f'{nm}_{int(-z)}_{i + 1}', gg, g.geo(nm, M[nm], 'ground'), M4(Q, (rr * math.cos(a), rr * math.sin(a), z)))
            gg = g.node('root_inserts_1', pt, extras=ex_('42CrMo4+QT', 'turned, thread cut, grooved and blasted, bonded into the root by infusion', 'machined', count=stud_n))
            for i in range(stud_n): a = 2 * math.pi * (i + .5) / stud_n; g.node(f'root_insert_{i + 1}', gg, g.geo('insert', M['insert'], 'machined'), M4(rot('z', a), (in_bcd / 2 * math.cos(a), in_bcd / 2 * math.sin(a), 0)))
            for sn, (z0, z1) in {'blade_segment_25': (.235 * bl.Lb + 60, .235 * bl.Lb + 4500 * s - 60)}.items():
                c_, k_, st_ = it.blade_run(z0, z1); g.node('down_conductor_25', pt, g.geo('conductor', c_, 'cable'), extras=ex_(*MAT['conductor'], 'cable')); g.node('down_conductor_clips_25', pt, g.geo('clips', k_, 'rubber'), extras=ex_('polyamide', 'moulded, bonded', 'rubber')); g.node('cap_bonding_strap_25', pt, g.geo('strap', st_, 'brass'), extras=ex_('tinned copper braid', 'bonded to the carbon cap so lightning cannot jump through the web', 'brass'))
            g.node('blade_walkway', pt, g.geo('walkway', it.walkway(3500 * s), 'laminate_bare'), extras=ex_('glass grating', 'pultruded, bonded brackets', 'laminate_bare'))
            for sn, S in segs.items():
                sg = g.node(sn, pt)
                for lay, v in S.items(): g.node(f'{sn}_{lay}', sg, g.geo(f'{sn}_{lay}', v, FIN[lay]), extras=ex_(*MAT[lay], FIN[lay]))
    g.save(path, {'up': 'z', 'units': 'metres', 'frame': 'rotor frame: origin at the hub centre, x downwind along the shaft, blade 1 along +z, cone included; tilt and azimuth are the caller\'s', 'triangles_stored': g.tris, 'triangles_drawn': g.drawn, 'pitch_gear_ratio': gear_z / pinion_z, 'scale': s})
    say(f'{path.name}: {g.tris} triangles stored, {g.drawn} drawn, {len(g.nodes)} nodes, {path.stat().st_size / 1e6:.2f} MB')
    for nme, i in sorted(g.gi.items(), key=lambda q: -g.mt[q[1]])[:14]: print('      ', nme, g.mt[i])
if __name__ == '__main__':                                                  # python cad/rotor/build.py glb: only the page model. Without a word: everything, numbers and parts list, page model, clash check, STEP, rotor.step, STL
    import subprocess
    run = lambda *a: subprocess.run([sys.executable, *map(str, a)], check=True)
    if 'glb' not in sys.argv: run(HERE / 'design.py'); run(HERE / 'parts.py')
    glb(HERE / 'rotor.glb')
    if 'glb' not in sys.argv: run(HERE / 'clash.py'); run(HERE / 'solids.py')
