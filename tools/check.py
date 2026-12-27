#!/usr/bin/env python3
"""Recompute the headline numbers from source and fail when one has drifted, when two files disagree, or when the page would call home.
  ./check.sh              all checks, side by side
  ./check.sh --accept     write today's headline numbers as the expected ones (only after you meant to change the machine)
validation/headlines.expected.json holds the expected numbers for the machine in machine.json. A remix has its own dials, so its expected file is written by --accept and the published comparisons are skipped by name, never silently."""
import json, os, pathlib, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
R = pathlib.Path(__file__).resolve().parent.parent; PY = os.environ.get('PYTHON', sys.executable); os.chdir(R)
def sh(*c, t=540): 
    r = subprocess.run([str(x) for x in c], capture_output=True, text=True, timeout=t); return r.returncode, r.stdout + r.stderr
def tail(o, n=6): return ' / '.join(l.strip() for l in o.strip().splitlines()[-n:])[:900]
def headlines():
    c, o = sh('node', 'model/headlines.mjs')
    if c: return False, tail(o)
    H = json.loads((R / 'build/headlines.json').read_text())['numbers']; E = R / 'validation/headlines.expected.json'; dial = json.loads((R / 'machine.json').read_text())
    if '--accept' in sys.argv:
        if json.loads((R / 'build/headlines.json').read_text())['reference_machine']: shutil.copy(R / 'build/headlines.json', R / 'validation/headlines.reference.json')
        E.write_text(json.dumps({'dial': dial['dial'], 'site': dial['site'], 'numbers': {k: {'value': v['value'], 'tol': v.get('tol', .02), 'unit': v.get('unit', '')} for k, v in H.items()}}, indent=1) + '\n'); return True, f'{len(H)} numbers accepted as expected'
    X = json.loads(E.read_text()); bad = []
    if X['dial'] != dial['dial'] or X['site'] != dial['site']: return False, 'machine.json has changed since the expected numbers were written. If you meant it: ./check.sh --accept'
    for k, e in X['numbers'].items():
        if k not in H: bad.append(f'{k} is gone'); continue
        v, w = H[k]['value'], e['value']
        if isinstance(w, (int, float)) and not isinstance(w, bool):
            if not isinstance(v, (int, float)) or abs(v - w) > e['tol'] * max(abs(w), 1e-9): bad.append(f"{k}: {v} was {w} {e['unit']}")
        elif v != w: bad.append(f'{k}: {v} was {w}')
    return not bad, '; '.join(bad) or f"{len(X['numbers'])} headline numbers recomputed, none moved"
def parts(): c, o = sh(PY, 'cad/assemble.py', '--lists'); return c == 0, tail(o, 4)
def frontier(): c, o = sh(PY, 'analysis/frontier/build.py'); return c == 0, tail(o, 3)
def page():
    p = R / 'page/index.html'; s = p.read_text(errors='replace'); bad = []
    if p.stat().st_size > 7e6: bad.append(f'page is {p.stat().st_size / 1e6:.2f} MB, limit 7')
    bad += [f'page asks the network: {m}' for m in set(re.findall(r'(?:src|href)\s*=\s*["\'](?:https?:)?//[^"\']+\.(?:js|css|woff2?|png|jpe?g|webp|glb|json)', s))][:3]
    m = re.search(r'<script type="application/json" id="headlines">(.*?)</script>', s, re.S)
    if not m: bad.append('page carries no headline numbers to compare')
    else:
        P = json.loads(m[1])['numbers']; E = json.loads((R / 'validation/headlines.expected.json').read_text())['numbers']
        for k, e in E.items():
            v = P.get(k, {}).get('value'); w = e['value']
            if isinstance(w, (int, float)) and (not isinstance(v, (int, float)) or abs(v - w) > e['tol'] * max(abs(w), 1e-9)): bad.append(f'page says {k} = {v}, source says {w}')
    return not bad, '; '.join(bad[:6]) or f'{p.stat().st_size / 1e6:.2f} MB, no network, its numbers are the recomputed ones'
def text():
    files = subprocess.run(['git', 'ls-files'], capture_output=True, text=True).stdout.split('\n'); bad = []
    for f in files:
        if not f or (f.startswith(('reference/iea15/', 'page/index.html')) or '/dist/' in f) or not f.endswith(('.md', '.json', '.jsonl', '.csv', '.py', '.mjs', '.js', '.sh', '.html')) or 'package-lock' in f or not (R / f).exists(): continue
        s = (R / f).read_text(errors='replace')
        if '\u2014' in s and '"quote"' not in s: bad.append(f'em dash in {f}')
        i = s.find('@')  # look only around each @: a whole-file pattern takes minutes on a packed page
        while i >= 0:
            a = re.search(r'[A-Za-z0-9._%+-]+$', s[max(0, i - 40):i]); b = re.match(r'[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[a-z]{2,6}\b', s[i + 1:i + 60])
            if a and b and 'noreply' not in b[0] and not re.fullmatch(r'[0-9.]+', b[0]): bad.append(f'address in {f}')
            i = s.find('@', i + 1)
        if len(s) > 2.1e7: bad.append(f'{f} is above 20 MB')
    return not bad, '; '.join(sorted(set(bad))[:8]) or f'{len(files)} files clean'
def jsonl():
    n = 0
    for f in ('frontier.jsonl',):
        for i, l in enumerate(open(R / f), 1):
            if l.strip(): json.loads(l); n += 1
    json.loads((R / 'build.json').read_text()); return True, f'{n} rows and build.json parse'
def refinement():
    f = R / 'validation/refinement.mjs'; c, o = sh('node', f, '--quick') if f.exists() else (1, 'validation/refinement.mjs is missing'); return c == 0, tail(o, 2)
def life(): c, o = sh(PY, 'analysis/life/check.py'); return c == 0, tail(o, 3)
def sizes(): c, o = sh('node', 'validation/scaling.mjs', '--quick'); return c == 0, tail(o, 2)
def agree():
    """the dense machine (machine/layout.py) against the files that computed its sizes"""
    sys.path.insert(0, str(R / 'machine')); import layout as L
    bad, n = [], 0
    def same(name, a, b):
        nonlocal n
        if isinstance(a, dict): [same(f'{name}.{k}', v, b[k]) for k, v in a.items() if k in b]; return
        if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)): [same(name, x, y) for x, y in zip(a, b)]; return
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            n += 1
            if abs(a - b) > max(.5, .002 * abs(a)): bad.append(f'{name}: computed {a:g}, drawn {b:g}')
    J = json.loads((R / 'cad/rotor/for_layout.json').read_text()); [same(k, J[k], getattr(L, k)) for k in ('H', 'PB', 'BR')]
    B = {s['id']: s for s in json.loads((R / 'build.json').read_text()).get('steps', []) if 'id' in s}; m = re.search(r'(\d+)\D{0,12}M48', json.dumps(B.get('blade_1', {})))
    if m: same('blade studs in build.json', L.BR.stud_n, int(m[1]))
    return not bad, '; '.join(bad[:6]) or f'{n} main sizes: drawn as computed'
CHECKS = [agree, headlines, parts, frontier, text, jsonl, refinement, life, sizes]
def run(f):
    t = time.time()
    try: ok, say = f()
    except Exception as e: ok, say = False, f'{type(e).__name__}: {e}'
    return f.__name__, ok, say, time.time() - t
if __name__ == '__main__':
    t0 = time.time()
    c, o = sh('node', 'model/derive.mjs'); print(o.strip(), flush=True)
    if c: sys.exit(1)
    with ThreadPoolExecutor(max(2, min(4, (os.cpu_count() or 2)))) as ex: res = list(ex.map(run, CHECKS))
    res.append(run(page))
    for n, ok, say, t in res: print(f"{'ok  ' if ok else 'FAIL'} {n:11s} {t:5.0f} s  {say}")
    k = sum(not r[1] for r in res); print(f'\n{len(res) - k} of {len(res)} checks pass, {time.time() - t0:.0f} s'); sys.exit(bool(k))
