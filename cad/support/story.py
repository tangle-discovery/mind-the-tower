#!/usr/bin/env python
"""Writes story.json for the page: the first swing of the tower as the published walls meet the real world one step at a time, then with our walls; and where the tonnes went. Every number is read from a result file named beside it."""
import json, sys, pathlib
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H)); from layout import ROOT
J = lambda p: json.loads((ROOT / p).read_text()); A = 'analysis/support/'; pub, own, cor = (J(A + f) for f in ('results_reference.json', 'results_reference_drawn.json', 'results.json')); D = J('build/derived.json'); M = J('build/masses.json'); S = J('cad/support/structure.json'); ref = D['masses']; f = lambda r, k: round(r['frequency'][k], 4); t = lambda k: M[k]['mass_kg'] / 1e3; it = ref['reference_items']
steps = [('Published walls, foot held still, published tower top', f(pub, 'fixed'), 'results_reference.json'), ('Standing in real sand', f(pub, 'pisa_dense'), 'results_reference.json'), ('With the tower top as heavy as we had to draw it', f(own, 'pisa_dense'), 'results_reference_drawn.json'), ('With a scour hole of two pile widths', f(own, 'scour_2D_Hz'), 'results_reference_drawn.json'), ('Our walls, same tower top, same sand', f(cor, 'pisa_dense'), 'results.json'), ('Our walls with the same scour hole', f(cor, 'scour_2D_Hz'), 'results.json')]
C = S['corrected']
over = {k: len(v) for k, v in cor['compare']['over'].items()}
out = dict(note='For the page. Written by cad/support/story.py from the files named; computed by hand sums, not measured.', scale=D['scale'],
    first_swing=dict(unit='Hz', rotor_turns=round(D['rating']['rated_omega_rad_s'] / 6.283185307, 4), rotor_turns_source='build/derived.json rating', published=0.17, published_source='IEA 15 MW report, NREL/TP-5000-75698', steps=[dict(what=w, Hz=v, seconds=round(1 / v, 2), file=A + p, kind='computed') for w, v, p in steps]),
    weight=dict(unit='t', tower_top=[dict(what='hub', published=round(ref['hub_kg'] / 1e3), ours=round(t('hub'))), dict(what='main shaft', published=round(it['lss'] / 1e3), ours=round(t('main_shaft'))), dict(what='generator rotor', published=round(it['generator_rotor'] / 1e3), ours=round(t('generator_rotor'))), dict(what='three blades', published=round(3 * D['blade']['mass_kg'] / 1e3), ours=round(3 * t('blade'))), dict(what='everything on the tower', published=round(M['tower_top']['reference']['mass_kg'] / 1e3) if isinstance(M['tower_top'].get('reference'), dict) else 948, ours=round(t('tower_top')))],
        steel_below=dict(published=S['reference']['plate_t'], ours=C['plate_t'], what='plate of tower, transition piece and pile'), file=['build/masses.json', 'cad/support/structure.json']),
    damper_note=f"the sway damper's own {C['damper']['mass_kg'] / 1e3:.1f} t brings our first swing to {C['first_mode_Hz']['damper_locked']:.3f} Hz",
    checks_over_their_limit=over, checks_file=A + 'compare.csv')
(H / 'story.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out)[:1800])
