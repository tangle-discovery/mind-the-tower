"""Layout of the support structure: one place that turns build/derived.json and design.json into every dimension.
The CAD, the drawings, the analysis and the page model all call layout(). Lengths in metres, masses in kg.
Frame: origin on the tower axis at mean sea level, x downwind, y left looking downwind, z up.
"""
import hashlib, json, math, os, pathlib, subprocess, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
RHO = 7850.0  # plate steel; the reference report's Table 4-1 value (its yaml uses 7800)
# d: (pitch, nut across flats, nut height, washer od, washer thickness, clearance hole) mm. Narrow nuts as on the tensioner makers' own charts (HV nuts are 5 mm wider and would cost 2% of the studs); ISO 273 medium holes. analysis/support/rules.json 6.1, 6.2
BOLTS = {30: (3.5, 46, 25.6, 56, 5, 33), 36: (4, 55, 31, 66, 6, 39), 42: (4.5, 65, 34, 78, 8, 45), 48: (5, 75, 38, 92, 8, 52), 56: (5.5, 85, 45, 105, 10, 62),
         64: (6, 95, 51, 115, 10, 70), 72: (6, 105, 58, 125, 10, 78), 80: (6, 115, 64, 140, 12, 86), 90: (6, 130, 72, 160, 12, 96)}
# slim tensioners for 10.9 studs, diameter and height, mm: ITH catalogue page 10 (rules.json 6.3). M80 and M90 are made on request: carried on along the same line, a maker's offer would settle it
TOOLS = {48: (142, 152), 56: (165, 182), 64: (189, 199), 72: (214, 217), 80: (237, 240), 90: (267, 270)}
FYB, FUB = 900.0, 1000.0  # MPa, property class 10.9

# ---- which machine: the published walls with their faults, or the one we would build
def _json(p): return json.loads(pathlib.Path(p).read_text())
def design_name(): n = os.environ.get('SUPPORT_DESIGN') or (_json(ROOT / 'machine.json').get('support_design') if (ROOT / 'machine.json').exists() else None) or _json(HERE / 'design.json')['support_design']['value']; return n if n in ('reference', 'corrected') else sys.exit(f'support: support_design is "{n}", use reference or corrected')
def top_name(): n = os.environ.get('TOP_MASS') or ('reference' if design_name() == 'reference' else 'drawn'); return n if n in ('reference', 'drawn') else sys.exit(f'support: TOP_MASS is "{n}", use reference or drawn')
def top_mass(D, which=None):
    """What sits on the tower top flange. reference: the published masses. drawn: build/masses.json, weighed from the parts lists by tools/weigh.py. Overhang is how hard its weight pulls the tower forward."""
    which = which or top_name(); s = D['scale']; M = D['masses']; g = D['geometry']; B = D['blade']
    if which == 'reference':
        x = [v * g['blade_length_m'] + g['hub_radius_m'] for v in B['span']]; r2 = sum((B['mass_kg_m'][i] * x[i] ** 2 + B['mass_kg_m'][i + 1] * x[i + 1] ** 2) / 2 * (x[i + 1] - x[i]) for i in range(len(x) - 1)); m = M['hub_kg'] + M['nacelle_kg'] + M['yaw_bearing_kg'] + 3 * B['mass_kg']; bare = m - 3 * B['mass_kg']
        return dict(which=which, mass_kg=m, z_m=4.598 * s, x_m=-7.32 * s, I_kgm2=1.5 * r2 + 3 * B['mass_kg'] * (4.1 * s) ** 2 + M['nacelle_kg'] * (3.5 * s) ** 2, overhang_Nm=m * 9.81 * 7.32 * s, blade_kg=B['mass_kg'], bare_kg=bare, bare_I_kgm2=M['nacelle_kg'] * (3.5 * s) ** 2, source='published workbook, RNA row')
    p = ROOT / 'build/masses.json'
    if not p.exists():
        r = subprocess.run([sys.executable, str(ROOT / 'tools/weigh.py')], capture_output=True, text=True)
        if r.returncode: raise SystemExit('support: build/masses.json is missing and tools/weigh.py cannot make it. Build cad/rotor and cad/nacelle first, or set TOP_MASS=reference.\n' + r.stderr[-800:])
    W = _json(p); f = s / W['scale']; t = W['tower_top']; n = 3 * W['blade']['mass_kg']
    return dict(which=which, mass_kg=t['mass_kg'] * f ** 3, z_m=t['centre_m'][2] * f, x_m=t['centre_m'][0] * f, I_kgm2=t['inertia_about_centre_kgm2'][1] * f ** 5, overhang_Nm=-t['mass_kg'] * 9.81 * t['centre_m'][0] * f ** 4, blade_kg=W['blade']['mass_kg'] * f ** 3, bare_kg=(t['mass_kg'] - n) * f ** 3, bare_I_kgm2=(W['nacelle']['inertia_kgm2'][1] + W['hub']['mass_kg'] * (W['hub']['centre_m'][0] - W['nacelle']['centre_m'][0]) ** 2 / 2) * f ** 5, source='build/masses.json')

def bolt(d, tools='maker', preload=0.7 * FUB):
    P, af, m, wod, wt, dh = BOLTS[d]
    As = math.pi / 4 * (d - 0.9382 * P) ** 2
    Fp = preload * As  # N. 0.7 of the tensile strength on the stress area (rules.json 4.3); the first draft took 0.7 of yield
    if tools == 'maker': tool_od, tool_h = TOOLS.get(d, (5 * math.ceil(2.96 * d / 5), 5 * math.ceil(3.05 * d / 5)))
    else:  # the first draft's own sum: 1500 bar, one annular piston, 10% overpull, 16 mm wall. 3 to 5% too narrow against real tools; kept so that the reference design does not move
        need = 1.10 * 0.7 * FYB * As / 150.0; rod = 1.45 * d; tool_od = 5 * math.ceil((math.sqrt(need * 4 / math.pi + rod ** 2) + 2 * 0.17 * d) / 5); tool_h = 5 * math.ceil(2.35 * d / 5)
    return dict(d=d, P=P, af=af, m=m, wod=wod, wt=wt, dh=dh, As=As, Fp=Fp, tool_od=tool_od, tool_h=tool_h)

def pick_bolt(d_ref, s):
    want = d_ref * s
    if want > 90.1: raise SystemExit(f'support: bolt M{want:.0f} asked for, larger than M90; the flange idea stops here (rotor too large)')
    return min((k for k in BOLTS if k >= want - 1), default=90)  # next size up, never down

def lflange(od, t, d, clear, tf_factor, n_mult=4, face_z=0.0, up=True, name='', tools='maker', preload=0.7 * FUB, edge=None):
    """Ring flange, bolts inside. od, t shell in m. Returns metres, pitch chosen so a tool on one stud clears the next nut.
    a: bolt to the inside face of the shell. b: bolt to the free inner edge; edge sets it as a share of the lever to the shell middle, 1.25 at most counts for strength (rules.json 5.2)."""
    b = bolt(d, tools, preload); ri = od / 2 - t
    a = (b['tool_od'] / 2 + clear) / 1000
    rbc = ri - a
    pitch_min = max(b['tool_od'] / 2 + b['af'] / 2 / math.cos(math.pi / 6) + 4, 2.2 * d) / 1000
    n = int(2 * math.pi * rbc / pitch_min) // n_mult * n_mult
    bi = max((b['wod'] / 2 + 0.75 * d) / 1000, edge * (a + t / 2) if edge else 0)
    tf = math.ceil(tf_factor * d / 5) * 5 / 1000
    neck = 0.10 * min(1, d / 72)
    r_in = rbc - bi
    prof_area = (od / 2 - r_in) * tf + t * neck
    rc = ((od / 2 - r_in) * tf * (od / 2 + r_in) / 2 + t * neck * (od / 2 - t / 2)) / prof_area
    vol = 2 * math.pi * rc * prof_area - n * math.pi / 4 * (b['dh'] / 1000) ** 2 * tf
    return dict(name=name, od=od, t=t, ri_shell=ri, r_bc=rbc, r_in=r_in, tf=tf, neck=neck, h=tf + neck, a=a, b=bi, n=n, bolt=b, pitch=2 * math.pi * rbc / n, mass=vol * RHO, up=up, z=face_z)

def load(derived=None):
    p = pathlib.Path(derived or os.environ.get('DERIVED') or ROOT / 'build/derived.json')
    if not p.exists(): raise SystemExit(f'support: {p} is missing, run node model/derive.mjs first')
    return json.loads(p.read_text()), {k: v['value'] for k, v in json.loads((HERE / 'design.json').read_text()).items() if not k.startswith('_')}

def published(D, G):  # stations of the published table at this machine's heights, walls rounded to plate that can be ordered
    step = G['plate_thickness_step_mm']; rt = lambda mm: math.ceil(mm / step - 0.35) * step / 1000; rows = D['tower']['sections']
    return [dict(z0=round(a['z_m'], 2), z1=round(b['z_m'], 2), od0=a['od_m'], od1=b['od_m'], t=rt(a['wall_mm']), t_ref=a['wall_mm'] / 1000) for a, b in zip(rows[::2], rows[1::2]) if b['z_m'] - a['z_m'] > 0.05]
def stamp(D, G, W):  # everything the sizing depends on, its own code included, so that a stored design is never used for another machine
    A = ROOT / 'analysis/support'; code = b''.join(p.read_bytes() for p in (HERE / 'layout.py', HERE / 'size.py', A / 'demand.py', A / 'fatigue.py', A / 'buckling.py', A / 'flange.py', A / 'frequency.py', A / 'waves.py') if p.exists()); f = ROOT / 'analysis/loads/design_loads.json'; q = _json(f)['loads'] if f.exists() else {}; q = {k: q[k].get('governing_once_factored') for k in ('tower_base_bending_resultant', 'yaw_bearing_bending_resultant', 'mudline_bending_resultant', 'yaw_bearing_Mz', 'tower_base_Fx') if k in q}
    n = ROOT / 'cad/nacelle/interface.json'; nj = _json(n).get('tower_top_joint', {}) if n.exists() else {}; nj = {k: nj.get(k) for k in ('bolt_circle', 'bolts', 'thread', 'flange_thickness', 'flange_inside_diameter_max')}
    r = lambda v: {k: r(x) for k, x in v.items()} if isinstance(v, dict) else [r(x) for x in v] if isinstance(v, list) else float(f'{v:.6g}') if isinstance(v, (int, float)) else v
    return hashlib.sha1(code + (fb.read_bytes() if (fb := ROOT / 'analysis/loads/fatigue_bins.csv').exists() else b'') + json.dumps(r([D['geometry'], D['tower']['sections'], D['rating'], D['life_years'], D['site'], W, G, q, nj, BOLTS, TOOLS]), sort_keys=True).encode()).hexdigest()[:12]
def corrected(D, G):  # the sized design from cad/support/structure.json, sized again when anything it rests on has moved
    W = top_mass(D); k = stamp(D, G, W); p = HERE / 'structure.json'; c = _json(p).get('corrected', {}) if p.exists() else {}
    if c.get('stamp') != k:
        r = subprocess.run([sys.executable, str(HERE / 'size.py'), k], capture_output=True, text=True, env={**os.environ, 'SUPPORT_DESIGN': 'reference', 'TOP_MASS': top_name()}); sys.stderr.write('\n'.join(l for l in r.stdout.splitlines() if l.startswith(('size: tower top', 'size: structure', 'size: the damper'))) + '\n')  # its own process: the checks it uses are written against one layout at a time
        if r.returncode: raise SystemExit(r.stderr.strip()[-3000:])
        c = _json(p)['corrected']
    return c
def layout(derived=None, design=None, st=None, joints=None, damper=None):
    """design: reference or corrected (default from machine.json or design.json). st, joints, damper: the sizing hands its trial walls and joints in here."""
    D, G = load(derived); s = D['scale']; g = D['geometry']; design = design or design_name(); plate = published(D, G)
    if st is None and design == 'corrected': c = corrected(D, G); st, joints, damper = [dict(q) for q in c['stations']], c['joints'], c['damper']
    tb, tt, wd = g['tower_base_m'], g['tower_top_m'], g['water_depth_m']; st = st or plate
    pile = [q for q in st if q['z0'] < tb - 0.05]; tower = [q for q in st if q['z0'] >= tb - 0.05]
    if len(tower) != 10 or tb <= 2 or tt - tb < 20 or wd < 5: raise SystemExit(f'support: this yard builds towers on a pile in the sea: tower {tt - tb:.0f} m (at least 20), foot {tb:.1f} m above the water (at least 2), water {wd:.0f} m deep (at least 5). On land the tower needs a concrete foot, which nobody has drawn yet')
    tower[0]['z0'] = tb; tower[-1]['z1'] = tt; pile[-1]['z1'] = tb
    def od(z):
        for q in st:
            if q['z0'] - 0.02 <= z <= q['z1'] + 0.02: return q['od0'] + (q['od1'] - q['od0']) * (z - q['z0']) / (q['z1'] - q['z0'])
        raise ValueError(z)
    def wall(z, below=False):
        for q in (reversed(st) if not below else st):
            if q['z0'] - 0.02 <= z <= q['z1'] + 0.02: return q['t']
    L = dict(D=D, G=G, s=s, design=design, damper=damper, tb=tb, tt=tt, wd=wd, zmud=-wd, ztoe=st[0]['z0'], stations=st, tower=tower, pile=pile, od=od, wall=wall)
    # flanges: joint plane z, one ring above and one below
    cut = G['tower_section_stations']; zj = [tower[i]['z0'] for i in cut[:-1]] + [tt]
    zmp = L['zmp'] = round(tb * G['pile_flange_fraction'], 2)
    old = joints is None  # the reference keeps the first draft's joints: published walls have none of their own
    if old: joints = [dict(d=pick_bolt(d, s)) for d in G['bolts_by_joint']]
    kw = dict(tools='sum', preload=0.7 * FYB) if old else {}; L['flanges'] = []
    for i, (z, J) in enumerate(zip([zmp] + zj, joints)):
        d = J['d']; k = dict(kw, edge=J.get('edge')); tff = J.get('tf_factor', G['flange_thickness_factor']); lo = lflange(od(z), wall(z - 0.05, True), d, G['tool_clearance_mm'], tff, face_z=z, up=False, **k); hi = lflange(od(z), wall(z + 0.05) if z < tt else wall(tt), d, G['tool_clearance_mm'], tff, face_z=z, up=True, **k)
        r = min(lo['r_bc'], hi['r_bc']); ri = min(lo['r_in'], hi['r_in'])  # the two rings share the bolt circle of the thicker shell
        for f in (lo, hi): f['r_bc'] = r; f['r_in'] = ri; f['n'] = min(lo['n'], hi['n']); f['pitch'] = 2 * math.pi * r / f['n']
        if i == 5:  # the tower top ring is shared with the nacelle: circle, count and bore are what both sides agreed on
            tr = G['top_ring']; T_ = J.get('fixed') or {}; r = lo['r_bc'] = T_.get('bolt_circle', 2 * r) / 2; lo['n'] = T_.get('n', lo['n']); lo['pitch'] = 2 * math.pi * r / lo['n']; lo['a'] = lo['ri_shell'] - r
            lo['r_in'] = min(r - lo['b'], T_.get('inside_diameter', tr['inside_diameter'] * s) / 2) if J.get('fixed') else min(ri, tr['inside_diameter'] / 2 * s); lo['tf'] = max(lo['tf'], T_.get('thickness', round(tr['thickness'] * s, 3))); lo['h'] = lo['tf'] + lo['neck']; lo['b'] = r - lo['r_in']; m_ = (lo['od'] / 2 - lo['r_in']) * lo['tf']; lo['mass'] = RHO * (2 * math.pi * (lo['od'] / 2 + lo['r_in']) / 2 * m_ + 2 * math.pi * (lo['od'] / 2 - lo['t'] / 2) * lo['t'] * lo['neck'] - lo['n'] * math.pi / 4 * (lo['bolt']['dh'] / 1000) ** 2 * lo['tf'])
        L['flanges'].append(dict(id=['F0_pile_tp', 'F1_tower_base', 'F2', 'F3', 'F4', 'F5_tower_top'][i] if i in (0, 1, 5) else f'F{i}_section', z=z, d=d, n=lo['n'], lo=lo, hi=hi if z < tt - 0.01 else None, disc=G['yaw_disc_clamped_mm'] / 1000 * s))
    # shells into cans
    def cans(z0, z1, hmax, tag):
        out = []
        for q in st:
            a, b = max(z0, q['z0']), min(z1, q['z1'])
            if b - a < 0.02: continue
            n = math.ceil((b - a) / hmax - 1e-6)
            for i in range(n):
                c0, c1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
                od0, od1 = od(c0 + 1e-6) if c0 > a else od(a), od(c1)
                rm = (od0 + od1) / 4 - q['t'] / 2; slant = math.hypot(c1 - c0, (od1 - od0) / 2)
                k = max(1, math.ceil(math.pi * max(od0, od1) / G['plate_length_max']))
                out.append(dict(id=f'{tag}{len(out) + 1:02d}', z0=c0, z1=c1, od0=od0, od1=od1, t=q['t'], ground=bool(q.get('ground')), long_seams=k, mass=2 * math.pi * rm * q['t'] * slant * RHO))
        return out
    F = L['flanges']; L['sections'] = []
    for i in range(1, len(F) - 1):
        z0, z1 = F[i]['z'], F[i + 1]['z']; lo, hi = F[i]['hi'], F[i + 1]['lo']
        c = cans(z0 + lo['h'], z1 - hi['h'], G['can_height_max_tower'], f'T{i}-')
        L['sections'].append(dict(id=f'tower_section_{i}', z0=z0, z1=z1, cans=c, shell=sum(q['mass'] for q in c), flanges=lo['mass'] + hi['mass']))
    L['tp_cans'] = cans(zmp + F[0]['hi']['h'], tb - F[1]['lo']['h'], G['can_height_max_tower'], 'TP-')
    if design == 'corrected': L['shoe'] = dict(t=math.ceil(wall(L['ztoe']) * G['driving_shoe']['wall_factor'] * 200) / 200, length=round(G['driving_shoe']['length_over_width'] * od(L['ztoe']), 2), taper=round(3 * (math.ceil(wall(L['ztoe']) * G['driving_shoe']['wall_factor'] * 200) / 200 - wall(L['ztoe'])), 2))  # thicker foot, all of the extra on the inside, square at the edge
    L['pile_cans'] = cans(L['ztoe'], zmp - F[0]['lo']['h'], G['can_height_max_pile'], 'MP-')
    # human sized things: they do not scale
    dr = G['door']; do = L['door'] = dict(w=dr['width'], h=dr['height'], z0=tb + dr['sill_above_flange'], az=math.radians(dr['azimuth_deg']), frame_t=max(0.08, 3.2 * wall(tb + 3)), frame_d=max(0.26, 8 * wall(tb + 3)))
    if do['w'] + 2 * do['frame_t'] > 0.55 * od(tb): raise SystemExit('support: the door is too wide for this tower')
    L['z_airtight'] = tb - 1.35; L['z_door_deck'] = tb + dr['sill_above_flange'] - 0.05; L['z_ext_deck'] = tb - 0.30
    L['platforms'] = [dict(id='platform_airtight', z=L['z_airtight']), dict(id='platform_door', z=L['z_door_deck'])] + [dict(id=f'platform_{f["id"]}', z=f['z'] - f['lo']['tf'] - 1.15) for f in F[2:]]
    for p in L['platforms']: p['r'] = od(p['z']) / 2 - wall(p['z']) - 0.03
    return L

def damper_shape(L):
    """The sway damper in metres: a stack of plates 1.5 times as high as wide on four rods in the middle of the tower, and round it a ring of tube with the buffers it may lean on in a storm. Sizes come from structure.json; the buffers are 250 x 250 cellular polyurethane."""
    d = L['damper']; r = d.get('block_radius_m') or (d['mass_kg'] / RHO / 3 / math.pi) ** (1 / 3); h = d['mass_kg'] / RHO / math.pi / r ** 2; zc = d['z_m'] - d['length_m']; b = .25; R = r + d.get('free_swing_m', 1.0) + b; wall = L['od'](zc) / 2 - L['wall'](zc)
    return dict(mass_kg=d['mass_kg'], r=r, h=h, z_hang=d['z_m'], z_block=zc, length=d['length_m'], rod_d=.05, rod_at=.6 * r, plates=8, buffer=b, buffers=int(d.get('buffers_around', 16)), ring_in=R, ring_tube=.194, brackets=8, wall_in=wall)

def stud_len(f):  # clamped length and whole length in mm
    b = f['lo']['bolt']
    if f['hi'] is None: grip = f['lo']['tf'] * 1000 + f['disc'] * 1000 + b['wt']; return dict(grip=grip, total=5 * math.ceil((grip + 1.4 * b['d'] + b['m'] + 3 * b['P'] + 1.0 * b['d']) / 5))  # tower top: nut and puller below, the other end screwed 1.4 d into the yaw ring, the yaw brake disc clamped between (cad/nacelle/interface.json)
    grip = (f['lo']['tf'] + f['hi']['tf']) * 1000 + 2 * b['wt']
    return dict(grip=grip, total=5 * math.ceil((grip + 2 * b['m'] + 3 * b['P'] + 1.0 * b['d']) / 5))  # one diameter of free thread for the puller

if __name__ == '__main__':
    L = layout(); D = L['D']; print('design', L['design'], 'top mass', top_name())
    print(f"scale {L['s']:.4f}  tower {L['tb']:.2f} to {L['tt']:.2f} m  pile flange {L['zmp']:.2f} m  toe {L['ztoe']:.2f} m")
    for f in L['flanges']:
        q = f['lo']; print(f"{f['id']:14s} z {f['z']:7.2f}  M{f['d']} x {f['n']}  tool {q['bolt']['tool_od']} mm  a {q['a']*1e3:.0f} b {q['b']*1e3:.0f} tf {q['tf']*1e3:.0f} pitch {q['pitch']*1e3:.1f} mm  preload {q['bolt']['Fp']/1e3:.0f} kN  ring {q['mass']/1e3:.1f} t")
    for q in L['sections']: print(q['id'], f"{q['z0']:.1f} to {q['z1']:.1f} m, {len(q['cans'])} cans, shell {q['shell']/1e3:.1f} t, flanges {q['flanges']/1e3:.1f} t")
    print(f"tp {len(L['tp_cans'])} cans {sum(c['mass'] for c in L['tp_cans'])/1e3:.1f} t; pile {len(L['pile_cans'])} cans {sum(c['mass'] for c in L['pile_cans'])/1e3:.1f} t")
