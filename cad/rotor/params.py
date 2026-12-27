"""Every rotor dimension in one place, computed from build/derived.json.

Lengths in millimetres, forces in newtons, moments in newton metres unless the name says otherwise.
A number chosen here is either computed from the loads and the dials, or carries a reason in design.json.
Change rotor_diameter_m in machine.json, run node model/derive.mjs, and everything here moves.
"""
import json, math, os
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
D = json.loads(Path(os.environ.get('DERIVED', ROOT / 'build/derived.json')).read_text())
s = D['scale']; G = D['geometry']; B = D['blade']
span = np.array(B['span']); g_acc = 9.81
def at(name, x): return float(np.interp(x, span, B[name]))
def layer(name, x, web=None):
    for l in B['layers']:
        if l['name'] == name and (web is None or l['web'] == web):
            t = l['thickness_m']; return float(np.interp(x, t['grid'], t['values'])) * 1000
    raise KeyError(name)

_set = json.loads(os.environ.get('ROTOR_SET', '{}'))                        # studies only: ROTOR_SET='{"plate_t": 80}' tries another value without editing

# Preferred sizes. (nominal, pitch, stress area mm2, nut across flats, nut height, washer od) coarse thread, ISO 898-1 / 4032 / 7089.
THREADS = {24: (3, 353, 36, 21.5, 44), 27: (3, 459, 41, 23.8, 50), 30: (3.5, 561, 46, 25.6, 56), 33: (3.5, 694, 50, 28.7, 60), 36: (4, 817, 55, 31, 66), 39: (4, 976, 60, 33.4, 72),
           42: (4.5, 1121, 65, 34, 78), 45: (4.5, 1306, 70, 36, 85), 48: (5, 1473, 75, 38, 92), 52: (5, 1758, 80, 42, 98), 56: (5.5, 2030, 85, 45, 105), 64: (6, 2676, 95, 51, 115), 72: (6, 3460, 105, 58, 125), 80: (6, 4344, 115, 64, 140), 90: (6, 5591, 130, 72, 160), 100: (6, 6995, 145, 80, 175)}
# published: Atlas Copco Tentec Aero WTB blade tensioners, data sheet TDR189R1 (2015): width A, height B, smallest stud spacing D, stud end above the seat, greatest pull in kN. Lengths in mm
TOOL = {30: (72, 205, 64, 59, 69, 465), 33: (79, 217.5, 71, 64, 73, 576), 36: (84.5, 229.5, 77, 71, 81, 678), 39: (92, 263, 83, 76, 86, 811), 42: (97, 262.5, 95, 83, 93, 930), 45: (105, 275.5, 94.5, 88, 98, 1079), 48: (111, 286.5, 100.5, 94, 104, 1222), 56: (132, 314, 115, 110, 120, 1686), 64: (150, 352, 124, 124, 134, 2221)}
def tool(d):
    """The catalogue tool for a thread. Sizes the maker does not list are scaled from the nearest one and say so."""
    if d in TOOL: return dict(zip(('od', 'height', 'spacing', 'out_min', 'out_max', 'pull_kN'), TOOL[d]), name=f'Tentec Aero WTB{d}', kind='published')
    k = min(TOOL, key=lambda q: abs(q - d)); f = d / k; a = TOOL[k]; return dict(od=a[0] * f, height=a[1] * f, spacing=a[2] * f, out_min=a[3] * f, out_max=a[4] * f, pull_kN=a[5] * f * f, name=f'scaled from WTB{k}', kind='assumed')
def thread_up(d):
    for k in THREADS:
        if k >= d - 1e-6: return k
    raise ValueError(f'No standard bolt as large as M{d:.0f}: the joint needs a second row, redesign it')
def even(n, m): return int(math.ceil(n / m) * m)

# ---------------------------------------------------------------- loads (hand values until analysis/loads publishes)
def loads():
    x = span * G['blade_length_m']; m = np.array(B['mass_kg_m']); R0 = G['hub_radius_m']; om = D['rating']['rated_omega_rad_s']
    tz = lambda f: float(np.trapezoid(f, x))
    M = tz(m); rcg = tz(m * x) / M
    # published: figure 6-1 of NREL/TP-5000-75698, bars measured in the PDF, highest case: flap 89 MNm, edge 30.6 MNm, reading error about 1 MNm. Moments go with s^3.
    flap, edge = 89.0e6 * s ** 3, 30.6e6 * s ** 3
    out = dict(blade_mass_kg=M, blade_cg_m=rcg, flap_char_Nm=flap, edge_char_Nm=edge, gamma_f=1.35,
               res_char_Nm=math.hypot(flap, 0.6 * edge), centrifugal_N=tz(m * (x + R0)) * om ** 2, weight_N=M * g_acc,
               edge_gravity_range_Nm=2 * M * g_acc * rcg, thrust_N=2.75e6 * s ** 2)
    out['res_design_Nm'] = out['gamma_f'] * out['res_char_Nm']
    out['source'] = 'published figure 6-1, read from the drawing, plus hand gravity and centrifugal sums'; out['axial_char_N'] = out['centrifugal_N'] + out['weight_N']; out['hub_bending_char_Nm'] = .5 * flap; out['pitching_char_Nm'] = None; out['flap_low_char_Nm'] = -.5 * flap
    f = ROOT / 'analysis/loads/design_loads.json'
    if f.exists():                                                        # simulated loads, at scale 1; each value already the largest over all cases on file
        J = json.loads(f.read_text()); q = lambda k, w='ultimate_max': abs(J['loads'][k][w]['value']) * 1e6
        if q('blade_root_bending_resultant') > .9 * 89e6:                 # the file is filled step by step: take it only once its extreme cases are in
            out.update(flap_char_Nm=q('blade_root_flap_moment') * s ** 3, edge_char_Nm=q('blade_root_edge_moment') * s ** 3, res_char_Nm=q('blade_root_bending_resultant') * s ** 3, axial_char_N=q('blade_root_axial_force') * s ** 2, thrust_N=q('hub_thrust') * s ** 2,
                       hub_bending_char_Nm=q('hub_bending_resultant') * s ** 3, pitching_char_Nm=q('blade_root_pitching_moment') * s ** 3, flap_low_char_Nm=-q('blade_root_flap_moment', 'ultimate_min') * s ** 3, source='analysis/loads/design_loads.json, ' + J['about']['date'])
            out['res_design_Nm'] = out['gamma_f'] * out['res_char_Nm']
    return out
L = loads()

# ---------------------------------------------------------------- blade root joint: bonded steel inserts, studs, nuts under the bearing ring
root_od = G['root_diameter_m'] * 1000
root_lam = layer('Shell_skin', 0) + layer('Shell_skin_inner', 0)          # 100 mm at s = 1
root_bcd = root_od - root_lam
def size_root():
    d = thread_up(48 * s)                                                 # the thread goes with the laminate: insert od + 2 x 10 mm cover must stay inside it
    ins = round(1.625 * d)                                                # M48 -> 78 mm insert
    n = _set.get('stud_n', int(math.floor(min(math.pi * root_bcd / (ins * 1.28), math.pi / math.asin(tool(d)['spacing'] / root_bcd)) / 4) * 4))      # 1.28 insert diameters apart (a real 84.5 m blade has 112 bushings of 62 mm on 2.8 m, 1.27 apart, Coatings 2024, 14, 129), and room for the maker's slimmest tensioner
    return d, ins, n
stud_d, insert_od, stud_n = size_root()
stud_waist = _set.get('stud_waist', .82)                                  # shank over thread diameter: a slim shank stretches and bends more easily, so the thread sees less of each gust
insert_len = _set.get('insert_len', round(13 * stud_d)); stud_engage = round(1.25 * stud_d)
thread_start = _set.get('thread_start', round(1.1 * stud_d))              # the thread begins this deep inside the insert. Deeper is worse: the hollow insert in front of the thread is soft and hands the pull to the stud (root_sector_deep45.json)
stud_As = THREADS[stud_d][1]; stud_fub = 1040.0                           # 10.9
stud_preload = 0.7 * stud_fub * stud_As / 1.1                             # IEC 61400-6 / VDI 2230 tightening with a tensioner
hole = {24: 26, 27: 30, 30: 33, 33: 36, 36: 39, 39: 42, 42: 45, 45: 48, 48: 52, 52: 56, 56: 62, 64: 70, 72: 78, 80: 86, 90: 96, 100: 107}

# ---------------------------------------------------------------- pitch bearing: three row roller, blade on the inner ring, internal teeth
r5 = lambda v, q=5: round(v / q) * q
sleeve_l = r5(_set.get('sleeve_l', 300) * s)                              # steel sleeve between ring and nut: a longer stud that the blade's pull does not pass through
collar_w = r5(_set.get('collar_w', 125) * s)                             # 0: loose sleeves. Otherwise one deep ring of this width in their place: the inner ring rolls about the plate and only depth resists (analysis/rotor/bearing_section.py)
plate_t = r5(_set.get('plate_t', 30) * s)                                 # stiffener plate between blade root and inner ring. It keeps the hub's bearing seat round, which lets the casting do without floors; 20 mm would buckle at 0.54 times that load (analysis/rotor/plate_buckling.json)
plate_hole_r = r5(max(400, 420 * s))                                      # a person in a harness goes through into the blade; closed by a hinged hatch
roller_d = r5(_set.get('roller_d', 70) * s); roller_l = roller_d; radial_d = r5(40 * s)         # axial rows; square rollers limit the slip at their ends
mod = max(8, r5(20 * s, 2)); gear_z = 240                                 # internal gear: z held, module follows the size
gear_pd = mod * gear_z; gear_tip = gear_pd - 2 * mod; gear_root = gear_pd + 2.5 * mod
in_bcd = root_bcd
nose_ri = in_bcd / 2 + hole[stud_d] / 2 + r5(_set.get('meat', 40) * s)                      # outside of the inner ring body
race_mid = nose_ri + 8 * s + roller_l / 2                                 # axial raceway mid radius
nose_ro = nose_ri + 16 * s + roller_l + 6 * s
nose_h = r5(_set.get('nose_h', 110) * s); lip_h = r5(_set.get('lip_h', 155) * s); lip_lo = r5(_set.get('lip_lo', 45) * s)      # the upper lip holds the blade's pull on an arm and is thick; the lower one lies on the pad (analysis/rotor/outer_joint.py)
ring_h = nose_h + 2 * roller_d + lip_h + lip_lo                           # outer ring stack height
out_ri = nose_ri + 4 * s                                                  # bore of the outer ring lips
out_body_ri = nose_ro + radial_d                                          # outer ring body bore: the radial row runs between nose and body
hub_d = thread_up(_set.get('hub_d', 64) * s); hub_edge = r5(_set.get('hub_edge', 80) * s)      # studs of the outer ring and the land outside their holes: the rollers pull 150 mm inside the bolts, so the ring wants to roll open
out_bcd = 2 * (out_body_ri + r5(35 * s) + hole[hub_d] / 2 + 0)
out_od = out_bcd + hole[hub_d] + 2 * hub_edge
hub_n = _set.get('hub_n', int(math.floor(math.pi / math.asin(tool(hub_d)['spacing'] / out_bcd) / 4) * 4)); hub_waist = _set.get('hub_waist', stud_waist); hub_sleeve = r5(_set.get('hub_sleeve', 0) * s); lip_fillet = _set.get('lip_fillet', 20) * s; hub_stud_out = round((tool(hub_d)['out_min'] + tool(hub_d)['out_max']) / 2); washer_od = THREADS[hub_d][4] if hub_d in THREADS else 1.85 * hub_d
race_d = 2 * race_mid
collar_ri, collar_ro = r5(_set.get('collar_ri', 2440) * s), nose_ri - 4 * s      # from just behind the gear teeth to just inside the outer ring
in_gap = r5(12 * s)                                                       # inner ring stands proud of the outer ring towards the blade
in_h = ring_h - r5(20 * s) + in_gap                                       # and stops short of the hub face
roller_pitch = roller_d * 1.10
axial_n = int(math.floor(math.pi * race_d / roller_pitch / 4) * 4)
radial_n = int(math.floor(math.pi * (2 * nose_ro + radial_d) / (radial_d * 1.6) / 4) * 4)
# ---------------------------------------------------------------- where the hub starts
root_R = G['hub_radius_m'] * 1000                                         # blade root plane, from the hub centre along the coned pitch axis
z_plate = root_R - plate_t                                                # top of the inner ring
z_out_top = z_plate - in_gap
z_hubface = z_out_top - ring_h                                            # pad on the casting
cone = math.radians(G['cone_deg'])

# ---------------------------------------------------------------- pitch drives
drive_n = 4
pinion_z = 17; pinion_w = r5(200 * s)
pinion_pd = mod * pinion_z; pinion_cr = (gear_pd - pinion_pd) / 2         # centre radius
drive_angles = [math.radians(a) for a in (52, 128, 232, 308)]             # from the rotor axis, clear of the man way fore and aft
# ---------------------------------------------------------------- hub casting
hub_wall = r5(_set.get('hub_wall', 52) * s, 1)
hub_open_r = r5(out_ri + 10 * s)                                           # open to the full bore, so a tensioner reaches every blade nut from inside the hub
hub_neck_r = out_od / 2
hub_neck_h1, hub_neck_h2 = r5(_set.get('hub_neck_h1', 200) * s), r5(520 * s)                       # full width behind the pad (tapped holes), then a taper to the wall
tool_h = tool(stud_d)['height'] + 4                                      # published height of the tensioner over the washer, and a little air
stud_out = round((tool(stud_d)['out_min'] + tool(stud_d)['out_max']) / 2)      # stud end above the seat: middle of what the tool wants
z_in_bot = z_plate - in_h
z_lug = r5(z_in_bot - sleeve_l - stud_out - tool_h)                                  # drive pads sit below the tool
web_t = r5(_set.get('web_t', 50) * s); lug_t = web_t; web_hole_r = r5(_set.get('web_hole_r', 1600) * s); web_fillet = r5(_set.get('web_fillet', 160) * s); drive_flange_r = r5(290 * s)      # cast diaphragm across each blade opening: keeps the pad round and carries the pitch drives
collar_ri = max(collar_ri, math.ceil(pinion_cr + .98 * .70 * drive_flange_r + 10 * s))      # the nut ring clears the nose of the pitch gearbox by 10 mm; at 260 m the gear's round module moves the pinion outwards
shaft_od = D['shaft']['od_m'] * 1000; shaft_id = shaft_od - 2 * D['shaft']['wall_m'] * 1000
flange_x = _set.get('flange_x', root_R)                                                         # hub flange to main shaft, one hub radius behind the centre, as the reference places it
_nac = ROOT / 'cad/nacelle/interface.json'                                 # the main bearing decides this joint, so it is read from the nacelle, at scale 1, and scaled here
_mj = json.loads(_nac.read_text())['main_shaft_joint'] if _nac.exists() else dict(bolt_circle=4200, bolts=108, thread='M64', hub_opening_min=3650, hub_flange_od_max=4460)
main_from_nacelle = _nac.exists()
main_d = thread_up(int(_mj['thread'][1:]) * s); main_bcd = r5(_mj['bolt_circle'] * s, 10); main_n = min(84, int(math.floor(math.pi / math.asin(tool(main_d)['spacing'] / main_bcd) / 6) * 6))      # 84: divides by three blades and leaves 157 mm between studs; the catalogue tool for M64 wants 124 (faults.md F24 found 108 studs too close)
main_flange_od = r5(_mj['hub_flange_od_max'] * s, 10); main_flange_t = r5(_set.get('main_flange_t', 480) * s); main_open_r = r5(main_bcd / 2 - THREADS[main_d][4] / 2 - 80 * s)      # room for the tensioner foot inside the nut circle
main_open_r = max(main_open_r, math.ceil(_mj['hub_opening_min'] * s / 2)); assert main_bcd / 2 - main_open_r >= THREADS[main_d][4] / 2 + 8 * s, f'limit: the nut seat on the shaft flange, {main_bcd / 2 - main_open_r:.0f} mm of iron inside the bolt circle is less than half a washer'
hub_front_x = r5(3300 * s); hub_yz = r5(4350 * s); hub_rear_x = r5((flange_x - 200 * s) / math.sqrt(1 - (main_flange_od / 2 / hub_yz) ** 2))      # the shell arrives at the shaft flange with the flange's own radius                         # half axes of the shell
manhole_r = r5(max(450, 850 * s))                                         # front of the hub: the way out into the spinner, and the way a pitch gearbox is changed
pocket_wall = r5(_set.get('pocket_wall', 90) * s)                         # wall of the ring round each blade opening, below the tapped holes
neck_wall = r5(_set.get('neck_wall', 90) * s)                             # the neck below the drive floor carries the whole blade moment into the shell, so it is thicker than the shell
bead_w, bead_h = r5(_set.get('bead_w', 120) * s), r5(_set.get('bead_h', 150) * s)      # cast bead under the drive floor round its opening
boss_h = r5(_set.get('boss_h', 110) * s)                                   # extra iron round each drive hole, under the floor
rear_extra = r5(_set.get('rear_extra', 115) * s); front_extra = r5(_set.get('front_extra', 80) * s); neck_fil_out = r5(_set.get('neck_fil_out', 420) * s); neck_fil_in = r5(_set.get('neck_fil_in', 300) * s)      # thicker nose and the blends where a blade neck leaves the shell: the hottest place in the casting
seat_fil, cone_up = r5(_set.get('seat_fil', 90) * s), r5(_set.get('cone_up', 160) * s)      # turned radius between nut seat and wall behind the shaft flange, and how far the cone outside it stands above the flange: a smaller radius hides on a coarse mesh and reads 261 MPa on a finer one (run f2)
rim_w = r5(_set.get('rim_w', 180) * s); rim_d = r5(_set.get('rim_d', 240) * s)      # iron collar round the front opening: width and how far it reaches into the hub
hub_kind = _set.get('hub_kind', 'ball')                                    # 'ball': one skin through the corners of pads and shaft flange. 'necks': the first shape, with cast drive floors, 160 t (analysis/rotor/hub_mass.md)
ball_R = math.hypot(z_hubface, out_od / 2 + 10 * s)                        # the skin passes 10 mm outside the pad's corner, and with it lands on the corner of the shaft flange too: hypot(3970, 2230) is 4553
pad_h, pad_fil, flange_fil = r5(_set.get('pad_h', 170) * s), r5(_set.get('pad_fil', 250) * s), r5(_set.get('flange_fil', 250) * s); band_t, band_w = r5(_set.get('band_t', 0) * s), r5(_set.get('band_w', 600) * s); rear_t, rear_deg, belt_run = r5(_set.get('rear_t', 50) * s), _set.get('rear_deg', 46), _set.get('belt_run', 20); relief_r, knuckle = r5(_set.get('relief_r', 200) * s), r5(_set.get('knuckle', 0) * s)
if hub_kind == 'ball':                                                     # no cast floor: each pitch drive hangs on a welded bracket, bolted under the pad ring. The studs above a bracket are reached by turning the blade
    lug_t, boss_h = r5(60 * s), 0; z_lug = r5(z_in_bot - sleeve_l - stud_out - 10 * s); hub_front_x = math.sqrt(ball_R ** 2 - (manhole_r + rim_w) ** 2) - 40 * s; hub_yz = hub_rear_x = ball_R
brk_d, brk_r0, brk_r1, brk_y = thread_up(42 * s), hub_open_r + 10 * s, hub_open_r + 320 * s, 450 * s      # bracket: bolt size, inner and outer radius of its flange, half width
brk_bolts = [(math.sqrt(r_ * r_ - y_ * y_), y_) for r_ in (brk_r0 + 55 * s, brk_r1 - 50 * s) for y_ in (-400 * s, -205 * s, 0, 205 * s, 400 * s)]      # on two circles inside and outside the hub studs. M42: M36 would slip at 0.89 of the worst pinion push (analysis/rotor/pitch_drive.py)
# ---------------------------------------------------------------- spinner
spin_R = r5(math.hypot(root_R - 0 * s, out_od / 2) + 130 * s, 10)
spin_front = r5(spin_R * 1.06, 10); spin_back = r5(3150 * s, 10)
spin_skin, spin_core = 4.0 * max(s, .6), r5(20 * s)

def summary():
    keep = {k: v for k, v in globals().items() if isinstance(v, (int, float)) and not k.startswith('_')}
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in keep.items()}
if __name__ == '__main__':
    print(json.dumps({**summary(), 'loads': L}, indent=1))
