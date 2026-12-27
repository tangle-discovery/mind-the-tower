"""Step 2 of twist_loads.mjs: the same point loads on the published BeamDyn blade, solved statically by NREL's own BeamDyn driver (OpenFAST 3.5.3).
Usage: python twist_beamdyn.py <folder with IEA-15-240-RWT_BeamDyn.dat> <beamdyn_driver> <scratch folder>   Writes twist_beamdyn.csv"""
import sys, os, re, csv, shutil, subprocess, math
src, exe, scr = sys.argv[1:4]; here = os.path.dirname(os.path.abspath(__file__)); shutil.rmtree(scr, ignore_errors=True); os.makedirs(scr)
rows = list(csv.reader(open(os.path.join(here, 'twist_loads.csv'))))[1:]
for f in ('IEA-15-240-RWT_BeamDyn.dat', 'IEA-15-240-RWT_BeamDyn_blade.dat'): shutil.copy(os.path.join(src, f), scr)
p = os.path.join(scr, 'IEA-15-240-RWT_BeamDyn.dat'); t = open(p).read(); t = re.sub(r'(?im)^\s*\S+(\s+load_retries)', r' 100\1', t); t = re.sub(r'(?im)^\s*\S+(\s+NRMax)', r' 100\1', t)
i = re.search(r'(?m)^\s*(\S.*)?OutList.*$', t).end(); t = t[:i] + '\n"TipTDxr, TipTDyr, TipTDzr"\n"TipRDxr, TipRDyr, TipRDzr"\nEND of input file\n---\n'; open(p, 'w').write(t)
D = lambda v, k: f'{v}   {k}   - \n'; L = '-' * 20
def drv(loads):
    s = L + ' BEAMDYN DRIVER\nstatic blade under given loads\n' + L + ' SIMULATION CONTROL\n' + D('False', 'DynamicSolve') + D('0.0', 't_initial') + D('1.0', 't_final') + D('1.0', 'dt') + L + ' GRAVITY PARAMETER\n' + ''.join(D('0.0', g) for g in ('Gx', 'Gy', 'Gz')) + L + ' FRAME PARAMETER\n' + ''.join(D('0.0', f'GlbPos({k})') for k in (1, 2, 3)) + '--- orientation\n--- of the root\n1.0 0.0 0.0\n0.0 1.0 0.0\n0.0 0.0 1.0\n' + D('True', 'GlbRotBladeT0') + L + ' ROOT VELOCITY PARAMETER\n' + ''.join(D('0.0', f'RootVel({k})') for k in (4, 5, 6)) + L + ' APPLIED FORCE\n' + ''.join(D('0.0', f'DistrLoad({k})') for k in range(1, 7)) + ''.join(D('0.0', f'TipLoad({k})') for k in range(1, 7)) + D(len(loads), 'NumPointLoads') + 'eta Fx Fy Fz Mx My Mz\n(-) (N) (N) (N) (N-m) (N-m) (N-m)\n' + '\n'.join(' '.join(r) for r in loads) + '\n' + L + ' PRIMARY INPUT FILE\n' + D('"IEA-15-240-RWT_BeamDyn.dat"', 'InputFile') + L + ' OUTPUTS\n' + D('0', 'WrVTK') + D('15', 'VTK_fps')
    open(os.path.join(scr, 'drv.inp'), 'w').write(s); r = subprocess.run([exe, 'drv.inp'], cwd=scr, capture_output=True, text=True); out = [f for f in os.listdir(scr) if f.endswith('.out')]
    if not out: print(r.stdout[-1500:]); raise SystemExit(1)
    T = [l.split() for l in open(os.path.join(scr, out[0])) if l.strip()]; h = next(k for k, l in enumerate(T) if l[0] == 'Time'); v = dict(zip(T[h], map(float, T[-1]))); os.remove(os.path.join(scr, out[0])); return v
v = drv(rows); w = drv([r[:4] + ['0', '0', '0'] for r in rows])
# BeamDyn gives rotations as Wiener-Milenkovic parameters, 4 tan(angle / 4)
def twist(v): return math.degrees(4 * math.atan(v['TipRDzr'] / 4))
ours = dict(csv.reader(open(os.path.join(here, 'twist_ours.csv')))); last = [r for r in csv.reader(open(os.path.join(here, 'twist_ours.csv')))][24]
out = [['quantity', 'unit', 'ours', 'beamdyn', 'ours_with_the_6x6_stiffness'], ['tip towards the tower', 'm', ours['tip_x_m'], round(v['TipTDxr'], 3), ours['tip_x_m_6x6']], ['tip in plane', 'm', ours['tip_y_m'], round(v['TipTDyr'], 3), ours['tip_y_m_6x6']], ['tip along the blade', 'm', ours['tip_z_m'], round(v['TipTDzr'], 3), ours['tip_z_m_6x6']], ['tip twist', 'deg', last[1], round(twist(v), 3), ours['twist_deg_6x6']], ['tip twist without the section moments', 'deg', '', round(twist(w), 3), ''], ['raw BeamDyn rotation parameters x y z', '-', '', ' '.join(str(round(v[k], 5)) for k in ('TipRDxr', 'TipRDyr', 'TipRDzr')), '']]
csv.writer(open(os.path.join(here, 'twist_beamdyn.csv'), 'w', newline='')).writerows(out); [print(r) for r in out]
