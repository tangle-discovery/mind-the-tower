"""All dimensions of the nacelle, in millimetres, from build/derived.json and design.json.
Shaft frame: X along the shaft, downwind positive, zero where the shaft line crosses the tower axis; r from the shaft line.
Nacelle frame: origin on the yaw axis at the tower top flange, x downwind, z up."""
from core import *
DES = json.loads((HERE / 'design.json').read_text())
G = D['geometry']


class NS(dict):
    __getattr__ = dict.__getitem__
    __setattr__ = dict.__setitem__


def v(k): return DES[k]['value']
def q(x): return x * S      # length at the reference size -> length on this dial


L = NS()
L.tilt = G['tilt_deg']; L.zs = G['twr2shaft_m'] * 1e3                       # shaft line height over the tower top at the tower axis
L.u_hub = -(G['overhang_m'] - G['hub_radius_m']) * 1e3                       # face between hub and shaft
L.u_bed = -q(5000) / math.cos(math.radians(L.tilt))                          # face between nose and bedplate (5 m from the tower axis)
M_DRIVE = T(0, 0, L.zs * 1e-3) @ R('y', L.tilt)
LOC_DRIVE = Pos(0, 0, L.zs) * Rot(0, L.tilt, 0)

# ---- main bearings: two single rows of tapered rollers, back to back; every size comes from the rating
RB = json.loads((ROOT / 'analysis/nacelle/bearings/results.json').read_text()); RG = json.loads((ROOT / 'analysis/nacelle/generator/results.json').read_text())
rb = lambda k: RB[k]['value']
def rg(k, d=None): return RG[k]['value'] if k in RG else d
B = NS(); L.B = B
B.pcd, B.L, B.Z = q(rb('mb1_pitch_diameter_mm')), q(rb('mb1_roller_length_mm')), int(rb('mb1_roller_count'))
B.dL, B.dS = q(rb('mb1_roller_big_end_diameter_mm')), q(rb('mb1_roller_small_end_diameter_mm')); B.Dm = (B.dL + B.dS) / 2; B.be = math.atan((B.dL - B.dS) / 2 / B.L)
B.al = math.radians(rb('mb1_roller_axis_angle_deg')); B.u1, B.u2 = q(rb('mb1_station_mm')), q(rb('mb2_station_mm'))
e_, n_ = np.array([math.cos(B.al), math.sin(B.al)]), np.array([-math.sin(B.al), math.cos(B.al)]); c0 = np.array([0, B.pcd / 2])
B.cupS, B.cupL = c0 + e_ * -B.L / 2 + n_ * B.dS / 2, c0 + e_ * B.L / 2 + n_ * B.dL / 2
B.conS, B.conL = c0 + e_ * -B.L / 2 - n_ * B.dS / 2, c0 + e_ * B.L / 2 - n_ * B.dL / 2
B.od, B.bore = q(rb('mb1_od_mm')), q(rb('mb1_bore_mm'))
B.a_cup = (q(rb('mb1_outer_ring_start_from_roller_middle_mm')), q(rb('mb1_outer_ring_end_from_roller_middle_mm'))); B.a_con = (q(rb('mb1_inner_ring_start_from_roller_middle_mm')), q(rb('mb1_inner_ring_end_from_roller_middle_mm')))
B.rib = q(rb('mb1_rib_height_mm')); B.width = B.a_con[1] - B.a_cup[0]

# ---- shaft and nose
L.r_seat_o, L.r_seat_i = B.od / 2, B.bore / 2
L.sh_wall = q(v('shaft_wall')); L.r_sh = L.r_seat_o + L.sh_wall
L.t_shfl = q(200); L.r_shfl = q(v('shaft_flange_od')) / 2
L.u_shfl2 = L.u_hub + L.t_shfl
L.u_c1 = (B.u1 - B.a_cup[1], B.u1 - B.a_cup[0]); L.u_c2 = (B.u2 + B.a_cup[0], B.u2 + B.a_cup[1])      # cups in the shaft
L.u_k1 = (B.u1 - B.a_con[1], B.u1 - B.a_con[0]); L.u_k2 = (B.u2 + B.a_con[0], B.u2 + B.a_con[1])      # cones on the nose
L.r_nose_i = L.r_seat_i - q(v('nose_wall'))
L.r_shoulder = L.r_seat_i + q(85)                                           # the corner radius under the rear cone needs the height
L.t_nfl = q(150); L.r_nfl = q(1945); L.nose_pcd, L.nose_pcd2 = 2 * q(1440), 2 * q(1866); L.nose_n, L.nose_n2 = 64, 80      # studs on both sides of the casting wall, so the flange does not roll; each stands 95 mm off the wall for a tensioner 165 mm across
L.u_sh_end = L.u_c2[1] + q(75)
L.u_nose = L.u_k1[0] + q(6)                                                 # nose stops short so the clamp ring bears on the cone
L.clamp_t = q(140)                                                          # ring on two feet, cone and nose end

# ---- generator, from analysis/nacelle/generator/results.json
E_ = NS(); L.E = E_
E_.poles, E_.slots, E_.nseg = int(rg('poles')), int(rg('slots')), int(rg('segments'))
E_.stack, E_.magnet_h, E_.magnet_w, E_.rotor_yoke = q(rg('stack_length_mm')), q(rg('magnet_height_mm')), q(rg('magnet_width_mm')), q(rg('rotor_yoke_plus_rim_mm'))
E_.r_so = q(rg('stator_outer_radius_mm')); E_.air_gap = q(rg('air_gap_mm')); E_.r_mi = E_.r_so + E_.air_gap; E_.r_ri = E_.r_mi + E_.magnet_h; E_.r_ro = E_.r_ri + E_.rotor_yoke
E_.slot_depth, E_.tooth_w, E_.stator_yoke = q(rg('slot_depth_mm')), q(rg('tooth_width_mm')), q(rg('stator_yoke_mm')); E_.r_sb = E_.r_so - E_.slot_depth; E_.r_sy = E_.r_sb - E_.stator_yoke
E_.slot_w = 2 * math.pi * E_.r_so / E_.slots - E_.tooth_w; E_.stator_rim = q(v('stator_rim')); E_.r_si = E_.r_sy - E_.stator_rim
E_.ducts, E_.duct_w = int(rg('radial_ducts', 0)), q(rg('radial_duct_width_mm', 6)); E_.endwinding = q(rg('end_winding_overhang_mm'))
E_.uc = -q(6552.6); E_.u0, E_.u1 = E_.uc - E_.stack / 2, E_.uc + E_.stack / 2
E_.t_plate = q(40); E_.u_rp = L.u_shfl2                                       # rotor plate sits on the back of the shaft flange
E_.u_rim1 = E_.u1 + E_.endwinding + q(75)                                     # open end of the rotor rim
E_.t_brake = q(50); E_.r_brake = (q(4760), E_.r_ri - q(2))
E_.r_tube = L.r_sh + q(45); E_.t_tube = q(45)                                  # stator frame tube round the shaft
E_.t_sfl = q(110); E_.st_pcd = 2 * (E_.r_tube + E_.t_tube + q(95)); E_.r_sfl = E_.st_pcd / 2 + q(95)
E_.u_sp = (E_.u0 + q(210), E_.u1 - q(210)); E_.t_sp = q(35)
E_.rot_pcd = q(v('rotor_bolt_pcd'))

# ---- yaw
Y = NS(); L.Y = Y
Y.r_tow, Y.t_disc = q(3250), q(40)
Y.pcd = q(v('yaw_ball_circle')); Y.ball = q(v('yaw_ball')); Y.h = q(v('yaw_ring_h')); Y.z0 = Y.t_disc; Y.gap = q(10)
Y.mod = min([5, 6, 8, 10, 12, 14, 16, 18, 20, 22, 25, 28, 32], key=lambda m: abs(m - 25 * S)); Y.zg = 2 * round(q(6500) / Y.mod / 2); Y.d_gear = Y.zg * Y.mod; Y.zp = 17; Y.d_pin = Y.zp * Y.mod
Y.r_oi, Y.r_io = Y.pcd / 2 + q(6), Y.pcd / 2 - q(6); Y.r_ii = q(2570); Y.r_up = q(2660)      # ring bore, circle of the studs into the bedplate
Y.r_lip, Y.t_lip = q(2255), q(90); Y.r_pad = q(2485); Y.r_disc_i = Y.r_pad - q(69)            # lip that carries the calipers; pads are 138 mm wide
Y.z_top = Y.z0 + Y.gap + Y.h; Y.n = int(v('yaw_drives')); Y.r_dr = (Y.d_gear + Y.d_pin) / 2; Y.r_boss = Y.d_pin / 2 + Y.mod + q(12)      # the drive goes in pinion first, so the boss lets the tip circle through
Y.bolt = mbolt(q(64)); Y.nb = int(v('yaw_stud_n')); Y.bolt_low = mbolt(q(v('tower_bolt_d'))); Y.nc = int(v('yaw_calipers')); Y.l_tap = 1.4

# ---- bedplate casting
P = NS(); L.P = P
P.tw = [q(x) for x in v('bed_wall')]; P.t = P.tw[2]; P.r0 = q(2990); P.r1 = q(1730); P.t_base = q(130); P.t_fl = q(150)
P.p0 = np.array([0, 0, Y.z_top]); ca, sa = math.cos(math.radians(L.tilt)), math.sin(math.radians(L.tilt))
P.p1 = np.array([L.u_bed * ca, 0, L.zs - L.u_bed * sa]); P.d0 = np.array([0, 0, 1.]); P.d1 = np.array([-ca, 0, sa])


def elbow(t):
    """centre line of the casting: leaves the tower straight up, arrives along the shaft"""
    k = q(2750); a, b, c_, d = P.p0, P.p0 + P.d0 * k, P.p1 - P.d1 * k, P.p1
    p = (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c_ + t ** 3 * d
    g = 3 * (1 - t) ** 2 * (b - a) + 6 * (1 - t) * t * (c_ - b) + 3 * t * t * (d - c_)
    return p, g / np.linalg.norm(g)


_ts = np.linspace(0, 1, 401); _pp = np.array([elbow(t)[0] for t in _ts]); _sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(_pp, axis=0), axis=1))]
P.len = _sl[-1]; P.flare0, P.flare1 = q(220), q(60)


def bed_wall(t): return float(np.interp(t, [.1, .5, .9], P.tw))                 # wall along the elbow: tower end, middle, nose end
def elbow_t(sl): return float(np.interp(sl, _sl, _ts))


def elbow_r(t, wall=0.):
    """outer radius along the elbow, or the inner radius if a wall is given"""
    w = 3 * t * t - 2 * t ** 3; return P.r0 * (1 - w) + P.r1 * w - wall



# ---- house
H = NS(); L.H = H
H.x0, H.x1 = -q(4700), q(9800); H.w, H.z0, H.z1 = q(10400), -q(350), q(10150); H.z_floor = q(620); H.r_front = E_.r_ro + q(95)

# ---- bolts shared between areas
L.hub_pcd = q(v('hub_bolt_pcd')); L.rot_bolt = mbolt(q(42)); L.nose_bolt = mbolt(q(56)); L.stator_bolt = mbolt(q(56)); L.clamp_pcd = 2 * (L.r_seat_i - q(58))
