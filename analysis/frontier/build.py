#!/usr/bin/env python3
"""Join what the old hands found (knowledge/rows/*.jsonl) with what our own tests said (analysis/frontier/results/<id>.json).
  python3 analysis/frontier/build.py          joins existing results, seconds; writes frontier.jsonl, page/assets-src/knowledge.json, the count in knowledge/README.md
  python3 analysis/frontier/build.py --run    runs every test again first (nice, one at a time); --run id id ... runs those only
  python3 analysis/frontier/build.py --check  joins and compares, writes nothing, fails if the files on disk are out of date
A row without a source, page, quote or file stops the build, and so does an em dash of ours, a doubled id or an unknown verdict.
A row nobody has tested is called untested. A row on the page must say why when it says "cannot say": what the model lacks (missing) and what would settle it (would_change_it)."""
import hashlib, json, os, pathlib, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
H = pathlib.Path(__file__).resolve().parent; R = H.parent.parent; OUT = R / 'frontier.jsonl'; PAGE = R / 'page/assets-src/knowledge.json'; README = R / 'knowledge/README.md'
KINDS = ('craft', 'settled', 'disputed', 'lost', 'open'); VERDICTS = ('agrees', 'disagrees', 'cannot say'); ALL = (*VERDICTS, 'untested')
PLACES = ('tip', 'leading-edge', 'blade', 'root', 'pitch-bearing', 'hub', 'main-bearing', 'air-gap', 'bedplate', 'yaw', 'tower', 'flange', 'waterline', 'seabed')
PLACE = {'blade-inside': 'blade', 'generator': 'air-gap', 'whole': 'blade', 'nacelle': 'bedplate', 'foundation': 'seabed', 'sea': 'waterline', 'monopile': 'seabed'}
EM = '\u2014'; bad = []
def stop():
    if bad: print('frontier: ' + str(len(bad)) + ' faults\n' + '\n'.join('  ' + b for b in bad)); sys.exit(1)
def need(row, id, *keys, at=''):
    for k in keys:
        v = row.get(k)
        if v is None or (isinstance(v, str) and not v.strip()): bad.append(f'{id}: {at}{k} is missing')
def dashes(o, id, key=''):
    if isinstance(o, str):
        if EM in o and key not in ('quote', 'title'): bad.append(f'{id}: em dash in {key}: {o[:60]}')
    elif isinstance(o, dict): [dashes(v, id, k) for k, v in o.items()]
    elif isinstance(o, list): [dashes(v, id, key) for v in o]
def source(s, id, at='source '):
    if not isinstance(s, dict): bad.append(f'{id}: {at}is missing'); return
    need(s, id, 'title', 'author', 'year', 'page', 'url', 'quote', at=at)
def script(id):
    for e in ('.mjs', '.py'):
        if (H / (id + e)).exists(): return H / (id + e)
    for f in sorted([*H.glob('*.mjs'), *H.glob('*.py')]):   # one script may answer several rows: it says so in a line  rows: a, b
        m = re.search(r'\browss?: *([a-z0-9, -]+)', f.read_text()[:1500])
        if f.name != 'build.py' and m and id in [x.strip() for x in m[1].split(',')]: return f
def run(f):
    t = time.time(); c = ['nice', '-n', '10', *(['node'] if f.suffix == '.mjs' else [os.environ.get('PYTHON', sys.executable)]), str(f)]
    try: r = subprocess.run(c, cwd=R, capture_output=True, text=True, timeout=900); return f.name, r.returncode, (r.stdout + r.stderr).strip().splitlines()[-1:], time.time() - t
    except subprocess.TimeoutExpired: return f.name, 1, ['over 15 minutes'], time.time() - t
# --- rows
rows, bench, seen = [], [], {}   # knowledge/bench.jsonl: rows held back. Same rules, their tests stay on file, but they do not go into frontier.jsonl or on the page
for f in [*sorted((R / 'knowledge/rows').glob('*.jsonl')), *[b for b in [R / 'knowledge/bench.jsonl'] if b.exists()]]:
    for n, l in enumerate(f.read_text().splitlines(), 1):
        if not l.strip(): continue
        try: r = json.loads(l)
        except ValueError as e: bad.append(f'{f.name} line {n}: {e}'); continue
        id = r.get('id') or f'{f.name} line {n}'
        if id in seen: bad.append(f'{id}: in {seen[id]} and again in {f.name}')
        seen[id] = f.name; r['_file'] = str(f.relative_to(R)); (bench if f.name == 'bench.jsonl' else rows).append(r)
        need(r, id, 'where', 'kind', 'claim', 'who_when', 'how_found', 'physics', 'page_line'); source(r.get('source'), id); dashes(r, id)
        if r.get('kind') not in KINDS: bad.append(f"{id}: kind {r.get('kind')} is not one of {KINDS}")
        if r.get('kind') == 'disputed':
            for s in ('side_a', 'side_b'):
                if not isinstance(r.get(s), dict): bad.append(f'{id}: {s} is missing'); continue
                if not (r[s].get('position') or r[s].get('case')): bad.append(f'{id}: {s} says nothing')
                source(r[s].get('source'), id, s + ' source ')
        if r.get('kind') == 'open': need(r, id, 'tried', 'stopped_by', 'would_settle')
stop()
# --- tests
if '--run' in sys.argv:
    want = [a for a in sys.argv[sys.argv.index('--run') + 1:] if not a.startswith('-')] or [r['id'] for r in rows + bench]
    todo = sorted({s for s in map(script, want) if s})
    with ThreadPoolExecutor(1) as ex:
        for name, c, last, t in ex.map(run, todo):
            print(f"{'ok  ' if not c else 'FAIL'} {name} {t:.0f} s {''.join(last)[:200]}", flush=True)
            if c: bad.append(f'{name} failed: {last}')
    stop()
# --- join
dial = json.loads((R / 'machine.json').read_text())['dial']; other, untested, out = [], [], []
for r in rows:
    id = r['id']; f = H / 'results' / (id + '.json'); m = None
    if f.exists():
        m = json.loads(f.read_text()); need(m, id, 'verdict', 'says', 'file', at='result '); dashes(m, id)
        if m.get('id') != id: bad.append(f"{id}: result file is for {m.get('id')}")
        if m.get('verdict') not in VERDICTS: bad.append(f"{id}: verdict {m.get('verdict')} is not one of {VERDICTS}")
        if m.get('file') and not (R / m['file']).exists(): bad.append(f"{id}: {m['file']} is not on file")
        if m.get('dial') and m['dial'] != dial: other.append(id)
        s = script(id)
        if s and m.get('script_sha') and m['script_sha'] != hashlib.sha256(s.read_bytes()).hexdigest()[:12]: print(f'  note: {s.name} changed after its result was written: build.py --run {id}')
    else: untested.append(id)
    model = {k: m[k] for k in ('verdict', 'leans', 'says', 'number', 'unit', 'file', 'why_this_test', 'assumed', 'run', 'missing', 'would_change_it') if m.get(k) not in (None, '', [])} if m else {'verdict': 'untested', 'says': 'Untested: we have not put this claim to our model. The test we would run is written beside it.', 'file': r['_file']}
    if m: model['result'] = f'analysis/frontier/results/{id}.json'
    if m and m.get('inputs'): model['inputs'] = m['inputs']
    side = lambda s: {'position': s.get('position') or s.get('case'), 'source': s['source']}
    o = {'id': id, 'where': r['where'].replace('_', '-'), 'kind': r['kind'], 'claim': r['claim'], 'who_when': r['who_when'], 'how_found': r['how_found'], 'physics': r['physics'], 'model': model, 'source': r['source'], 'page_line': r['page_line'], 'sound_or_feel': r.get('sound_or_feel', '')}
    for k in ('side_a', 'side_b'):
        if r.get(k): o[k] = side(r[k])
    for k in ('tried', 'stopped_by', 'would_settle', 'model_test'):
        if r.get(k): o[k] = r[k]
    out.append(o)
# --- the page's share
RANK = (R / 'knowledge/ranking.md').read_text(); lst = re.search(r'```json\s*(\[.*?\])\s*```', RANK, re.S); wh = re.search(r'`where_on_machine`: `(\{.*?\})`', RANK)   # the old hand's ranking says which rows and in what order; lines and claims come from the rows; nothing is written here by hand
if not lst: bad.append('knowledge/ranking.md has no json list of rows for the page'); stop()
P = {'page': json.loads(lst[1]), 'where_on_machine': json.loads(wh[1]) if wh else {}}; by = {o['id']: o for o in out}; cards = []
for id in P['page']:
    if id not in by: bad.append(f'knowledge/ranking.md asks for {id}, no such row{' in knowledge/rows: it is on the bench' if id in seen else ''}'); continue
    o = by[id]; s = o['source']; mo = o['model']
    if mo['verdict'] == 'untested': bad.append(f'{id}: on the page without a test: write one, or take it off the list in knowledge/ranking.md'); continue
    if mo['verdict'] == 'cannot say': need(mo, id, 'missing', 'would_change_it', at='on the page and "cannot say", but ')
    w = P.get('where_on_machine', {}).get(id, o['where']); w = PLACE.get(w, w)
    if w not in PLACES: bad.append(f'{id}: the page has no place called {w}: name one in knowledge/ranking.md, where_on_machine'); continue
    pg = str(s['page']); pg = pg if re.search('page|abstract|text', pg) else ('pages ' if re.search(r'\bto\b|,|;', pg) else 'page ') + pg
    cards.append({'id': id, 'where': w, 'kind': o['kind'], 'page_line': o['page_line'], 'claim': o['claim'], 'source': f"{s['author']}, {s['title']}, {s['year']}, {pg}", 'url': s['url'], 'quote': s['quote'], 'language': s.get('language', 'en'), 'sound_or_feel': o['sound_or_feel'], 'verdict': o['model']['verdict'], 'model_says': re.split(r'(?<=[.!?])\s+(?=[A-Z])', o['model']['says'])[0], 'number': o['model'].get('number'), 'unit': o['model'].get('unit'), 'file': o['model']['file'], **({'missing': mo['missing'], 'would_settle': mo['would_change_it']} if mo['verdict'] == 'cannot say' and mo.get('missing') and mo.get('would_change_it') else {})})
if len(P['page']) != len(set(P['page'])): bad.append('knowledge/ranking.md lists a row twice')
stop()
n = {v: sum(o['model']['verdict'] == v for o in out) for v in ALL}; count = f"{len(out)} rows: {n['agrees']} agree with our model, {n['disagrees']} disagree, {n['cannot say']} cannot say, {n['untested']} untested"
files = {OUT: ''.join(json.dumps(o, ensure_ascii=False) + '\n' for o in out), PAGE: json.dumps({'made_by': 'analysis/frontier/build.py from frontier.jsonl; rows and order from knowledge/ranking.md, lines from knowledge/rows', 'counts': n, 'rows': cards}, ensure_ascii=False, indent=1) + '\n'}
if README.exists():
    kinds = {k: [o for o in out if o['kind'] == k] for k in KINDS}
    table = '| Kind | Rows | Agrees | Disagrees | Cannot say | Untested |\n|---|---|---|---|---|---|\n' + ''.join(f"| {k} | {len(v)} | " + ' | '.join(str(sum(o['model']['verdict'] == x for o in v)) for x in ALL) + ' |\n' for k, v in kinds.items())
    if bench: table += f"\n{len(bench)} more rows wait in `knowledge/bench.jsonl`; {sum((H / 'results' / (r['id'] + '.json')).exists() for r in bench)} of them have been tested.\n"
    files[README] = re.sub(r'(<!-- count -->).*?(<!-- /count -->)', lambda m: f'{m[1]}\n{count}.\n\n{table}{m[2]}', README.read_text(), flags=re.S)
lost = sorted(f.stem for f in (H / 'results').glob('*.json') if f.stem not in seen)
if lost: print('  note: results without a row: ' + ', '.join(lost))
stale = [str(f.relative_to(R)) for f, t in files.items() if not f.exists() or f.read_text() != t]
if '--check' in sys.argv:
    if stale: print('out of date: ' + ', '.join(stale)); sys.exit(1)
else:
    for f, t in files.items(): f.parent.mkdir(parents=True, exist_ok=True); f.write_text(t)
if other: print(f'  note: {len(other)} verdicts were computed for another machine.json; build.py --run makes them new')
print(count + f'; {len(cards)} on the page' + (f'; {len(bench)} more on the bench' if bench else ''))
