#!/usr/bin/env python
"""The sway damper against its stops, stepped through time: the tower's first three modes, the hanging weight, and buffers that push back only when they are touched.
Seas: the roughest the turbine runs in, and the 50 year storm with the rotor parked, waves straight across the weak direction. Wind in the storm is not modelled. Instead the push is raised until a damper without stops swings as far as two published studies of this turbine say: 3.54 m with 1% (rules.json 15.3), 5.37 m with 28 t (11.2).
Writes results.json[damper_stops] and puts stop_m and the stop force into structure.json."""
from common import *
from numba import njit
import waves as WV
RATE = 65e3, 285e3, .20  # one 250 x 250 cellular polyurethane buffer: flat near 65 kN, 350 kN at its full 200 mm (rules.json 15.1, 15.2, read off the maker's diagrams for 2 m/s). Half of the energy comes back: assumed
@njit(cache=True)
def step(wn, ze, ph, m, wd, zd, gap, nb, Fq, dt, sub):  # Fq: modal force, modes x time. nb buffers share each hit; nb 0: no stops. Semi-implicit steps, sub per sample
    nm, nt = Fq.shape; q, v, x, u = np.zeros(nm), np.zeros(nm), 0.0, 0.0; h = dt / sub; out = np.zeros((6, nt)); qs = np.zeros((nm, nt)); hits = 0; on = False; vin = []
    for i in range(nt - 1):
        peak = 0.0
        for k in range(sub):
            r, s = 0.0, 0.0  # r, s: swing against the tower and its speed
            for j in range(nm): r += ph[j] * q[j]; s += ph[j] * v[j]
            r = x - r; s = u - s; c = abs(r) - gap; Fb = 0.0
            if nb and c > 0:
                if not on: on = True; hits += 1; vin.append(abs(s))
                Fb = nb * (65e3 * min(1.0, c / .01) + 285e3 * (c / .20) ** 4 + 5e7 * max(0.0, c - .20))
                if s * r < 0: Fb *= .5 if c < .2 else 1.0
                Fb *= 1.0 if r > 0 else -1.0
            elif c <= 0: on = False
            P = m * (wd * wd * r + 2 * zd * wd * s) + Fb; peak = max(peak, abs(Fb)); w = (k / sub)
            for j in range(nm): v[j] += h * (Fq[j, i] * (1 - w) + Fq[j, i + 1] * w + ph[j] * P - wn[j] ** 2 * q[j] - 2 * ze[j] * wn[j] * v[j]); q[j] += h * v[j]
            u -= h * P / m; x += h * u
        out[0, i + 1] = r; out[1, i + 1] = peak; out[2, i + 1] = P
        for j in range(nm): qs[j, i + 1] = q[j]
    return out, qs, hits, vin
def series(P, sea, hours, seed, nm=3, dt=.05, gain=1.0):  # one irregular sea as modal force
    n = int(hours * 3600 / dt); n += n % 2; w = 2 * math.pi * np.fft.rfftfreq(n, dt); f = w / 2 / math.pi; S = np.zeros_like(f); S[1:] = WV.jonswap(f[1:], sea[1], sea[2]); g = np.random.default_rng(seed); a = np.sqrt(S * f[1]) / 2 * (g.normal(size=len(f)) + 1j * g.normal(size=len(f))) * ((w > P.w[0]) & (w < P.w[-1])); return gain * np.array([np.fft.irfft(np.interp(w, P.w, P.F[j].real) * a + 1j * np.interp(w, P.w, P.F[j].imag) * a, n) * n for j in range(nm)]), dt
def swing(P, dp, sea, seeds=6, hours=3, gain=1.0, nb=0, nm=3):
    ph = np.array([P.V[2 * P.b.node(dp['z_m'])][j] for j in range(nm)]); ze = np.array([WV.ZS] + [.01] * (nm - 1)); ib = int(np.argmin(abs(P.zc - P.L['tb'] - 1))); od = P.L['od'](P.zc[ib]); Wb = ring(od, P.t[ib])[1] / (od / 2); R = []
    for s in range(seeds):
        Fq, dt = series(P, sea, hours, s, nm, gain=gain); o, q, hits, vin = step(P.wn[:nm], ze, ph, dp['mass_kg'], 2 * math.pi * dp['f_Hz'], dp['damping_ratio'], dp.get('free_swing_m', 9.0), nb, Fq, dt, 10); R.append((np.abs(o[0]).max(), o[1].max(), hits / hours, max(list(vin) + [0]), np.abs(P.V[-2][:nm] @ q).max(), np.abs(P.shape[:nm, ib] @ q).max() * Wb))
    return dict(zip(('swing_m', 'stop_force_MN', 'hits_an_hour', 'hit_speed_m_s', 'tower_top_m', 'tower_base_MNm'), (np.mean(np.array(R), axis=0) * [1, 1e-6, 1, 1, 1, 1e-6]).round(3).tolist()))
if __name__ == '__main__':
    L = layout(); dp = L['damper']; P = WV.Pile(L)
    if not dp: raise SystemExit('damper: the reference design has none')
    RUN, STORM = WV.SEA[-1], (0, WV.HS50, WV.TP50); S = WV.jonswap(P.w / 2 / math.pi, *RUN[1:]); lin = math.sqrt(np.trapezoid(S * P.response(WV.ZS, dp)[2] ** 2, P.w / 2 / math.pi)); free = swing(P, dp, RUN); ratio = free['swing_m'] / lin
    print(f"check: 3 hour peak {free['swing_m']:.2f} m is {ratio:.2f} times the standard deviation {lin:.3f} m of the frequency sum; about 3.7 to 3.9 is expected of a 3 hour sea"); assert 3.0 < ratio < 4.6
    say = lambda mu, z: swing(P, dict(mass_kg=mu, z_m=dp['z_m'], f_Hz=P.fn[0] / math.sqrt(1 + mu / P.modal_mass), damping_ratio=z), STORM)['swing_m']; k3 = L['s'] ** 3; g1, g2 = say(.01 * P.modal_mass, .06), say(28e3 * k3, .08); mild, gain = max(1.0, 3.54 / g1), max(1.0, 5.37 / g2)  # two published swings for this turbine in the worst storm, wind included; own damping of those two dampers assumed at the textbook best
    print(f'waves alone, no stops: 1% damper {g1:.2f} m against 3.54 published, push raised {mild:.2f} times; 28 t damper {g2:.2f} m against 5.37 published, push raised {gain:.2f} times. The stops are sized for the second')
    out = dict(check_peak_over_sigma=ratio, one_percent_waves_only_m=g1, t28_waves_only_m=g2, mild_gain=mild, raised_storm_gain=gain, mild_storm_no_stops=swing(P, dp, STORM, gain=mild), free_swing_m=dp['free_swing_m'], running_24_m_s=free, storm_no_stops=swing(P, dp, STORM), raised_storm_no_stops=swing(P, dp, STORM, gain=gain))
    for nb in (1, 2, 3, 4, 6):
        r = swing(P, dp, STORM, gain=gain, nb=nb); use = (r['swing_m'] - dp['free_swing_m']) / RATE[2]; print(nb, 'buffers sharing a hit:', r, f'{100 * max(0, use):.0f}% of their stroke')
        if use < .75: break
    out.update(buffers_sharing_a_hit=nb, buffer_stroke_used=use, raised_storm_with_stops=r, storm_with_stops=swing(P, dp, STORM, nb=nb), running_with_stops=swing(P, dp, RUN, nb=nb)); [print(f'{k:26s}', v) for k, v in out.items() if isinstance(v, dict)]
    p = ROOT / 'cad/support/structure.json'; d = json.loads(p.read_text()); d['corrected']['damper'].update(stop_m=round(dp['free_swing_m'] + .2, 2), buffers_around=int(4 * nb), stop_force_MN=round(r['stop_force_MN'], 2)); t = p.with_suffix('.tmp'); t.write_text(json.dumps(d, indent=1)); t.replace(p); save('damper_stops', out)
