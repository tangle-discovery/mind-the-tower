"""What sits on and in the blade besides laminate: leading edge shell, lightning receptors, vortex generators, drain, tip. Blade frame, millimetres.
Sizes are assumed ordinary shop sizes unless a line says otherwise; cad/rotor/design.json lists what would settle each."""
from blade import *
from lib import cat, box, moved, rod, M4, mesh
tip_speed = D['rating']['rated_rpm'] * math.pi / 30 * D['geometry']['rotor_diameter_m'] / 2
R_hub = root_R / 1000
LE_SPEED = 60.0                                                             # m/s: below it rain wears slowly; analysis/life/erosion has the damage by span
le_x0 = max(.3, min(.95, (LE_SPEED / tip_speed * D['geometry']['rotor_diameter_m'] / 2 - R_hub) / (Lb / 1000)))
LE_HALF, LE_T, LE_RHO = 170 * max(s, .6), 4.0, 1150                         # half width each side of the nose, thickness in the middle, polyurethane
VG_X = (.06, .32); VG_H = lambda x: (30 - 40 * (x - .06)) * max(s, .5)       # from the root over the thick part of the blade; height falls outwards
VG_CHORD = .45                                                              # share of chord behind the nose, suction side
RECEPTORS = (.30, .55, .75, .90, .985)                                       # pairs, one each side
REC_D = 40 * max(s, .6)
DRAIN_X, DRAIN_D = .992, 8.0
def vg_stations():
    """Pairs of small fins, one pair every 6.5 heights."""
    x, out = VG_X[0], []
    while x < VG_X[1]: h = VG_H(x); out.append((x, h)); x += 6.5 * h / Lb
    return out
def cond_area(): return 95.0                                                # mm2 copper down conductor; IEC 61400-24 asks 50 at least
def masses():
    n = len(vg_stations()); h = np.mean([v[1] for v in vg_stations()])
    return dict(le_shell=(1 - le_x0) * Lb * 2 * LE_HALF * LE_T * .8 * LE_RHO * 1e-9, receptor=math.pi / 4 * REC_D ** 2 * 60 * 8.5e-6, vg=2 * (3 * h * h / 2 * 2.5 + 3 * h * 1.2 * h * 2) * 1.2e-6, vg_pairs=n,
                conductor=cond_area() * Lb * 8.96e-6 * 1.12, drain=.15)
def arc_of_nose(x): return anchor('LE', 'start_nd_arc', x)
def outer_at(x, u):
    """Point and outward normal on the outside surface, blade frame with twist and prebend."""
    sec = section(x); a = sec['arc'] + np.arange(len(sec['arc'])) * 1e-9; P_ = np.array([np.interp(u, a, sec['C'][0][:, i]) for i in (0, 1)]); n = -np.array([np.interp(u, a, sec['n'][:, i]) for i in (0, 1)]); return P_, n / np.linalg.norm(n)
def le_shell(z0, z1, n=9):
    """Curved cap over the nose, 4 mm in the middle, feathered to nothing at both edges."""
    sts, zs = [], np.linspace(z0, z1, n)
    for z in zs:
        x = z / Lb; w = LE_HALF / section(x)['per']; a = arc_of_nose(x); U = np.linspace(a - w, a + w, 15); q = [outer_at(x, u) for u in U]; t = LE_T * np.clip(1.25 * (1 - np.abs(np.linspace(-1, 1, 15)) ** 3), 0.08, 1)
        sts.append((np.array([p + m * .2 for p, m in q]), np.array([p + m * (.2 + e) for (p, m), e in zip(q, t)])))
    return loft(sts, zs)
def frame_on(x, u):
    """4x4 matrix that stands something on the outer surface: x along the chord towards the trailing edge, z outwards."""
    p, n = outer_at(x, u); nz = np.array([n[0], n[1], 0]); ez = np.array([0, 0, 1.]); t = np.cross(ez, nz); t = t if t[1] > 0 else -t; y = np.cross(nz, t); return M4(np.c_[t, y, nz], (p[0], p[1], x * Lb))
def receptor():
    r = REC_D / 2; return cat(rod(r, -52, 1.5, 14), rod(r * .3, 1.5, 1.6, 6))
def vg_pair(h):
    """Two fins, 15 degrees each way, on one thin foot."""
    out = [box(-1.6 * h, 1.6 * h, -1.5 * h, 1.5 * h, 0, 2.)]
    for q in (-1, 1):
        a = math.radians(15) * q; c, d_ = math.cos(a), math.sin(a); V = np.array([(-1.5 * h, 0, 2), (1.5 * h, 0, 2), (1.5 * h, 0, h)]); V = np.r_[V + [0, -1.2, 0], V + [0, 1.2, 0]]; F = np.array([[0, 1, 2], [3, 5, 4], [0, 3, 4], [0, 4, 1], [1, 4, 5], [1, 5, 2], [0, 2, 5], [0, 5, 3]]); V = V @ np.array([[c, d_, 0], [-d_, c, 0], [0, 0, 1]]) + [0, q * .75 * h, 0]
        P_ = V[F]; nn = np.cross(P_[:, 1] - P_[:, 0], P_[:, 2] - P_[:, 0]); nn /= np.linalg.norm(nn, axis=1, keepdims=True); out.append((P_.reshape(-1, 3), np.repeat(nn, 3, 0), np.arange(24).reshape(-1, 3)))
    return cat(*out)
def arc_at_chord(x, share):
    """Arc of the suction side point that lies this share of the chord behind the nose."""
    u, l = unit_airfoil(x); a = np.linspace(0.02, arc_of_nose(x), 200); p, q, N, per = outer(x, 721); off = at('pitch_axis_offset_m', x) * 1000; c = at('chord_m', x) * 1000; y = np.interp(a, q, p[:, 1]); return float(np.interp(share, ((y + off) / c)[::-1], a[::-1]))
if __name__ == '__main__': print(dict(le_from=round(le_x0, 3), tip_speed=round(tip_speed, 1), **{k: round(v, 3) for k, v in masses().items()}))
