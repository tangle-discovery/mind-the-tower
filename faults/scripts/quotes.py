#!/usr/bin/env python3
"""Looks for every quotation of knowledge/rows in the text of its source, fetched beforehand with web.py into a cache folder.
Usage: quotes.py <cache folder with fetched.txt> [url=textfile ...]  Prints the page the words stand on beside the page the row claims."""
import json, re, sys, os, difflib
here = os.path.dirname(os.path.abspath(__file__)); cache = sys.argv[1]; m = {}
for l in open(os.path.join(cache, 'fetched.txt')):
    p = l.split()
    if len(p) > 2 and p[1].startswith('.web'): m[p[0]] = p[1]
for a in sys.argv[2:]: u, t = a.split('=', 1); m[u] = t
norm = lambda s: re.sub(r'[\s\-­‐‑–"“”„]+', '', s.replace('ﬁ', 'fi').replace('ﬂ', 'fl').replace('’', "'")).lower()
def sources(r):
    yield r['source']
    for k in ('source', 'side_a', 'side_b'):
        q = r.get(k) or {}; q = q.get('also') if k == 'source' else q.get('source')
        if q and q.get('quote'): yield q
for f in ('rows/machinery', 'rows/structures', 'rows/craft', 'bench'):
    for r, s in [(r, s) for r in map(json.loads, open(os.path.join(here, f'../../knowledge/{f}.jsonl'))) for s in sources(r)]:
        t = next((v for k, v in m.items() if k == s['url']), None)
        if not t: print(r['id'], 'NO TEXT', s['url']); continue
        x = open(os.path.join(cache, t)).read(); n = norm(x)
        for q in [p for p in re.split(r'\.\.\.|…|\[\.\.\.\]', s['quote']) if len(p.strip()) > 5]:
            i = n.find(norm(q)); 
            if i < 0:
                b = difflib.SequenceMatcher(None, n, norm(q), autojunk=False).find_longest_match(0, len(n), 0, len(norm(q))) if len(n) < 4e5 else None
                print(f"{r['id']:32} MISSING longest run {b.size if b else '?'} of {len(norm(q))} | claims {s['page']} | {q[:90]}")
            else: print(f"{r['id']:32} found pdf page {len(re.findall(r'\[page\d+\]', n[:i]))} | claims {s['page']}")
