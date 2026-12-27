#!/usr/bin/env python
"""If the sand is stiffer than the design says, how much scour does the first swing survive? All soil springs of frequency.py (dense sand, PISA) times one factor k, base included and base left alone.
Why: 47 finished towers all swing faster than designed and slower than clamped (Nernheim and others, ISFOG 2025, paper 403, pages 3 to 7: design reaches 85 to 97 percent of the measured value; factor 1 is today's design, 2 their high estimate, 10 their upper bound).
Writes soil_stiffness.csv and results.json[soil_stiffness]. Computed by beam elements, not measured."""
import csv
from common import *
import frequency as F_
SAND = F_.sand; KS = (1, 2, 5, 10, 1000); SC = (0.0, 15.0, 20.0)
def case(design, top): F_.L = layout(design=design); w = top_mass(F_.D, top); F_.RNA, F_.zcm, F_.I_rna = w['mass_kg'], w['z_m'], w['I_kgm2']; return F_.L['damper']
def swing(k=1.0, scour=0.0, base_too=True, **kw):
    """First frequency with every lateral spring times k. base_too: the spring at the foot of the pile as well."""
    F_.sand = lambda z, DR: (SAND(z, DR)[0], k * SAND(z, DR)[1])
    if base_too: f = F_.model('pisa', scour=scour, **kw)[0][0]
    else:  # put the foot's own two springs back to what they were
        L = F_.L; z = L['zmud'] - scour - L['ztoe']; Dp = L['od'](L['ztoe']); G0 = SAND(z, .75)[1]; b = F_.model('pisa', scour=scour, **kw)[1]; b.K[0, 0] -= (k - 1) * (6.505 - 2.985 * .75 + (-.007969 - .4299 * .75) * z / Dp) * G0 * Dp; b.K[1, 1] -= (k - 1) * .3515 * G0 * Dp ** 3; f = b.modes(3)[0][0]
    F_.sand = SAND; return float(f)
if __name__ == '__main__':
    lim = 1.1 * F_.D['rating']['rated_omega_rad_s'] / 2 / math.pi; rows, out = [], dict(limit_Hz=lim, limit='1.1 times once a turn at full speed'); s = F_.D['scale']
    for name, des, top in (('published pile, tower top as drawn', 'reference', 'drawn'), ('published pile, published tower top', 'reference', 'reference'), ('pile we would build, tower top as drawn', 'corrected', 'drawn')):
        dp = case(des, top); kw = dict(extra=[(dp['z_m'], dp['mass_kg'])]) if dp else {}; o = out[name] = dict(damper_t=dp['mass_kg'] / 1e3 if dp else 0, clamped_at_the_sea_floor_Hz=float(F_.model('fixed', **kw)[0][0]))
        for sc in SC:
            f = {k: swing(k, sc * s, **kw) for k in KS}; g = {k: swing(k, sc * s, False, **kw) for k in KS}; [rows.append([name, sc * s, k, round(f[k], 4), round(g[k], 4)]) for k in KS]
            def least(sc=sc):  # smallest k that keeps the swing 10% above once a turn
                if f[1000] < lim: return None
                a, b = -1.0, 3.0
                if swing(.1, sc * s, **kw) >= lim: return .1
                for _ in range(25): m = (a + b) / 2; a, b = (a, m) if swing(10 ** m, sc * s, **kw) >= lim else (m, b)
                return round(10 ** b, 3)
            o[f'scour_{sc:.0f}_m'] = dict(Hz=f, base_spring_left_alone_Hz=g, least_k=least()); print(f"{name}, scour {sc * s:4.1f} m: " + ', '.join(f'k {k}: {f[k]:.4f}' for k in KS) + f" Hz; foot spring left alone {', '.join(f'{g[k]:.4f}' for k in KS)}; smallest k for {lim:.4f} Hz: {o[f'scour_{sc:.0f}_m']['least_k']}")
    case('reference', 'drawn'); b0 = swing(); o = out['what_moves_it_as_much'] = dict(base_Hz=b0, k_2=swing(2), k_10=swing(10), steel_210_not_200_GPa=swing(E=210e9), water_mass_left_out=swing(water=False), sand_medium_dense=float(F_.model('pisa', DR=.5)[0][0]), scour_1p3_widths=swing(scour=1.3 * F_.L['od'](0))); case('reference', 'reference'); o['published_tower_top'] = swing(); print('published pile, drawn tower top, change against', round(b0, 4), 'Hz:', {k: f'{v - b0:+.4f}' for k, v in o.items() if k != 'base_Hz'})
    with open(HERE / 'soil_stiffness.csv', 'w', newline='') as fh: w = csv.writer(fh); w.writerow(['case', 'scour_m', 'factor_on_soil_springs', 'first_swing_Hz', 'first_swing_Hz_foot_spring_left_alone']); w.writerows(rows)
    save('soil_stiffness', out)
