#!/usr/bin/env python3
"""Load spectrum at the hub for the main bearings. Reads build/derived.json and reference/iea15.json, writes loads.json.

Frame: x along the shaft, positive downwind; z up, square to the shaft; y to the left when looking downwind.
Stations are measured along the shaft from the tower axis, upwind negative. Moments are taken at the hub centre.
Mtilt positive = pushes the top of the rotor downwind (nose up, works against the weight moment). Myaw: about z.
A later OpenFAST run can replace the list "bins" (same keys) and the bearing script will not notice the difference.
"""
import csv, json, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
G = 9.80665
HUB_T = 190.0  # hub with pitch system, t; only used when cad/rotor/masses.json is missing
TURNS = {'main_shaft', 'mb1_cup', 'mb2_cup', 'mb1_roller', 'mb2_roller', 'mb1_cage', 'mb2_cage', 'front_cover', 'front_cover_screws', 'inspection_plug', 'front_seal_1', 'front_seal_2', 'rear_seal_1', 'rear_seal_2', 'rear_retainer',
         'rear_retainer_screws', 'front_retainer', 'front_retainer_screws', 'cup_ring', 'cup_ring_screws', 'seal_carrier', 'seal_carrier_screws', 'oil_pool', 'oil_pool_front'}      # what turns with the shaft
trap = getattr(np, 'trapezoid', None) or np.trapz


def load_inputs():
    d = json.load(open(os.path.join(ROOT, 'build/derived.json'))); r = json.load(open(os.path.join(ROOT, 'reference/iea15.json')))
    return d, r


def drawn_masses(d):
    """what the CAD has drawn: hub, pitch system and blades from cad/rotor/masses.json, everything that turns in the nacelle from cad/nacelle/parts.csv; None for a file that is missing.
    Each file carries one reference mass, so the size it was drawn at is known and the masses are moved to the size asked for now."""
    fr, fn, fd = (os.path.join(ROOT, p) for p in ('cad/rotor/masses.json', 'cad/nacelle/parts.csv', 'analysis/nacelle/bearings/drive_masses.json')); ro = na = None
    if os.path.exists(fr):
        q = json.load(open(fr)); f = d['blade']['mass_kg_total'] / q['reference_blade']; ro = {k: v * f for k, v in q.items()}
    if os.path.exists(fn):
        p = {r['id']: r for r in csv.DictReader(open(fn))}; f = d['masses']['reference_items']['lss'] / float(p['main_shaft']['reference_mass_kg']); m = lambda ids: f * sum(float(p[i]['qty']) * float(p[i]['mass_kg']) for i in ids if i in p)
        gen = [i for i in p if i.startswith(('rotor_', 'magnet')) and i != 'rotor_caliper'] + ['brake_disc']; na = dict(gen=m(gen), shaft=m([i for i in p if i in TURNS]), shaft_at=None, file='cad/nacelle/parts.csv')
    if os.path.exists(fd):                                                    # weighed on its own by weigh.py, newer than the last build of the whole nacelle
        q = json.load(open(fd)); f = d['scale'] / q['scale']; p2 = {i: v for i, v in q['parts'].items() if i in TURNS}; kg = sum(v['qty'] * v['mass_kg'] for v in p2.values()); known = [v for v in p2.values() if v['station_mm']]
        if na and abs(na['shaft'] / (kg * f**3) - 1) > 0.02: print(f'NOTE: cad/nacelle/parts.csv has {na["shaft"]/1e3:.1f} t of turning shaft and bearing parts, drive_masses.json {kg*f**3/1e3:.1f} t. The second is used; run weigh.py if drive.py is newer')
        na = dict(gen=na['gen'] if na else 0, shaft=kg * f**3, shaft_at=f * sum(v['qty'] * v['mass_kg'] * v['station_mm'] for v in known) / sum(v['qty'] * v['mass_kg'] for v in known) / 1e3, file='analysis/nacelle/bearings/drive_masses.json (weigh.py)')
    return ro, na


def masses(d, drawn=True):
    """drawn=False gives the masses used before the rotor was drawn (blades and hub of the reference), which OpenFAST also has in its blades"""
    g, b, s = d['geometry'], d['blade'], d['scale']
    hub = -g['overhang_m']; x = np.array(b['span']) * g['blade_length_m']; m = np.array(b['mass_kg_m']); pb = np.array(b['prebend_m'])
    M = trap(m, x); cg = trap(m * x, x) / M; pbm = trap(m * pb, x) / M; cone = np.radians(g['cone_deg']); d = {**d, 'blade': {**b, 'mass_kg_total': M}}
    up = (cg + g['hub_radius_m']) * np.sin(cone) - pbm * np.cos(cone)  # cone and prebend both move the mass upwind
    it = d['masses']['reference_items']; ro, na = drawn_masses(d) if drawn else (None, None); root = g['hub_radius_m'] * np.sin(cone)
    blades = dict(name='three blades', kg=3 * M, station_m=hub - up, kind='computed', note=f'fallback, cad/rotor/masses.json not used: reference blade, centre of mass {cg:.2f} m from the root, {up:.2f} m upwind of the hub centre (cone and prebend)')
    hubs = dict(name='hub with pitch system', kg=max(d['masses']['hub_kg'], HUB_T * 1e3 * s**3), station_m=hub, kind='published', note='fallback, cad/rotor/masses.json not used: report table 5-1, 190 t')
    if ro:
        a, c = 3 * ro['blade_laminate'], 3 * ro['root_steel_per_blade']; blades = dict(name='three blades', kg=a + c, station_m=hub - (a * up + c * root) / (a + c), kind='computed',
            note=f'cad/rotor/masses.json: laminate 3 x {ro["blade_laminate"]/1e3:.1f} t with the centre of the reference blade, {up:.2f} m upwind of the hub centre, and root steel 3 x {ro["root_steel_per_blade"]/1e3:.1f} t at the root, {root:.2f} m upwind')
        hubs = dict(name='hub with pitch system', kg=ro['hub_system'], station_m=hub - ro['pitch_system'] * root / ro['hub_system'], kind='computed', note=f'cad/rotor/masses.json: casting {ro["hub_casting"]/1e3:.0f} t and spinner {ro["spinner"]/1e3:.1f} t put at the hub centre, pitch system {ro["pitch_system"]/1e3:.0f} t on the cone, {root:.2f} m upwind; 190 t before the hub was drawn')
    gen = dict(name='generator rotor', kg=max(it['generator_rotor'], 144963 * s**3), station_m=-6.55 * s, kind='published', note='report table 5-1: 144.963 t; the YAML run gives 130.349 t; the heavier one is used')
    shaft = dict(name='main shaft', kg=it['lss'] * 1.6, station_m=-6.75 * s, kind='assumed', note='report shaft 15.7 t times 1.6 for the wider, longer shaft of this design')
    if na and na['gen'] > gen['kg']: gen.update(kg=na['gen'], station_m=-6.75 * s, kind='computed', note='cad/nacelle/parts.csv: rotor_* without the caliper, magnet*, brake_disc; heavier than the report value of 145 t. Centre by hand from the stations in cad/nacelle/layout.py, the front plate pulls it upwind')
    if na and na['shaft'] > shaft['kg']: shaft.update(kg=na['shaft'], station_m=na['shaft_at'] or -6.90 * s, kind='computed', note=f'{na["file"]}: main shaft, outer rings, rollers, cages, front cover, retainers, seals, oil lying in the shaft')
    return [blades, hubs, gen, shaft], up


def aero(d, r, blade_x):
    """Quasi steady strip model: du at a blade strip changes the lift by 0.5 rho c 2 pi (Omega r) du, wake frozen."""
    g, b, site, s = d['geometry'], d['blade'], d['site'], d['scale']
    rho, H, a_sh = site['air_density_kg_m3'], g['hub_height_m'], site['shear_exponent']
    span = np.linspace(0, 1, 25); rr = g['hub_radius_m'] + span * g['blade_length_m']; c = np.interp(span, b['span'], b['chord_m'])
    F = np.clip(2 / np.pi * np.arccos(np.exp(-1.5 * (rr[-1] - rr) / rr / 0.12)), 0, 1)  # tip loss, inflow angle about 0.12
    thick = np.interp(span, b['span'], b['rthick']); lift = np.where(thick > 0.8, 0, 2 * np.pi)  # the round root makes no lift
    w = np.gradient(rr); w[[0, -1]] /= 2; k = 0.5 * rho * c * lift * F * w   # times Omega r = N per m/s
    P = np.array([[row[0], row[5], row[7]] for row in r['performance']['rows']])
    Vt, rpm_t, T_t = P[:, 0], P[:, 1] / s, P[:, 2] * 1e6 * s**2
    keep = np.r_[True, np.diff(Vt) > 1e-6]; Vt, rpm_t, T_t = Vt[keep], rpm_t[keep], T_t[keep]
    # turbulence: Kaimal spectrum and IEC 61400-1 coherence
    f = np.geomspace(5e-4, 4, 160); df = np.gradient(f); Lk = 8.1 * 42.0
    psi0 = np.radians(np.arange(0, 120, 20)); pts_r = np.tile(rr, 3); nb = np.repeat(np.arange(3), len(rr))
    out = []
    tower = d['tower']['sections']; zt = np.array([q['z_m'] for q in tower]); od = np.array([q['od_m'] for q in tower])
    def sample(V, sig1):
        Om = np.interp(V, Vt, rpm_t) * np.pi / 30; T = np.interp(V, Vt, T_t); gk = np.tile(k * Om * rr, 3)
        S = 4 * sig1**2 * Lk / V / (1 + 6 * f * Lk / V)**(5 / 3); S *= sig1**2 / trap(S, f)
        # correlation against distance, all of the band and the part above the pitch loop
        fc = 0.2 / s / (2 * np.pi)
        dist = np.linspace(0, 2.05 * rr[-1], 60)
        coh = np.exp(-12 * np.sqrt((f[None] * dist[:, None] / V)**2 + (0.12 * dist[:, None] / Lk)**2))
        Rall = trap(S * coh, f, axis=1); hi = f > fc; Rhi = trap((S * coh)[:, hi], f[hi], axis=1)
        vT = vt = vy = vThi = 0; mt = 0
        for p0 in psi0:
            ps = p0 + nb * 2 * np.pi / 3; y, z = pts_r * np.sin(ps), pts_r * np.cos(ps)
            D = np.hypot(y[:, None] - y[None], z[:, None] - z[None]); R1 = np.interp(D, dist, Rall); R2 = np.interp(D, dist, Rhi)
            one = gk; ti = gk * z; ya = gk * y
            vT += one @ R1 @ one; vThi += one @ R2 @ one; vt += ti @ R1 @ ti; vy += ya @ R1 @ ya
            um = V * (np.maximum(H + z, 1) / H)**a_sh - V
            Rt = np.interp(H + z, zt, od) / 2; gap = g['overhang_m'] + pts_r * np.sin(np.radians(g['cone_deg'])) - z * np.sin(np.radians(g['tilt_deg']))
            sh = np.where(H + z < g['tower_top_m'], -V * Rt**2 * (gap**2 - y**2) / (gap**2 + y**2)**2, 0)
            mt += ti @ (um + sh)
        n = len(psi0); vT, vThi, vt, vy, mt = vT / n, vThi / n, vt / n, vy / n, mt / n
        frozen = gk.sum(); slow = np.sqrt(vT - vThi) / frozen   # slow gusts (m/s) move along the steady curve, fast ones hit a fixed pitch
        xs = np.linspace(-3, 3, 61); wg = np.exp(-xs**2 / 2); wg /= wg.sum(); Ts = np.interp(V + xs * slow, Vt, T_t)
        sT = np.sqrt((wg @ (Ts - wg @ Ts)**2) + vThi); T_top = Ts.max() + 3.5 * np.sqrt(vThi)
        return dict(rpm=Om * 30 / np.pi, T_mean_N=T, T_std_N=sT, T_top_N=T_top, Mtilt_mean_Nm=mt, Mtilt_std_Nm=np.sqrt(vt), Myaw_mean_Nm=0.0, Myaw_std_Nm=np.sqrt(vy))
    return sample, Vt


def build(turb_scale=1.0, write=True, shear_scale=1.0):
    d, r = load_inputs(); s = d['scale']; m, up = masses(d); sample, Vt = aero(d, r, up); site = d['site']
    A, kw, I = site['weibull_A_m_s'], site['weibull_k'], site['turbulence_Iref'] * turb_scale
    vin, vout = d['rating']['cut_in_m_s'], d['rating']['cut_out_m_s']; edges = np.linspace(vin, vout, 12)
    cdf = lambda v: 1 - np.exp(-(v / A)**kw); bins = []
    for a, b in zip(edges[:-1], edges[1:]):
        V = (a + b) / 2; q = sample(V, I * (0.75 * V + 5.6)); q['Mtilt_mean_Nm'] *= shear_scale
        bins.append(dict(wind_m_s=V, fraction_of_time=float(cdf(b) - cdf(a)), sigma1_m_s=I * (0.75 * V + 5.6), **{k: float(v) for k, v in q.items()}))
    # extreme: IEC 61400-1 extreme turbulence model (load case 1.3), class I mean wind 0.2 Vref, 3.5 standard deviations, load factor 1.35
    ext = []; Vave = 0.2 * site['Vref_m_s']; pk, gf = 3.5, 1.35
    for V in (11.0, 14.0, 18.0, 25.0):
        se = 2 * I * (0.072 * (Vave / 2 + 3) * (V / 2 - 4) + 10); q = sample(V, se)
        for name, sg in (('nose down', -1), ('nose up', 1)):
            ext.append(dict(name=f'extreme turbulence {V:.0f} m/s, {name}', wind_m_s=V, sigma1_m_s=se, rpm=float(q['rpm']),
                T_N=float(gf * q['T_top_N']), Mtilt_Nm=float(gf * (q['Mtilt_mean_Nm'] + sg * pk * q['Mtilt_std_Nm'])), Myaw_Nm=float(gf * q['Myaw_std_Nm']), weight_factor=1.1))
    out = dict(source='loads.py',
        note='Loads at the hub centre for the main bearings. Swap "bins" for OpenFAST results when they exist: same keys, and set "source" to its name, then bearings.py leaves the file alone.', scale=s, frame='x along the shaft downwind, z up, Mtilt positive nose up',
        kinds=dict(masses='published and computed, see each line', T_mean_N='published: performance table, scaled with s^2', Mtilt_mean_Nm='computed: wind shear and tower blockage on a strip model with frozen wake',
            T_std_N='computed: Kaimal turbulence, IEC 90 percent level; pitch loop at 0.2 rad/s assumed', Mtilt_std_Nm='computed: same field, coherence over the disc, three blades', Myaw_std_Nm='computed: as Mtilt',
            Myaw_mean_Nm='assumed: zero mean yaw error', fraction_of_time='computed: site Weibull; assumed: the machine always runs between cut in and cut out',
            extreme='computed: extreme turbulence of IEC 61400-1 load case 1.3; assumed: peak at 3.5 standard deviations with thrust and moment together, load factor 1.35 on wind and 1.1 on weight'),
        masses=m, bins=bins, extreme=ext, not_covered=['parked rotor in the 50 year storm', 'emergency stop', 'generator short circuit', 'side pull of the air gap', 'sea motion'])
    if write: json.dump(out, open(os.path.join(HERE, 'loads.json'), 'w'), indent=1)
    return out


if __name__ == '__main__':
    o = build()
    for m in o['masses']: print(f"{m['name']:24s} {m['kg']/1e3:7.1f} t at {m['station_m']:8.3f} m")
    for b in o['bins']: print(' '.join(f'{x:7.2f}' for x in (b['wind_m_s'], b['fraction_of_time'], b['rpm'], b['T_mean_N'] / 1e6, b['T_std_N'] / 1e6, b['Mtilt_mean_Nm'] / 1e6, b['Mtilt_std_Nm'] / 1e6, b['Myaw_std_Nm'] / 1e6)))
    for e in o['extreme']: print(e['name'], *(f'{e[k]/1e6:.1f}' for k in ('T_N', 'Mtilt_Nm', 'Myaw_Nm')))
