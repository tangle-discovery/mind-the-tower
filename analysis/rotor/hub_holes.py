"""Where may anyone drill and tap the hub's skin?

The casting has no iron to spare: 0.87 of its fatigue life at the worst place. A round hole lets the stress beside it rise to three times the pull across it, less the pull along it.
This takes the solved hub (mesh p1_140), turns the blades once, and asks at every point of the skin what the rim of a plain round hole would feel, in the worst of 12 directions round the hole.
The hole is taken as going right through the skin. A blind thread is a little kinder and its root a little sharper; neither is counted. The limit is that of the cast skin; a rim that is bored, rounded and polished bears 1/0.85 as much.
python analysis/rotor/hub_holes.py [x y ...]     writes hub_holes.csv and hub_holes.json, about 20 s. Needs ~/fe/hub_p1_140.npz from hub_solve.py"""
import csv, sys
from hub_post import *
from scipy.spatial import cKDTree
from lib import rot
TAG = 'p1_140'
NAMED = {'core plug, front (through, 120 mm)': (-3300, 420), 'core plug, rear (through, 120 mm)': (1900, 900), 'drain, middle (through, 60 mm)': (-200, 0), 'drain, rear (through, 60 mm)': (2850, 0), 'spinner strut foot, front (tapped M20)': (-2850, 388), 'spinner strut foot, rear (tapped M20)': (2350, 388), 'a better place for a core plug': (-1000, 0), 'and a second': (-2400, 0)}      # holes as machine/parts/hub.py had them on 2026-12-24 at 06:22, strut feet as in cad/rotor/spinner.py, outermost screw, between two blades: along the shaft, and off the middle line
def swing(tag=TAG):
    P_, S, J, z = load(tag); RJ = json.loads(Path(__file__).with_name('root_joint.json').read_text()); Me, Ma = (RJ[k]['value'] * 5e5 for k in ('edge_equivalent_range', 'flap_equivalent_range')); T3 = D['rating']['rated_torque_Nm'] / 3; Mm = .55 * L['flap_char_Nm']; W = L['weight_N']; H_ = []
    for psi in np.arange(12) * math.pi / 6:
        c = {}
        for k in range(3): p = psi + 2 * math.pi * k / 3; c.update({f'Mflap{k + 1}': Mm + Ma * math.cos(p), f'Medge{k + 1}': -T3 - Me * math.sin(p), f'Fz{k + 1}': L['centrifugal_N'] - W * math.cos(p), f'Fy{k + 1}': W * math.sin(p)})
        q, _ = held(z, c); c.update({f'{n}{k + 1}': q[2 * k + i] for k in range(3) for i, n in enumerate(('OvC', 'OvS'))}); H_.append(sum(S[k] * v for k, v in c.items()))
    U = [];
    for c in cases().values(): q, _ = held(z, c); c = {**c, **{f'{n}{k + 1}': q[2 * k + i] for k in range(3) for i, n in enumerate(('OvC', 'OvS'))}}; U.append(sum(S[k] * v for k, v in c.items()))
    return P_, np.array(H_), np.array(U)
def rim(s, N, up):
    """Stress along the rim of a round hole for stress tensors s (cases, points, 6), skin normals N: 12 directions. Returns (12, cases, points)."""
    m = np.empty(s.shape[:2] + (3, 3)); a, b, c, d, e, f = np.moveaxis(s, -1, 0); m[..., 0, 0], m[..., 1, 1], m[..., 2, 2] = a, b, c; m[..., 0, 1] = m[..., 1, 0] = d; m[..., 1, 2] = m[..., 2, 1] = e; m[..., 0, 2] = m[..., 2, 0] = f
    u = np.cross(N, up); u /= np.linalg.norm(u, axis=1, keepdims=True); v = np.cross(N, u); g = lambda p, q: np.einsum('ni,cnij,nj->cn', p, m, q); sx, sy, t = g(u, u), g(v, v), g(u, v)
    return np.array([sx + sy - 2 * (sx - sy) * math.cos(2 * h) - 4 * t * math.sin(2 * h) for h in np.arange(12) * math.pi / 12]), np.array([.5 * (sx + sy) + .5 * (sx - sy) * math.cos(2 * h) + t * math.sin(2 * h) for h in np.arange(12) * math.pi / 12])
def use(line): amp = (line.max(1) - line.min(1)) / 2; mean = np.maximum(line.mean(1), 0); return ((amp + MSENS * mean) / A_ALLOW).max(0)
if __name__ == '__main__':
    P_, H_, U = swing(); r = np.linalg.norm(P_, axis=1); out = []; ask = [float(q) for q in sys.argv[1:]]
    spots = list(zip(ask[::2], ask[1::2])) or [(x, y) for x in np.arange(-3400, 2801, 200) * s for y in np.arange(0, 1601, 200) * s]
    for side, R0 in (('outside', ball_R), ('inside', ball_R - hub_wall)):
        ix = np.where(abs(r - R0) < 14 * s)[0]; tr = cKDTree(P_[ix])
        for k in range(3):
            az = math.radians(60 + 120 * k); Q = rot('x', az)
            pts = np.array([(x, y, math.sqrt(R0 ** 2 - x * x - y * y)) for x, y in spots]) @ Q.T; dist, j = tr.query(pts); j = ix[j]; n = P_[j] / r[j][:, None]
            hole, plain = rim(H_[:, j], n, np.array([1., 0, 0])); hu, pl = rim(U[:, j], n, np.array([1., 0, 0]))
            for i, (x, y) in enumerate(spots):
                if dist[i] < 120 * s: out.append(dict(side=side, between_blades=f'{k + 1} and {(k + 1) % 3 + 1}', x_mm=round(x), y_mm=round(y), fatigue_use_plain=round(float(use(plain)[i]), 2), fatigue_use_at_a_hole=round(float(use(hole)[i]), 2), gust_MPa_plain=round(float(np.abs(pl).max((0, 1))[i])), gust_MPa_at_a_hole=round(float(np.abs(hu).max((0, 1))[i]))))
    # worst of the three gaps between blades
    best = {}
    for o in out:
        k = (o['side'], o['x_mm'], o['y_mm']); 
        if k not in best or o['fatigue_use_at_a_hole'] > best[k]['fatigue_use_at_a_hole']: best[k] = o
    rows = sorted(best.values(), key=lambda o: (o['side'], o['y_mm'], o['x_mm']))
    if ask: [print(o) for o in rows]; sys.exit()
    with open(Path(__file__).with_name('hub_holes.csv'), 'w', newline='') as f: w = csv.DictWriter(f, rows[0]); w.writeheader(); w.writerows(rows)
    for side in ('outside', 'inside'):
        print(side, '  use at the rim of a hole; rows y, columns x'); xs = sorted({o['x_mm'] for o in rows}); print('      ' + ''.join(f'{x:6d}' for x in xs))
        for y in sorted({o['y_mm'] for o in rows}): print(f'{y:5d} ' + ''.join(f"{best[side, x, y]['fatigue_use_at_a_hole']:6.2f}" if (side, x, y) in best else '     .' for x in xs))
    named = {}
    for n_, (x, y) in NAMED.items():
        w = []
        for side, R0 in (('outside', ball_R), ('inside', ball_R - hub_wall)):
            ix = np.where(abs(r - R0) < 14 * s)[0]; tr = cKDTree(P_[ix])
            for k in range(3):
                for sg in (1, -1): q = rot('x', math.radians(60 + 120 * k)) @ np.array([x * s, sg * y * s, math.sqrt(R0 ** 2 - (x * s) ** 2 - (y * s) ** 2)]); d, j = tr.query(q); j = ix[[j]]; w += [(float(use(rim(H_[:, j], P_[j] / r[j][:, None], np.array([1., 0, 0]))[0])[0]), float(np.abs(rim(U[:, j], P_[j] / r[j][:, None], np.array([1., 0, 0]))[0]).max()), side)] if d < 150 * s else []
        w = [q for q in w if 'strut' not in n_ or q[2] == 'outside']; b = max(w); named[n_] = dict(x_mm=x, y_mm=y, fatigue_use_at_the_rim=round(b[0], 2), fatigue_use_if_the_rim_is_smooth=round(b[0] * SKIN, 2), gust_MPa_at_the_rim=round(max(q[1] for q in w)), worst_side=b[2], verdict='lives' if b[0] <= 1 else 'lives only with a smooth machined rim, no thread' if b[0] * SKIN <= 1 else 'cracks'); print(n_, named[n_])      # the strut screws go in from outside and stop 20 mm short of the inside
    ok = [o for o in rows if o['fatigue_use_at_a_hole'] <= 1]
    json.dump(dict(what='a tapped hole straight into the skin of the hub', places_asked=len(rows), places_that_live_25_years=len(ok), share_percent=round(100 * len(ok) / len(rows)), places_that_live_with_a_smooth_rim=len([o for o in rows if o['fatigue_use_at_a_hole'] * SKIN <= 1]), worst_use=max(o['fatigue_use_at_a_hole'] for o in rows), median_use=round(float(np.median([o['fatigue_use_at_a_hole'] for o in rows])), 2), rule='hole rim: sum of both pulls, less twice their difference (Kirsch, flat plate, hole small against the wall); swings as in hub_post.py, no notch relief counted', named_places=named), open(Path(__file__).with_name('hub_holes.json'), 'w'), indent=1); print(len(ok), 'of', len(rows), 'live')
