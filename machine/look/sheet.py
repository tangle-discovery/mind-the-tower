"""The contact sheet: every material on a small piece it would really be on, at true size, before the machine wears it.

    python machine/look/sheet.py 0            # sheet 0 to 10, eight materials each: writes build/look/sheet_0.npz
    blender -b -P machine/look/scene.py -- sheet 0
"""
import sys
from prep import *
from kit import *

def boss(): return cut(join(box(300, 210, 60, 10, True), lathe([(0, 0), (70, 0), (58, 26), (52, 110), (46, 116), (0, 116)], 96).translate((-50, 0, 40)), hull(*[(x, y, z) for x, z in ((20, 50), (120, 50), (20, 120)) for y in (-12, 12)]), torus(150, 26, 96).translate((-50, 0, 62))), cyl(50, 300, 0, n=64).translate((-50, 0, -5)), cyl(26, 200, 0, n=48).translate((105, 60, -5)))
def turned_ring(): return cut(lathe([(70, 0), (150, 0), (150, 24), (112, 24), (112, 30), (108, 34), (108, 90), (104, 94), (70, 94)], 128), at_all(cyl(16, 60, 0, n=32).translate((0, 0, -5)), polar(12, 131)))
def block(): return cut(box(300, 200, 70, 2, True), box(120, 60, 60, 1).translate((40, 30, 70)), cyl(30, 90, 0, n=48).translate((-90, -40, -5)))
def nuts(): return join(*[mv(stud(48, 30, 60), T(x, y, 30)) for x in (-75, 25, 125) for y in (-55, 50)], box(320, 220, 12, 2, True).translate((25, 0, 8)))
def tube(): return cable([(-160, -60, 24), (-60, 40, 26), (40, -40, 40), (150, 60, 90)], 38, 60)
def tubes(): return [cable([(-160, y, 14), (-60, y + 30, 16), (40, y - 25, 22), (160, y + 20, 50)], 22, 60) for y in (-70, -20, 30)]
def sheetm(): return join(box(310, 210, 5, .5, True), channel(300, 60, 40, 5).translate((0, 40, 35)))
def beads(): return [weld([(-140, y, 12), (140, y, 12)], 14) for y in (-50, 0, 50)]
def panel(): return hull(*[(x * (1 if z < 30 else .86), y * (1 if z < 30 else .8), z) for x in (-150, 150) for y in (-100, 100) for z in (0, 14, 44)])
def dome(): return lathe([(0, 0), (120, 0), (118, 40), (90, 82), (50, 104), (0, 112)], 96)
def tread(): return box(330, 230, 6, .5, True)
def sticker(): return plate(210, 300, 2, r=6).rotate((55, 0, 0)).translate((0, 90, 5))
def bulk(): return cyl(150, 80, 6, n=96)
def blob(): return hull(*[(s * 130 * math.cos(a), 80 * math.sin(a), z) for s, z in ((1, 0), (.95, 20), (.6, 42)) for a in np.arange(40) * pi / 20])
WHICH = {'cast': boss, 'paint': block, 'machined': turned_ring, 'ground': turned_ring, 'turned': turned_ring, 'bolt': nuts, 'cable': tubes, 'hose': tube, 'rope': tube, 'weld': beads, 'alu_tread': tread, 'paint_deck': tread, 'galvanised': sheetm, 'stainless': sheetm, 'steel_plate': sheetm, 'gelcoat': panel, 'label': sticker, 'data_plate': sticker, 'screen': sticker, 'lamp': bulk, 'copper': block, 'brass': turned_ring, 'bronze': turned_ring, 'grease': blob, 'oil': blob, 'glass': dome, 'polycarbonate': dome, 'porcelain': dome, 'rock': boss, 'cut': block}
def piece(m): return next((WHICH[k] for k in sorted(WHICH, key=len, reverse=True) if m.startswith(k)), block)()

if __name__ == '__main__':
    n = int(sys.argv[1]); extra = ['cut_iron', 'cut_steel', 'cut_copper', 'cut_bronze', 'cut_alu', 'cut_plastic']; allm = list(MATERIALS) + extra; pick = sys.argv[2].split(',') if len(sys.argv) > 2 else allm[n * 8:n * 8 + 8]; P = Pack()
    for i, m in enumerate(pick):
        p = piece(m)
        for s in p if isinstance(p, (list, tuple)) else [p]: q = s.to_mesh(); P.add(np.asarray(q.vert_properties)[:, :3], q.tri_verts, m, T((i % 4 - 1.5) * 400, (.5 - i // 4) * 330 + 40, 0) @ RZ(-14), m, 'sheet')
    print(P.save(ROOT / f'build/look/sheet_{n}.npz', view='sheet'), pick)
