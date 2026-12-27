"""What a tonne taken off the pitch bearing costs. Runs bearing_section.py once per change and files the answers in tonnes.json for hub_mass.md."""
import subprocess, json, os, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
A = Path(__file__).resolve().parent
CHANGES = [('as drawn', {}), ('nut ring 60 mm shorter', dict(sleeve_l=240)), ('nut ring 50 mm narrower', dict(collar_ri=2490)), ('no nut ring, loose sleeves', dict(collar_w=0)), ('upper lip 25 mm thinner', dict(lip_h=130)), ('nose 20 mm thinner', dict(nose_h=90)), ('25 mm less steel outside the outer bolts', dict(hub_edge=55)), ('stiffener plate 45 mm, as first drawn', dict(plate_t=45)), ('rollers 60 instead of 70 mm', dict(roller_d=60))]
def go(c):
    r = subprocess.run([sys.executable, str(A / 'bearing_section.py')], env=dict(os.environ, ROTOR_SET=json.dumps(c[1]), QUICK='1', H='18', OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1'), capture_output=True, text=True); j = json.loads(next(l for l in r.stdout.splitlines() if l.startswith('{"tag"')))
    return dict(change=c[0], settings=c[1], one_bearing_t=round(j['inner_ring_t'] + j['outer_ring_t'] + j['collar_t'] + j['plate_t'], 2), **{k: j[k] for k in ('blade_stud_MPa_per_kN', 'hub_stud_peak_MPa', 'lip_peak_MPa', 'nose_peak_MPa', 'roller_end_load_over_mean', 'static_factor', 'joints_closed_at_ultimate')})
if __name__ == '__main__':
    with ThreadPoolExecutor(3) as ex: out = list(ex.map(go, CHANGES))
    (A / 'tonnes.json').write_text(json.dumps(out, indent=1)); [print(o['change'].ljust(42), o['one_bearing_t'], o['blade_stud_MPa_per_kN'], o['hub_stud_peak_MPa'], o['lip_peak_MPa'], o['nose_peak_MPa'], o['static_factor']) for o in out]
