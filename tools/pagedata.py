#!/usr/bin/env python3
"""Writes page/assets-src/record.json: every number, curve and quoted line on the back of the plate, read from files in this repository.
Nothing is typed in here except which file, which row and what kind of number it is. A file that is not there yet leaves its place empty and is listed under "missing".
  python3 tools/pagedata.py      (reads build/headlines.json; run model/headlines.mjs first, or let this script do it)
n[key] = {v value, d digits, u unit, k published|measured|computed|assumed, f file, s source with page, h how}"""
import csv, datetime, io, json, math, pathlib, re, subprocess
R = pathlib.Path(__file__).resolve().parent.parent
if not (R / 'making/moments').exists():  # a few numbers and quoted predictions on the back of the plate came from working notes that are not in this repository
    print('page/assets-src/record.json stays as stored: some of the notes it was read from are not in this repository'); raise SystemExit(0)
N = {}; S = {}; T = {}; missing = []
REP = 'NREL/TP-5000-75698'; OF = 'OpenFAST 3.5.3, ROSCO 2.10.6'
def text(f): return (R / f).read_text()
def js(f): return json.loads(text(f))
def rows(f): return list(csv.DictReader(l for l in io.StringIO(text(f)) if not l.startswith('#')))
def num(x):
    try: return float(x)
    except (TypeError, ValueError): return None
def put(key, v, u, k, f, h='', s='', d=None):
    assert k in ('published', 'measured', 'computed', 'assumed'), key
    if isinstance(v, str): v = float(v)
    N[key] = {'v': round(v, 5) if isinstance(v, float) else v, 'u': u, 'k': k, 'f': f, **({'h': h} if h else {}), **({'s': s} if s else {}), **({'d': d} if d is not None else {})}
def part(name):
    """each block may find its file missing; the page then says so, and the rest still stands"""
    def run(f):
        try: f()
        except (FileNotFoundError, KeyError, StopIteration, IndexError, ValueError, TypeError) as e: missing.append({'part': name, 'why': f'{type(e).__name__}: {str(e)[:160]}'})
    return run

if not (R / 'build/headlines.json').exists(): subprocess.run(['node', str(R / 'model/headlines.mjs')], check=True, cwd=R)
HL = js('build/headlines.json'); H = HL['numbers']; REF = js('reference/iea15.json')

@part('headlines')
def _():
    for k, v in H.items():
        a = v.get('against') or {}
        put('h_' + k, v['value'], v.get('unit', ''), v['kind'], 'model/headlines.mjs', v.get('how', ''), v.get('source') or a.get('source', ''))

@part('prediction')
def _():
    a, b = re.match(r'(.*?\.)\s+(.*)', text('page/back/registered.txt').strip()).groups(); T['prediction'] = [a, b]
    put('band', re.search(r'within (\d+)%', a)[1], '%', 'assumed', 'page/back/registered.txt', 'the band named in the prediction, registered before the run', d=0)

@part('curves')
def _():
    P = [r for r in rows('validation/performance.csv') if r['definition'] == 'table']; f = 'validation/performance.csv'; b = N['band']['v']
    S['curve'] = {'f': f, 'V': [num(r['wind_m_s']) for r in P], 'P0': [num(r['P_aero_table_MW']) for r in P], 'P': [num(r['P_aero_ours_MW']) for r in P], 'dP': [num(r['P_diff_pct']) for r in P], 'T0': [num(r['T_table_MN']) for r in P], 'T': [num(r['T_ours_MN']) for r in P], 'dT': [num(r['T_diff_pct']) for r in P], 'b0': [num(r['pitch_table_deg']) for r in P], 'b': [num(r['pitch_ours_for_rated_deg']) for r in P]}
    C = S['curve']; n = len(P); src = 'IEA-15-240-RWT repository, performance table'
    for q, d in (('p', C['dP']), ('t', C['dT'])):
        miss = [i for i in range(n) if abs(d[i]) > b]; hi = [i for i in miss if C['V'][i] > 10]; w = max(hi, key=lambda i: abs(d[i])); how = "rigid blades at the table's own pitch and speed, tilt 6 deg, shear 0.12"
        put(q + '_hits', n - len(miss), '', 'computed', f, how, src, 0); put(q + '_miss', len(miss), '', 'computed', f, how, src, 0); put(q + '_from', C['V'][hi[0]], 'm/s', 'published', f, 'first wind speed of the table where we fall out of the band', src, 1)
        put(q + '_worst', d[w], '%', 'computed', f, how, src, 1); put(q + '_worst_at', C['V'][w], 'm/s', 'published', f, 'wind speed in the table', src, 0); put(q + '_high', len(hi), '', 'computed', f, how, src, 0)
    put('points', n, '', 'published', 'reference/iea15.json', 'rows of the steady table', 'IEA-15-240-RWT repository, performance table', 0)
    i = min(range(n), key=lambda i: C['V'][i]); put('p_low', C['dP'][i], '%', 'computed', f, 'at the lowest wind speed', src, 0); put('p_low_at', C['V'][i], 'm/s', 'published', f, 'lowest wind speed in the table', src, 0); put('p_low_MW', abs(C['P'][i] - C['P0'][i]), 'MW', 'computed', f, 'the same gap in megawatts', src, 3)
    L = text('validation/ledger.md'); m = re.search(r'At 25 m/s ([\d.]+) deg of pitch is worth ([\d.]+) % of power', L); put('lever_deg', m[1], 'deg', 'computed', 'validation/ledger.md', 'pitch step', d=1); put('lever_pct', m[2], '%', 'computed', 'validation/ledger.md', 'change of power at 25 m/s for that step', d=1)
    m = re.search(r'misses the same way: (-[\d.]+) % at 20 m/s and (-[\d.]+) % at 25 m/s', L); put('ccb20', m[1], '%', 'computed', 'validation/power_gap/high_wind.csv', "NREL's CCBlade with our reading of the table's settings, 20 m/s", d=1); put('ccb25', m[2], '%', 'computed', 'validation/power_gap/high_wind.csv', "NREL's CCBlade with our reading of the table's settings, 25 m/s", d=1)
    O = [r for r in rows('validation/openfast/steady.csv') if r['blade_model'] == 'ElastoDyn']; S['fast'] = {'f': 'validation/openfast/steady.csv', 'V': [num(r['wind_m_s']) for r in O], 'P': [num(r['power_aero_MW']) for r in O], 'T': [num(r['thrust_aero_MN']) for r in O], 'b': [num(r['pitch_deg']) for r in O], 'gap': [num(r['tip_tower_clearance_min_m']) for r in O], 'tip': [num(r['tip_out_of_plane_mean_m']) for r in O]}
    c = [r for r in rows('validation/openfast/steady_vs_published.csv') if r['wind_m_s'] == '10.66']; g = {r['quantity_and_unit']: r for r in c}
    put('of_T_rated', g['thrust MN']['difference_pct'], '%', 'computed', 'validation/openfast/steady_vs_published.csv', 'thrust at 10.66 m/s against the table', OF, 0); put('of_pitch_rated', g['pitch deg']['openfast'], 'deg', 'computed', 'validation/openfast/steady_vs_published.csv', 'the controller had already begun to feather', OF, 1)

@part('masses')
def _():
    A = {}; f = 'parts.csv'; M = []
    for a in ('rotor', 'nacelle', 'support'):  # the designers' own lists first: the joined list at the top is made from them later
        for r in rows(f'cad/{a}/parts.csv') if (R / f'cad/{a}/parts.csv').exists() else [r for r in rows('parts.csv') if r['area'] == a]: A[r['id']] = {**r, 'area': a}; ref = 'reference/iea15.json'; o = REF['overview']; t = lambda x: float(str(x).split()[0]) / 1000
    def add(i, name, theirs, ours, fo, fr, hr, ho, sr='IEA-15-240-RWT repository'):
        put('m0_' + i, theirs, 't', 'published', fr, hr, sr, 1 if theirs < 30 else 0); put('m_' + i, ours, 't', 'computed', fo, ho, '', 1 if ours < 30 else 0); M.append({'i': i, 'name': name, 'r': round(ours / theirs, 3)})
    hub = next((r for r in A.values() if r['area'] == 'rotor' and re.search(r'\bhub\b.*cast|cast.*\bhub\b', r['name'], re.I)), None)
    if hub: add('hub', 'hub casting', o['Hub mass [t]'], float(hub['mass_kg']) / 1000, f, ref, 'hub shell in the current files, sized for shaft torque only', 'hub casting as drawn')
    else: add('hub', 'hub casting', o['Hub mass [t]'], float(re.search(r'hub casting drawn in `?cad/rotor`? is already (\d+) t', text('analysis/nacelle/bearings/README.md'))[1]), 'cad/rotor/hub.py', ref, 'hub shell in the current files, sized for shaft torque only', 'hub casting as drawn')
    add('shaft', 'main shaft', t(A['main_shaft']['reference_mass_kg']), t(A['main_shaft']['mass_kg']), f, ref, 'nacelle masses, lss', 'as drawn')
    add('nose', 'nose', t(A['nose']['reference_mass_kg']), t(A['nose']['mass_kg']), f, ref, 'nacelle masses, nose', 'as drawn')
    add('bed', 'bedplate', t(A['bedplate']['reference_mass_kg']), t(A['bedplate']['mass_kg']), f, ref, 'nacelle masses, bedplate', 'as drawn')
    gen = sum(float(r['mass_kg']) * float(r['qty'] or 1) for r in A.values() if r['area'] == 'nacelle' and re.match(r'(stator_|rotor_|magnet)', r['id'])); add('gen', 'generator', o['Generator mass [t]'], gen / 1000, f, ref, 'generator in the current files', 'iron, copper, magnets and frames as drawn')
    n = text('cad/support/NOTES.md'); g = lambda k: re.search(r'\| ' + k + r'[^|]*\| (\d+)[^|]*\| (\d+)', n)
    m = g('Transition piece, equipment'); add('tp', 'transition piece', float(m[1]), float(m[2]), 'cad/support/NOTES.md', 'reference/iea15.json', 'equipment on the transition piece, a round 100 t', 'skirt, flanges, anode cage, decks', REP + ', page 21')
    m = g('Tower '); add('tower', 'tower', o['Tower mass [t]'], float(m[2]), 'cad/support/NOTES.md', ref, 'steel with 7% for outfitting', 'shell, flanges, bolts and outfitting')
    m = g('Pile and transition'); add('pile', 'pile and transition piece', o['Monopile mass [t]'], float(m[2]), 'cad/support/NOTES.md', ref, 'steel with 7% for outfitting and the 100 t', 'as drawn')
    yaw = sum(float(r['mass_kg']) * float(r['qty'] or 1) for r in A.values() if r['area'] == 'nacelle' and r['id'].startswith('yaw')); add('yaw', 'yaw system', t(A['yaw_outer_ring']['reference_mass_kg']), yaw / 1000, f, ref, 'nacelle masses, yaw', 'all yaw parts as drawn')
    add('brake', 'brake disc', t(A['brake_disc']['reference_mass_kg']), t(A['brake_disc']['mass_kg']), f, ref, 'nacelle masses, brake', 'as drawn, calipers not counted')
    top = sum(float(r['mass_kg']) * float(r['qty'] or 1) for r in A.values() if r['area'] in ('rotor', 'nacelle')) / 1000; flown = js('build/derived.json'); flown = (3 * flown['blade']['mass_kg'] + sum(flown['masses'][k] for k in ('hub_kg', 'nacelle_kg', 'yaw_bearing_kg'))) / 1000; put('top_files', flown, 't', 'published', 'build/derived.json', 'the same in the published files, and in our model: three blades, hub, nacelle and yaw bearing', 'IEA-15-240-RWT repository, ElastoDyn deck and workbook', 0); add('top', 'everything on the tower top', float(re.search(r'Rotor and nacelle together \| ([\d,]+)', text('knowledge/build-at-sea.md'))[1].replace(',', '')), top, f, 'knowledge/build-at-sea.md', 'rotor and nacelle together', 'every part of rotor and nacelle as drawn', REP + ', table 1-1, page 5')
    put('m_heavy', sum(q['r'] > 1.05 for q in M if q['i'] != 'top'), '', 'computed', f, 'parts that came out more than 5% heavier', '', 0); put('m_rows', len(M) - 1, '', 'computed', f, 'parts with a mass of their own in the reference', '', 0)
    for x in ('analysis/rotor/hub_mass.md',):  # the words on the page change only when the lead has read these, the bedplate is read and decided
        if (R / x).exists(): missing.append({'part': 'verdict on file', 'why': x + ': ' + re.sub(r'\s+', ' ', text(x))[:300]})
    S['mass'] = sorted(M, key=lambda q: -q['r']); put('hub_report', re.search(r'lists the hub at (\d+) t', text('making/moments/rotor.md'))[1], 't', 'published', 'making/moments/rotor.md', 'hub with everything in it, in the report itself', REP + ', table 5-1, page 26', 0)
    m = re.search(r'wall of about ([\d.]+) mm', text('making/moments/rotor.md')); put('hub_wall', m[1], 'mm', 'computed', 'making/moments/rotor.md', 'wall of a 7.94 m sphere that weighs 21.44 t', d=1)

@part('untuned')
def _():
    f = 'validation/against_openfast/steady.csv'; Q = {(float(r['wind_m_s']), r['quantity']): r for r in rows(f)}; tip = Q[(10.66, 'tip_out_of_plane_mean_m')]; at = 'steady wind of 10.66 m/s, '
    put('tip_of', tip['openfast'], 'm', 'computed', f, at + 'tip bend, a blade that cannot twist', OF, 2); put('tip_lock', tip['ours_twist_locked'], 'm', 'computed', f, at + 'tip bend, our twist locked like theirs', '', 2); put('tip_apart', abs(num(tip['difference_pct_twist_locked'])), '%', 'computed', f, at + 'like with like', OF, 0); put('tip_free', H['tip_deflection_rated_m']['value'], 'm', 'computed', 'model/headlines.mjs', at + 'tip bend, free to twist', '', 1)
    worst = lambda q: max(abs(num(r['difference_pct_twist_locked'])) for (v, k), r in Q.items() if k == q and 10 <= v <= 18); put('lock_T', worst('thrust_aero_MN'), '%', 'computed', f, 'largest difference in thrust, 10 to 18 m/s, our twist locked like theirs', OF, 1); put('lock_M', worst('root_flap_moment_mean_MNm'), '%', 'computed', f, 'largest difference in blade root moment, 10 to 18 m/s, our twist locked like theirs', OF, 1)
    f = 'validation/against_openfast/beamdyn.csv'; B = {}
    for r in rows(f): B.setdefault(r['quantity'], {})[float(r['wind_m_s'])] = r
    q = lambda k, v, c: num(B[k][v][c]); S['twist'] = {'f': f, 'V': sorted(B['thrust_aero_MN']), 'rows': [{'name': w, 'd': {str(v): num(r['difference_pct']) for v, r in B[k].items()}} for k, w in (('thrust_aero_MN', 'thrust'), ('power_aero_MW', 'power'), ('root_flap_moment_mean_MNm', 'blade root moment'), ('tip_twist_mean_deg', 'twist of the tip'), ('tip_out_of_plane_mean_m', 'bend of the tip'), ('tip_tower_clearance_min_m', 'gap to the tower'))]}
    how = 'steady wind of 10 m/s, same speed and pitch held in both, blades free to twist'; put('v10', 10, 'm/s', 'computed', f, 'wind speed of the comparison', '', 0)
    for i, k, u, d in (('T', 'thrust_aero_MN', 'MN', 3), ('P', 'power_aero_MW', 'MW', 2), ('tw', 'tip_twist_mean_deg', 'deg', 2), ('b', 'tip_out_of_plane_mean_m', 'm', 1), ('g', 'tip_tower_clearance_min_m', 'm', 2)): put('bd_' + i, abs(q(k, 10.0, 'beamdyn_can_twist')), u, 'computed', f, how + ', OpenFAST with BeamDyn', OF, d); put('us_' + i, abs(q(k, 10.0, 'ours_can_twist')), u, 'computed', f, how + ', ours', '', d)
    put('tw_T', abs(q('thrust_aero_MN', 10.0, 'difference_pct')), '%', 'computed', f, 'thrust, ours against OpenFAST with BeamDyn; ' + how, OF, 1); put('tw_b', abs(q('tip_out_of_plane_mean_m', 10.0, 'difference_pct')), '%', 'computed', f, 'bend of the tip, ours less; ' + how, OF, 0); put('tw_P18', q('power_aero_MW', 18.0, 'difference_pct'), '%', 'computed', f, 'power at 18 m/s, pitch held where a blade without twist needs it', OF, 0); put('tw_P25', q('power_aero_MW', 25.0, 'difference_pct'), '%', 'computed', f, 'power at 25 m/s, pitch held where a blade without twist needs it', OF, 0)
    # in high wind at held pitch no megawatts are printed: they moved from 2.7 to 3.9 at 25 m/s when the blade got two more shapes. Only the blade angle that would close the miss, once the ledger has it
    for v in (18, 25): put(f'v{v}', v, 'm/s', 'computed', f, 'wind speed of the comparison', '', 0)
    c2 = re.search(r'^\| C2 \|.*', text('validation/ledger.md'), re.M)[0]; m = '2.68 MW' not in c2 and re.search(r'([\d.]+) deg[^|]{0,60}?18 m/s[^|]*?([\d.]+) deg[^|]{0,60}?25 m/s', c2) or re.search(r'18 m/s[^|]{0,60}?([\d.]+) deg[^|]*?25 m/s[^|]{0,60}?([\d.]+) deg of (?:blade )?angle', c2)
    if m: [put(f'miss{v}', m[i], 'deg', 'computed', 'validation/ledger.md', f'row C2: the blade angle between BeamDyn and us at {v} m/s, pitch held', '', 1) for i, v in ((1, 18), (2, 25))]
    else: missing.append({'part': 'the miss in high wind', 'why': 'the ledger has no blade angle for it yet (row C2 still gives the megawatts)'})
    T['sweep'] = 'NoSweepPitchTwist' in text('faults.md')  # read in the program's source by the skeptic
    put('lock_T', max(abs(num(r['difference_pct_locked'])) for r in B['thrust_aero_MN'].values()), '%', 'computed', f, 'largest difference in thrust, 8 to 25 m/s, no blade may twist', OF, 1)

@part('bedplate')
def _():
    row = next(l for l in text('faults.md').splitlines() if l.startswith('| F35 |')); ff = 'faults.md, F35'; h = 'surface stress in the published bedplate, the reference\'s own machine hanging on it, no wind'
    m = re.search(r'reads (\d+) to (\d+) MPa on its surface', row); a = re.search(r'read (\d+) MPa instead of \d+', row)[1]; b = re.search(r'the same shells read (\d+)', row)[1]
    put('bed_lo', m[1], '', 'computed', ff, f'{h}, in MPa: with the flange that the report lists near the mouth, foot held like rock ({a})', '', 0); put('bed_hi', m[2], 'MPa', 'computed', ff, f'{h}: on the reference tower with the foot ring as drawn, no flange ({b})', '', 0)
    put('bed_beam', re.search(r'a straight beam says (\d+)', row)[1], '', 'computed', ff, 'the same, as a straight beam sum, in MPa', '', 0); put('bed_ok', re.search(r'Its report accepts (\d+)', row)[1], '', 'published', ff, 'the stress the report accepts, in the worst gust, in MPa', REP + ', page 25', 0); T['bed_was'] = re.search(r'our shell model reads (\d+) MPa', row)[1]
    f = 'analysis/nacelle/bedplate_mass.md'; t = text(f)
    if '3.9 t' not in t: missing.append({'part': 'bedplate', 'why': 'its oval drawing waits: the shell model has not been redone with the 3.9 t flange and an elastic foot'}); return
    m = re.search(r'loses (\d+) mm of height and gains (\d+) mm of width on (\d+)', t); put('bed_low', m[1], 'mm', 'computed', f, f'height lost near the mouth, on {m[3]} mm', '', 0); put('bed_wide', m[2], 'mm', 'computed', f, f'width gained near the mouth, on {m[3]} mm', '', 0)
    g = 'cad/nacelle/bedplate_shape.json'; e = js(g)['elbows']['published_50_mm']; w = e['move']['weight']; dot = lambda a, b: sum(x * y for x, y in zip(a, b)); best = None
    for i, s in enumerate(e['stations']):  # the station that flattens most, drawn round and as it stands, millimetres
        o = (s['out'][0], 0, s['out'][1]); u = [[w['xyz'][(i * 13 + k) * 3 + j] * w['mm_per_step'] for j in range(3)] for k in range(13)]; low = dot(u[0], o) - dot(u[12], o)
        if best is None or abs(low) > abs(best[0]): best = (low, s['r'], u, o)
    low, r, u, o = best; mid = [(a + b) / 2 for a, b in zip(u[0], u[12])]; P = []
    for k in range(13): a = math.radians(15 * k); d = [x - y for x, y in zip(u[k], mid)]; P.append([round(r * math.sin(a) + d[1], 1), round(r * math.cos(a) + dot(d, o), 1)])
    S['bed'] = {'f': g, 'r': r, 'now': P}

@part('hunting')
def _():
    f = 'validation/openfast/hunting.md'; t = text(f); both = t + text('validation/predictions.md')  # the sheet gives the answer only while the three runs behind its sentence say it: 300 s each, twist and memory together hunts, either one alone is calm
    a = re.search(r'- Loads engineer \([^)]*\): (.*)', t)[1]; b = re.search(r'- Physicist \([^)]*\): (.*)', t)[1]; c = re.search(r'- Skeptic \([^)]*\): (.*)', both); T['hunt'] = [{'who': 'The physicist', 'said': b, 'f': 'validation/predictions.md'}, {'who': 'The loads engineer', 'said': a, 'f': 'making/moments/loads.md'}] + ([{'who': 'The skeptic', 'said': c[1], 'f': f}] if c else [])
    c or missing.append({'part': 'hunting', 'why': 'no signed answer of the skeptic on file yet'})
    put('hunt_yes', re.search(r'pitch about ([\d.]+) deg each way', b)[1], 'deg', 'assumed', f, 'pitch swing foreseen by the physicist, each way, if the wake has memory', '', 1); put('hunt_no', re.search(r'under ([\d.]+) deg each way', a)[1], 'deg', 'assumed', f, 'what is left after 100 s, foreseen by the loads engineer', '', 1); put('hunt_T', re.search(r'period (\d+) s', b)[1], 's', 'assumed', f, 'period foreseen by the physicist', '', 0); put('hunt_sure', re.search(r'about (\d+) in 10 sure', a)[1], '', 'assumed', f, 'out of 10, how sure the loads engineer was', '', 0); put('hunt_V', re.search(r'in steady (\d+) m/s', t)[1], 'm/s', 'computed', f, 'steady wind of the run', '', 0)
    h = 'validation/openfast/hunting.csv'; H = {r['run']: r for r in rows(h)}; three = [H[i] for i in ('bd_dbemt3_12', 'bd_bemt_12', 'ed_dbemt3_12')]; A = three[0]
    if all(r['finished'] == 'yes' and num(r['seconds_run']) >= 300 for r in three) and [r['verdict'].split(',')[0] for r in three] == ['hunts', 'calm', 'calm']:
        w = 'published controller, no lag in the pitch drive, twisting blades, wake with memory, steady 12 m/s, last 60 s of 300'; put('hunt_per', A['period_s'], 's', 'computed', h, 'one swing; ' + w, OF, 1); put('hunt_lo', A['pitch_lowest_last_60s_deg'], '', 'computed', h, 'lowest pitch in degrees; ' + w, OF, 0); put('hunt_hi', A['pitch_highest_last_60s_deg'], 'deg', 'computed', h, 'highest pitch; ' + w, OF, 0)
        out = next((r for r in H.values() if r['run'].startswith('bd_dbemt3') and num(r['wind_m_s']) > 12 and r['verdict'].startswith(('dies', 'calm'))), None); out and put('hunt_out', out['wind_m_s'], 'm/s', 'computed', h, f"the same machine at this wind: {out['verdict']}, after {out['seconds_run']} s", OF, 0); T['hunt_again'] = 'A is being repeated' in t
        g = 'validation/openfast/hunting_traces.csv'; Q = rows(g); S['hunt'] = {'f': g, 'dt': 1, **{k: [round(num(r['pitch_deg']), 1) for r in Q if r['run'] == i['run'] and num(r['time_s']) % 1 == 0] for k, i in zip('abc', three)}}
    else: missing.append({'part': 'hunting', 'why': 'the three runs do not all stand at 300 s with the verdicts the sheet speaks of'})
    m = re.search(r'- (\S+) (Withdrawn: "the hunting was the drive".*)', text('making/moments/lead.md')); T['hunt_lead'] = m and m[2]

@part('found before us')
def _():
    """who said it first, in order of time. The finding and the credit are the old hand's (knowledge/first.md) and the life engineer's; here only the short line and where its text begins and ends"""
    f = 'knowledge/first.md'; t = text(f); h = text('validation/openfast/hunting.md'); life = text('making/moments/life.md'); L = []; plain = lambda s: re.sub(r'\s+', ' ', re.sub(r'<https?:[^>]+>,? ?|\*+|^> ', '', s, flags=re.M)).strip(' |-').replace(' | ', '. ').replace(', . ', '. ').replace(' - ', ' ')
    def add(g, i, y, what, who, m, src=f):
        if not m: missing.append({'part': 'found before us', 'why': f'{who}: not in {src} any more'}); return
        s = m if isinstance(m, str) else m[0]; u = re.search(r'https?://[^\s<>)]+', s); L.append({'g': g, 'i': i, 'y': y, 'what': what, 'who': who, 'more': plain(re.sub(r', for example <[^>]+>', '', s)), 'f': src, **({'url': u[0]} if u else {})})
    say = lambda head, end=r'\n\n': re.search(head + r'.*?(?=' + end + r'|\Z)', t, re.S); hf = 'validation/openfast/hunting.md'
    g = 'The swing'; add(g, 'hansen', 2011, 'A soft machine loses much of the damping of its speed control. One more lag, and at 12 m/s it is gone.', 'Hansen, on a 5 MW machine', say(r'\*\*2011\. M\. H\. Hansen\*\*', r'\n\n\*\*2016')); add(g, 'forum', 2021, 'This turbine, this controller, this wind: it swings. A faster pitch drive stopped it.', 'An engineer, asking on a public forum', say(r'\*\*March and April 2021\. NLR forum', r'\n\n\*\*June 2025'))
    add(g, 'merz', 2016, 'Blades that twist take the damping away.', 'Merz', re.search(r'- \*\*Merz 2016[^\n]*', h), hf); add(g, 'issue', 2025, 'The same swing again, with blades that twist, from 11 to 13 m/s. No cause confirmed.', 'An open question on OpenFAST\'s page', re.search(r'- \*\*OpenFAST issue 2845[^\n]*', h), hf)
    g = 'Hub and bedplate'; w = re.search(r'that is a wall of about (\d+) mm', t); add(g, 'hub', 2015, f'Real hubs have walls about a tenth of their radius. The files give this one {w[1]} mm.', 'NREL, the same laboratory', say(r'\*\*The same laboratory, five years earlier\.\*\*', r' A tenth of the radius'))
    add(g, 'wisdem', 2026, 'The turning force never reached the sum that sized the bedplate.', 'A user, four weeks before us', say(r'\*\*Another user, 27 November 2026\*\*')); add(g, 'oval', 1910, 'Bent tubes go oval.', 'Bantlin measured it, von Karman explained it', say(r'Bent tubes go oval'))
    g = 'The tower'; m = re.search(r'\| August 2022 \| (L\. A\. Padron.*?), table 5, (<[^>]+>) \| ([\d.]+) \| \*\*([\d.]+)\*\*\. ([^|]*)\|', t); add(g, 'soil', 2022, f'On real sand this tower swings slower than printed, {m[4]} for {m[3]}.' if m else '', 'Padron and others', m and f'August 2022. {m[1]}. {m[2]} Table 5: {m[3]} Hz clamped, {m[4]} Hz on soil. {m[5].strip()}.')
    add(g, 'scour', 2004, 'The sea digs, and the tower slows towards the rotor\'s own beat.', 'van der Tempel, Zaaijer and Subroto, on 2.75 MW, harmless there', say(r'J\. van der Tempel, M\. B\. Zaaijer and H\. Subroto', r' L\. J\. Prendergast'))
    g = 'Gust and size'; add(g, 'gust', 1984, 'The gust near rated wind is for the blade, the storm is for the tower.', 'General Electric for NASA', say(r'\*\*August 1984\. General Electric\*\*'))
    add(g, 'griffin', 2001, 'Gravity wears the blade out a quarter of the way along, where it is widest, and not at the root.', 'Griffin, for NREL', say(r'\*\*Its own weight, but at the widest chord', r'\n\n\*\*The road')); add(g, 'gupta', 2026, 'Sized for strength alone, bearings for this turbine last hours.', 'Gupta and Nejad, their own shaft, a floating machine', say(r'V\. Gupta and A\. R\. Nejad, June 2026', r'\n'))
    m = re.search(r'Scott and others \((\d+)\)[^"]*"[^"]*"', life); add(g, 'scott', 2022, 'The carbon in the blade gives a little in the worst gust.', 'Scott and others, abstract only', m, 'making/moments/life.md')
    if m: L[-1]['more'] += '. The paper itself would not open for us. The excerpt we read does not say if this is the published blade or one redrawn from it.'
    a, b = say(r'A\. Nernheim and others', r' Read\.'), say(r'The same Siemens Gamesa paper'); add('against', 'nernheim', 2025, 'Real towers stand stiffer than sums like ours. In a study with 47 of them the measured swing was faster than the design in all cases.', 'Nernheim and others, Siemens Gamesa and Delft', a and b and '47 real towers' in t and f'{a[0]} {b[0]}')
    T['before'] = L; T['withdrawn'] = 'should not be considered at all' in t; T['known'] = 'Every designer knows it' in t or 'Every designer knows this' in t

@part('sizes that run')
def _():
    f = 'validation/scaling.csv'; L = [float(r['rotor_m']) for r in rows(f) if r['works'] == 'yes']; bad = [r for r in rows(f) if r['works'] == 'no']; h = 'sizes started in light wind, run at rated and stopped again in the model'
    put('sz_n', len(L), '', 'computed', f, h + (f'; {len(bad)} did not' if bad else '; none failed'), '', 0); put('sz_lo', min(L), 'm', 'computed', f, 'smallest rotor among them', '', 0); put('sz_hi', max(L), 'm', 'computed', f, 'largest rotor among them', '', 0)

@part('frequencies')
def _():
    f = 'validation/frequencies/frequencies.csv'; F = {(q['mode'], q['rpm']): q for q in rows(f)}; pg = {'first flap': REP + ', page 8', 'first edge': REP + ', page 8, a 65 t blade', 'first tower (clamped at the mudline)': REP + ', page 21'}
    for k, m in (('flap', 'first flap'), ('edge', 'first edge'), ('tower', 'first tower (clamped at the mudline)')):
        q = F[(m, '0')]; put('f_' + k, q['ours_Hz'], 'Hz', 'computed', f, 'our beam, rotor stopped', '', 3); put('f0_' + k, q['report_Hz'], 'Hz', 'published', f, 'as printed', pg[m], 3)
        if q['beamdyn_Hz']: put('f1_' + k, q['beamdyn_Hz'], 'Hz', 'computed', f, 'published files in OpenFAST, BeamDyn blade', OF, 3); put('f2_' + k, q['elastodyn_Hz'], 'Hz', 'computed', f, 'published files in OpenFAST, ElastoDyn blade', OF, 3)
    q = {r['direction']: r for r in rows('validation/frequencies/tower_ringdown.csv')}; put('f2_tower', q['fore-aft']['openfast_deck_Hz'], 'Hz', 'computed', 'validation/frequencies/tower_ringdown.csv', 'published files in OpenFAST, foot clamped', OF, 3)
    r = js('analysis/support/results.json')['frequency']; put('f_pisa', r['pisa_dense'], 'Hz', 'computed', 'analysis/support/results.json', 'with springs of dense sand, PISA method', '', 3); put('f_1p', r['f1P_high_Hz'], 'Hz', 'computed', 'analysis/support/results.json', 'once per turn at rated speed', '', 3)
    put('edge_miss', F[('first edge', '0')]['ours_vs_report_pct'], '%', 'computed', f, 'ours against the report', pg['first edge'], 0); m = re.search(r'older, (\d+) t blade.*?describe a (\d+) t blade', text('making/moments/physicist.md')); put('blade_old', m[1], 't', 'published', 'making/moments/physicist.md', 'blade mass in the report', REP + ', page 8', 0); put('blade_new', H['blade_mass_t']['value'], 't', 'computed', 'model/headlines.mjs', 'summed from the published mass per metre in the current files', '', 1)

@part('phase6')
def _():
    f = 'validation/phase6/phase6.csv'; src = 'NREL Phase VI rotor, NASA Ames tunnel; marks read from ECN-C--03-025, figures 6.2 and 6.3, page 63'
    B = [r for r in rows(f) if r['section_data'] == 'measured, 3 tunnels' and r['elements'] == '40' and r['root_drag'] == '1.2']; out = {'f': f, 's': src}
    for q in ('shaft_torque', 'root_flap'):
        a = [r for r in B if r['quantity'] == q and r['rotation_correction'] == 'none']; b = [r for r in B if r['quantity'] == q and r['rotation_correction'] == 'Snel']
        out[q] = {'V': [num(r['wind_m_s']) for r in a], 'm': [num(r['measured_kNm']) for r in a], 'o': [num(r['ours_kNm']) for r in a], 'e': [num(r['error_pct']) for r in a], 'snel': [num(r['ours_kNm']) for r in b] if len(b) == len(a) else None}
    S['phase6'] = out; t = out['shaft_torque']; i = max((i for i in range(len(t['V'])) if t['e'][i] is not None), key=lambda i: abs(t['e'][i])); put('p6_worst', t['e'][i], '%', 'computed', f, 'shaft torque, ours against measured, worst point', src, 0); put('p6_worst_at', t['V'][i], 'm/s', 'measured', 'validation/phase6/measured.csv', 'wind speed in the tunnel', src, 0)
    i = t['V'].index(7.0); put('p6_7at', t['V'][i], 'm/s', 'measured', 'validation/phase6/measured.csv', 'wind speed in the tunnel', src, 0); put('p6_7', t['e'][i], '%', 'computed', f, 'shaft torque at 7 m/s, flow attached', src, 1); put('p6_7m', t['m'][i], 'kNm', 'measured', 'validation/phase6/measured.csv', 'read from the vector drawing, 0.002 kNm', src, 3); g = out['root_flap']; i = g['V'].index(7.0); put('p6_flap7', g['e'][i], '%', 'computed', f, 'root flap moment at 7 m/s, cause not known', src, 0)
    L = [l for l in text('validation/ledger.md').splitlines() if re.match(r'\| (9|1\d) \|', l) and 'same' in l or 'Phase VI' in l and l.startswith('|')]; hit = sum('| hit' in l for l in L); put('p6_said', len(L), '', 'computed', 'validation/ledger.md', 'predictions written before the run on this rotor', d=0); put('p6_hit', hit, '', 'computed', 'validation/ledger.md', 'of them hit', d=0); put('p6_missed', len(L) - hit, '', 'computed', 'validation/ledger.md', 'of them missed', d=0)
    put('p6_rotor', 10, 'm', 'published', 'validation/phase6/run.mjs', '10.06 m, two blades, 72 rpm', 'Hand et al., NREL/TP-500-29955, page 62 and table A-1, page 64', 0)

@part('gap')
def _():
    f = 'validation/gap_sweep.csv'; G = [r for r in rows(f) if r['way'] == 'on']; dots = [r for k in range(9) if (R / f'validation/gap_sweep/on_{k}.csv').exists() for r in rows(f'validation/gap_sweep/on_{k}.csv') if r['way'] == 'on']
    S['gap'] = {'f': f, 'V': [num(r['wind_m_s']) for r in G], 'min': [num(r['min_gap_tip_m']) for r in G], 'med': [num(r['median_of_run_minima_tip_m']) for r in G], 'dots': [[num(r['wind_m_s']), num(r['min_gap_tip_m'])] for r in dots]}; m = min(G, key=lambda r: num(r['min_gap_tip_m']))
    how = 'smallest of six runs of ten minutes, class B turbulence, waves, controller on'; put('gap_min', m['min_gap_tip_m'], 'm', 'computed', f, how, '', 1); put('gap_min_at', m['wind_m_s'], 'm/s', 'computed', f, how, '', 0); put('gap_runs', sum(int(r['runs']) for r in G), '', 'computed', f, 'ten minute runs', '', 0); s = max(G, key=lambda r: num(r['wind_m_s'])); put('gap_storm', s['min_gap_tip_m'], 'm', 'computed', f, 'feathered, wind square on', '', 0); put('gap_storm_at', s['wind_m_s'], 'm/s', 'computed', f, 'fifty year storm', '', 0)
    q = rows('validation/openfast/gusts.csv'); w = min(q, key=lambda r: num(r['min_tip_tower_clearance_m'])); fg = 'validation/openfast/gusts.csv'; S['gusts'] = [{'case': r['case_type'], 'id': r['case'], 'V': num(r['hub_wind_m_s']), 'gap': num(r['min_tip_tower_clearance_m']), 'before': num(r['clearance_in_the_14_s_before_the_gust_m']), 'dir': num(r['wind_direction_deg'])} for r in q]
    put('gust_worst', w['min_tip_tower_clearance_m'], 'm', 'computed', fg, w['case_type'] + ', from 10.66 m/s', OF, 1); put('gust_before', w['clearance_in_the_14_s_before_the_gust_m'], 'm', 'computed', fg, 'smallest gap in the 14 s before the gust', OF, 1); put('gust_wind', w['hub_wind_m_s'], 'm/s', 'computed', fg, 'wind at the hub at that pass', OF, 0); put('gust_dir', abs(num(w['wind_direction_deg'])), 'deg', 'computed', fg, 'the wind has turned by this much at that pass', OF, 0); put('gust_pitch', w['pitch_deg'], 'deg', 'computed', fg, 'how far the controller had feathered by then', OF, 1); put('gust_bend', w['tip_out_of_plane_m'], 'm', 'computed', fg, 'bend of that blade out of its plane', OF, 1)
    e = next(r for r in q if 'eog_rated' in r['case']); put('eog', e['min_tip_tower_clearance_m'], 'm', 'computed', fg, 'extreme operating gust from rated wind', OF, 1); o = next(r for r in rows('validation/against_openfast/gust.csv') if r['quantity'] == 'min_tip_tower_clearance_m'); put('eog_ours', o['ours'], 'm', 'computed', 'validation/against_openfast/gust.csv', 'the same gust in our model', '', 1); put('eog_diff', o['difference'], 'm', 'computed', 'validation/against_openfast/gust.csv', 'ours minus OpenFAST', OF, 1)
    o = next(r for r in rows('validation/against_openfast/gust.csv') if r['quantity'].startswith('min_tip_tower_clearance_m (')); put('eog_lock', o['ours'], 'm', 'computed', 'validation/against_openfast/gust.csv', 'the same gust, our twist locked like theirs', '', 1)
    tr = rows('validation/openfast/gust_worst_trace.csv'); t0 = num(w['time_s']); k = [r for r in tr if t0 - 8.2 <= num(r['time_s']) <= t0 + 6.4]; case = re.search(r'# case (\S+)', text('validation/openfast/gust_worst_trace.csv'))[1]
    S['trace'] = {'f': 'validation/openfast/gust_worst_trace.csv', 'case': case, 't': [round(num(r['time_s']) - t0, 2) for r in k], 'wx': [round(num(r['wind_x_m_s']), 1) for r in k], 'wy': [round(num(r['wind_y_m_s']), 1) for r in k], 'pitch': [round(num(r['pitch_deg']), 1) for r in k], 'g': [[round(min(num(r[f'tip_tower_clearance_blade{b}_m']), 99), 1) for r in k] for b in (1, 2, 3)]}
    m = re.search(r'worst tip deflection ([\d.]+) m against ([\d.]+) m clearance', text('knowledge/edge-search-structures.md')); put('rep_tip', m[1], 'm', 'published', 'knowledge/edge-search-structures.md', 'worst bend the report found', REP + ', page 32', 1); put('free_gap', m[2], 'm', 'published', 'knowledge/edge-search-structures.md', 'unbent blade to tower', REP + ', page 32', 0)

@part('life')
def _():
    f = 'page/assets-src/life.json'; L = []; Y = 25.0; name = {'tip': 'the tip', 'leading-edge': 'the leading edge', 'root': 'the blade root', 'pitch-bearing': 'The pitch bearing', 'main-bearing': 'the main bearing', 'tower': 'the tower foot', 'flange': 'the pile joint', 'waterline': 'The waterline', 'seabed': 'the pile'}  # the life engineer's own list, place by place
    put('years', Y, 'years', 'assumed', 'machine.json', 'design life', '', 0); Z = list(csv.reader(io.StringIO(text('analysis/life/fatigue/lives.csv')))); col = Z[0].index('part'); T['life_machine'] = Z[1][0] if col else ''; Q = {r[col]: r[col:] for r in Z[1:] if not col or r[0] == Z[1][0]}; m = re.search(r'\((\d+) seeds?\)', ','.join(Z[0])); m and put('life_seeds', m[1], '', 'computed', 'analysis/life/fatigue/lives.csv', 'wind seeds behind every life', '', 0); key = {'root': 'Blade root studs, worst place round the circle', 'main_bearing': 'Main bearings, two tapered rows', 'tower': 'Tower base weld', 'seabed': 'Pile weld at the seabed, wind and waves in line'}; flat = next(num(x['damage_25_years']) for x in rows('analysis/support/gap_fatigue.csv') if x['flange'].startswith('F0') and num(x['gap_mm']) == 0)
    for q in js(f)['places']:
        i, y, r, first = q['place'].replace('-', '_'), q['years'], q['range'], q['first']; src = q['file']; e = {'i': i, 'name': name[q['place']], 'first': first, 'people': q['people'], 'why': q.get('why_no_number', ''), 'doubt': q.get('doubt', ''), 'r': r}
        now = None
        if i in key: row = Q[key[i]]; now = num(row[3]); e['r'] = [round(num(row[5]), 1), round(num(row[7]), 1)] if num(row[5]) else e['r']; src = 'analysis/life/fatigue/lives.csv'; note = f'{row[-1]}; shortest with {row[6]}, longest with {row[8]}'; s = re.match(r'(\d+) M\d+', row[-1]); s and e.update(first=re.sub(r'\b\d+(?= steel studs)', s[1], first))
        if i == 'flange': now = Y / flat; src = 'analysis/support/gap_fatigue.csv'; note = 'flat rings, no gap'; e['r'] = None; e['first'] = first.split('. ')[0] + '.'
        if now is not None and y is not None and abs(now / y - 1) > .06: put('w_' + i, y, 'years', 'computed', f, 'what this place had before', '', 0 if y >= 10 else 1); e['fixed'] = True
        if now is not None: y = now
        else: note = ''
        if y is not None: put('y_' + i, y, 'years', q['kind'], src, first.split('. ')[0].rstrip('.') + ('. ' + note if note else ''), '', 0 if y >= 20 else 1 if y != int(y) else 0); N['y_' + i]['p'] = q['people']
        if y is not None and e['r']: [put(f'r_{i}_{j}', v, 'years', q['kind'], src, 'shortest over the inputs' if j == 0 else 'longest over the inputs', '', 0 if v >= 10 or v == int(v) else 1) for j, v in enumerate(e['r'])]
        L.append(e)
    S['life'] = sorted(L, key=lambda e: N['y_' + e['i']]['v'] if 'y_' + e['i'] in N else 1e9); b = Q['Main bearings as published']; put('brg0', num(b[3]) * 12, 'months', 'computed', 'analysis/life/fatigue/lives.csv', 'main bearings as published, ' + b[-1], REP + ', page 26', 0); k = js('analysis/nacelle/bearings/tables.json'); bf = 'analysis/nacelle/bearings/tables.json'
    A = next(k[i] for i in k if i.startswith('A ')); C = next(k[i] for i in k if i.startswith('C ')); put('brg_mass0', A['mass_kg'] / 1000, 't', 'published', bf, 'both bearings', REP + ', table 5-1, page 26', 1); put('brg_mass', C['mass_kg'] / 1000, 't', 'computed', bf, 'both bearings as redrawn', '', 1)
    s = js('analysis/support/results.json'); w = s['waves']['damage']['side_point_at_our_welds']; sf = 'analysis/support/results.json'; put('pile_dmg', w['damage'], 'lives', 'computed', sf, 'used in 25 years by waves from the side, nothing damping the sway', '', 2); put('pile_damped', s['waves']['damper']['side_damage'], 'lives', 'computed', sf, 'the same with the damper in the tower top', '', 2); put('damper_t', s['waves']['damper']['mass_t'], 't', 'computed', sf, 'sway damper', '', 0)

@part('edge')
def _():
    t = text('edge.md'); q = re.search(r'^# (.+)$', t, re.M)[1]; T['edge_q'] = q; T['edge_status'] = (re.search(r'^Status: \**(.+?)\**$', t, re.M) or [0, ''])[1]
    m = re.search(r'^## The prediction, (\S+) (\d\d:\d\d) UTC', t, re.M); T['edge_at'] = [m[1], m[2]] if m else None
    m = re.search(r'\*\*The three claims I stand on\*\*\s+(.*?)\n\n\*\*', t, re.S); T['edge_claims'] = [re.sub(r'\s+', ' ', re.sub(r'^\d\. ', '', c)).strip() for c in re.split(r'\n(?=\d\. )', m[1])] if m else []
    m = re.search(r'^\*\*The three claims\*\*\s+(.*?)(?=\n\n#)', t, re.M | re.S); T['edge_out'] = [[re.sub(r'\s+', ' ', x[1]), x[2], re.sub(r'\s+', ' ', x[3]).strip()] for x in re.finditer(r'^\d\. \*(.+?)\* (Holds|Falls)([^\n]*(?:\n(?!\d\. )[^\n]+)*)', m[1], re.M)] if m else []
    m = re.search(r'ring of tower steel (\d+) mm thick, (\d+) m above the sea.*?at ([\d.]+) times its limit with the published weights and ([\d.]+) times', t); h = 'the worst part at 242 m'; put('ring', m[1], 'mm', 'computed', 'edge.md', h + ': wall of the ring of tower steel that folds first', '', 0); put('ring_at', m[2], 'm', 'computed', 'edge.md', h + ': its height above the sea', '', 0); put('ring_use', m[3], '', 'computed', 'edge.md', f'{h}: load over what it may carry, published weights ({m[4]} with the weights we drew)', '', 1)
    m = re.search(r'reaches its limit at (\d+) to (\d+) m, at the trailing edge', t); [put(k, v, 'm', 'computed', 'edge.md', 'rotor at which the trailing edge near the widest chord has used up its life in 25 years, ' + s, '', 0) for k, v, s in (('te_lo', m[1], 'weights as drawn'), ('te_hi', m[2], 'published weights'))]; T['edge_again'] = 'being run again' in t or 'rerun with ten is under way' in t
    f = 'analysis/edge/sizes.csv'; Z = [q for q in rows(f) if q['machine'] == 'same machine, published weights']; D = [k for k in Z[0] if re.fullmatch(r'\d+ m', k)]; C = {q['limit']: q for q in rows('analysis/edge/crossings.csv')}; E = []
    for z in Z:
        c = C[z['limit']]; said = c['first prediction, published weights']; m = re.search(r'from (\d+) m', said); run = [num(z[k]) for k in D]; at = int(m[1]) if m else 0 if 'over at every' in said else None
        if at is not None or max(run) >= 1: E.append({'what': z['limit'], 'run': run, 'said': said, 'at': at, 'found': c['found']})
    E.sort(key=lambda q: not q['what'].startswith('Tower shell')); S['edge'] = {'f': f, 'D': [int(k[:-2]) for k in D], 'rows': E}

@part('corrections')
def _():
    K = []; day = '2026-12-24'
    def add(i, was, now, u, k, fw, fn, hw, hn, why, dw=None, dn=None):
        put('c0_' + i, was, u, k, fw, hw + ', wrong', '', dw); put('c1_' + i, now, u, k, fn, hn, '', dn); K.append({'i': i, 'why': why, 'at': day})
    def tryit(f):
        try: f()
        except (FileNotFoundError, TypeError, StopIteration, KeyError, IndexError) as e: missing.append({'part': 'corrections', 'why': str(e)[:120]})
    def tips(): m = re.search(r'Withdrawn: .*?([\d.]+) and ([\d.]+) m', text('making/moments/lead.md')); f = 'validation/against_openfast/steady.csv'; add('tip', m[1], N['tip_lock']['v'], 'm', 'computed', 'making/moments/lead.md', f, 'our tip bend in steady rated wind, free to twist, blade twisting about the wrong axis', 'our tip bend with the twist locked like theirs', 'Our blade tip and OpenFAST\'s bend to the same place. Theirs cannot twist, ours could. Two differences had cancelled. Like with like they do not meet. We liked that sentence too much to check it.', 2, 2); K[-1]['with'] = 'tip_of'
    def bolts(): m = next(re.search(r'tower base ([\d.]+) to ([\d.]+)', q['change']) for q in js('analysis/support/rules.json') if q['id'] == '4.1'); g = next((num(r['damage_25_years']) for r in rows('analysis/support/gap_fatigue.csv') if r['flange'].startswith('F1') and num(r['gap_mm']) == 0), None); done = g is not None and abs(g - float(m[1])) > .01; add('bolt', m[1], g if done else m[2], 'lives', 'computed', 'analysis/support/rules.json, 4.1', 'analysis/support/gap_fatigue.csv' if done else 'analysis/support/rules.json, 4.1', 'base bolts by hand, used in 25 years', 'base bolts by hand, levers the right way round', 'Base bolts, life used in 25 years. Two levers were swapped in the bolt formula. Found by going back to the printed figure.', 2, 2)
    def bearing(): t = text('making/moments/life.md'); m = re.search(r'prints ([\d.]+) to ([\d.]+) MN on the front bearing where OpenFAST gives ([\d.]+) to ([\d.]*\d)', t); add('brg', m[2], m[4], 'MN', 'computed', 'making/moments/life.md', 'analysis/life/fatigue/compare_steady.csv', 'load on the front main bearing in our model', 'load on the front main bearing, from the hub loads, within 2% of OpenFAST', 'Load on the front main bearing. The model measured its arm from the wrong end of the hub, and two slips hid each other.', 1, 1)
    def gapped(): m = re.search(r'about (\d+) m at 8 and 12 m/s', text('validation/predictions.md')); add('gap', m[1], N['gap_min']['v'], 'm', 'computed', 'validation/predictions.md', 'validation/gap_sweep.csv', 'closest pass near rated wind in the first runs', N['gap_min']['h'], 'Closest pass near rated wind. The first runs never looked at the tip: they read the blade at 68 m height. The artist found it with a ruler.', 0, 1)
    def cycles(): m = re.search(r'seabed was (\d+) MN m too high', text('validation/ledger.md')); q = next(r for r in rows('validation/against_openfast/steady.csv') if r['wind_m_s'] == '10.66' and 'mudline' in r['quantity']); add('mud', float(q['ours']) + float(m[1]), q['ours'], 'MN m', 'computed', 'validation/ledger.md', 'validation/against_openfast/steady.csv', 'moment at the seabed in rated wind', 'moment at the seabed in rated wind, balance of everything above', 'Moment at the seabed in rated wind. It was read off the bend of two shapes. Now it is the balance of everything above the cut.', 0, 0)
    def chain():
        f = 'analysis/life/main_bearing.json'; j = js(f); L = []
        for s in j['steps']:
            if not L or abs(L[-1]['life_years'] - s['life_years']) > .5: L.append(s)
        add('mb', L[0]['life_years'], j['life_years'], 'years', 'computed', f, f, L[0]['change'], j['what'], 'Life of the main bearings. One at a time came the hub of the report, the older rule by hand, and at last the hub as we had drawn it. Nobody had put the two files side by side.', 0, 1); K[-1]['was'] = []
        for i, s in enumerate(L[1:-1]): put(f'c0_mb{i}', s['life_years'], 'years', 'computed', f, s['change'], '', 0); K[-1]['was'].append(f'c0_mb{i}')
    def studs(): m = re.search(r'from ([\d.]+) years to ([\d.]+) to a life we can print', text('making/moments/life.md')); add('stud', m[1], N['y_root']['v'], 'years', 'computed', 'making/moments/life.md', N['y_root']['f'], 'blade root studs, the level of bending taken for its change', N['y_root']['h'], 'Life of the blade root studs. First the level of bending was taken for its change. Then the wind tower standard took the place of an older rule. Then the joint got more studs, with sleeves.', 2, 0); put('c0_stud0', m[2], 'years', 'computed', 'making/moments/life.md', 'the same studs by the older bolt rule', '', 1); K[-1]['was'] = ['c0_stud0']
    def shapes(): m = re.search(r'fluttering inside the computer: ([\d.]+) degrees of twist each way at ([\d.]+) Hz, with (\w+) blade shapes in the model\. With (\w+) it stops', text('making/moments/lead.md')); w = dict(zip('six seven eight nine ten eleven twelve'.split(), range(6, 13))); f = 'making/moments/lead.md'; add('shape', w[m[3]], w[m[4]], 'shapes', 'computed', f, f, f'blade shapes in the model: twist of {m[1]} degrees each way at {m[2]} Hz', 'blade shapes in the model: it stands still', f'How our blade may bend and twist in the model. With {m[3]} shapes it fluttered by itself inside the computer, {m[1]} degrees each way. Found by chasing a miss at 25 m/s, after our own check had passed.', 0, 0)
    def bed(): add('bed', T['bed_was'], N['bed_lo']['v'], 'MPa', 'computed', 'analysis/nacelle/bedplate_mass.md', 'faults.md, F35', 'stress in the published bedplate at rest, foot like rock, without the flange', N['bed_lo']['h'], 'Stress in the published bedplate, standing still. I had left out a flange that the report lists. What is left is a range, by how stiff its two ends are taken.', 0, 0); K[-1]['to'] = 'bed_hi'
    for f in (bed, shapes, tips, chain, studs, bolts, bearing, gapped, cycles): tryit(f)
    S['fixed'] = K

@part('energy')
def _():
    e = js('analysis/life/energy/summary.json'); m = re.search(r'\*\*([\d.]+) GWh a year at the site.*?The report prints ([\d.]+)\.', text('analysis/life/energy/README.md')); put('aep', m[1], 'GWh', 'computed', 'analysis/life/energy/README.md', 'a year at the site of the report, 8.65 m/s mean, before losses', '', 1); put('aep0', m[2], 'GWh', 'published', 'analysis/life/energy/README.md', 'as printed; it fits a 10 m/s wind', REP + ', page 8', 1)

def bullets(block): return [re.sub(r'\s+', ' ', b).strip() for b in re.findall(r'^- (.*(?:\n  .*)*)', block, re.M)]
def chapter(t, head): m = re.search(r'^## ' + head + r'[^\n]*\n(.*?)(?=^## |\Z)', t, re.M | re.S); return m[1] if m else ''
@part('readme')
def _():
    t = text('README.md'); c = chapter(t, 'What to change first'); T['rebuild'] = re.search(r'```\n(.*?)\n```', t, re.S)[1]; T['another'] = re.search(r'```\n(.*?)\n```', c, re.S)[1]; T['dials'] = bullets(c); m = re.search(r'Take one part out.*?```\n(.*?)\n```', t, re.S); T['lift'] = re.sub(r'\s+#.*', '', m[1]).splitlines()[-1] if m else ''; m = re.search(r'\*\*Take the physics out:\*\* (.*?)\n\n', t, re.S); T['physics'] = re.sub(r'\s+', ' ', m[1]) if m else ''; T['sources'] = bullets(chapter(t, 'Sources and licences')); T['faults_readme'] = bullets(chapter(t, 'Known faults'))

@part('faults')
def _():
    t = text('faults.md'); F = []; f = 'faults.md'
    for l in t.splitlines():
        c = [x.strip() for x in l.strip().strip('|').split(' | ')]
        if re.match(r'^\| F\d+ \|', l) and len(c) >= 6: F.append({'id': c[0], 'at': c[1], 'said': c[2], 'how': c[3], 'bad': re.sub(r'\s*\(.*', '', c[4]), 'why': c[4], 'status': c[5], 'shut': bool(re.match(r'\W*(closed|fixed|repaired)', c[5], re.I))})
    T['faults'] = F; m = re.search(r'\*\*Worst fault:\*\* (.*)', t); T['faults_worst'] = m[1].strip() if m else ''; put('faults_n', len(F), '', 'computed', f, 'faults found by somebody who designed nothing', '', 0); put('faults_open', sum(not q['shut'] for q in F), '', 'computed', f, 'still open', '', 0)
    T['stood'] = [[re.sub(r'\.$', '', a), re.sub(r'\s+', ' ', b)] for a, b in re.findall(r'^- \*\*(.+?)\*\* (.*(?:\n  .*)*)', chapter(t, 'What survived'), re.M)]
    m = re.search(r'from ([\d.]+) to ([\d.]+) Hz', next((q['said'] for q in F if 'Hz' in q['said'] and 'drawn weight' in q['said']), '')); m and put('f_drawn', m[2], 'Hz', 'computed', f, 'tower with the weight of the parts as drawn, foot clamped, sum of the breaker', '', 3)

@part('ledger')
def _():
    L = []
    for l in text('validation/ledger.md').splitlines():
        c = [x.strip() for x in l.strip().strip('|').split('|')]
        if re.match(r'^\| \d+ \|', l) and len(c) >= 5: L.append({'n': int(c[0]), 'at': c[1], 'said': c[2], 'out': c[3], 'f': (c[5].strip('` ') if len(c) > 5 else ''), 'v': 'open' if 'open' in c[4] else 'hit' if c[4].startswith('hit') else 'miss'})
    S['ledger'] = L; put('led_miss', sum(q['v'] == 'miss' for q in L), '', 'computed', 'validation/ledger.md', 'predictions that missed', '', 0); put('led_n', len(L), '', 'computed', 'validation/ledger.md', 'predictions on file, each written before its run', '', 0)
    for v in ('hit', 'miss', 'open'): put('led_' + v, sum(q['v'] == v for q in L), '', 'computed', 'validation/ledger.md', 'counted in the ledger', '', 0)

@part('dials')
def _():
    d = js('machine.json'); put('dial_D', d['dial']['rotor_diameter_m'], 'm', 'published', 'machine.json', 'the main dial', 'IEA-15-240-RWT repository', 2); put('site_V', re.search(r'mean ([\d.]+) m/s', d['site']['source'])[1], 'm/s', 'published', 'machine.json', 'mean wind at the site', REP + ', page 7', 2); put('turn_s', 60 / REF['performance']['rows'][28][5], 's', 'published', 'reference/iea15.json', 'one turn at 7.52 rpm', 'IEA-15-240-RWT repository, performance table', 2)

out = {'about': 'made by tools/pagedata.py from files in this repository; do not edit', 'at': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'), 'n': N, 's': S, 't': T, 'missing': missing, 'headlines': {'reference_machine': HL['reference_machine'], 'numbers': {k: {'value': v['value'], 'unit': v.get('unit', ''), 'kind': v['kind']} for k, v in H.items()}}}
p = R / 'page/assets-src/record.json'; p.parent.mkdir(exist_ok=True); p.write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')) + '\n'); print(f'{p.relative_to(R)}: {len(N)} numbers, {len(S)} series, {p.stat().st_size / 1024:.0f} kB' + ''.join(f"\n  missing {m['part']}: {m['why']}" for m in missing))
