"""Where the reference's 21.4 t hub comes from, worked back through its own sizing rule. Writes hub_reference.json.
Rule: WISDEM, drivetrainse/hub.py, class HubShell (read on 2026-12-24): a full sphere whose wall carries the emergency stop torque in torsion, plus a flat ring for the shaft flange. Blade root bending is not an input."""
import json, math
from pathlib import Path
from scipy.optimize import brentq
R = Path(__file__).resolve().parents[2]; J = json.loads((R / 'reference/iea15.json').read_text()); D = json.loads((R / 'build/derived.json').read_text()); h = J['hub']
RHO = 7200.0; d = h['diameter']; target = 21440.5                           # density of cast iron as the reference tool uses it, assumed 7200; mass from the repository's hub shell
def mass(t): r = d / 2; fo = d * h['flange_OD2hub_D'] / 2; fi = fo * h['flange_ID2OD']; return RHO * (4 / 3 * math.pi * (r ** 3 - (r - t) ** 3) + math.pi * h['flange_t2shell_t'] * t * (fo ** 2 - fi ** 2))
t = brentq(lambda q: mass(q) - target, 1e-3, .3); r = d / 2; J_ = math.pi / 32 * (d ** 4 - (d - 2 * t) ** 4); tau = 1.0
open_ = 3 * 2 * math.pi * r * (r - math.sqrt(r * r - (D['geometry']['root_diameter_m'] / 2) ** 2))       # three caps cut away for the blades, which the rule leaves in
Mb = 97.02e6 * 1.35; Zneck = math.pi * (D['geometry']['root_diameter_m'] / 2) ** 2 * t
out = dict(hub_shell_mass_kg=target, sphere_diameter_m=d, wall_mm=round(t * 1e3, 2), shaft_flange_mm=round(h['flange_t2shell_t'] * t * 1e3, 1), torque_that_gives_this_wall_MNm_per_MPa=round(J_ / r * 1e6 / 1e6, 2), iron_counted_where_the_blades_go_kg=round(open_ * t * RHO),
           bending_stress_at_the_blade_mouth_MPa=round(Mb / Zneck / 1e6), note='last line: blade root design moment 131 MN m over a round tube of the blade root diameter with this wall, M / (pi r2 t), before any bending of the shell itself',
           report_190t='NREL/TP-5000-75698 table 5-1 has one line, Hub 190.0 t. Section 5.2 says the shell is sized for an emergency stop and the pitch system mass comes from regression. No split is printed, so the line covers the hub shell and the pitch system; whether the spinner is in it is not on file.',
           repository_69t='Hub system 69.0 t = hub shell 21.4 t + pitch system and spinner 47.6 t (the tool has one line for each; the split of the 47.6 t is not in our reference file).')
if __name__ == '__main__': Path(__file__).with_name('hub_reference.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
