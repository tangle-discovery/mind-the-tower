# Takes the maker's own pictures: python shot.py out phone|large [turn] -> the turn of the glass, or the whole sheet in strips of four screens
import sys, shutil; from pathlib import Path; from PIL import Image; from playwright.sync_api import sync_playwright
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); kind = sys.argv[2]; turn = 'turn' in sys.argv; w, h, d = (390, 844, 2) if kind == 'phone' else (1440, 900, 1)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=shutil.which('chromium') or 'chromium', args=['--no-sandbox']); c = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=d, has_touch=kind == 'phone', is_mobile=kind == 'phone', offline=True); t = c.new_page()
    t.on('pageerror', lambda e: print('ERROR', str(e)[:900])); t.on('console', lambda m: print('LOG', m.text[:400])); t.goto((Path(__file__).parent / 'dist/index.html').resolve().as_uri()); t.wait_for_function('window.__ready', timeout=30000)
    shots = []
    def snap(): p = out / f'_{len(shots)}.png'; t.screenshot(path=p); shots.append(Image.open(p).convert('RGB'))
    if turn:
        for v in (0, .2, .42, .5, .62, .85): t.evaluate(f'__back.pose({v})'); t.wait_for_timeout(120); snap()
    else:
        t.evaluate('__back.open(true)'); t.wait_for_timeout(500); H = t.evaluate('__back.el.scrollHeight'); print('sheet', H, 'px,', round(H / h, 1), 'screens')
        wide = t.evaluate("[...document.querySelectorAll('.back *')].filter(e=>e.getBoundingClientRect().right>innerWidth+2&&e.getBoundingClientRect().width>0).slice(0,8).map(e=>(e.className.baseVal??e.className)+' '+e.tagName+' '+e.textContent.slice(0,40))"); print('over the edge:', wide)
        y = 0
        while y < H - 10: t.evaluate(f'__back.at({y})'); t.wait_for_timeout(700 if y else 200); snap(); y += h
    n = 4 if kind == 'phone' else 2
    for i in range(0, len(shots), n):
        g = shots[i:i + n]; s = Image.new('RGB', (sum(x.width for x in g) + 16 * (len(g) - 1), g[0].height), (255, 0, 255)); x = 0
        for q in g: s.paste(q, (x, 0)); x += q.width + 16
        s.save(out / f"{kind}-{'turn' if turn else 'sheet'}-{i // n}.png")
    for p in out.glob('_*.png'): p.unlink()
    print(len(shots), 'pictures'); b.close()
