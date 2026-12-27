#!/usr/bin/env python3
"""Thin wall section model of the blade from the published airfoils and layers.
Gives, at stations along the span: axial stiffness, both bending stiffnesses, where the neutral axis is, the
distance to the trailing edge reinforcement and to the spar caps, and how much of stiffness and mass is carbon.
Checked against the published stiffness (a gap means our simple laminate placement differs). Writes section.json"""
import json, os
import numpy as np
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.join(here, '../..')
d = json.load(open(os.path.join(root, 'reference/iea15.json'))); B = d['blade']; AF = d['airfoils']; MAT = d['materials']
L = B['length_m']; g = lambda o, x: np.interp(x, o['grid'], o['values'])
def surf(name, n=400):
    x, y = map(np.array, AF[name]['xy']);  s = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]; s /= s[-1]
    u = np.linspace(0, 1, n + 1); return np.interp(u, s, x), np.interp(u, s, y)
st = B['airfoil_stations']; pos = [p for _, p in st]; shp = [surf(n) for n, _ in st]
def section(eta):
    c, tr, pa = g(B['chord_m'], eta), g(B['rthick'], eta), g(B['pitch_axis_offset_m'], eta)
    i = min(max(np.searchsorted(pos, eta) - 1, 0), len(pos) - 2); f = np.clip((eta - pos[i]) / (pos[i + 1] - pos[i] + 1e-12), 0, 1)
    X = (1 - f) * shp[i][0] + f * shp[i + 1][0]; Y = (1 - f) * shp[i][1] + f * shp[i + 1][1]
    Y = Y * tr / (Y.max() - Y.min())
    X, Y = X * c, Y * c; ds = np.hypot(np.diff(X), np.diff(Y)); s = np.r_[0, np.cumsum(ds)]; per = s[-1]; u = (s[:-1] + s[1:]) / 2 / per
    xm, ym = (X[:-1] + X[1:]) / 2, (Y[:-1] + Y[1:]) / 2; nx, ny = -np.diff(Y) / ds, np.diff(X) / ds
    cx, cy = xm.mean(), ym.mean(); sg = np.sign((cx - xm) * nx + (cy - ym) * ny); nx, ny = nx * sg, ny * sg      # inward
    parts = []; A = B['anchors']; depth = np.zeros(len(u))
    def span_of(l):
        n = l['name']; a = A.get(n, {}); 
        w = g(a['width'], eta) if 'width' in a else None
        s0 = g(a['start_nd_arc'], eta) if 'start_nd_arc' in a else None; s1 = g(a['end_nd_arc'], eta) if 'end_nd_arc' in a else None
        if n in ('Spar_Cap_SS', 'Spar_Cap_PS'): m = (s0 + s1) / 2; return m - w / per / 2, m + w / per / 2
        if n == 'TE_reinforcement_SS': return 0, w / per
        if n == 'TE_reinforcement_PS': return 1 - w / per, 1
        if n == 'LE_reinforcement': return 0.5 - w / per / 2, 0.5 + w / per / 2
        if 'filler' in n and l['web'] is None:
            sc, sp, wte, wcap = [sum(span_of({'name': k, 'web': None})) / 2 for k in ('Spar_Cap_SS', 'Spar_Cap_PS')] + [g(A['TE_reinforcement_SS']['width'], eta) / per, g(A['Spar_Cap_SS']['width'], eta) / per / 2]
            return {'TE_SS': (wte, sc - wcap), 'LE_SS': (sc + wcap, 0.5), 'LE_PS': (0.5, sp - wcap), 'TE_PS': (sp + wcap, 1 - wte)}[n[:5]]
        return (0, 1) if s0 is None else (s0, s1)
    for l in B['layers']:
        t = g(l['thickness_m'], eta); gr = l['thickness_m']['grid']
        if eta < min(gr) - 1e-9 or eta > max(gr) + 1e-9 or t <= 0: continue
        mt = MAT[l['material']]; E, rho = mt['Young Modulus E_1 [MPa]'] * 1e6, mt['Density [kg/m^3]']
        if l['web'] is None:
            a, b = span_of(l); on = (u >= a) & (u <= b); w = ds * on * ((b - a) * per / max((ds * on).sum(), 1e-9))
            x, y = xm + nx * (depth + t / 2), ym + ny * (depth + t / 2); depth = depth + t * on
        else:
            k = l['web']; a, b = g(A[k]['start_nd_arc'], eta), g(A[k]['end_nd_arc'], eta); q = np.linspace(0, 1, 41); q = (q[1:] + q[:-1]) / 2
            x0, y0, x1, y1 = np.interp(a, s / per, X), np.interp(a, s / per, Y), np.interp(b, s / per, X), np.interp(b, s / per, Y); x, y = x0 + q * (x1 - x0), y0 + q * (y1 - y0); w = np.full(40, np.hypot(x1 - x0, y1 - y0) / 40)
        parts.append((l['name'], l['material'], E, rho, w * t, x, y))
    EA = sum((E * a).sum() for _, _, E, _, a, _, _ in parts); xn = sum((E * a * x).sum() for _, _, E, _, a, x, _ in parts) / EA; yn = sum((E * a * y).sum() for _, _, E, _, a, _, y in parts) / EA
    EIf = sum((E * a * (y - yn) ** 2).sum() for _, _, E, _, a, _, y in parts); EIe = sum((E * a * (x - xn) ** 2).sum() for _, _, E, _, a, x, _ in parts); m = sum((r * a).sum() for _, _, _, r, a, _, _ in parts)
    cap = [p for p in parts if p[0].startswith('Spar_Cap')]; te = [p for p in parts if p[0].startswith('TE_re')]
    ext = lambda ps, fn: max((fn(p)[p[4] > 0].max() for p in ps), default=0.0)
    rows = B['beam']['rows']; pub = lambda k: float(np.interp(eta, [r[0] for r in rows], [r[k] for r in rows]))
    return {'eta': eta, 'chord_m': c, 'EA': EA, 'EI_flap': EIf, 'EI_edge': EIe, 'mass_kg_m': m, 'pub_EI_flap': pub(4), 'pub_EI_edge': pub(5), 'pub_mass': pub(3),
            'neutral_from_LE_m': xn, 'te_reinf_dist_m': ext(te, lambda p: abs(p[5] - xn)), 'le_dist_m': xn, 'te_dist_m': c - xn, 'cap_dist_m': ext(cap, lambda p: abs(p[6] - yn)), 'half_thick_m': float(max(abs(ym - yn).max(), 0)),
            'cap_EI_flap_share': sum((p[2] * p[4] * (p[6] - yn) ** 2).sum() for p in cap) / EIf, 'cap_mass_kg_m': sum((p[3] * p[4]).sum() for p in cap), 'te_EI_edge_share': sum((p[2] * p[4] * (p[5] - xn) ** 2).sum() for p in te) / EIe, 'te_mass_kg_m': sum((p[3] * p[4]).sum() for p in te)}
if __name__ == '__main__':
    S = [section(e) for e in np.r_[0.0, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9]]
    json.dump([{k: float(v) for k, v in s.items()} for s in S], open(os.path.join(here, 'section.json'), 'w'), indent=0)
    print('eta  EIf/pub EIe/pub m/pub | xNA  TEr  TEdist cap  capEI capm  teEI')
    for s in S: print(f"{s['eta']:.2f} {s['EI_flap']/s['pub_EI_flap']:.2f} {s['EI_edge']/s['pub_EI_edge']:.2f} {s['mass_kg_m']/s['pub_mass']:.2f} | {s['neutral_from_LE_m']:.2f} {s['te_reinf_dist_m']:.2f} {s['te_dist_m']:.2f} {s['cap_dist_m']:.2f} {s['cap_EI_flap_share']:.2f} {s['cap_mass_kg_m']:.0f} {s['te_EI_edge_share']:.2f}")
