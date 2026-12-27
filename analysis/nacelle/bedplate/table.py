#!/usr/bin/env python
"""Turns elbow_runs.jsonl, collapse_runs.jsonl, shell_runs.jsonl and solid_runs.jsonl into analysis/nacelle/bedplate_mass.md.  python analysis/nacelle/bedplate/table.py"""
import json, math, subprocess, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]; sys.path[:0] = [str(HERE), str(ROOT / 'cad/nacelle')]; J = lambda n: [json.loads(x) for x in open(HERE / n)] if (HERE / n).exists() else []
import common as K; from layout import v
D = lambda x: f'{x:.2g}' if x < 100 else f'{x:,.0f}'.replace(',', ' '); DER = json.loads((ROOT / 'build/derived.json').read_text())
# ---- the published elbow
E = {}; [E.__setitem__((r['case'], r['nt'], r.get('h')), r) for r in J('elbow_runs.jsonl')]; e = lambda c, nt=48: E[(c, nt, None)]; pub, fine, rnd = e('published'), e('published', 96), e('round'); chk = E[('check', 64, .1)]; C = {}; [C.__setitem__((r['what'], r['yield_MPa'], r['nt']), r) for r in J('collapse_runs.jsonl')]
def wisdem(Mn, F, T, t=.05, L=5., H=4.875, DT=6.5, DN=2.2):
    """what the check in wisdem/drivetrainse/drive_structure.py says: straight beam in the axial slot, curved beam (outer fibre) in the hoop slot, both into von Mises. Moments in MNm at the nose flange, forces in MN"""
    a = np.linspace(.0, .98, 40) * np.pi / 2; x, z = L * np.cos(a), H * np.sin(a); D_ = np.hypot(DT * np.cos(a), DN * np.sin(a)); ro, ri = D_ / 2, D_ / 2 - t; A = np.pi * (ro ** 2 - ri ** 2); I = np.pi / 4 * (ro ** 4 - ri ** 4); Rc = np.hypot(x, z); Rn = A / (2 * np.pi * (np.sqrt(Rc ** 2 - ri ** 2) - np.sqrt(Rc ** 2 - ro ** 2))); Ro = np.hypot((L + DT / 2) * np.cos(a), (H + DN / 2) * np.sin(a))
    M = np.abs(Mn + F * x); ax = M * ro / I + abs(F) * np.sin(np.pi / 2 - a) / A; cu = M * (Ro - Rn) / (A * (Rc - Rn) * Ro); sh = 2 * abs(F) / A + T * ro / (2 * I); return float(np.sqrt(((ax + cu) / 2) ** 2 + 3 * (((ax - cu) / 2) ** 2 + sh ** 2)).max()), float(cu.max())
w0 = wisdem(pub['moment_at_flange_MNm'], pub['hanging_mass_t'] * 9.81e-3, 0.)
erow = lambda r, n, extra='': f"| {n} | {r['tube_mass_t'] + r['stiffener_mass_t']:.0f} | {r['dead_peak_MPa']:.0f} | {r['height_change_mm']:+.0f} / {r['width_change_mm']:+.0f} | {r['flange_drop_mm']:.0f} | {r['gust_peak_MPa']:.0f} | {D(r['fatigue_sum_25y'])} |"
col = lambda w, y, nt=24: C[(w, y, nt)]['last_load_factor_that_held']
partA = f"""# The bedplate that flattens

**The published bedplate of the 15 MW reference is a bent tube with a 50 mm wall. Hang the reference's own machine on it, without any wind, and our shell model reads {fine['dead_peak_MPa']:.0f} MPa. A beam sum for the same place says {pub['beam_there_MPa']:.0f}. The report allows itself 200, and that in the worst gust.** The tube goes oval: at the mouth it loses {-pub['height_change_mm']:.0f} mm of height and gains {pub['width_change_mm']:.0f} mm of width on {pub['diameter_there_mm']:.0f}. A beam has no word for that.

**A second reader inside the team took this number apart afterwards** (`faults.md`, F35). The model leaves out a flange of 3.9 t near the mouth; with it the same shells read 258 MPa. It also takes the foot as rock; on the reference tower with the foot ring as drawn they read 507. So the published tube stands somewhere between 250 and 500 MPa at rest, depending on two ends nobody has drawn. Over 200 it is in every case tried.

![The published elbow at rest](bedplate/oval.svg)

![Stress along the elbow](bedplate/along.svg)

The blue line is the proof. It is the same shell, the same load, the same wall, only every section is held round by weightless discs. The peak drops to {rnd['dead_peak_MPa']:.0f} MPa and sits on the beam sum. So the difference is not a modelling accident at a flange. It is the flattening and nothing else.

## What was put in
- **Shape.** Centre line a quarter ellipse, 5 m by 4.875 m; 6.5 m across at the tower, 2.2 m at the nose; wall 50 mm. Table 5-3 on page 28 and section 5.4 on page 27 of the report (NREL/TP-5000-75698, 2020). The taper between the two ends is not in the report. It is taken from the program that sized it, WISDEM, `drivetrainse/layout.py`: diameter = sqrt((6.5 cos a)^2 + (2.2 sin a)^2).
- **Mass.** The report prints 70.3 t (page 28). The later tabular file prints 42.3 t for the same wall. Our tube weighs {pub['tube_mass_t']:.1f} t, so the later figure is the one that belongs to 50 mm.
- **Load.** Blades, hub, shaft, bearings, generator, brake and nose, {pub['hanging_mass_t']:.0f} t, each at its own place from the mass table of the tabular file; {pub['moment_at_flange_MNm']:.1f} MNm at the nose flange. Plus the tube's own weight. The reference's own light hub, not ours, which is four times as heavy.
- **Support.** Foot held all round, as if the yaw bearing were rock. That is kind to it.
- **Steel.** The report does not name one. The data file says `steel_drive`, ASTM 4140, yield 485 MPa. That is a forging steel; plate of 50 mm for welding would be S355 with 335 (EN 10025).
- **Mesh.** 8 node shells in CalculiX, linear. Peak at rest {pub['dead_peak_MPa']:.0f} MPa with {pub['nodes']:,} nodes, {e('published', 72)['dead_peak_MPa']:.0f} with {e('published', 72)['nodes']:,}, {fine['dead_peak_MPa']:.0f} with {fine['nodes']:,}. In the gust {pub['gust_peak_MPa']:.0f}, {e('published', 72)['gust_peak_MPa']:.0f}, {fine['gust_peak_MPa']:.0f}.

## Four ways to read one tube, dead weight only

| method | peak, MPa | from |
|---|---|---|
| straight beam, M / (pi r^2 t) | {pub['beam_max_MPa']:.0f} | by hand |
| the check in today's WISDEM | {w0[0]:.0f} | our replay of `drive_structure.py`: curved beam, outer fibre only |
| hand formula for a curved tube between two flanges | {pub['with_two_flanges_MPa']:.0f} | beam x 1.8 / h^(1/3), h = {pub['h_there']:.2f} at the peak |
| the same for an endless bend | {pub['clark_reissner_there_MPa']:.0f} | beam x 1.8 / h^(2/3) |
| our shells | {fine['dead_peak_MPa']:.0f} | `elbow.py` |

h = wall x bend radius / tube radius squared. Theodor von Karman explained the flattening in 1911 (Zeitschrift des VDI 55, pages 1889 to 1895). R. A. Clark and E. Reissner gave the short formula in 1951 (Bending of Curved Tubes, Advances in Applied Mechanics 2, pages 93 to 122). We have not held either paper; both are cited in the report we did open: Rodabaugh, Iskander and Moore, End Effects on Elbows Subjected to Moment Loadings, ORNL/Sub-2913/7, 1978. Its page 3: "This difference between a curved pipe and a curved beam is due to distortions in the plane of the cross section." The milder power for flanges at both ends is the correction of the piping code ASME B31.3, table D300, as quoted by others; the code itself was not opened.

**Is our shell model any good?** Put to a plain 90 degree pipe bend with h = 0.1, it gives a stress factor of {chk['stress_factor']:.2f}; page 2 of the same Oak Ridge report has 1.95 / h^(2/3) = {chk['ornl_1p95_over_h23']:.2f}. It gives a flexibility of {chk['flexibility_factor']:.1f}; theory without ends says {chk['von_karman_1p65_over_h']:.1f}, and the report's page 22, with pipe on both ends, {chk['ornl_1p30_over_h']:.1f}.

## A real elbow would have stiffeners. Would they save it?
The report draws none and names none. We assumed a 100 mm ring at the nose flange, open in the middle. Kinder guesses:

| what is inside | mass, t | peak at rest, MPa | mouth height / width, mm | flange drops, mm | peak in our gust, MPa | fatigue sum, 25 years |
|---|---|---|---|---|---|---|
{erow(pub, 'nothing, as published')}
{erow(e('disc_nose'), 'a full plate over the nose mouth')}
{erow(e('discs1'), 'one full bulkhead, 50 mm, in the middle')}
{erow(e('rings3'), 'three ring frames, 350 x 50 mm')}
{erow(e('discs3'), 'three full bulkheads, 50 mm')}
{erow(e('rings7'), 'seven ring frames, 350 x 50 mm')}
{erow(rnd, 'held perfectly round, weightless')}

Three rings of 5.6 t cut the peak nearly in half. Nothing on this list meets 200 MPa in the gust, not even the tube held perfectly round: with 50 mm the wall itself is too thin for the moments we compute. The gust is ours, extreme turbulence and the gust that turns, load factor 1.35 included; the report prints no hub loads, so its own gust is not on file. That is why the case at rest is the one to quote.

## Does it fall down?
No. A peak on the surface is not a collapse. With yielding steel and large movements in the model, the elbow carries at least {col('rest', 485.):.1f} times its dead load with the 485 MPa steel ({C[('rest', 485., 36)]['last_load_factor_that_held']:.2f} on a finer mesh) and {col('rest', 335.):.1f} times with S355. In our strongest gust of extreme turbulence it gives way at {col('gust', 485.):.2f} of the load with the strong steel and at {col('gust', 335.):.2f} with S355. Below 1 means it folds. Script: `bedplate/collapse.py`, coarse mesh, the last load that still found balance.

## Has anybody written this before?
We looked on 24 December 2026 and found nobody who says that this elbow flattens. Where we looked:
- The report itself, pages 25 to 28: "circular ring elements" sized for "cumulative stresses from bending, torsion, shear forces, and axial loads to 200 MPa". No shell model is mentioned.
- **The later reference, IEA 22 MW (2024), section 3.3**: the same sentence, the same 200 MPa, a wall of 100 mm, 75 t. "The same process adopted during the design of the 15 MW RWT."
- Release notes of the 15 MW repository: version 1.1 replaces the nacelle masses of the report with those of the program. Its issue list has one entry with the word bedplate (number 199, about a centre of mass).
- WISDEM on GitHub: twelve issues and requests with "bedplate", none with ovality, ovalization or ovalisation. Number 746 (November 2026) found that the rotor torque never reached the bedplate; number 593 reworked the stress sum.
- **WISDEM's code, the nearest anybody came**: `drive_structure.py` corrects the bending of the bedplate for its curvature, as a curved beam. It takes the outer fibre; the line for the inner fibre, where a curved beam is worst, is there but switched off. The result goes into the slot for hoop stress of the von Mises sum, where it largely cancels against the straight sum. That is how we read the code; its authors should judge.
- Papers and theses by web search: work on the generator rotor of this machine (Bichan and others 2024, Machines 12, 277), on hollow forged shafts, which says that Frame3DD knows no notch factors (Hollas and others 2025, reply to referees of WES 2025-94), and on flexible drivetrains (WES 10, 2903, 2025). No shell or solid model of this bedplate.
- Not searched: theses behind library doors, papers in Chinese, company reports. If somebody got there first, the citation belongs here.

"""
# ---- ours
R = J('shell_runs.jsonl'); N = {r['note']: r for r in R}; SO = {r['h_mm']: r for r in J('solid_runs.jsonl') if r.get('wall_mm') == [round(x) for x in v('bed_wall')]}; hub = K.LD['masses'][1]['kg'] / 1e3; ch, ch2 = N['chosen wall'], N['chosen wall, finer mesh']; hs = sorted(SO, reverse=True)
rows = ['| elbow | wall, mm | elbow alone, t | beam sum in the gust, MPa | peak in the gust, MPa | peak at rest, MPa | flange drops in the gust, mm | gap moves, mm | fatigue sum over 25 years | verdict |', '|---|---|---|---|---|---|---|---|---|---|']
rows.append(f"| published: steel, 50 mm, its own masses, our gust | 50 | {pub['tube_mass_t']:.0f} | | {fine['gust_peak_MPa']:.0f} | {fine['dead_peak_MPa']:.0f} | | no stator circle in it | {D(fine['fatigue_sum_25y'])} | fails: strength and fatigue |")
for k, w in (('wall x 0.5', 'ours, half the wall'), ('wall x 0.6', 'ours x 0.6'), ('wall x 0.7', 'ours x 0.7'), ('wall x 0.8', 'ours x 0.8'), ('wall x 0.9', 'ours x 0.9'), ('chosen wall', '**ours**'), ('four rings inside a 100 mm wall', 'four rings inside'), ('60 mm web across a 100 mm wall', 'a 60 mm web across the middle'), ('the same wall without it', 'the wall we had for a 190 t hub'), ('the same wall with an oval core, flanks 15 % thicker', 'the same, core drawn oval, flanks 15 % thicker'), ('one bulkhead with a 1.2 m hole, wall 150/140/175', 'the same with one 80 mm bulkhead, 1.2 m hole')):
    if k not in N: continue
    r = N[k]; g, d = r['gust'], r['dead']; bad = [w_ for w_, b in (('strength', g['vm_max_MPa'] > 200), ('fatigue', r['fatigue_damage_25y'] > 1)) if b]; rows.append(f"| {w} | {'/'.join(map(str, r['wall_mm']))} | {r['elbow_mass_t']:.0f} | {r['beam_stress_gust_MPa']} | {g['vm_max_MPa']:.0f} | {d['vm_max_MPa']:.0f} | {g['flange_drop_mm']:.0f} | {g['gap_change_mm']} | {D(r['fatigue_damage_25y'])} | {'fails: ' + ' and '.join(bad) if bad else 'holds'} |")
s1, s8 = ch['gust']['vm_max_MPa'], N['wall x 0.8']['gust']['vm_max_MPa']; p = math.log(s8 / s1) / math.log(1 / .8); f = lambda k: N[k]['fatigue_damage_25y']; q = math.log(f('wall x 0.7') / f('wall x 0.9')) / math.log(.9 / .7); kf = .9 * f('wall x 0.9') ** (1 / q)
if SO:
    fin = SO[hs[-1]]; gk = fin['worst_gust']; pk = fin['cases'][gk]['vm_max_MPa']; tot = fin['mass_t']; ks = (pk / 200) ** (1 / p); sl = tot - ch['elbow_mass_t']; light = ch['elbow_mass_t'] * ks + sl
    solid = f"""Ours again as a solid casting with door, foot fillet and both flanges, worst load case "{gk}":

| element size | nodes | peak in the gust, MPa | 99.9 % of the casting below, MPa | gap moves, mm | fatigue sum |
|---|---|---|---|---|---|
""" + '\n'.join(f"| {h:.0f} mm | {SO[h]['nodes']:,} | {SO[h]['cases'][gk]['vm_max_MPa']:.0f} | {SO[h]['cases'][gk]['vm_99_9_MPa']:.0f} | {SO[h]['cases'][gk]['gap_change_mm']} | {D(SO[h]['fatigue_damage_25y'])} |" for h in hs) + f"\n\nRead the peak as \"about at the limit\", not as a margin.\n\n**The lightest one that works.** Wall against peak follows a power of {p:.2f} in our own runs. Scaled until the solid model reads 200 MPa, the wall could be {ks:.2f} times ours: {light:.0f} t against {tot:.0f} t. Fatigue alone would allow {kf:.2f} times the wall. {sl:.0f} t of the total are flanges, foot and door frame, which the shell rows leave out.\n"
else: tot = None; solid = f"The solid model of this wall has not been run yet; the last one, for the thinner wall, read 1.07 times the shell. **The lightest one that works:** wall against peak follows a power of {p:.2f} in our own runs, so with that factor the least that holds is {(s1 * 1.07 / 200) ** (1 / p):.2f} of our wall. Fatigue alone would allow {kf:.2f} times the wall.\n"
partB = f"""# Is ours just fat?

Ours is a casting, EN-GJS-400-18-LT, {'/'.join(str(round(x)) for x in v('bed_wall'))} mm at foot, middle and nose{f', {tot:.0f} t with flanges, foot and door frame' if tot else ''}. This part asks the thin one to do the job, with our own heavier machine on it ({hub:.0f} t hub with pitch system today).

**Strength decides, then fatigue. The air gap does not.** Rotor and stator hang on the same flange, so when the elbow bends they go down together. Only a flange that goes out of flat can move one against the other, and that takes {ch['gust']['gap_change_mm']} mm of the 10.16.

{chr(10).join(rows)}

Loads: extreme turbulence of our own model at 11 to 25 m/s, and the gust that turns, from OpenFAST: 68.7 MNm at the rotor centre (`analysis/loads/design_loads.json`), turned all round because the file does not say which way it pointed, with the largest thrust and with none. Load factors 1.35 on wind, 1.1 on weight. Worst: {ch['worst_gust']}. Allowed 200 MPa: yield 220 for walls of 60 to 200 mm (EN 1563) over 1.1. Shells {ch['nodes']:,} and {ch2['nodes']:,} nodes: {s1:.0f} and {ch2['gust']['vm_max_MPa']:.0f} MPa.

{solid}
**What we tried to make it lighter.** Four rings and a web looked good on paper and took the stress into themselves. An oval core with thicker flanks changes nothing, the peak moves round to where the wall got thin. One bulkhead in the middle with a hole to climb through works: the same peak with about a tenth less iron. It splits the sand core in two and puts a sloping wall in the way of the people who climb to the hub. Not taken yet. It is the first thing to try if the tower asks for tonnes. The other lever is the hub: by hand, every 10 t less out there takes about 1 t off here.

## Weak points of this page
- The turning gust is one pair of OpenFAST runs, coarse in time and with the reference's own blades and masses. It may be turned the kind way; the time series would settle it.
- No parked rotor in the 50 year storm and no emergency stop in the elbow runs.
- The fatigue curve for cast iron is the synthetic one of the GL 2010 guideline as the designer remembers it. The text could not be opened here. Whoever holds the guideline settles it. Steel is taken as welded plate, class 90.
- All load cycles are taken at three times the rotor speed. A rainflow count of a simulated year settles it.
- Nothing here has been compared with a built bedplate.

Rerun: `python analysis/nacelle/bedplate/elbow.py --case published --nt 48` (cases and meshes in its head), `collapse.py`, `figures.py`, `sweep.sh`, `fe.py --h 200`, then `table.py`. The page that moves the elbow reads `cad/nacelle/bedplate_shape.json`, written by `shape.py`.
"""
(ROOT / 'analysis/nacelle/bedplate_mass.md').write_text(partA + partB); print(partA[:200], w0, p, kf); assert '\u2014' not in partA + partB
