"""The hub mass table. `add TAG "words"` files a finished run (from hub_solve.py) in hub_runs.json; without arguments it writes hub_mass.md from what is filed. Every number in the table comes from hub_runs.json, hub_reference.json or a named source."""
import json, sys, math
from pathlib import Path
A = Path(__file__).resolve().parent; F = A / 'hub_runs.json'; runs = json.loads(F.read_text()) if F.exists() else {}
def add(tag, words, sets):
    import hub_post as HP
    r = HP.run(tag, verbose=False); c = r['cases']; st = {k: v for k, v in c.items() if k != 'fatigue'}; w = max(st, key=lambda k: st[k]['max_vM']); J = json.loads((HP.FE / f'hub_{tag}.json').read_text())
    runs[tag] = dict(words=words, settings=sets, mass_t=r['mass_t'], wall_mm=r['wall_mm'], floor_mm=r['web_mm'], mesh_mm=J['size'], unknowns=r['unknowns'], residual=J['residual'], peak_MPa=r['worst_vM'], peak_case=w, peak_where=st[w]['where'], top_0p1_MPa=max(v['top_0p1_percent'] for v in st.values()),
                     out_of_round_mm=max(v.get('seat_out_of_round_mm', 0) for v in st.values()), out_of_flat_mm=max(v.get('seat_out_of_flat_mm', 0) for v in st.values()), without_plate_round_mm=max(v.get('without_plate_round_mm', 0) for v in st.values()), plate_load_N_per_mm=max(v.get('plate_load_N_per_mm', 0) for v in st.values()), hot_spots={k: v['worst_places'] for k, v in st.items()}, fatigue_use=c['fatigue']['use'], fatigue_where=c['fatigue']['where'], limit_MPa=round(HP.RP2 / HP.GAM, 1), loads=HP.L['source'])
    F.write_text(json.dumps(runs, indent=1)); print(tag, runs[tag])
def verdict(r):
    bad = ([f"{r['peak_MPa'] / r['limit_MPa']:.2f} times the stress limit"] if r['peak_MPa'] > r['limit_MPa'] * 1.005 else []) + ([f"{r['fatigue_use']:.2f} times the 25 year fatigue limit"] if r['fatigue_use'] > 1.005 else [])
    return 'passes' if not bad else 'fails: ' + '; '.join(bad)
if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'add': add(sys.argv[2], sys.argv[3], json.loads(sys.argv[4]) if len(sys.argv) > 4 else {})
    else:
        import hub_text; (A / 'hub_mass.md').write_text(hub_text.text(runs, verdict)); print('hub_mass.md', len(runs), 'runs')
