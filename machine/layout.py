"""One layout for the whole crew: every main dimension, axis, joint face, bolt circle and port between subsystems.
Millimetres and degrees. The lead owns this file. A builder who needs another number asks; nobody else edits it.

World frame: origin on the tower axis at still water, x downwind, y to the left when you look downwind, z up.
Sizes marked q() follow the main dial (rotor diameter in machine.json). Things made for people (doors, ladders, rails, gratings, cabinets) keep their size.
Where a size comes from: cad/nacelle/layout.py, cad/rotor/params.py, cad/support/interface.json and structure.json, build/derived.json, the 2020 reference report. New sizes in this file are assumed by the lead and marked (a).
"""
import json, math, pathlib
import numpy as np
from kit import T, RX, RY, RZ
ROOT = pathlib.Path(__file__).resolve().parent.parent
DIAL = json.loads((ROOT / 'machine.json').read_text())['dial']
S = DIAL['rotor_diameter_m'] / 241.94
def q(x): return x * S if not isinstance(x, (list, tuple)) else type(x)(q(v) for v in x)
class NS(dict): __getattr__ = dict.__getitem__; __setattr__ = dict.__setitem__

# ------------------------------------------------------------------ frames (4x4, local -> world)
F = NS(); TILT, CONE = 6.0, 4.0
HUB_HEIGHT = DIAL['hub_height_m'] * 1000; TOWER_TOP = HUB_HEIGHT - q(5614)               # face of the tower top flange, 144 386
SHAFT_Z, OVERHANG, ROOT_R = q(4349.5), q(12097.6), q(3970)                                # shaft line over the tower top; hub centre before the tower axis; blade root plane from the hub centre
F.WORLD = np.eye(4)
F.NAC = T(0, 0, TOWER_TOP)                                                               # nacelle: origin on the yaw axis at the tower top face, x downwind, z up
F.SHAFT = F.NAC @ T(0, 0, SHAFT_Z) @ RY(TILT)                                            # X along the shaft, downwind positive, 0 where it crosses the tower axis; upwind end higher
_z = np.eye(4); _z[:3, :3] = np.array([[0, 0, 1.], [0, -1., 0], [1., 0, 0]])
F.SHAFTZ = F.SHAFT @ _z                                                                  # the same with z ALONG the shaft (z = station X), x up, y to the right when you look downwind: use this for anything turned
F.HUB = F.SHAFT @ T(-OVERHANG, 0, 0)                                                     # origin at the hub centre, x downwind along the shaft, z along blade 1 (up)
F.HUBZ = F.HUB @ _z                                                                      # z along the shaft, x up, origin at the hub centre
def PITCH(i): return RX(120 * i) @ RY(-CONE)                                             # in the HUB frame: z out along blade i (0, 1, 2), origin at the hub centre, x roughly downwind
def BLADE(i): return PITCH(i) @ T(0, 0, ROOT_R)                                          # the same with z=0 at the blade root face. LEADING edge towards -y, trailing edge +y, suction side downwind +x

# ------------------------------------------------------------------ hub, pitch, blade root (PITCH frame unless said)
H = NS(scope='hub', centre_ball_r=q(4558), wall=q(52), wall_behind_pads=q(102), thick_belt_deg=46, opening_r=q(2630), bearing_face_z=q(3480), pad_depth=q(170), pad_fillet=q(250),      # cad/rotor/for_layout.json: one thin ball, outer radius 4558; 111 t holds at 190 MPa on three meshes (analysis/rotor/hub_mass.md)
       shaft_face_x=q(3970), shaft_bcd=q(4200), shaft_n=84, shaft_d=64, shaft_flange_od=q(4460), shaft_flange_t=q(480), shaft_opening_d=q(3920),   # HUB frame. 84 studs, not 108: room for the tensioner. flange_t: length of the thick neck behind the turned face
       front_x=-q(4400), front_opening_r=q(850), front_collar_w=q(180), front_collar_depth=q(240), spinner_r=q(5070), spinner_front_x=-q(5370), spinner_back_x=q(3150),
       drive_bracket=NS(per_blade=4, flange_r=(q(2640), q(2950)), flange_half_width=q(450), flange_t=q(50), bolt_d=42, bolt_places_r_y=[(q(a), q(b)) for a, b in ((2665, -400), (2687, -205), (2695, 0), (2687, 205), (2665, 400), (2872, -400), (2893, -205), (2900, 0), (2893, 205), (2872, 400))], shelf_top_z=q(3090), shelf_t=q(60)))      # welded brackets under the pad carry the pitch drives; no cast floor across the opening (it weighed 18 t)
PB = NS(kind='three row roller, inner ring turns with the blade and carries the gear', outer_od=q(5866), outer_id=q(5240), outer_z=(q(3480), q(3930)), outer_bcd=q(5636), outer_n=140, outer_d=64,
        inner_od=q(5416), inner_id=q(4760), inner_z=(q(3500), q(3940)), race_d=q(5318), roller=q(70), axial_n=216, radial_n=264, radial_roller=q(40), gear_m=20 * S, gear_z=240, gear_pd=q(4800), pinion_z=17, pinion_n=4, pinion_r=q(2230), drive_angles=(52, 128, 232, 308), plate_z=(q(3940), q(3970)), plate_t=q(30), plate_hole_d=q(840), nut_ring_z=(q(3200), q(3500)))      # nut ring: six thick segments under the blade nuts in place of loose sleeves
BR = NS(root_od=q(5200), root_wall=q(100), stud_n=156, stud_d=48, stud_bcd=q(5100), stud_len=q(929), sleeve_len=q(300), insert_od=q(78), insert_len=q(624), thread_start=q(53), blade_len=q(117000))

# ------------------------------------------------------------------ shaft, main bearing, nose (SHAFTZ frame: z = station X, r from the shaft line)
MB = NS(shaft_od=q(4220), shaft_id=q(3980), shaft_flange_od=q(4780), shaft_flange_x=(-q(8127.6), -q(7927.6)), rotor_bcd=q(4620), rotor_n=96, rotor_d=42, shaft_end_x=-q(5517.9),
        x1=-q(7685), x2=-q(5720), pitch_d=q(3400), rollers=61, roller_l=q(500), roller_d_big=q(176.1), roller_d_small=q(143.9), roller_angle=45.84, od=q(3980), bore=q(2850),
        cup1_x=(-q(7812.1), -q(7448.4)), cup2_x=(-q(5956.6), -q(5592.9)), cone1_x=(-q(7967.6), -q(7533.8)), cone2_x=(-q(5871.2), -q(5437.4)),
        nose_od=q(2850), nose_id=q(2450), nose_x=(-q(7961.6), -q(5027.5)), nose_flange_od=q(3890), nose_flange_t=q(150), nose_face_x=-q(5027.5), nose_pcd_in=q(2880), nose_n_in=64, nose_pcd_out=q(3732), nose_n_out=80, nose_d=56,
        clamp_t=q(140), clamp_pcd=q(2734))
# ------------------------------------------------------------------ generator (SHAFTZ frame). The rotor is OUTSIDE and turns with the shaft; the stator stands inside it
G = NS(poles=200, slots=240, segments=20, x0=-q(7637.6), x1=-q(5467.6), stack=q(2170), centre_x=-q(6552.6), air_gap=q(10.16), stator_r=q(5068.7), magnet_ri=q(5078.9), magnet_ro=q(5137.3), magnet_w=q(127.6), magnet_h=q(58.4), rotor_yoke=q(127.3), rotor_ro=q(5264.6),
       slot_depth=q(141.3), tooth_w=q(72), slot_w=q(60.7), slot_bottom_r=q(4927.4), stator_yoke_ri=q(4880.9), stator_ri=q(4834.3), ducts=36, duct_w=5, end_winding=q(74.5),
       rotor_front_x=(-q(8357), -q(7927.6)), rotor_front_note='box front: two plates (22 mm upwind, 28 mm downwind) 430 deep at the shaft, 150 at the rim, 20 webs, hand holes; bolted to the BACK of the shaft flange', rotor_open_end_x=-q(5318.1), brake_disc_r=(q(4760), q(5135)), brake_disc_x=(-q(5368), -q(5318)),
       stator_tube_r=(q(2155), q(2200)), stator_flange_x=(-q(5230), -q(5120)), stator_bcd=q(4590), stator_n=120, stator_d=56, spider_plates_x=(-q(7427.6), -q(5677.6)), spider_t=q(35),
       note='The stator frame (tube, two spider plates with 20 radial webs, rim) is bolted to a collar on the nose flange side at stator_flange_x; the bedplate builder gives the seat at the same station and circle')
# ------------------------------------------------------------------ bedplate and yaw (NAC frame)
B = NS(note='one iron casting, a hollow elbow: leaves the tower straight up, arrives along the shaft', foot_r=q(2990), nose_r=q(1945), nose_face_x=-q(5027.5), wall=(q(165), q(165), q(165)), foot_z=(q(380), q(510)),
       p0=(0, 0, q(380)), p1=(-q(5000), 0, q(4875)), pull=q(2750), r_foot=q(2990), r_nose=q(1730), aft_opening=dict(centre=(q(2990), 0, q(1750)), w=1000, h=1900), top_opening=dict(at=(-q(1500), 0, q(6150)), d=900), side_brackets='rear frame bolts on at y = +-3000 (faces), x = 1500 and x = -1070 (between the yaw drives), 400 x 400 pads, z 700 to 1100: two a side, 4 x 4 M36 at pitch 105 each')
def elbow(t):
    """centre line of the bedplate, t from 0 (foot) to 1 (nose face): point and direction, NAC frame"""
    a = np.array(B.p0, float); d = np.array(B.p1, float); d0, d1 = np.array([0, 0, 1.]), np.array([-math.cos(math.radians(TILT)), 0, math.sin(math.radians(TILT))]); b, c = a + d0 * B.pull, d - d1 * B.pull
    p = (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d; g = 3 * (1 - t) ** 2 * (b - a) + 6 * (1 - t) * t * (c - b) + 3 * t * t * (d - c); return p, g / np.linalg.norm(g)
def elbow_r(t, wall=0): w = 3 * t * t - 2 * t ** 3; return B.r_foot * (1 - w) + B.r_nose * w - wall
Y = NS(tower_joint_z=0, disc_z=(0, q(40)), ring_z=(q(50), q(380)), outer_ring_r=(q(2962), q(3219)), inner_ring_r=(q(2570), q(2950)), gear_m=25 * S, gear_z=260, gear_od=q(6500), ball_d=q(120), ball_circle=q(5912), ball_rows_z=(q(134), q(296)), pinion_z=17, drives=10, drive_r=q(3462.5), drive_start=18,
       calipers=24, caliper_r=(q(2254), q(2564)), caliper_z=(-q(117), q(157)), up_bcd=q(5320), up_n=108, up_d=64, low_bcd=q(6197), low_n=112, low_d=72, low_flange_t=q(145))
# ------------------------------------------------------------------ nacelle house (NAC frame)
N = NS(x=(-q(4700), q(9800)), w=q(10400), z=(-q(350), q(10150)), floor=q(620), deck=q(4190), crane_rail_z=q(9050), crane_rail_y=q(3600), column_y=q(4640), columns_x=(-q(2200), q(2050), q(5400), q(8700)), roof=q(10150), helideck=dict(x=(q(1200), q(7400)), y=q(3300), z=q(10480)), cooler=dict(x=(q(8300), q(9100)), y=q(4200), z=(q(10150), q(13400))),
       hatch=dict(x=(q(6900), q(9000)), y=q(1600)), split_z=q(4400), side_beam_y=(q(3300), q(4700)), beam_top=q(610))
def cover_section(x, k=96):
    """outline (y, z) of the cover's outside at station x in the NAC frame: a circle round the generator that turns into a rounded box. The cover is split at z = N.split_z: the upper half lifts off"""
    f = min(max((x - N.x[0]) / q(3200), 0), 1); f = f * f * (3 - 2 * f); r = G.rotor_ro + q(95); zc0 = SHAFT_Z - x * math.tan(math.radians(TILT)) * (1 - f); e = 2 + 5 * f; a = 2 * math.pi * np.arange(k) / k; c, s = np.cos(a), np.sin(a)
    hw = r * (1 - f) + N.w / 2 * f; hz = r * (1 - f) + (N.z[1] - N.z[0]) / 2 * f; zc = zc0 * (1 - f) + sum(N.z) / 2 * f; t = min(max((x - q(8200)) / (N.x[1] - q(8200)), 0), 1); sh = 1 - .10 * t * t
    return np.stack([hw * sh * np.sign(c) * np.abs(c) ** (2 / e), zc + hz * sh * np.sign(s) * np.abs(s) ** (2 / e)], 1)

# Rooms in the nacelle: (x from, to), (y from, to), (z from, to). Stay inside your own; the gaps between them are where people walk.
ROOM = NS(
 converter=((q(3200), q(9300)), (-q(4650), -q(3350)), (q(620), q(3700))), transformer=((q(3900), q(6650)), (q(1300), q(4650)), (q(620), q(4000))),
 upper_electrical=((q(3000), q(6700)), (-q(4650), -q(1400)), (q(4190), q(7000))), trunk_cables=((-q(4300), q(9000)), (-q(3300), -q(2500)), (q(5900), q(6900))),
 pumps=((q(6750), q(9300)), (q(1500), q(4650)), (q(620), q(4000))), upper_cooling=((q(3000), q(9300)), (q(1400), q(4650)), (q(4190), q(7200))), pipe_mains=((-q(4300), q(9350)), (q(2500), q(3400)), (q(7000), q(7800))), air_ducts=((-q(4400), q(2800)), (-q(2300), q(2300)), (q(6700), q(8600))),
 services_left=((-q(2600), q(2900)), (q(3750), q(4650)), (q(620), q(4000))), services_right=((q(700), q(2900)), (-q(4650), -q(3750)), (q(620), q(4000))), upper_services=((-q(4300), q(2900)), (q(2500), q(4650)), (q(4190), q(6900))), upper_services_right=((-q(4300), q(2900)), (-q(4650), -q(3400)), (q(4190), q(5800))),
 stairs=((-q(2600), q(600)), (-q(4550), -q(3700)), (q(620), q(5400))), crane=((-q(3600), q(8900)), (-q(3700), q(3700)), (q(8600), q(9950))), crane_drop=((q(6900), q(9000)), (-q(1250), q(1250)), (q(620), q(8600))))
# Ports: where one builder's line ends and the next one's begins. (point, direction it goes on in, what it is, who gives, who takes). NAC frame unless said
PORT = NS(
 hv_down=((0, 0, q(620)), (0, 0, -1), 'loom on the yaw axis: 3 red 66 kV cables of 95 mm at radius 200 (angles 90, 210, 330), 6 grey control cables of 30 and 1 earth lead of 40 at radius 330', 'electrical', 'tower: from here down through the yaw deck with one twist loop'),
 hv_in=((q(2990), 0, q(1100)), (-1, 0, 0), 'the same loom enters the bedplate through its aft opening on a tray', 'electrical', 'electrical'),
 gen_power=[((-q(4650), y, z), (1, 0, 0), 'terminal box of one three phase line, 6 black cables of 62 mm', 'stator', 'electrical, to the trunk tray at y -2900 z 6400') for y, z in ((-q(2500), q(6700)), (-q(3300), q(5900)))],
 coolant=[((q(9150), q(2700) + k * q(380), q(7400)), (0, 0, 1), f'coolant main {n}, stainless 168.3 x 3, along the roof at z 7400, y {2700 + 380 * k}, x -4300 to 9150 (behind the end of the crane), then up through the roof to the cooler', 'cooling', 'cooling') for k, n in enumerate(('warm', 'cold'))],
 coolant_stator=[((-q(4650), q(2700) + k * q(380), q(7400)), (-1, 0, 0), 'flange DN150 at the stator manifold', 'cooling', 'stator') for k in (0, 1)], coolant_transformer=((q(5300), q(2700), q(4100)), (0, 0, -1), 'two DN80 stubs, 300 apart in x', 'cooling', 'electrical'), coolant_converter=((q(9150), -q(3500), q(3500)), (0, 0, -1), 'two DN80 stubs, 300 apart in y', 'cooling', 'electrical'),
 hyd_yaw=((q(2831), q(2057), q(760)), (0, -1, 0), 'pressure 30 mm and return 38 mm, 90 apart in x', 'services', 'bedplate'), hyd_rotor_lock=((-q(4500), q(1900), q(3000)), (-1, 0, 0), 'two hoses of 25', 'services', 'stator'), grease_main_bearing=((-q(4700), 0, q(5400)), (-1, 0, 0), 'two tubes of 15 along the top of the nose bore', 'services', 'main_bearing'),
 hub_power=((-q(8000), 0, 0), (-1, 0, 0), 'SHAFT frame: 6 black cables of 40 and 2 orange of 20 in a tube of 220 on the shaft line. main_bearing carries it from -5030 to -8000, hub from there to the slip ring in the hub', 'main_bearing', 'hub'), tray_control=((-q(4000), q(4500), q(6500)), (1, 0, 0), 'control trays 300 wide run along both walls at z 6500', 'services', 'electrical'))

# ------------------------------------------------------------------ tower, foundation, sea (WORLD frame)
_s = json.loads((ROOT / 'cad/support/structure.json').read_text())['corrected']['sections'] if (ROOT / 'cad/support/structure.json').exists() else []
W = NS(sections=[(r['z_m'] * 1000, r['od_m'] * 1000, r['wall_mm']) for r in _s], note='sections: (z, outside diameter, wall) at the scale of the last cad/support build',
       flanges={'F0_pile_tp': dict(z=5000, bcd=q(9607), n=156, d=80, id=q(9090), t=q(160)), 'F1_tower_base': dict(z=15000, bcd=q(9651), n=176, d=72, id=q(9188), t=q(145)), 'F2': dict(z=41000, bcd=q(9617), n=196, d=64, id=q(9296), t=q(130)), 'F3': dict(z=67000, bcd=q(8537), n=172, d=64, id=q(8136), t=q(130)), 'F4': dict(z=106000, bcd=q(7369), n=148, d=64, id=q(6975), t=q(130)), 'F5_top': dict(z=TOWER_TOP, bcd=q(6197), n=112, d=72, id=q(5864), t=q(145), od=q(6500))},
       door=dict(azimuth=-90, w=1000, h=2300, sill=17000), ladder_azimuth=90, tp_top=15000, tp_platform_z=15000, tp_platform_r=q(5000) + 2600, boat_landing_azimuth=-45, davit_azimuth=-20, pile_od=q(10000), sea=0, seabed=-DIAL['water_depth_m'] * 1000, pile_toe=-DIAL['water_depth_m'] * 1000 - q(45000), yaw_deck_z=TOWER_TOP - 2600)
VESSEL = NS(at=T(q(9000), -q(16500), 0) @ RZ(8), length=84000, beam=19000, draught=5600, note='service operation vessel, bow to +x of its own frame, 0 at midship on the waterline; its gangway reaches the platform railing gate at azimuth -45, z 15 000 (a)')

# ------------------------------------------------------------------ who builds what: file, frame, target pieces
CREW = {
 'hub': ('HUB', 1700), 'blade': ('HUB', 2300), 'main_bearing': ('SHAFTZ', 900), 'gen_rotor': ('SHAFTZ', 2800), 'stator': ('SHAFTZ', 2600), 'bedplate': ('NAC', 1900), 'electrical': ('NAC', 1900), 'cooling': ('NAC', 1500), 'services': ('NAC', 1500), 'access': ('NAC', 1700), 'cover': ('NAC', 1300), 'tower': ('WORLD', 2600), 'foundation': ('WORLD', 1500), 'vessel': ('WORLD', 1500)}
EXPLODE = {'hub': (-26, 0, 6), 'blade': (-26, 0, 6), 'main_bearing': (-9, 0, 2), 'gen_rotor': (-18, 0, 4), 'stator': (-13, 0, 3), 'bedplate': (0, 0, 0), 'electrical': (5, -9, 2), 'cooling': (6, 10, 5), 'services': (0, 9, 1), 'access': (8, 0, -4), 'cover': (3, 0, 13), 'tower': (0, 0, -7), 'foundation': (0, 0, -14), 'vessel': (0, 0, -14)}   # metres each subsystem floats in the exploded picture
