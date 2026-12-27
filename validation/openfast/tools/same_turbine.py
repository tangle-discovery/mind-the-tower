"""Do the 3.5-format decks describe the same turbine as commit 28ae083? Compare every value by keyword, print every difference."""
import re, sys; sys.path.insert(0, __file__.rsplit('/', 1)[0])
from deck import BASE, PIN, MONO, COMMON, read
KEY = re.compile(r'^\s*(\S.*?)\s+([A-Za-z]\w*(?:\(\d\))?)\s+(?:-\s|\S)')
def table(p):
    r = {}
    for l in read(p).splitlines():
        m = re.match(r'^\s*("[^"]*"|\S+(?:\s*,\s*\S+)*)\s+([A-Za-z]\w*(?:\(\d+\))?)(?:\s|$)', l)
        if m and m[2] not in r: r[m[2]] = m[1].strip('"')
    return r
def num(v):
    try: return [float(x) for x in re.split(r'[,\s]+', v)]
    except ValueError: return v.lower()
def rows(p): return [[float(x) for x in l.replace(',', ' ').split()] for l in read(p).splitlines() if re.match(r'^\s*[-+.\d][-+.\deE\s]*$', l) and len(l.split()) > 1]
same = diff = 0
for f in ('ElastoDyn', 'ElastoDyn_tower', 'ServoDyn', 'AeroDyn15', 'SubDyn', 'HydroDyn'):
    a, b = table(BASE / MONO / f'{MONO}_{f}.dat'), table(PIN / MONO / f'{MONO}_{f}.dat')
    if f == 'HydroDyn': b = {**table(PIN / MONO / f'{MONO}_SeaState.dat'), **b}
    for k in sorted(a.keys() & b.keys()):
        if num(a[k]) == num(b[k]): same += 1
        else: diff += 1; print(f'  {f}.{k}: 3.5 deck {a[k]}  pinned {b[k]}')
    print(f, 'only in 3.5 deck:', sorted(a.keys() - b.keys()), '| only in pinned:', sorted(b.keys() - a.keys()))
    ra, rb = rows(BASE / MONO / f'{MONO}_{f}.dat'), rows(PIN / MONO / f'{MONO}_{f}.dat')
    if f != 'HydroDyn': print(f, 'numeric table rows equal:', [r for r in ra if r not in rb] == [], len(ra), len(rb))
for p in sorted((BASE / COMMON).rglob('*')):
    if p.is_file():
        q = PIN / COMMON / p.relative_to(BASE / COMMON)
        if not q.exists(): print('missing in pinned', p.name)
        elif read(p) != read(q):
            ra, rb = rows(p), rows(q); print(f'  {p.name}: text differs, numeric rows equal: {ra == rb}')
        else: same += 1
print('values or files equal:', same, ' different:', diff)
