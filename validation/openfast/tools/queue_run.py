"""A small job queue: drop case specs in $OFAST_RUNS/queue, N workers run them lowest priority number first.
usage: queue_run.py daemon [workers] (start with setsid) | more N (extra workers, setsid) | stop (the daemon only) | status [lines]
Other scripts call put(name, prio, **make_arguments). A finished case leaves <name>/done.json with ok, seconds and message.
Each job starts as its own process, so edits to these scripts count from the next job on.
"""
import json, os, signal, subprocess, sys, threading, time
from pathlib import Path
sys.path.insert(0, __file__.rsplit('/', 1)[0])
import deck
ME = str(Path(__file__).resolve())
Q = deck.RUNS / 'queue'; Q.mkdir(parents=True, exist_ok=True)
FAST = dict(dt=0.01, tp_in_ed=True)   # the settings every ElastoDyn case uses; yaw_stability.py shows why


def put(name, prio, force=False, **kw):
    d = deck.RUNS / name / 'done.json'; tail = f"__{name.replace('/', '+')}"
    if d.exists() and not force and json.loads(d.read_text())['ok']: return False
    if any(p.stem.endswith(tail) for p in Q.glob('*.busy')): return False
    if d.exists(): d.unlink()
    for p in Q.glob(f'*{tail}.json'): p.unlink()
    f = Q / f"{prio:04d}{tail}.json"
    tmp = f.with_suffix('.tmp'); tmp.write_text(json.dumps({'name': name, 'prio': prio, 'kw': {**(FAST if not kw.get('beamdyn') else {}), **kw}}, default=str)); tmp.rename(f)
    return True


def gate():
    """Wait for a free place: $OFAST_RUNS/slots holds how many solvers may run at once on this crowded machine (paused ones do not count)."""
    import fcntl
    with open(Q / 'gate.lock', 'w') as l:
        fcntl.flock(l, fcntl.LOCK_EX)
        while True:
            p = deck.RUNS / 'slots'; n = int(p.read_text()) if p.exists() else 99; s = subprocess.run(['ps', '-C', 'openfast', '-o', 'stat='], capture_output=True, text=True).stdout.split()
            if sum(not x.startswith('T') for x in s) < n: time.sleep(4); return
            time.sleep(3)


def one(f):
    """Run one job file in this process; exit code 75 means a case it depends on is not finished yet."""
    s = json.loads(f.read_text()); gate(); t0 = time.time()
    try:
        kw = s['kw']
        if kw.get('holdpitch'):      # the pitch the controller had when the gust came, read from the finished control case
            src = kw.pop('holdpitch')
            if not (deck.RUNS / src / 'done.json').exists(): sys.exit(75)
            e = deck.load(src); i = int(abs(e['Time'] - float(kw['srv']['TPitManS(1)'])).argmin())
            for b in (1, 2, 3): kw['srv'][f'BlPitchF({b})'] = float(e['BldPitch1'][i])
        if kw.get('adnodes'):
            import blades; p, tip = blades.blade(kw.pop('adnodes')); kw.update(adblade=p, blout='3, 6, 8, 11, 13, 17, 21, 23, 26' if kw.pop('hiout', False) else '3, 6, 8, 11, 13, 15, 18, 21, 26' if tip == 26 else '11, 21, 31, 41, 49, 59, 69, 83, 99')
        if 'ts' in kw['wind']:
            import turb; kw['wind'] = {**{k: v for k, v in kw['wind'].items() if k != 'ts'}, 'bts': turb.box(**kw['wind']['ts'])}
        ok, sec, msg = deck.run(deck.make(s['name'], **kw), timeout=4 * 3600)
    except Exception as x: ok, msg = False, repr(x)
    d = deck.RUNS / s['name']; d.mkdir(parents=True, exist_ok=True)
    (d / 'done.json').write_text(json.dumps({'ok': ok, 's': round(time.time() - t0), 'msg': msg}))
    with open(deck.RUNS / 'queue.log', 'a') as l: l.write(f"{time.strftime('%H:%M:%S')} {'ok  ' if ok else 'FAIL'} {s['name']} {time.time() - t0:.0f}s {msg[-300:]}\n")


def worker(lock):
    while True:
        with lock:
            js = sorted(Q.glob('*.json')); f = None
            if js:
                f = js[0].with_suffix('.busy')
                try: js[0].rename(f)
                except FileNotFoundError: continue      # another worker process took it first
        if f is None: time.sleep(2); continue
        rc = subprocess.run([sys.executable, ME, 'one', str(f)]).returncode
        if rc == 75: f.rename(Q / f"{int(f.stem[:4]) + 1:04d}{f.stem[4:]}.json"); time.sleep(3)
        else: f.unlink()


if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'one': one(Path(sys.argv[2]))
    elif a == 'stop': os.killpg(int((deck.RUNS / 'daemon.pid').read_text()), signal.SIGKILL)
    elif a == 'daemon':
        (deck.RUNS / 'daemon.pid').write_text(str(os.getpid()))
        for f in Q.glob('*.busy'): f.rename(f.with_suffix('.json'))
        lock = threading.Lock(); ts = [threading.Thread(target=worker, args=(lock,)) for _ in range(int(sys.argv[2]) if len(sys.argv) > 2 else 4)]
        for t in ts: t.start()
        for t in ts: t.join()
    elif a == 'more':         # extra workers beside a running daemon; leaves its busy files alone
        lock = threading.Lock(); ts = [threading.Thread(target=worker, args=(lock,)) for _ in range(int(sys.argv[2]))]
        for t in ts: t.start()
        for t in ts: t.join()
    elif a == 'status':
        (deck.RUNS / 'queue.log').touch(); print('busy:', *(f.stem.split('__')[1] for f in Q.glob('*.busy'))); js = sorted(Q.glob('*.json')); print('waiting:', len(js), *(j.stem for j in js[:6]))
        print(*(deck.RUNS / 'queue.log').read_text().splitlines()[-int(sys.argv[2]) if len(sys.argv) > 2 else -8:], sep='\n')
