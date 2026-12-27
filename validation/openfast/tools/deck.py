"""Build, run and read OpenFAST 3.5.3 cases for the IEA 15 MW monopile turbine.

The published decks at commit 28ae083 are written for OpenFAST 4.x. The same repository, one commit before
its 4.0 conversion (parent of 4f5e13b), holds the same turbine in the 3.5.x file format. We build from that
older format and take from the pinned commit every file that 3.5.3 can read unchanged (see "Every change made" in ../README.md).
Nothing in here writes outside $OFAST_RUNS (default ~/runs).
"""
import os, re, shutil, struct, subprocess, sys, threading, time
from pathlib import Path
import numpy as np

HOME = Path.home()
BASE = Path(os.environ.get('IEA_BASE35', HOME / 'iea/old/OpenFAST'))              # 3.5 format, parent of 4f5e13b
PIN = Path(os.environ.get('IEA_PIN', HOME / 'iea/IEA-15-240-RWT/OpenFAST'))       # commit 28ae083
ENV = Path(os.environ.get('OFAST_ENV', HOME / 'ofast/envs/of'))
RUNS = Path(os.environ.get('OFAST_RUNS', HOME / 'runs'))
MONO, COMMON = 'IEA-15-240-RWT-Monopile', 'IEA-15-240-RWT'
TIP_NODE = 50
_LOCK = threading.Lock()

ED_OUT = """RotSpeed Azimuth BldPitch1 BldPitch2 BldPitch3 OoPDefl1 OoPDefl2 OoPDefl3 IPDefl1 IPDefl2 IPDefl3 TipRDzc1
TipClrnc1 TipClrnc2 TipClrnc3
RootFxb1 RootFyb1 RootFzb1 RootMxb1 RootMyb1 RootMzb1 RootFxc1 RootFyc1 RootMxc1 RootMyc1
RootFxb2 RootFyb2 RootMxb2 RootMyb2 RootMxc2 RootMyc2 RootFxb3 RootFyb3 RootMxb3 RootMyb3 RootMxc3 RootMyc3
RotThrust LSShftFys LSShftFzs LSShftFya LSShftFza RotTorq LSSTipMys LSSTipMzs LSSTipMya LSSTipMza LSSGagMys LSSGagMzs
YawBrFxp YawBrFyp YawBrFzp YawBrMxp YawBrMyp YawBrMzp YawBrTDxt YawBrTDyt YawBrRDyt YawBrTAxp YawBrTAyp NacYaw
TwrBsFxt TwrBsFyt TwrBsFzt TwrBsMxt TwrBsMyt TwrBsMzt PtfmSurge PtfmPitch""".split()
AD_OUT = [f'B{b}N9Clrnc' for b in (1, 2, 3)] + ['B1N6Alpha', 'B1N8Alpha', 'B1N6Vrel', 'RtAeroFxh', 'RtAeroMxh', 'RtAeroPwr', 'RtAeroCp', 'RtAeroCt', 'RtVAvgxh', 'B1AeroMx', 'B1AeroMy', 'B1AeroFx']
SD_OUT = ['-ReactFXss', '-ReactFYss', '-ReactFZss', '-ReactMXss', '-ReactMYss', '-ReactMZss']


def setv(text, key, val):
    """Replace the value on the first line whose keyword is `key`; fail loudly if there is none."""
    pat = re.compile(r'^[ \t]*\S(?:(?! - ).)*?(?=[ \t]+' + re.escape(key) + r'(?:[ \t]|$))', re.M)
    new, n = pat.subn(lambda m: str(val), text, count=1)
    if n != 1:
        raise KeyError(key)
    return new


def setoutlist(text, names):
    """Replace the first OutList block with `names`; drop any optional nodal block after its END."""
    m = re.search(r'^\s*(?:SSOutList|-* ?OutList|-+ SSOutList|-+ OUTPUT CHANNELS).*$', text, re.M | re.I)
    end = re.search(r'^END.*$', text[m.end():], re.M)
    body = '\n'.join('"%s"' % n for n in names)
    return text[:m.end()] + '\n' + body + '\nEND of input file\n' + '-' * 60 + '\n'


def read(p):
    return Path(p).read_text(errors='replace').replace('\r', '')


def shared():
    """Files no case changes: airfoils, blades, tower, controller tables."""
    s = RUNS / 'shared'
    if not (s / 'done').exists():
        tmp = RUNS / f'shared.{os.getpid()}'
        shutil.copytree(BASE / COMMON, tmp / COMMON)
        shutil.copy(PIN / COMMON / 'Cp_Ct_Cq.IEA15MW.txt', tmp / COMMON)
        shutil.copy(BASE / MONO / f'{MONO}_ElastoDyn_tower.dat', tmp)
        (tmp / 'done').write_text('')
        if s.exists(): shutil.rmtree(s)
        tmp.rename(s)
    return s


def make(name, tmax, wind, pitch=0., rpm=7.5, azimuth=0., yaw=0., dt=0.005, dt_out=0.05, tstart=0., beamdyn=False,
         waves=None, fst=None, ed=None, ad=None, srv=None, disc=None, hd=None, bd=None, sd=None, blade=None, adblade=None,
         ed_out=(), ad_out=(), bd_out=(), blout=None, subst=True, nodal=(), mdiv=None, tp_in_ed=False, guyan=None):
    """Write the case and return its .fst path. Dictionaries override single keywords in each module file."""
    with _LOCK: s = shared()
    d = RUNS / name
    if d.exists(): shutil.rmtree(d)
    d.mkdir(parents=True)
    q = lambda p: f'"{p}"'
    # main file
    t = read(BASE / MONO / f'{MONO}.fst')
    t = setv(t, 'TMax', tmax); t = setv(t, 'DT', dt); t = setv(t, 'DT_Out', dt_out); t = setv(t, 'TStart', tstart)
    t = setv(t, 'OutFileFmt', 2); t = setv(t, 'SttsTime', 60)
    t = setv(t, 'CompElast', 2 if beamdyn else 1)
    if not subst: t = setv(t, 'CompSub', 0); t = setv(t, 'CompHydro', 0)   # clamps the tower base
    for k, f in (('EDFile', 'ed.dat'), ('InflowFile', 'ifw.dat'), ('AeroFile', 'ad.dat'), ('ServoFile', 'srv.dat'), ('HydroFile', 'hd.dat'), ('SubFile', 'sd.dat')):
        t = setv(t, k, q(f))
    for i in (1, 2, 3): t = setv(t, f'BDBldFile({i})', q('bd.dat'))
    for k, v in (fst or {}).items(): t = setv(t, k, v)
    (d / 'case.fst').write_text(t)
    # structure
    t = read(BASE / MONO / f'{MONO}_ElastoDyn.dat')
    for i in (1, 2, 3):
        t = setv(t, f'BlPitch({i})', pitch); t = setv(t, f'BldFile{i}', q(blade or s / COMMON / f'{COMMON}_ElastoDyn_blade.dat'))
    t = setv(t, 'RotSpeed', rpm); t = setv(t, 'Azimuth', azimuth); t = setv(t, 'NacYaw', yaw)
    t = setv(t, 'TwrFile', q(s / f'{MONO}_ElastoDyn_tower.dat')); t = setv(t, 'SumPrint', 'True')
    if beamdyn:
        for k in ('FlapDOF1', 'FlapDOF2', 'EdgeDOF'): t = setv(t, k, 'False')
    if not subst:
        for k in ('PtfmSgDOF', 'PtfmSwDOF', 'PtfmHvDOF', 'PtfmRDOF', 'PtfmPDOF', 'PtfmYDOF'): t = setv(t, k, 'False')
    if tp_in_ed and subst:   # the 100 t transition piece moves here whole from SubDyn joint 19 (see below); PtfmYIner was already 1e8
        for k, v in (('PtfmMass', 100000.0), ('PtfmRIner', 1250000.0), ('PtfmPIner', 1250000.0), ('PtfmYIner', 102500000.0)): t = setv(t, k, v)
    for k, v in (ed or {}).items(): t = setv(t, k, v)
    (d / 'ed.dat').write_text(setoutlist(t, [*ED_OUT, *ed_out]))
    if beamdyn:
        t = read(BASE / COMMON / f'{COMMON}_BeamDyn.dat')
        t = setv(t, 'BldFile', q(s / COMMON / f'{COMMON}_BeamDyn_blade.dat'))
        for k, v in (bd or {}).items(): t = setv(t, k, v)
        (d / 'bd.dat').write_text(setoutlist(t, ['RootFxr', 'RootFyr', 'RootMxr', 'RootMyr', 'RootMzr', 'TipTDxr', 'TipTDyr', 'TipRDzr', *bd_out]))
    # wind
    t = read(BASE / COMMON / f'{COMMON}_InflowFile.dat')
    if 'u' in wind:
        t = setv(t, 'WindType', 1); t = setv(t, 'HWindSpeed', wind['u']); t = setv(t, 'PLexp', wind.get('shear', 0.0))
        t = setv(t, 'PropagationDir', wind.get('dir', 0.0))
    elif 'uni' in wind:
        (d / 'wind.wnd').write_text('! t(s) speed(m/s) dir(deg) vert(m/s) hshear vshear(power) linvshear gust(m/s)\n' + '\n'.join(' '.join('%.6g' % x for x in r) for r in wind['uni']) + '\n')
        t = setv(t, 'WindType', 2); t = setv(t, 'Filename_Uni', q('wind.wnd')); t = setv(t, 'RefLength', 241.94)
        t = setv(t, 'PropagationDir', wind.get('dir', 0.0))
    elif 'bts' in wind:
        t = setv(t, 'WindType', 3); t = setv(t, 'FileName_BTS', q(wind['bts'])); t = setv(t, 'PropagationDir', wind.get('dir', 0.0))
    (d / 'ifw.dat').write_text(setoutlist(t, ['Wind1VelX', 'Wind1VelY', 'Wind1VelZ']))
    # aerodynamics
    t = read(BASE / MONO / f'{MONO}_AeroDyn15.dat').replace('../' + COMMON + '/', str(s / COMMON) + '/')
    t = setv(t, 'BlOutNd', blout or f'6, 11, 16, 21, 25, 30, 35, 42, {TIP_NODE}')
    if adblade:
        for i in (1, 2, 3): t = setv(t, f'ADBlFile({i})', q(adblade))
    for k, v in (ad or {}).items(): t = setv(t, k, v)
    t = setoutlist(t, [*AD_OUT, *ad_out])
    if nodal:
        t += '====== Outputs for all blade stations\n 1 BldNd_BladesOut - blades\n "All" BldNd_BlOutNd - nodes\n OutList - list\n' + '\n'.join('"%s"' % n for n in nodal) + '\nEND of nodal list\n' + '-' * 60 + '\n'
    (d / 'ad.dat').write_text(t)
    # controller
    t = read(BASE / MONO / f'{MONO}_ServoDyn.dat')
    t = setv(t, 'DLL_FileName', q(ENV / 'lib/libdiscon.so')); t = setv(t, 'DLL_InFile', q('discon.in'))
    for k, v in (srv or {}).items(): t = setv(t, k, v)
    (d / 'srv.dat').write_text(setoutlist(t, ['GenPwr', 'GenTq']))
    t = read(PIN / MONO / f'{MONO}_DISCON.IN').replace('../' + COMMON + '/', str(s / COMMON) + '/')
    t = re.sub(r'^1(\s+! LoggingLevel)', r'0\1', t, flags=re.M)
    for k, v in (disc or {}).items():
        t, n = re.subn(r'^.*?(\s+!\s*' + re.escape(k) + r'\b)', lambda m: str(v) + m.group(1), t, count=1, flags=re.M)
        if n != 1: raise KeyError(k)
    (d / 'discon.in').write_text(t)
    # sea and foundation
    if subst:
        t = read(BASE / MONO / f'{MONO}_HydroDyn.dat')
        if waves: t = setv(t, 'WaveMod', 2); t = setv(t, 'WaveHs', waves['hs']); t = setv(t, 'WaveTp', waves['tp']); t = setv(t, 'WaveSeed(1)', waves['seed']); t = setv(t, 'WaveTMax', max(tmax, waves.get('tmax', 0)))
        else: t = setv(t, 'WaveMod', 0)
        t = setv(t, 'HDSum', 'False')
        for k, v in (hd or {}).items(): t = setv(t, k, v)
        if mdiv: t = re.sub(r'^(\s+1\s+1\s+2\s+1\s+1\s+)0\.5(\s)', lambda m: m[1] + str(mdiv) + m[2], t, count=1, flags=re.M)
        (d / 'hd.dat').write_text(t)
        t = read(BASE / MONO / f'{MONO}_SubDyn.dat')
        t = setv(t, 'Echo', 'False'); t = setv(t, 'SumPrint', 'False')
        for k, v in (sd or {}).items(): t = setv(t, k, v)
        if guyan:      # (row, column, value) in the 6x6 interface damping matrix; units N s/m or N m s/rad
            t = setv(t, 'GuyanDampMod', 2); L = t.splitlines(); i = next(k for k, l in enumerate(L) if 'GuyanDampSize' in l)
            v = L[i + guyan[0]].split(); v[guyan[1] - 1] = '%.4g' % guyan[2]; L[i + guyan[0]] = '  '.join(v); t = '\n'.join(L) + '\n'
        if tp_in_ed:   # the 100 t transition piece sits in ElastoDyn instead of SubDyn: same joint, same mass, better conditioned coupling
            t, n = re.subn(r'^(\s+19\s+)100000\.0(\s+)1250000\.0(\s+)1250000\.0(\s+)2500000\.0', r'\g<1>0.0\g<2>0.0\g<3>0.0\g<4>0.0', t, flags=re.M)
            if n != 1: raise KeyError('transition piece mass')
        m = re.search(r'^-+ SSOutList.*$', t, re.M)
        (d / 'sd.dat').write_text(t[:m.end()] + '\n' + '\n'.join('"%s"' % n for n in SD_OUT) + '\nEND of input file\n')
    return d / 'case.fst'


def run(fst, timeout=None, keep=False):
    """Run one case; return (ok, seconds, last lines)."""
    d = Path(fst).parent; t0 = time.time()
    env = dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1', LD_LIBRARY_PATH=str(ENV / 'lib'))
    with open(d / 'log.txt', 'w') as log:
        try: subprocess.run([str(ENV / 'bin/openfast'), 'case.fst'], cwd=d, stdout=log, stderr=subprocess.STDOUT, env=env, timeout=timeout)
        except subprocess.TimeoutExpired: log.write('\nTIMEOUT\n')
    txt = read(d / 'log.txt'); ok = 'terminated normally' in txt
    return ok, time.time() - t0, '' if ok else ' | '.join(l.strip() for l in txt.splitlines() if l.strip())[-700:]


def runall(cases, jobs=None, timeout=None):
    """cases: list of (name, kwargs for make). Runs them in parallel, longest first, and returns {name: ok}."""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    jobs = jobs or int(os.environ.get('OFAST_JOBS', os.cpu_count()))
    out = {}; cases = [(n, k, make(n, **k)) for n, k in cases]      # build all first, so a bad keyword fails at once
    def one(c): return c[0], run(c[2], timeout)
    with ThreadPoolExecutor(jobs) as ex:
        for f in as_completed([ex.submit(one, c) for c in sorted(cases, key=lambda c: -c[1]['tmax'])]):
            n, (ok, sec, msg) = f.result(); out[n] = ok
            print(f'{"ok  " if ok else "FAIL"} {n} {sec:.0f}s {msg}', flush=True)
    return out


def outb(path):
    """Read an OpenFAST binary output file: dict of channel name to array, with 'Time', and '_units'."""
    b = Path(path).read_bytes(); o = 0
    def take(fmt):
        nonlocal o
        v = struct.unpack_from('<' + fmt, b, o); o += struct.calcsize('<' + fmt); return v if len(v) > 1 else v[0]
    fid = take('h'); ln = take('h') if fid == 4 else 10
    n = take('i'); nt = take('i'); a = take('d'); c = take('d')
    if fid != 3:
        scl = np.frombuffer(b, '<f4', n, o).astype(float); o += 4 * n; off = np.frombuffer(b, '<f4', n, o).astype(float); o += 4 * n
    ld = take('i'); o += ld
    names = [b[o + i * ln:o + (i + 1) * ln].decode().strip() for i in range(n + 1)]; o += (n + 1) * ln
    units = [b[o + i * ln:o + (i + 1) * ln].decode().strip().strip('()') for i in range(n + 1)]; o += (n + 1) * ln
    if fid == 1:
        t = (np.frombuffer(b, '<i4', nt, o) - c) / a; o += 4 * nt
    else: t = a + c * np.arange(nt)
    if fid == 3: x = np.frombuffer(b, '<f8', nt * n, o).reshape(nt, n)
    else: x = (np.frombuffer(b, '<i2', nt * n, o).reshape(nt, n) - off) / scl
    r = {'Time': t, **{k: x[:, i] for i, k in enumerate(names[1:])}}
    r['_units'] = dict(zip(names, units))
    return r


def load(name):
    return outb(RUNS / name / 'case.outb')
