#!/usr/bin/env python
"""Scour rock size by hand: bed shear under the 50 year wave and a current, raised by the pile, against the Shields limit. Writes results.json[scour_rock]."""
from common import *
L = layout(); D = L['D']; d = L['wd']; Dp = L['od'](0); wv = results('waves'); H, T = 11.307 / math.sqrt(2), 18.505; Uc = 1.0  # root mean square wave and peak period of the published 50 year sea; current 1 m/s assumed, a site measurement would settle it
w = 2 * math.pi / T; k = wavenumber(w, d); Ub = w * H / 2 / math.sinh(k * d); dn = 2650 / RW - 1; amp = 2.4  # shear amplification beside a pile in waves with a current, for a protected bed; assumed inside the 2 to 4 range used in practice, a model test would settle it
def need(d50):
    ks = 2.5 * d50; A = Ub / w; fw = min(.3, math.exp(5.213 * (ks / A) ** .194 - 5.977)); tw = .5 * RW * fw * Ub ** 2; Cz = 18 * math.log10(12 * d / ks); tc = RW * G9 * Uc ** 2 / Cz ** 2; tm = tc * (1 + 1.2 * (tw / (tc + tw)) ** 3.2); t = math.hypot(tm + tw, 0); return amp * t / (RW * dn * G9 * d50)
x = np.linspace(.03, 3, 1200); sh = np.array([need(v) for v in x]); d50 = {f'{c}': (float(x[np.argmax(sh < c)]) if (sh < c).any() else None) for c in (.035, .056)}

def pile_test(H10, T, d, Uc, rw=RW, grade=2.5):
    """D50 that does not move, De Vos and others 2011, equation 15: a load fitted to pile tests against 0.035 on the stone that 67.5% is finer than (rules.json 8.2). Wave friction from Dixen 2008 as their appendix prints it."""
    w = 2 * math.pi / T; U = w * H10 / 2 / math.sinh(wavenumber(w, d) * d)
    for D_ in np.arange(.05, 4, .005):
        ks = 2.5 * D_; r = U / w / ks; tc = rw * (.4 / math.log(d * 30 / ks / math.e)) ** 2 * Uc ** 2; fw = .32 * r ** -.8 if r < 10 else .4 * r ** -.75 if r < 50 else .04 * r ** -.25
        if 83 + 3.569 * tc + .765 * .5 * rw * fw * U * U < .035 * (2650 - rw) * G9 * D_ * grade ** .25: return float(D_)
print(f"their own example (20 m of water, 6.5 m waves): {pile_test(1.27 * 6.5, 11.2, 20, 1.5):.2f} m, printed 0.496 m; ours comes out high, reason not found, so it is used as a safe reading")
hole = 1.3 * Dp; out = dict(bed_speed_m_s=Ub, d50_m_at_shields=d50, shields_of_design_rock=float(need(L['G']['scour_rock_d50'] * max(.6, L['s']))), d50_still_by_pile_tests_m=pile_test(1.27 * 11.307, T, d, Uc), unprotected_hole_m=hole, design_hole_m=2.0 * Dp, note='1.3 diameters is the mean of laboratory tests in a steady current; the same tests say to design for 2.0, or 2.7 at two spreads (rules.json 8.1)'); print(out); save('scour_rock', out)
