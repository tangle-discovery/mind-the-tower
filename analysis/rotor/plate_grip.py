"""Do the clamped faces hold the plate that keeps the bearing seat round? The seat pushes the inner ring oval with q cos 2a; only friction between ring, plate and blade root passes it on.
Two answers by hand: where the clamp is thinnest (the pulled side of the bent blade), and the whole circle, by the work friction can do on the oval shape u = cos 2a, v = -sin 2a / 2. Writes plate_grip.json."""
import sys, json, math
from pathlib import Path
A = Path(__file__).parent; R = A.parents[1]; sys.path.insert(0, str(R / 'cad/rotor'))
import numpy as np
from params import *
j = json.loads((A / 'root_joint.json').read_text()); q0 = json.loads((A / 'hub_runs.json').read_text())['p1']['plate_load_N_per_mm']; v = lambda k: j[k]['value']
per = math.pi * in_bcd / stud_n; p0 = v('preload') * 1e3 * (1 - v('preload_loss')) / per; pmin = p0 * (1 - 1 / v('separation_reserve')); a = np.linspace(0, 2 * math.pi, 3601); p = p0 - (p0 - pmin) * np.cos(a)
O = dict(oval_load_N_per_mm=q0, clamp_mean_N_per_mm=round(p0), clamp_on_the_pulled_side_N_per_mm=round(pmin), cases=[])
for mu in (.15, .2, .3, .4):
    work = np.trapezoid(mu * p * np.sqrt(np.cos(2 * a) ** 2 + .25 * np.sin(2 * a) ** 2), a); need = np.trapezoid(q0 * np.cos(2 * a) ** 2, a)
    O['cases'].append(dict(friction=mu, local_reserve_on_the_pulled_side=round(mu * pmin / q0, 2), whole_circle_reserve=round(work / need, 2), circle_share_that_slips_if_nothing_spreads=round(float((mu * p < q0 * abs(np.cos(2 * a))).mean()), 3)))
O['reading'] = 'One face, design load. Local below 1 means the faces creep there and the load spreads round the circle; whole circle above 1 means the plate still holds.'
O['friction_source'] = 'assumed: 0.15 oily, 0.3 clean and blasted; a slip test on the coated faces settles it'
(A / 'plate_grip.json').write_text(json.dumps(O, indent=1)); print(json.dumps(O, indent=1))
