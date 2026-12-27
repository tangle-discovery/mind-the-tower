"""One picture, one command. Builds what is not there yet, saws and packs the machine if anything changed, renders, writes the picture.

    . .venv/bin/activate       (python with requirements.txt; ./rebuild.sh makes this folder. Blender 4 or newer has to be on the path)
    python machine/look/shoot.py hero                          900 px, renders/hero.png
    python machine/look/shoot.py hero w=2400 s=128 t=16        the big one
    python machine/look/shoot.py all w=2400 s=128 t=16         every view of views.py, one after the other
    python machine/look/shoot.py hero w=480 s=2 clay=1         a quick look for the camera
  w width in px, s samples, t threads, out=renders/x.png, and every key of a view (lens=50 at=[13,-9,9])
  round=2 also leaves renders/round_2/<view>.webp, 900 px, quality 80
"""
import os, pathlib, subprocess, sys
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent.parent; sys.path.insert(0, str(HERE)); import views
def at_sea(kv):
    """whole: sea.py packs the machine and marches the clouds once, renders, and develops renders/whole.jpg"""
    me, env = str(HERE / 'sea.py'), {**os.environ, 'SHOP_QUEUE': ''}; pack = ROOT / 'build/look/whole.npz'; newest = max((f.stat().st_mtime for f in (ROOT / 'build/machine').glob('*.npz')), default=0)
    if not pack.exists() or pack.stat().st_mtime < newest: subprocess.run(['nice', '-n', '5', sys.executable, me], check=True, cwd=ROOT, env=env)
    subprocess.run(['nice', '-n', '5', 'blender', '-b', '-t', kv.get('t', '3'), '-P', me, '--', 'out=renders/work/whole.png', *[f'{k}={x}' for k, x in kv.items() if k not in ('out', 'round', 't', 'clay')]], check=True, cwd=ROOT, stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable, me, 'develop', 'renders/work/whole.png', kv.get('out', 'renders/whole.jpg')], check=True, cwd=ROOT, env=env)
    if 'round' in kv: small(ROOT / kv.get('out', 'renders/whole.jpg'), kv['round'], 'whole')
def small(src, n, v):
    from PIL import Image
    w = ROOT / f'renders/round_{n}/{v}.webp'; w.parent.mkdir(parents=True, exist_ok=True); i = Image.open(src).convert('RGB'); i.thumbnail((900, 1200), Image.LANCZOS); i.save(w, quality=80)
def main(a):
    kv = dict(x.split('=', 1) for x in a if '=' in x); names = [x for x in a if '=' not in x]; names = list(views.VIEWS) if names == ['all'] else names
    for v in names:
        if views.VIEWS.get(v, {}).get('by') == 'sea.py': at_sea(kv); continue
        # outside the builders' queue (machine/turn.py), as the lead allows: one view at a time and at nice 5
        subprocess.run(['nice', '-n', '5', sys.executable, str(HERE / 'prep.py'), '--if-old', v], check=True, cwd=ROOT, env={**os.environ, 'SHOP_QUEUE': ''})
        out = kv.get('out', f'renders/{v}.png'); arg = [f'{k}={x}' for k, x in kv.items() if k not in ('out', 'round')]
        p = subprocess.Popen(['nice', '-n', '5', 'blender', '-b', '-t', kv.get('t', '3'), '-P', str(HERE / 'scene.py'), '--', v, f'out={out}', *arg], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=ROOT)
        for l in p.stdout:
            if l.strip() and not l.startswith(('Fra:', 'Blender', 'Read')): print(l.rstrip(), flush=True)
        if p.wait(): sys.exit(f'{v}: Blender stopped with {p.returncode}')
        if 'round' in kv: small(ROOT / out, kv['round'], v)
if __name__ == '__main__': main(sys.argv[1:]) if len(sys.argv) > 1 else print(__doc__)
