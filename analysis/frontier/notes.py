#!/usr/bin/env python3
"""Checks page/teach/notes/*.json against the parts that exist, and says how many kinds of part have an answer.
  python3 analysis/frontier/notes.py [subsystem ...] [--left]      --left names the parts nobody wrote about
Hard faults: a pattern that finds no part, a missing field, a quotation above 25 words, an em dash, an unknown frontier row, a kind that needs a source and has none.
The first note that fits a part answers for it, so the narrow patterns stand above the wide ones. Quotations are looked up in the saved web texts when those are there (WEB=folder)."""
import collections, json, os, pathlib, re, sys, unicodedata
R = pathlib.Path(__file__).resolve().parent.parent.parent; N = R / 'page/teach/notes'; REP = R / 'build/machine/report.json'
KINDS = ('craft', 'settled', 'disputed', 'lost', 'open', 'calculated', 'assumed'); FREE = ('calculated', 'assumed')
args = [a for a in sys.argv[1:] if a[0] != '-']; names = {k: v['names'] for k, v in json.loads(REP.read_text()).items() if isinstance(v, dict) and 'names' in v}
rows = {json.loads(l)['id'] for f in (R / 'frontier.jsonl', R / 'knowledge/bench.jsonl') for l in f.read_text().splitlines() if l.strip()}
flat = lambda s: re.sub(r'[\W_]+', '', unicodedata.normalize('NFKC', s).lower())
web = os.environ.get('WEB'); lib = {f.name: flat(f.read_text(errors='replace')) for f in pathlib.Path(web).glob('*.*') if f.suffix in ('.txt', '.md')} if web else {}
bad, total = [], collections.Counter()
for f in sorted(N.glob('*.json')):
    sub = f.stem
    if args and sub not in args: continue
    if sub not in names: bad.append(f'{f.name}: no such subsystem in the report'); continue
    notes, own, unseen = json.loads(f.read_text()), collections.OrderedDict(), []
    for i, n in enumerate(notes):
        at = f"{sub} {i + 1} \"{n.get('head', '')[:40]}\""; say = lambda s: bad.append(f'{at}: {s}')
        for k in ('match', 'head', 'lines', 'kind'):
            if not n.get(k): say(f'{k} is missing')
        if n.get('kind') not in KINDS: say(f"kind {n.get('kind')}")
        text = json.dumps(n, ensure_ascii=False)
        if '\u2014' in text or '\u2013' in text: say('a long dash')
        if len(n.get('head', '').split()) > 14: say('head longer than 14 words')
        if len(n.get('lines', [])) > 2 or any(len(l.split()) > 26 for l in n.get('lines', [])): say('more than two lines, or one above 26 words')
        s = n.get('source') or {}
        if n.get('kind') not in FREE:
            for k in ('who', 'title', 'year', 'words', 'url'):
                if not s.get(k): say(f'source.{k} is missing')
        if len(s.get('words', '').split()) > 25 or len(s.get('words', '')) > 260: say('more than 25 words quoted')
        if n.get('frontier') and n['frontier'] not in rows: say(f"no row {n['frontier']}")
        if lib and s.get('words') and not n.get('frontier') and not any(flat(s['words']) in t for t in lib.values()): unseen.append(at)
        hit = [p for p in names[sub] if re.search(n['match'], p)]; new = [p for p in hit if p not in own]
        if not hit: say(f"no part fits {n['match']}")
        elif not new: say('every part it fits is taken by a note above it')
        for w in n['match'].strip('^$()').replace('.*', '').split('|'):
            if re.fullmatch(r'[a-z0-9_]+', w) and not any(re.search(w, p) for p in names[sub]): say(f'"{w}" fits no part')
        for p in new: own[p] = i
    print(f"{sub}: {len(notes)} notes, {len(own)} of {len(names[sub])} kinds of part answer; " + ', '.join(f'{v} {k}' for k, v in collections.Counter(n['kind'] for n in notes).items()))
    if unseen: print('  quotation not found in the saved texts: ' + '; '.join(unseen))
    if '--left' in sys.argv: print('  left: ' + ', '.join(sorted(set(names[sub]) - set(own))))
if bad: print(f'notes: {len(bad)} faults\n' + '\n'.join('  ' + b for b in bad)); sys.exit(1)
