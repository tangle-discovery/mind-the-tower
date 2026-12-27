"""Look at solids in seconds. Writes a picture you can open.
  python machine/view.py hub                                   the subsystem from three sides
  python machine/view.py hub --from 1 -1 0.5                   one view from that direction (its own frame: where the eye stands)
  python machine/view.py hub --cut y 0                         sawn through at y = 0 of its frame, the half nearer the eye is taken away (solid parts show solid faces)
  python machine/view.py hub --cut x -3000 --from -1 0.3 0.2 --at -3000 0 1200 --size 2500      close view: look at a point, picture 2500 mm wide
  python machine/view.py hub stator --only stud               only parts whose name contains a word; --not cover takes some away
  --world: directions, cuts and points in the world frame; --nac: in the nacelle frame (use this for the whole nacelle)   --out file.png   --w 1100 pixels"""
import argparse, ctypes, importlib, os, pathlib, subprocess, sys, time
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
from kit import Manifold, mv
from manifold3d import Mesh
import layout
COL = dict(cast_paint_white=(214, 214, 206), cast_paint_grey=(186, 190, 190), cast_raw=(98, 88, 80), machined=(198, 202, 206), ground=(220, 224, 228), turned=(190, 194, 200), steel_plate=(120, 126, 134), steel_hot=(150, 120, 110), steel_worn=(176, 176, 174), galvanised=(168, 174, 176), stainless=(200, 204, 206), bolt_black=(62, 62, 66), bolt_zinc=(158, 160, 156), weld=(150, 144, 138), rust=(140, 78, 44), primer_red=(140, 62, 48),
           paint_white=(236, 236, 230), paint_tower=(206, 210, 208), paint_grey=(150, 156, 160), paint_dark=(66, 72, 78), paint_yellow=(240, 190, 30), paint_orange=(230, 110, 30), paint_red=(196, 34, 30), paint_blue=(40, 100, 170), paint_green=(60, 120, 80), paint_deck=(110, 116, 112), antifouling=(120, 50, 40), marking_red=(220, 40, 30), marking_white=(240, 240, 240), copper=(214, 128, 84), copper_enamel=(140, 60, 30), copper_tinned=(200, 190, 180), brass=(208, 172, 84), bronze=(176, 128, 66), aluminium=(204, 208, 212), alu_fin=(190, 196, 200), alu_tread=(176, 182, 186), lamination=(120, 124, 130), magnet=(180, 176, 160), mica_tape=(178, 136, 70), resin=(190, 130, 50), busbar_red=(200, 50, 40), porcelain=(110, 56, 34), silicone_grey=(140, 142, 146),
           rubber=(40, 40, 42), hose_black=(44, 44, 48), hose_braided=(170, 172, 176), cable_black=(36, 36, 40), cable_grey=(130, 134, 138), cable_orange=(236, 120, 30), cable_blue=(40, 84, 160), cable_red=(190, 30, 30), cable_earth=(120, 170, 40), plastic_black=(48, 48, 50), plastic_white=(230, 230, 226), plastic_grey=(150, 152, 154), plastic_red=(210, 40, 34), plastic_yellow=(240, 200, 40), plastic_blue=(40, 90, 180), polycarbonate=(190, 210, 216), glass=(120, 150, 160), insulation=(50, 50, 52), foil=(214, 216, 218), filter_paper=(222, 214, 190), gelcoat=(236, 238, 236), gelcoat_red=(196, 30, 26), laminate=(160, 172, 120), carbon=(44, 46, 50), foam_core=(222, 200, 120), balsa=(206, 170, 116), adhesive=(140, 160, 140), edge_tape=(210, 214, 212), lamp=(255, 250, 230), lamp_red=(255, 60, 40), lamp_green=(80, 230, 100), screen=(90, 170, 220), label_white=(244, 244, 240), label_yellow=(250, 210, 40), data_plate=(190, 194, 196), grease=(130, 90, 40), oil=(90, 60, 30), rope=(200, 190, 160), canvas=(230, 120, 40), wood=(150, 112, 74), rock=(120, 118, 112), sand=(180, 164, 128), marine_growth=(70, 84, 44), zinc_anode=(180, 182, 178))
def lib():
    so = pathlib.Path(os.environ.get('XDG_CACHE_HOME', '/tmp')) / f'turbine_view_{os.getuid()}_{int((HERE / "view.c").stat().st_mtime)}.so'
    if not so.exists(): tmp = so.with_suffix(f'.{os.getpid()}'); subprocess.run(['gcc', '-O3', '-ffast-math', '-shared', '-fPIC', '-o', str(tmp), str(HERE / 'view.c'), '-lm'], check=True); tmp.rename(so)
    return ctypes.CDLL(str(so))
class Saved:
    """a subsystem as machine/assemble.py left it: opens in a blink"""
    def __init__(s, n, d):
        s.name, s.frame = n, layout.F[layout.CREW[n][0]]; inv = np.linalg.inv(s.frame); s.parts = [dict(name=str(d['names'][k]), mat=str(d['mats'][k]), mesh=(d['V'][d['voff'][k]:d['voff'][k + 1]].astype(float), d['F'][d['foff'][k]:d['foff'][k + 1]]), at=[inv @ a for a in d['AT'][d['aoff'][k]:d['aoff'][k + 1]]]) for k in range(len(d['names']))]
    def pieces(s): return sum(len(p['at']) for p in s.parts)
    def kinds(s): return len({p['name'] for p in s.parts})
def saved(n, old=False):
    import assemble; f = assemble.OUT / f'{n}.npz'
    if not f.exists(): return None
    d = np.load(f); return Saved(n, {k: d[k] for k in ('names', 'mats', 'V', 'F', 'AT', 'voff', 'foff', 'aoff')}) if old or str(d['stamp']) == assemble.stamp(n) else None
def load(names):
    out = []
    for n in names:
        m = saved(n, len(names) > 1)      # one name: always the newest; several: as last joined
        if m: out.append(m); continue
        m = importlib.import_module('parts.' + n)
        if hasattr(m, 'build'): out.append(m.build())
        else: print(f'{n}: no build() yet')
    return out
def triangles(asms, base=np.eye(4), cut=None, keep=1, only=None, drop=None):
    """all triangles in the frame `base` (4x4, world -> that frame is its inverse), sawn at cut=(axis, value) keeping the side `keep`"""
    V, C, I, k = [], [], [], 0; inv = np.linalg.inv(base); n = np.zeros(3)
    if cut: n['xyz'.index(cut[0])] = keep
    for A in asms:
        for p in A.parts:
            if only and not any(w in p['name'] for w in only): continue
            if drop and any(w in p['name'] for w in drop): continue
            v0, f0 = p['mesh'] if 'mesh' in p else (lambda me: (np.asarray(me.vert_properties)[:, :3].astype(float), np.asarray(me.tri_verts)))(p['solid'].to_mesh()); c = np.array(COL.get(p['mat'], (200, 0, 200)), np.uint8)
            for a in p['at']:
                k += 1; m = inv @ A.frame @ a; v, f, cc = v0 @ m[:3, :3].T + m[:3, 3], f0, c
                if cut:
                    d = v @ n - cut[1] * keep
                    if d.max() <= 1e-6: continue
                    if d.min() < -1e-6:
                        s = mv(p['solid'] if 'solid' in p else Manifold(Mesh(vert_properties=v0.astype(np.float32), tri_verts=f0.astype(np.uint32))), m).trim_by_plane(tuple(n), float(cut[1] * keep)); me = s.to_mesh(); v, f = np.asarray(me.vert_properties)[:, :3].astype(float), np.asarray(me.tri_verts)
                        if not len(f): continue
                V.append(v[f].reshape(-1, 9).astype(np.float32)); C.append(np.repeat(c[None], len(f), 0)); I.append(np.full(len(f), k, np.int32))
    if not V: sys.exit('nothing to show: no part left')
    return np.concatenate(V), np.concatenate(C), np.concatenate(I)
def picture(V, C, I, eye, at=None, size=None, w=1100, h=None, persp=True, up=(0, 0, 1)):
    L = lib(); P = V.reshape(-1, 3); lo, hi = P.min(0), P.max(0); ctr = np.array(at, float) if at is not None else (lo + hi) / 2; d = -np.array(eye, float); d /= np.linalg.norm(d); u = np.array(up, float); u = u if abs(u @ d) < .98 else np.array([1., 0, 0]); x = np.cross(d, u); x /= np.linalg.norm(x); y = np.cross(x, d); h = h or int(w * .72)
    q = (P[::max(1, len(P) // 400000)] - ctr) @ np.stack([x, y, d], 1)
    if size is None: size = 1.06 * max(np.abs(q[:, 0]).max() * 2, np.abs(q[:, 1]).max() * 2 * w / h)
    dist = size * 2.4 if persp else 0; foc = w * dist / size if persp else w / size; S = 2; W, H = w * S, h * S; T = ((P - ctr) @ np.stack([x, y, d], 1) + [0, 0, dist]).astype(np.float32).reshape(-1, 9)
    Z = np.full(W * H, 0 if persp else -1e30, np.float32); K = np.zeros((W * H, 3), np.uint8); N = np.zeros((W * H, 3), np.float32); J = np.full(W * H, -1, np.int32); O = np.zeros((H, W, 3), np.uint8); c = lambda a: a.ctypes.data_as(ctypes.c_void_p); F = ctypes.c_float
    T, C, I = np.ascontiguousarray(T), np.ascontiguousarray(C), np.ascontiguousarray(I); L.paint(c(T), c(C), c(I), ctypes.c_long(len(T)), W, H, F(foc * S), int(persp), F(size * .02 if persp else -1e30), c(Z), c(K), c(N), c(J)); l = np.array([-.45, .62, -.64], np.float32); l /= np.linalg.norm(l); L.shade(c(Z), c(K), c(N), c(J), W, H, int(persp), F(foc * S), c(l), c(O))
    from PIL import Image; return Image.fromarray(O).resize((w, h), Image.LANCZOS)
if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('names', nargs='+'); a.add_argument('--from', dest='eye', nargs=3, type=float); a.add_argument('--at', nargs=3, type=float); a.add_argument('--size', type=float); a.add_argument('--cut', nargs=2); a.add_argument('--only', nargs='+'); a.add_argument('--not', dest='drop', nargs='+'); a.add_argument('--world', action='store_true'); a.add_argument('--nac', action='store_true'); a.add_argument('--out'); a.add_argument('--w', type=int, default=1100); a.add_argument('--ortho', action='store_true')
    o = a.parse_args(); t = time.time(); names = [n for n in layout.CREW if (HERE / 'parts' / f'{n}.py').exists()] if o.names == ['all'] else o.names; A = load(names); base = np.eye(4) if o.world else layout.F.NAC if o.nac or len(A) > 1 else A[0].frame; cut = (o.cut[0], float(o.cut[1])) if o.cut else None; views = [o.eye] if o.eye else [(-.8, -1, .55), (1, .7, .35), (0.02, -1, 0.03)] if not cut else [{'x': (-1, -.35, .3), 'y': (-.35, -1, .3), 'z': (-.5, -.6, 1)}[cut[0]]]
    keep = -1 if cut and np.array(views[0])['xyz'.index(cut[0])] > 0 else 1; V, C, I = triangles(A, base, cut, keep, o.only, o.drop); im = [picture(V, C, I, e, o.at, o.size, o.w if len(views) == 1 else o.w // 2 + 200, persp=not o.ortho) for e in views]
    from PIL import Image; s = Image.new('RGB', (max(i.width for i in im), sum(i.height for i in im))); y = 0
    for i in im: s.paste(i, (0, y)); y += i.height
    out = o.out or f'/tmp/view_{"_".join(names[:3])}.png'; s.save(out); [print(f'{x.name}: {x.pieces()} pieces, {x.kinds()} kinds') for x in A]; print(f'{len(V):,} triangles, {time.time() - t:.1f} s -> {out}')
