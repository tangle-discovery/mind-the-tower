# The maker's own pictures. python shot.py outdir '[["name","phone",{"u":"mainbearing","sec":2}], ...]' [query]
import sys, json, time, shutil; from pathlib import Path; from playwright.sync_api import sync_playwright
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); shots = json.loads(sys.argv[2]); q = sys.argv[3] if len(sys.argv) > 3 else 'q=2&scale=1'
page = (Path(__file__).parent / 'dist/index.html').resolve().as_uri() + '?still&' + q; exe = shutil.which('chromium') or 'chromium'
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=exe, args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
    for kind, w, h, d in (('phone', 390, 844, 1), ('large', 1440, 900, 1), ('small', 960, 600, 1), ('strip', 234, 500, 1)):
        todo = [s for s in shots if s[1] == kind]
        if not todo: continue
        c = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=d, has_touch=kind == 'phone', is_mobile=kind == 'phone', offline=True); t = c.new_page(); t.set_default_timeout(240000)
        t.on('pageerror', lambda e: print('ERROR', str(e)[:1500])); t.on('console', lambda m: print('LOG', m.text[:1800])); a = time.time(); t.goto(page); t.wait_for_function('window.__ready', timeout=240000); print(kind, 'open %.1f s' % (time.time() - a), t.evaluate('window.__ready'))
        for name, _, st in todo:
            a = time.time(); r = t.evaluate('o=>window.__shot(o)', st); t.wait_for_timeout(150); t.screenshot(path=out / f'{name}.jpg', type='jpeg', quality=88, timeout=240000); print(name, '%.1f s' % (time.time() - a), json.dumps(r)[:300], flush=True)
        c.close()
    b.close()
