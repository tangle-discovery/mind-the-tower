"""What a technician meets inside: hatches, rungs, cabinets, grease and cable runs in the hub; cable, straps, drain and walkway in the blade.
Meshes for the page. Sizes marked assumed in design.json are ordinary shop sizes, not published ones."""
from hub import *
import bearing as Bg, blade as bl
sc = max(s, .5)                                                            # people do not scale: rungs and hatches keep their size, boxes follow a little
def wall_r(x):
    """Inside radius of the shell at station x, midway between two blades."""
    if hub_kind == 'ball': q0 = math.degrees(math.acos(max(-1, min(1, x / (ball_R - hub_wall))))); return math.sqrt(max(0, (ball_R - hub_wall - rear_t * max(0, min(1, 1 - (q0 - rear_deg) / math.degrees(belt_run * rear_t / ball_R)))) ** 2 - x * x))
    a = (hub_front_x if x < 0 else hub_rear_x) - hub_wall; return (hub_yz - hub_wall) * math.sqrt(max(0, 1 - (x / a) ** 2))
def around(m, a): return moved(m, M4(rot('x', a)))                          # z up is azimuth 0, turns the way the rotor turns
def rungs():
    """Grab rungs of 25 mm bar every 300 mm along the shell between the blades. As the hub stops, one row is the floor and one is the ladder."""
    out = []; xs = np.arange(-hub_front_x + hub_wall + 750 * s, 3100 * s, 300)
    for x in xs:
        r = wall_r(x); dr = (wall_r(x + 5) - wall_r(x - 5)) / 10; n = np.array([dr, 0, -1]) / math.hypot(dr, 1); b = np.array([x, 0, r])
        P_ = [b + [0, -190, 0], b + [0, -190, 0] + n * 150, b + [0, 190, 0] + n * 150, b + [0, 190, 0]]; Q = [P_[0], P_[0] * .12 + P_[1] * .88, P_[1] * .88 + P_[2] * .12 + (P_[1] - P_[0]) * 0, P_[1] * .12 + P_[2] * .88, P_[3] * .12 + P_[2] * .88, P_[3]]
        out.append(pipe(Q, 12.5, 6))
    return cat(*out)
def cabinet(w=1000, d=620, h=460):
    """Steel cabinet on four rubber feet, base on z = 0, door on top (towards the hub centre), rain gutter, two latches."""
    k = sc; w, d, h = w * k, d * k, h * k
    return cat(box(-w / 2, w / 2, -d / 2, d / 2, 60, 60 + h), box(-w / 2 + 25, w / 2 - 25, -d / 2 + 25, d / 2 - 25, 60 + h, 60 + h + 22), box(-w / 2 + 70, -w / 2 + 100, -d / 4 - 40, -d / 4 + 40, 60 + h + 22, 60 + h + 52), box(-w / 2 + 70, -w / 2 + 100, d / 4 - 40, d / 4 + 40, 60 + h + 22, 60 + h + 52),
               *[box(x - 35, x + 35, y - 35, y + 35, 0, 60) for x in (-w / 2 + 60, w / 2 - 60) for y in (-d / 2 + 60, d / 2 - 60)], *[box(-w / 2 + 200 + 130 * i, -w / 2 + 250 + 130 * i, d / 2, d / 2 + 45, 60 + h * .3, 60 + h * .3 + 50) for i in range(5)])
def on_wall(m, x, az):
    """Stand something on the shell at station x and azimuth az, its z axis pointing at the shaft line."""
    r = wall_r(x); dr = (wall_r(x + 5) - wall_r(x - 5)) / 10; n = np.array([dr, 0, -1]) / math.hypot(dr, 1); ex = np.array([1, 0, dr]) / math.hypot(dr, 1); R_ = np.c_[ex, np.cross(n, ex), n]
    return moved(m, M4(rot('x', az) @ R_, rot('x', az) @ np.array([x, 0, r])))
def front_cover():
    """Bolted steel cover over the front opening with a hinged hatch 700 mm across and a hand wheel."""
    x0 = -hub_front_x - 40 * s; b = turned([(350, x0 - 14), (manhole_r + 110 * s, x0 - 14), (manhole_r + 110 * s, x0), (350, x0)], 'x'); lid = turned([(0, x0 - 34), (385, x0 - 34), (400, x0 - 20), (400, x0 - 14), (0, x0 - 14)], 'x')
    return cat(mesh(b, 4, .25), mesh(lid, 4, .3), pipe([(x0 - 95, 130 * math.cos(a), 130 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 19)], 9, 6), pipe([(x0 - 30, 0, 0), (x0 - 95, 0, 0)], 14, 8), *[pipe([(x0 - 95, 0, 0), (x0 - 95, 130 * math.cos(a), 130 * math.sin(a))], 7, 5) for a in (0, 2.09, 4.19)], box(x0 - 45, x0 - 8, 370, 460, -140, -60), box(x0 - 45, x0 - 8, 370, 460, 60, 140))
def blade_hatch():
    """Hinged hatch in the stiffener plate, opens into the hub so the blade side stays flush. Blade frame."""
    z0 = -plate_t; r = plate_hole_r
    return cat(mesh(turned([(0, z0 - 8), (r + 45, z0 - 8), (r + 45, z0), (0, z0)]), 3, .25), pipe([(-150, -60, z0 - 8), (-150, -60, z0 - 60), (-150, 60, z0 - 60), (-150, 60, z0 - 8)], 9, 6), box(r - 20, r + 120, -120, -50, z0 - 26, z0), box(r - 20, r + 120, 50, 120, z0 - 26, z0))
def grease():
    """One pump per blade under the pad ring, a distributor, and a hose to each of eight drilled ways that run up through the pad into the outer ring. Blade frame."""
    u = z_hubface - pad_h - root_R; a0 = math.pi / 2; r0 = hub_open_r + 165 * s; p0 = np.array([0, r0, u]); body = [moved(rod(105 * sc, -330 * sc, 0, 14), M4(np.eye(3), p0)), moved(rod(60 * sc, -470 * sc, -330 * sc, 10), M4(np.eye(3), p0)), box(p0[0] - 170 * sc, p0[0] - 110 * sc, p0[1] - 60, p0[1] + 60, u - 90, u)]
    hose = []; rr = brk_r1 + 28 * s
    for i in range(8):
        a = a0 + (i + .5 - 4) * math.pi / 4; n = max(2, int(abs(a - a0) / .3)); zh = u - 26 * s - 13 * i; arc = [(rr * math.cos(q), rr * math.sin(q), zh) for q in np.linspace(a0 + (.07 if a > a0 else -.07), a, n + 1)]; e = np.array([math.cos(a), math.sin(a)])
        hose.append(pipe([(p0[0] - 140 * sc, r0 + 40 * (i % 2), u - 88), (p0[0] - 140 * sc, r0 + 40 * (i % 2), u - 120)] + arc + [(*(e * (hub_open_r + 60 * s)), zh), (*(e * (hub_open_r + 60 * s)), u)], 7, 4))
    return cat(*body), cat(*hose)
def cables():
    """Power and signal from the slip ring: a loom round the shaft opening, then one run along the shell to each cabinet pair."""
    x = flange_x - main_flange_t - 30 * s; r = main_bcd / 2 + tool(main_d)['od'] / 2 + 60 * s; loom = [pipe([(x - 40 * k, (r + 45 * j) * math.sin(q), (r + 45 * j) * math.cos(q)) for q in np.linspace(0, 2 * math.pi, 49)], 19, 5) for k, j in ((0, 0), (1, 0), (.5, .9))]
    for b in range(3):
        az = math.pi / 3 * (1 + 2 * b) + math.radians(6.5)
        for j in range(3): xs = np.linspace(x - 420 * s, 850 * s, 9); loom.append(pipe([rot('x', az) @ np.array(v_) for v_ in [(x, 45 * j, r + 60 * s), (x - 60 * s, 45 * j, r + 260 * s)] + [(q, 45 * j, wall_r(q) - 32 - 70 * s * max(0, min(1, (q - 2000 * s) / (500 * s)))) for q in xs]], 17, 5))
    return cat(*loom)
def blade_run(z0, z1, clip=500):
    """Lightning down conductor on the inside face of the forward web, clips, and one copper strap from the carbon cap to the cable. Blade frame."""
    pts, clips = [], []
    def pos(z):
        w = [q for q in bl.web(z / bl.Lb, 'web0') if q[0] == 'web_skin'][0]; m = w[3].mean(0); a = w[3][1] - w[3][0]; a = a / np.linalg.norm(a); n = np.array([-a[1], a[0]]); n = n if n[1] > 0 else -n; return m, a, n
    for z in np.linspace(z0, z1, 7): m, a, n = pos(z); pts.append((*(m + n * 16), z))
    for z in np.arange(z0 + 200, z1 - 100, clip): m, a, n = pos(z); c = m + n * 14; R_ = np.array([[a[0], n[0], 0], [a[1], n[1], 0], [0, 0, 1]]); clips.append(moved(box(-34, 34, -14, 18, -20, 20), M4(R_, (*c, z))))
    z = (z0 + z1) / 2; m, a, n = pos(z); sk = [q for q in bl.web(z / bl.Lb, 'web0') if q[0] == 'web_skin'][0][3]; strap = pipe([(*(sk[0] + a * 25 + n * 90), z), (*(sk[0] + a * 60 + n * 8), z), (*(m + n * 8 - a * 30), z), (*(m + n * 30), z)], 9, 4)
    return pipe(pts, 13, 8), cat(*clips), strap
def walkway(z1):
    """Glass grating 500 mm wide on bonded brackets, along the low side of the root when the blade is parked level. Blade frame."""
    r = root_od / 2 - root_lam; h = 330; w = 500 * sc; y = -(r - h); bars = [box(y0 * 1.0, y0 + 14, 0, 0, 0, 0) for y0 in ()]
    out = [box(x - 7, x + 7, y - 38, y, 350 * s, z1) for x in np.linspace(-w / 2, w / 2, 7)] + [box(-w / 2, w / 2, y - 30, y - 8, z, z + 12) for z in np.arange(350 * s, z1, 240)]
    for z in np.arange(600 * s, z1, 1100 * s):
        for x in (-w / 2 + 30, w / 2 - 30): out.append(box(x - 25, x + 25, -math.sqrt(r * r - x * x), y - 38, z, z + 60))
    return cat(*out)
