"""One command makes one picture, from nothing:   python machine/look/shoot.py <view> w=2400 s=128 t=16
Views: hero, cutaway, exploded, whole, close_hub, close_bearing, close_gap, close_converter; `all` makes them all. (shoot.py has the other words.)

The pictures owed: what each shows, what is lifted off or sawn, where the camera stands and which light is on.

base: the frame the scene is built in (NAC: origin on the yaw axis at the tower's top, x downwind, z up). cam: the frame of `at`, `to`, `focus`, in metres.
drop / only / move / keep use rules: 'tower' (a subsystem), 'hub:spinner.*' (its parts by name), 'mat:lamp', 'group:cover_top', 'any:.*rail.*'.
cuts: half (everything on one side of a plane goes), box, wedge (a sector round z of its frame); keep: what a draughtsman never saws, bolts, balls, rollers.
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
INSIDE = ['hub', 'main_bearing', 'gen_rotor', 'stator', 'bedplate', 'electrical', 'cooling', 'services', 'access', 'cover']
UNCUT = ['mat:bolt_.*', 'any:(?!.*_numbers).*(roller|ball|bolt|stud|nut|screw|washer).*']
HALL = ['blade', 'tower', 'foundation', 'vessel']

STUBS = [dict(kind='half', frame=f'PITCH{i}', axis='z', side=1, at=9000, subs=['blade']) for i in range(3)]      # the blades sawn off five metres out: 117 metres do not go through the hall's door

APART = [('group:spinner', (-31, 0, 0)), ('hub', (-21, 0, 0)), ('blade', (-21, 0, 0)), ('main_bearing', (-17, 0, 0)), ('gen_rotor', (-10.5, 0, 0)), ('stator', (-4.5, 0, 0)), ('tower', (0, 0, -4)), ('group:cover_top', (15, 0, 6.4)), ('cover', (15, 0, -7.5)), ('cooling', (15, 0, 0)),
         ('bedplate', (0, 0, 0)), ('any:.*', (15, 0, 0))]          # the machine pulled apart along its shaft, metres: spinner, hub, shaft and bearings, drum, stator, bedplate on the tower's top, the floors with the machines, the cover above and below

def sheet(n): return dict(file=f'build/look/sheet_{n}.npz', out=f'renders/work/sheet_{n}.png', set='bench', at=(.1, -1.75, 1.72), to=(0., .03, .02), lens=53, w=900, ratio=1.72, s=48)

VIEWS = {
 'hero': dict(fine=0, subs=INSIDE, set='hall', move=[('group:cover_top', (9, 21.5, -6.2)), ('cooling', (9, 21.5, -6.2), (-9, -9, 9.9), (19, 9, 19))], drop=['access:.*(grating_clip).*'], stack=[('access:deck_grating', (2.9, -5, 4), (9.5, 0, 5), (15.2, -7.6, -2.55), (0, 0, .036))],
              also=[(['cover', 'gen_rotor', 'cooling'], (-21, 27, 0), 0)], also_drop=['cover:.*(letter|number|words|text).*', 'cooling:(?!cooler|fin).*'], at=(15.2, -10.6, 11.4), to=(-1.5, .9, 3.4), lens=35, fstop=8, ratio=1.5, s=48),
 'cutaway': dict(fine=0, subs=INSIDE + ['tower', 'blade'], set='hall', key='cut', stand=False, floor=-6.4, rim=.018, cuts=[{**STUBS[0], 'at': 22000}, *STUBS[1:]] + [dict(kind='half', frame='NAC', axis='y', side=-1, at=0, keep=UNCUT), dict(kind='half', frame='NAC', axis='z', side=-1, at=-6000, subs=['tower'])], at=(-6.5, -34, 7.2), to=(-3.3, 0, 4.4), lens=44, ratio=1.7, s=48),
 'exploded': dict(fine=0, subs=INSIDE + ['blade', 'tower'], set='plain', floor=-13., rim=.02, least=45, apart=APART, move=[('cooling', (0, 0, 6.4), (-9, -9, 9.9), (19, 9, 19))], level=['hub', 'blade', 'main_bearing', 'gen_rotor', 'stator'], cuts=[{**c, 'at': 7600} for c in STUBS] + [dict(kind='half', frame='NAC', axis='z', side=-1, at=-5000, subs=['tower'])], at=(-104, -228, 67), to=(-11.5, 0, 6.2), lens=118, ratio=16 / 7, s=48),
 'whole': dict(by='sea.py'),          # the machine at sea has its own photographer: camera, waves and sky stand in sea.py
 'close_bearing': dict(subs=['hub', 'main_bearing', 'gen_rotor', 'stator', 'bedplate'], set='hall', key='cut', cam='SHAFTZ', cuts=[dict(kind='half', frame='SHAFTZ', axis='y', side=1, at=0, keep=UNCUT)], at=(3.6, 4.4, -4.6), to=(1.55, 0, -6.5), lens=50, fstop=4, ratio=1.5),
 'close_gap': dict(subs=['gen_rotor', 'stator', 'main_bearing', 'bedplate'], set='hall', key='cut', cam='SHAFTZ', cuts=[dict(kind='wedge', frame='SHAFTZ', deg=(18, 62), z=(-9000, -6700), subs=['gen_rotor', 'stator'], keep=['mat:bolt_.*'])], at=(4.02, 3.92, -8.02), to=(3.84, 3.20, -6.72), focus=(3.88, 3.26, -6.7), lens=50, fstop=9, ratio=1.5),
 'close_converter': dict(subs=INSIDE + ['tower'], drop=['group:cover_top'], stack=[('cooling', (-9, -9, 9.9), (19, 9, 19), None, None)], set='hall', key='room', at=(9.35, -1.0, 2.5), to=(3.4, -3.7, 1.95), lens=30, fstop=5.6, ratio=1.5),
 'close_hub': dict(subs=['hub', 'main_bearing', 'gen_rotor', 'stator'], drop=['group:spinner'], stack=[('hub:(pitch_stiffener_plate|blade_manhole.*|pitch_scale.*)', (-30, -30, -30), (0, -1.5, 5.6), None, None), ('hub:pitch_stud_cap', (-30, -30, 4.1), (0, -1.5, 5.9), None, None)], set='hall', cam='HUB', near=0, at=(-5.6, -8.6, -.2), to=(-.1, -1.5, -.75), lens=35, fstop=5.6, ratio=1.5),
}

# The same material name in other company. A bead of weld is painted with the plate it holds
SWAP = {('tower', 'weld'): 'weld_tower', ('cover', 'weld'): 'weld_grey', ('access', 'weld'): 'weld_grey', ('foundation', 'weld'): 'weld_yellow', ('gen_rotor', 'weld'): 'weld_white', ('stator', 'weld'): 'weld_grey', ('hub', 'weld'): 'weld_white', ('vessel', 'weld'): 'weld_grey'}
# by name, where the builders' one white covers what a yard would have painted, zinced or left bare. First rule that fits wins
HUES = [('hub:hub_(casting|foundry_mark)', ('cast_paint_white',), 'cast_paint_hub'), ('hub:pitch_stud_cap', ('plastic_white',), 'cap_grey'), ('hub:(pitch_bearing_stud|pitch_stud_.*)', ('bolt_zinc',), 'bolt_black'), ('main_bearing:(outer_ring|inner_ring|preload_ring|front_seal_sleeve|rear_seal_sleeve).*', ('ground',), 'turned'), ('blade:blade_(stud|nut).*', ('bolt_zinc', 'turned'), 'bolt_black'),
        ('electrical:.*(cabinet|door|panel|cover|roof|wall|frame|housing).*', ('paint_white',), 'cabinet'), ('services:.*(cabinet|door|box).*', ('paint_white',), 'cabinet'), ('access:(floor_joist|floor_cantilever|deck_beam|deck_wall_channel|deck_edge_channel|bedplate_bracket.*)', ('paint_grey',), 'steel_primed')]
def swap(sub, name, mat):
    import re
    for r, old, new in HUES:
        a, _, b = r.partition(':')
        if a == sub and mat in old and re.fullmatch(b, name): return new
    return SWAP.get((sub, mat), mat)

def get(name):
    if name.startswith('sheet'): return sheet(int(name[5:] or 0))
    return dict(VIEWS[name])
