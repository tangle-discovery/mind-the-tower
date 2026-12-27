#!/usr/bin/env python3
"""Life of the chosen main bearings against the mass on the hub side (hub with pitch system, blades not counted). Writes life_vs_hub_mass.csv, .json and .svg. About 20 s."""
import csv, json, os, sys
import numpy as np
sys.dont_write_bytecode = True
import bearings as B
o = B.LD.build(write=False); s3 = B.S**3; op = B.option_C(ns=14); today = o['masses'][1]['kg'] / s3 / 1e3; Y = B.YEARS


def life(t):
    z = json.loads(json.dumps(o)); z['masses'][1]['kg'] = t * 1e3 * s3; h, l = B.hand_option(op, z)[0], B.lamina(op, z)
    return dict(front_hand=h[0]['L10_years'], rear_hand=h[1]['L10_years'], pair_hand=B.together(h, 'L10_years'), front_strip=l[0]['L10r_years'], rear_strip=l[1]['L10r_years'], pair_strip=B.together(l))


def crossing(key):
    a, b = 100., 900.
    if life(a)[key] < Y or life(b)[key] > Y: return None
    for _ in range(18): m = (a + b) / 2; a, b = (m, b) if life(m)[key] > Y else (a, m)
    return round((a + b) / 2, 1)


xs = list(range(180, 321, 10)); rows = [dict(hub_side_mass_t=x, **{k: round(float(v), 2) for k, v in life(x).items()}) for x in xs]; raw = life(today); now = {k: round(float(v), 2) for k, v in raw.items()}; cross = {k: crossing(k) for k in ('pair_hand', 'pair_strip')}
with open(os.path.join(B.HERE, 'life_vs_hub_mass.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, list(rows[0]), lineterminator='\n'); w.writeheader(); w.writerows(rows)
r = op['rows'][0]; g = op['geo']; at290 = {k: round(float(v), 2) for k, v in life(290).items()}
# the same hub in one steady wind: rated wind, mean shear, no turbulence. Force on the front row where a 45 degree row acts, and at the middle of its rollers
sample, _ = B.LD.aero(*B.LD.load_inputs(), 0); D = B.D; P = np.array([[q[0], q[5]] for q in json.load(open(os.path.join(B.HERE, '../../../reference/iea15.json')))['performance']['rows']]); Vr = 10.64
q = sample(Vr, 0.1); T1, M1 = np.array([float(q['T_mean_N'])]), np.array([[float(q['Mtilt_mean_Nm']) * 1e3, 0.0]]); a = g['alpha']; x1, x2 = (v['x'] for v in op['rows']); c1, c2 = x1 - r['Dp'] / 2 * np.tan(a), x2 + r['Dp'] / 2 * np.tan(a); ref = B.LD.masses(D, drawn=False)[0]; ref[1]['kg'] = D['masses']['hub_kg']; it = D['masses']['reference_items']; ref[2]['kg'], ref[3]['kg'] = it['generator_rotor'], it['lss']
front = {n: dict(at_the_pressure_centres_MN=round(float(B.hand(dict(o, masses=m), T1, M1, c1, c2)[0][0]) / 1e6, 2), at_the_roller_middles_MN=round(float(B.hand(dict(o, masses=m), T1, M1, x1, x2)[0][0]) / 1e6, 2)) for n, m in (('masses as drawn', o['masses']), ('reference masses', ref))}
out = dict(kind='computed', made_by='analysis/nacelle/bearings/life_curve.py', target_years=Y, bearing=dict(rollers=f'{r["Z"]} of {r["Dw"]:.0f} x {r["Lw"]:.0f} mm a row', pitch_circle_mm=r['Dp'], bore_mm=g['bore'], outside_mm=g['od'], stations_mm=[x1, x2], rating_each_MN=round(r['C'] / 1e6, 2), pair_t=round(2 * g['mass'] / 1e3, 1)),
    masses_held_fixed_t={m['name']: round(m['kg'] / 1e3, 1) for i, m in enumerate(o['masses']) if i != 1}, masses_from={m['name']: m['note'] for m in o['masses']}, hub_side_mass_today_t=round(today, 1), life_today=now, life_at_290_t=at290,
    hub_side_mass_where_the_pair_falls_under_target_t=dict(hand=cross['pair_hand'], strip_model=cross['pair_strip']), front_row_force_in_steady_rated_wind=dict(wind_m_s=Vr, **front), rows=rows)
json.dump(out, open(os.path.join(B.HERE, 'life_vs_hub_mass.json'), 'w'), indent=1); print(json.dumps({k: v for k, v in out.items() if k != 'rows'}, indent=1))
for q in rows: print(q)

# ---- picture: blue is the hand sum, orange the strip model; the thick line is the pair, the thin one its front row
ink, ink2, grid, c = '#191919', '#666666', '#e4e4e4', dict(hand='#257de0', strip='#f47230'); W_, H_ = 860, 520; x0, x1_, y0, y1 = 64, 640, 92, 440; top = 10 * np.ceil(max(q['front_strip'] for q in rows) / 10)
X = lambda t: x0 + (t - 180) / 140 * (x1_ - x0); Yp = lambda v: y1 - v / top * (y1 - y0); e = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W_} {H_}" font-family="Helvetica,Arial,sans-serif" font-size="13"><rect width="100%" height="100%" fill="#fff"/>',
    f'<text x="24" y="30" font-size="17" font-weight="600" fill="{ink}">A heavier hub wears the main bearings out sooner</text><text x="24" y="52" fill="{ink2}">Basic life in years. Thick: both rows together. Thin: the front row alone. The rear row lives {min(q["rear_hand"] for q in rows):.0f} years or more.</text>']
for v in range(0, int(top) + 1, 20): e.append(f'<line x1="{x0}" x2="{x1_}" y1="{Yp(v):.1f}" y2="{Yp(v):.1f}" stroke="{grid}"/><text x="{x0-9}" y="{Yp(v)+4.5:.1f}" text-anchor="end" fill="{ink2}">{v}</text>')
for t in range(180, 321, 20): e.append(f'<text x="{X(t):.1f}" y="{y1+21}" text-anchor="middle" fill="{ink2}">{t}</text>')
e.append(f'<text x="{(x0+x1_)/2:.0f}" y="{y1+46}" text-anchor="middle" fill="{ink2}">hub with pitch system, tonnes (without blades)</text>')
e.append(f'<line x1="{x0}" x2="{x1_}" y1="{Yp(Y):.1f}" y2="{Yp(Y):.1f}" stroke="{ink}" stroke-width="1.5" stroke-dasharray="6 5"/><text x="{x0+6}" y="{Yp(Y)+17:.1f}" fill="{ink}">target {Y:.0f} years</text>')
e.append(f'<line x1="{X(today):.1f}" x2="{X(today):.1f}" y1="{y0-6}" y2="{y1}" stroke="{ink2}" stroke-width="1"/><text x="{X(today)-7:.1f}" y="{y0-4}" text-anchor="end" fill="{ink}">hub as drawn, {today:.0f} t</text>')
ends = []
for m, nm in (('strip', 'strip model'), ('hand', 'by hand')):
    for part, sw, lab in (('front', 1.5, 'front row'), ('pair', 3.5, 'pair')):
        k = f'{part}_{m}'; e.append(f'<polyline points="{" ".join(f"{X(q["hub_side_mass_t"]):.1f},{Yp(q[k]):.1f}" for q in rows)}" fill="none" stroke="{c[m]}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round"/>'); ends.append([Yp(rows[-1][k]), f'{lab}, {nm}', c[m], part == 'pair'])
    k = f'pair_{m}'; e.append(f'<circle cx="{X(today):.1f}" cy="{Yp(now[k]):.1f}" r="5" fill="{c[m]}" stroke="#fff" stroke-width="2"/><text x="{X(today)-(-9 if m == "strip" else 9):.1f}" y="{Yp(now[k])+(-26 if m == "strip" else 19):.1f}" text-anchor="{"start" if m == "strip" else "end"}" font-weight="600" fill="{ink}">{raw[k]:.1f}</text>')
ends.sort(key=lambda q: q[0]); mid = sum(q[0] for q in ends) / 4
for i, (y, t, col, bold) in enumerate(ends): ty = mid + (i - 1.5) * 20; e.append(f'<path d="M{x1_+4},{y:.1f} L{x1_+18},{ty:.1f} L{x1_+24},{ty:.1f}" fill="none" stroke="{col}" stroke-width="1"/><text x="{x1_+29}" y="{ty+4.5:.1f}" fill="{ink}"{" font-weight=%s600%s" % (chr(34), chr(34)) if bold else ""}>{t}</text>')
e.append(f'<text x="24" y="{H_-10}" font-size="12" fill="{ink2}">The pair falls under {Y:.0f} years at {cross["pair_hand"]:.0f} t by hand (ISO 281) and at {cross["pair_strip"]:.0f} t in the strip model. Two rows of {r["Z"]} rollers, {r["Dw"]:.0f} x {r["Lw"]:.0f} mm.</text></svg>')
open(os.path.join(B.HERE, 'life_vs_hub_mass.svg'), 'w').write('\n'.join(e) + '\n')
