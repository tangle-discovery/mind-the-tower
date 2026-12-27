#!/usr/bin/env python3
"""Weigh the machine from its solids: volume of every closed solid times the density of its material.
  python machine/weigh.py             weighs everything in build/machine/*.npz (python machine/assemble.py --no-check builds it), writes machine/WEIGHT.md and build/machine/weight.json
Three things a solid cannot tell, and what is done about each:
  1. A painted surface does not say what is under it. Names that begin with paint_, cast_paint_, primer_ count as the metal below: steel, or cast iron where IRON says so.
  2. Some things are drawn as a full block and are hollow or mixed in truth (a cabinet, a motor, a bottle). FULL gives them a mean density. Every one of those is assumed.
  3. Paint and gelcoat are drawn thicker than they are, so that they can be seen. COAT gives the real thickness over the drawn one.
Kinds of number: published = printed in a source we opened; handbook = common value from memory, not looked up here, good to about 3 percent; assumed = a guess, with the reason."""
import csv, json, pathlib, re, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; OUT = ROOT / 'build' / 'machine'; sys.path.insert(0, str(HERE))
import layout
S = layout.S; REF = 'reference/iea15.json, material table of the reference machine'
D = {}                                                                                  # material -> (kg/m3, kind, where from)
def den(rho, kind, src, *names):
    for n in names: D[n] = (rho, kind, src)
den(7850, 'published', REF + ', steel_drive', 'machined', 'ground', 'turned', 'steel_plate', 'steel_hot', 'steel_worn', 'galvanised', 'bolt_black', 'bolt_zinc', 'weld', 'rust', 'primer_red', 'paint_white', 'paint_tower', 'paint_grey', 'paint_dark', 'paint_yellow', 'paint_orange', 'paint_red', 'paint_blue', 'paint_green', 'paint_deck', 'marking_red', 'marking_white', 'antifouling', 'data_plate')
den(7200, 'published', REF + ', cast_iron', 'cast_paint_white', 'cast_paint_grey', 'cast_raw')
den(7900, 'handbook', 'stainless 1.4404', 'stainless'); den(2700, 'handbook', 'aluminium', 'aluminium', 'alu_fin', 'alu_tread', 'foil'); den(8900, 'handbook', 'copper', 'copper', 'copper_enamel', 'copper_tinned', 'busbar_red'); den(8500, 'handbook', 'brass', 'brass'); den(8800, 'handbook', 'tin bronze', 'bronze')
den(7650, 'handbook', 'silicon steel sheet', 'lamination'); den(7600, 'handbook', 'sintered NdFeB, 7500 to 7600', 'magnet'); den(1900, 'handbook', 'mica glass tape in resin', 'mica_tape'); den(1150, 'published', REF + ', resin', 'resin'); den(2400, 'handbook', 'porcelain', 'porcelain'); den(1200, 'handbook', 'silicone rubber', 'silicone_grey')
den(1940, 'published', REF + ', glass_uni, glass_biax, glass_triax', 'laminate'); den(1220, 'published', REF + ', CarbonUD. Pultruded plank is nearer 1550 to 1600; the reference value is kept so that like stands beside like', 'carbon'); den(130, 'published', REF + ', medium_density_foam', 'foam_core'); den(150, 'handbook', 'end grain balsa', 'balsa'); den(1100, 'published', REF + ', adhesive', 'adhesive'); den(1235, 'published', REF + ', Gelcoat', 'gelcoat', 'gelcoat_red'); den(1200, 'assumed', 'polyurethane shell', 'edge_tape')
den(1200, 'handbook', 'rubber', 'rubber'); den(1400, 'assumed', 'hose, rubber on steel wire', 'hose_black', 'hose_braided'); den(1200, 'handbook', 'plastics 1000 to 1400', 'plastic_black', 'plastic_white', 'plastic_grey', 'plastic_red', 'plastic_yellow', 'plastic_blue', 'polycarbonate', 'screen', 'lamp', 'lamp_red', 'lamp_green', 'label_white', 'label_yellow'); den(2500, 'handbook', 'glass', 'glass')
den(2400, 'assumed', 'copper cable with its jacket over the drawn outside diameter', 'cable_black', 'cable_red', 'cable_orange', 'cable_earth'); den(1900, 'assumed', 'control cable, copper and plastic', 'cable_grey', 'cable_blue')
den(60, 'assumed', 'mineral wool and closed cell foam, 40 to 100', 'insulation'); den(300, 'assumed', 'pleated paper in a frame', 'filter_paper'); den(920, 'handbook', 'oil and grease', 'grease', 'oil'); den(1000, 'assumed', 'rope and strap', 'rope', 'canvas'); den(600, 'handbook', 'timber', 'wood'); den(2650, 'handbook', 'granite', 'rock'); den(2000, 'handbook', 'wet sand', 'sand'); den(1100, 'assumed', 'weed and mussels, in air', 'marine_growth'); den(2750, 'handbook', 'Al-Zn-In anode metal; the material name says zinc, offshore anodes are aluminium', 'zinc_anode')
IRON = r'^(bedplate_casting|nose|main_shaft|hub_casting|hub_shell|hub_body)$'               # drawn with a machined skin, but cast: iron
COAT = [('tower', r'_coat$', 1500, .25, 'paint 0.35 mm, drawn 1.2 to 1.4'), ('*', r'(top_?coat|_coat(_|$)|^gelcoat)', None, None, 'counted as drawn')]
FULL = [  # subsystem, name, mean density, what it stands for. All assumed.
  ('*', r'(motor|gear_motor)$|motor_(housing|frame)$|^(hoist|drive|fan|pump|crane_travel|davit_winch)_motor', 5000, 'motor: iron, copper and air'), ('*', r'(gearbox|traction_hoist)$', 5000, 'gears in a housing with oil'),
  ('tower', r'^hv_switchgear_bay$', 1100, 'gas insulated 66 kV bay, about 1.4 t'), ('tower', r'^(tower_controller|low_voltage_board|network_cabinet)$', 350, 'electric cabinet, about 250 kg'), ('tower', r'^battery_cabinet$', 1200, 'lead batteries on shelves'), ('tower', r'^(dehumidifier|rescue_box)$', 280, 'sheet box with contents'), ('tower', r'^gas_tank$', 700, 'thin vessel with gas'), ('tower', r'^cabinet_plinth$|_plinth$', 900, 'folded frame'), ('tower', r'^oil_damper_body$', 4500, 'cylinder with oil'), ('tower', r'^pump_tank$', 1300, 'oil in sheet'), ('tower', r'^(lamp_body|lamp_diffuser|emergency_lamp|call_box|junction_box|control_splice_box)$', 500, 'hollow box'), ('*', r'extinguisher(_bottle)?$', 1600, 'bottle with powder'), ('tower', r'^lift_(floor|roof)$', 900, 'sandwich plate'),
  ('cooling', r'^(air_box|air_unit)_(panel|lid|floor|front|door)$', 420, 'two skins of 1 mm sheet with wool between'), ('cooling', r'^silencer_pod$', 200, 'perforated sheet with wool'), ('cooling', r'^(fill_tank)$', 150, 'empty plastic tank'), ('electrical', r'(_vessel|_chamber|chamber_link_tube)$', 900, 'cast shell, conductor and gas'), ('electrical', r'^(dc_link|filter)_capacitor$', 1300, 'film in resin'), ('electrical', r'^conservator$', 1100, 'thin tank, ester inside'), ('electrical', r'^roof_fan_housing$', 700, 'sheet box'), ('electrical', r'^(breaker_drive_housing|disconnector_drive|auxiliary_drive)$', 1800, 'spring drive in a box'), ('electrical', r'^battery_block_12v$', 2300, 'lead acid'), ('electrical', r'^voltage_transformer$', 2500, 'coil in resin and shell'), ('electrical', r'^cabinet_plinth$', 1500, 'folded frame'),
  ('services', r'^fire_gas_bottle$', 1400, 'steel bottle with gas at 300 bar'), ('services', r'^(waste_oil_drum|grease_barrel|oil_canister)$', 950, 'full drum'), ('services', r'^(oil_store_cabinet|air_receiver|network_unit|network_cabinet|first_aid_box|fire_control_panel|intercom_case|main_switch|servo_drive_case|hydraulic_junction_box)$', 500, 'sheet box or thin vessel with contents'), ('services', r'^(transport_case|spare_part_carton|spare_filter_box)$', 300, 'case with contents'), ('services', r'^accumulator_shell$', 4000, 'bottle with bladder and oil'), ('services', r'^flexible_air_duct$', 40, 'foil hose'),
  ('access', r'^(lamp_housing|emergency_lamp|lamp_junction_box|hoist_control_box)$', 600, 'hollow box'), ('stator', r'^(bay_lamp|probe_box)$', 500, 'hollow box'), ('bedplate', r'(lamp_body|terminal_box|feed_box)$', 700, 'hollow box'), ('main_bearing', r'(lamp_body|junction_box|lamp_glass)$', 500, 'hollow box'), ('cover', r'(_box|_lamp_body|light(_base)?|camera)$', 700, 'hollow box'),
  ('foundation', r'^(rescue_box|life_ring|extinguisher_box|measuring_box|inner_lamp_body|inner_junction_box|fog_horn_emitter|deck_lamp_head|landing_flood_light)$', 300, 'hollow box or foam'), ('foundation', r'^(battery_box|davit_power_unit)$', 1300, 'box with contents'), ('foundation', r'^davit_(column|jib|jib_end|slew_gear_motor|winch_drum)$', 2500, 'drawn full, a welded box in truth')]
ZONE = [  # what a kind belongs to, in the words of the report's table 5-1; first match wins
  ('vessel', '.*', 'ship'), ('foundation', r'^(sea_bed|scour|soil_plug|cable_mattress|marine_growth|growth_|mussel|tool_container|array_cable)', 'sea bed, growth, gear on loan'), ('foundation', '.*', 'monopile and transition piece'), ('tower', '.*', 'tower'), ('blade', '.*', 'blades'), ('hub', '.*', 'hub'),
  ('main_bearing', r'^nose', 'turret nose'), ('main_bearing', r'^(main_shaft|shaft_|locking_disc|rotor_)', 'main shaft'), ('main_bearing', '.*', 'main bearings'), ('gen_rotor', '.*', 'generator rotor'), ('stator', '.*', 'generator stator'), ('bedplate', r'^(yaw_|drive_|caliper|race_|tower_stud|stud_sleeve|lubricat|spent_grease|disc_|brake_)', 'yaw system'), ('bedplate', r'^bedplate_', 'bedplate'), ('*', '.*', 'cover, floors, electrics, cooling, stores')]
OUTSIDE = ('sea bed, growth, gear on loan', 'ship'); T51 = 'NREL/TP-5000-75698, table 5-1, page 26'; WB = 'the reference workbook, commit 28ae083, in reference/iea15.json'
PUB = {'yaw system': (100.0, T51, 28.1875), 'turret nose': (11.394, T51, 10.8757), 'generator stator': (226.629, T51, 238.49), 'generator rotor': (144.963, T51, 130.349), 'main shaft': (15.734, T51, 15.734), 'hub': (190.0, T51, 69.006), 'bedplate': (74.275, T51 + ': 70.329 and its flange 3.946', 42.2743), 'main bearings': (7.894, T51 + ': 2.230 and 5.664', 61.5713), 'cover, floors, electrics, cooling, stores': (50.0, T51 + ', "Misc. equipment"', 9.38178 + 48.672 + 20.556 + 30.635 + 11.9839), 'blades': (195.75, 'the same report, 65.25 t a blade, page 8', 203.763), 'tower': (860.0, 'the same report, page 5, with 7 percent for fittings', 853.463), 'monopile and transition piece': (1318.0, 'the same report, page 5, with 100 t for the transition piece', 1309.95)}
_hit = {}
def hit(sub, name, rows):
    k = (id(rows), sub, name)
    if k not in _hit: _hit[k] = next((r for r in rows if r[0] in ('*', sub) and re.search(r[1], name)), None)
    return _hit[k]
def density(sub, name, mat):
    """mean density for this kind: kg/m3, kind of number, reason"""
    c = hit(sub, name, COAT)
    if c and c[2] and mat.startswith('paint'): return c[2] * c[3], 'assumed', c[4]
    f = hit(sub, name, FULL)
    if f: return f[2], 'assumed', f[3]
    if re.search(IRON, name): return D['cast_raw']
    if c and re.search(r'^(cast_)?(paint|primer)', mat): return 1500, 'handbook', 'dry paint, thickness as drawn'
    return D[mat]
def weigh():
    """every part of every subsystem: volume and centre from its triangles, mass, place in the world"""
    rows = []
    for n in [x for x in layout.CREW if (OUT / f'{x}.npz').exists()]:
        d = np.load(OUT / f'{n}.npz'); V, F, AT = d['V'].astype(float), d['F'], d['AT']
        for k, name in enumerate(d['names']):
            v = V[d['voff'][k]:d['voff'][k + 1]]; o = v.mean(0); t = (v - o)[F[d['foff'][k]:d['foff'][k + 1]]]; six = np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])); vol = six.sum() / 6; c = (six[:, None] * t.sum(1)).sum(0) / 24 / vol + o; at = AT[d['aoff'][k]:d['aoff'][k + 1]]
            rho, kind, src = density(n, str(name), str(d['mats'][k])); one = abs(vol) * 1e-9 * rho; W = np.einsum('aij,j->ai', at[:, :3, :3], c) + at[:, :3, 3]; z = hit(n, str(name), ZONE)[2]
            rows.append(dict(sub=n, part=str(name), k=k, count=len(at), mat=str(d['mats'][k]), rho=rho, rho_kind=kind, rho_from=src, kg=one, sum_kg=one * len(at), at=W.mean(0), zone=z, why=str(d['why'][k]), how=str(d['how'][k])))
    return rows
LISTS = [('nacelle', 'main_shaft', 'main_bearing', ['main_shaft']), ('nacelle', 'nose', 'main_bearing', ['nose']), ('nacelle', 'bedplate', 'bedplate', ['bedplate_casting']), ('nacelle', 'rotor_rim', 'gen_rotor', ['rotor_rim', 'rim_axial_rib', 'rim_ring_rib', 'rim_cooling_fin']), ('nacelle', 'magnet_row', 'gen_rotor', ['magnet_block']), ('nacelle', 'stator_core', 'stator', ['lamination_packet']), ('nacelle', 'yaw_inner_ring', 'bedplate', ['yaw_inner_ring']), ('nacelle', 'yaw_outer_ring', 'bedplate', ['yaw_outer_ring']), ('rotor', 'hub', 'hub', ['hub_casting']), ('support', 'tower_section_', 'tower', ['tower_can']), ('support', 'pile_shell', 'foundation', ['pile_can']), ('support', 'tp_shell', 'foundation', ['tp_can']), ('support', 'sway_damper_block', 'tower', ['damper_plate'])]
def lists(rows):
    """the same parts in the designers' own lists, which come from other drawings and other code: the second method"""
    L = ['\n## Second method: the same part in the designers\' own lists\n\nThe lists in `cad/*/parts.csv` come from other drawings, made with other code (exact solids in a CAD kernel). The main dimensions are the same, so this checks the volumes and the densities, not the design. Same part, two ways:\n\n| Part | From these solids, t | Designer\'s list, t | Ratio |\n|---|---|---|---|']
    for area, a, sub, b in LISTS:
        x = sum(float(q['qty']) * float(q['mass_kg']) for q in csv.DictReader(open(ROOT / f'cad/{area}/parts.csv')) if q['id'] == a or (a.endswith('_') and re.fullmatch(a + r'\d+', q['id']))) / 1000; y = sum(r['sum_kg'] for r in rows if r['sub'] == sub and r['part'] in b) / 1000
        if x and y: L.append(f'| {a.strip("_").replace("_", " ")} | {y:.1f} | {x:.1f} | {y / x:.2f} |')
    return L
def tower_split(rows):
    """where the tower's extra tonnes go: shell for the gust, shell for the ring welds, flanges, damper, the rest. Published shell and the cure from analysis/edge/shell_cure.json, our walls and their reason from cad/support/structure.json"""
    c = json.loads((ROOT / 'analysis/edge/shell_cure.json').read_text()); st = [x for x in json.loads((ROOT / 'cad/support/structure.json').read_text())['corrected']['stations'] if x['z0'] >= 15]; x = lambda p: sum(r['sum_kg'] for r in rows if r['sub'] == 'tower' and re.search(p, r['part'])) / 1000
    shell, fl, damper, own = x(r'^tower_can$'), x(r'^(flange_|tower_top_flange|joint_stud)'), x(r'^(damper_|rod_|stop_|oil_damper|pivot)'), x('.'); return dict(own=own, shell=shell, more_shell=shell - c['shell_above_15m_t'], cure=c['cure_in_whole_rings_t'], bare=c['cure_without_safety_factors_t'], weld_rings=sum(q['why'] == 'weld life' for q in st), rings=len(st), flanges=fl, damper=damper, rest=own - shell - fl - damper)
def verdict(t, rows):
    """what the weighing says about the reference. The proof that a light part fails is never the weight: it is the file named beside it"""
    o = lambda z: f'{t[z]:,.0f} t'; u = [q for q in csv.reader(open(ROOT / 'analysis/edge/sizes.csv'))]; g = float(next(q for q in u if q[0].startswith('Tower shell') and 'published' in q[1] and 'same' in q[1])[u[0].index('242 m')]); s = tower_split(rows); h = lambda p: sum(r['sum_kg'] for r in rows if r['sub'] == 'hub' and re.search(p, r['part'])) / 1000
    HUB = [('casting', r'^hub_(casting|land_)', 'in the 190, without its own number. The workbook has 21.4 t for the same shell'), ('pitch bearings, three', r'^pitch_(bearing_(inner|outer)|roller|cage|seal|bearing_seal)', 'in the 190 as part of "pitch system", from a regression'), ('pitch drives, twelve', r'^pitch_(gearbox|motor|pinion|brake)', 'the same regression'), ('stiffener plates under the blades', r'^pitch_stiffener', 'not named'), ('studs, screws and nuts', r'(_stud|_bolt|_screw|_nut|_washer)(_|$)', 'not named'), ('brackets that hold the drives', r'^drive_bracket', 'not named'), ('spinner', r'^spinner', 'not named; the workbook has 47.6 t for pitch system and spinner together')]
    left = [r for r in rows if r['sub'] == 'hub']; hub = []
    for word, pat, says in sorted(HUB, key=lambda x: 'studs' not in x[0]): hub.append((word, sum(r['sum_kg'] for r in left if re.search(pat, r['part'])) / 1000, says)); left = [r for r in left if not re.search(pat, r['part'])]
    hub.sort(key=lambda x: -x[1]); hub.append(('cabinets, platforms, slip ring, cables, grease', sum(r['sum_kg'] for r in left) / 1000, 'not named')); named = sum(x[1] for x in hub if x[2].startswith('not named')); cast = next(x[1] for x in hub if x[0] == 'casting')
    return f"""## Is the reference too light?

Before anything was drawn we wrote: "Turning masses into real parts finds at least one place where the reference is too light." **It came true: one place beyond doubt, the bedplate. One by a small margin, the tower. One is a misprint in a table, the main bearings.** Heavier in our drawing proves nothing by itself, so a place counts only when a calculation on file shows that the published part cannot do its job.

| Place | Ours | Report | What is wrong with the light one | Where |
|---|---|---|---|---|
| Bedplate | {o('bedplate')} | 74 t, its workbook 42 t | the published tube goes oval: 250 to 500 MPa at rest, without wind, where the report allows 200. It was loaded with the reference's own machine | `analysis/nacelle/bedplate_mass.md`, `faults.md` F35 |
| Tower | {o('tower')} | 860 t | in a gust that turns, the published tower is over its limit at its thinnest ring, 119 m up: {g:.1f} times with the usual safety factors, {g / 1.35 / 1.1:.1f} without any | `analysis/edge/sizes.csv`, `analysis/edge/shell_cure.csv` |
| Main bearings | {o('main bearings')} | 7.9 t | the printed table is too light; the workbook of the same machine has 61.6 t | table 5-1, page 26, against `reference/iea15.json` |

**The tower needs far less than ours carries.** Curing that ring and the ones beside it takes 100 to 150 t of steel ({s['cure']} t in our own sum, {s['bare']} t if no safety factor is asked), not the {s['own'] - 860:.0f} t by which ours is heavier. The other {s['own'] - 860 - s['cure']:.0f} t: about {s['more_shell'] - s['cure']:.0f} t of thicker shell, because {s['weld_rings']} of the {s['rings']} rings are as thick as the life of their ring welds asks in our own sum; {s['flanges']:.0f} t of flanges and studs, {s['damper']:.0f} t of sway damper and {s['rest']:.0f} t of decks, cables, lift and cabinets, less the 56 t (7 percent) that the report allows for all fittings.

**The hub, {o('hub') if 'hub' in t else 'not drawn yet'} against 190 t, part by part.** The report prints one number without a split; it says only that the shell was sized for an emergency stop and that the pitch system comes from a regression (pages 25 and 26).

| In our hub | Tonnes | In the report's 190 t |
|---|---|---|
{chr(10).join(f'| {a} | {b:.1f} | {c} |' for a, b, c in hub)}

So {named:.0f} t of ours have no name in the report, and that is most of the {t.get('hub', 0) - 190:.0f} t between us. For the rest there is nothing to set beside them: one of the authors has since written that table 5-1 "should not be considered at all" (issue 74 of the repository, `knowledge/first.md`), and the number that stayed, 69 t in the workbook, is lighter still.

**A place this table cannot show, because the report does not split its hub.** The workbook's hub shell weighs 21.4 t. By the rotor engineer's calculation it carries about a third of the bending that the worst gust puts on one blade root, even if its iron shared the load perfectly; the lightest shell that held weighs 111 t (`analysis/rotor/hub_mass.md`). Ours is {cast:.0f} t from the solids.

Heavier here, but not shown to fail there: the turret nose ({o('turret nose')} against 11 t) and the main shaft ({o('main shaft')} against 16 t) follow from bearings of 3.4 m that we chose. The pile ({o('monopile and transition piece')} against 1,318 t) is thicker for weld life in our sums. Blades ({o('blades')} against 196 t) carry root steel, glue and lightning gear that the beam table does not list. "Misc. equipment" of 50 t in the report is a lump; its workbook adds up to 121 t, we have {o('cover, floors, electrics, cooling, stores')}.

And the other way round: the report gives more than we needed to the generator stator (227 t, ours {o('generator stator')}) and to the yaw system (100 t, ours {o('yaw system')}).

Not weighed: oil and ester inside tanks, water in pipes, paint thinner than a drawn skin.
"""
def report(rows):
    tot = {}; [tot.__setitem__(r['zone'], tot.get(r['zone'], 0) + r['sum_kg'] / 1000) for r in rows]; sub = {}; [sub.__setitem__(r['sub'], sub.get(r['sub'], 0) + r['sum_kg'] / 1000) for r in rows if r['zone'] not in OUTSIDE]; guess = {}; [guess.__setitem__(r['zone'], guess.get(r['zone'], 0) + r['sum_kg'] / 1000) for r in rows if r['rho_kind'] == 'assumed']
    def com(zs): q = [r for r in rows if r['zone'] in zs]; m = sum(r['sum_kg'] for r in q); return m / 1000, (sum(r['sum_kg'] * r['at'] for r in q) / m - [0, 0, layout.TOWER_TOP]) / 1000
    above = ['turret nose', 'main shaft', 'main bearings', 'generator rotor', 'generator stator', 'bedplate', 'cover, floors, electrics, cooling, stores', 'yaw system']; have = [z for z in above if z in tot]; L = []
    w = L.append; k3 = S ** 3
    w('# What the machine weighs, from its solids\n'); w(f'Made by `python machine/weigh.py`; do not edit. Rotor {layout.DIAL["rotor_diameter_m"]:.0f} m. Volume of every closed solid times a density a material. Every number below is computed, the densities are listed at the end with their kind.\n')
    w('| Part of the machine | Ours, t | of that on a guessed density, t | Report 2020, t | Ours over report | Workbook of the reference, t | Where the report says it |\n|---|---|---|---|---|---|---|')
    for z, (p, src, wb) in PUB.items():
        if z in tot: w(f'| {z} | {tot[z]:.1f} | {guess.get(z, 0):.1f} | {p * k3:.1f} | {tot[z] / p / k3:.2f} | {wb * k3:.1f} | {src} |')
        else: w(f'| {z} | not drawn yet | | {p * k3:.1f} | | {wb * k3:.1f} | {src} |')
    if abs(S - 1) > 1e-3: w(f'\nPublished masses are carried to this size with the cube of the diameter.')
    m, c = com(have); pm = sum(PUB[z][0] for z in have) * k3; w(f'\n**Nacelle with yaw system, without hub and blades: {m:.0f} t, centre {-c[0]:.2f} m upwind of the tower axis, {c[1]:+.2f} m to the left looking downwind, {c[2]:.2f} m over the tower top.** Table 5-1 prints {630.888 * k3:.0f} t at 3.95 m and 3.35 m ("Nacelle total minus hub").')
    ro = [z for z in ('blades', 'hub', 'main shaft', 'generator rotor') if z in tot]; m, c = com(ro); w(f'\n**What turns ({", ".join(ro)}): {m:.0f} t, centre {-c[0]:.2f} m upwind, {c[2]:.2f} m over the tower top**, blades unbent, one up.')
    if 'hub' in tot and 'blades' in tot: m, c = com(['blades', 'hub']); w(f'\n**Hub and blades: {m:.0f} t, centre {-c[0]:.2f} m upwind, {c[2]:.2f} m over the tower top.**'); m, c = com(['blades', 'hub'] + have); w(f'\n**Everything on the tower: {m:.0f} t, centre {-c[0]:.2f} m upwind, {c[2]:.2f} m over the tower top.** The report prints 1,017 t (page 5); its workbook 946 t, 7.32 m and 4.60 m.' if abs(S - 1) < 1e-3 else f'\n**Everything on the tower: {m:.0f} t.**')
    w('\n## By subsystem\n\nSea bed, scour stones, growth and gear on loan are left out. So is the ship: its engines, containers and cabins are drawn as full blocks and would weigh too much.\n\n| Subsystem | Tonnes | Pieces | The five heaviest kinds, t |\n|---|---|---|---|')
    for n in sub: q = {}; [q.__setitem__(r['part'], q.get(r['part'], 0) + r['sum_kg'] / 1000) for r in rows if r['sub'] == n and r['zone'] not in OUTSIDE]; w(f"| {n} | {sub[n]:,.1f} | {sum(r['count'] for r in rows if r['sub'] == n):,} | " + ', '.join(f'{a} {b:,.1f}' for a, b in sorted(q.items(), key=lambda x: -x[1])[:5]) + ' |')
    return L, tot, sub
def main():
    rows = weigh(); L, tot, sub = report(rows); w = L.append
    if abs(S - 1) < 1e-3: L[2:2] = [verdict(tot, rows)]; L += lists(rows)
    used = sorted({(r['mat'], *D[r['mat']]) for r in rows}); w('\n## Densities\n\n| Material | kg/m3 | Kind | From |\n|---|---|---|---|'); [w(f'| {a} | {b} | {c} | {d} |') for a, b, c, d in used]
    w('\n### Drawn full, hollow or mixed in truth (all assumed)\n\n| Subsystem | Kinds | Mean kg/m3 | Stands for | Together, t |\n|---|---|---|---|---|')
    for s, p, rho, what in FULL:
        q = [r for r in rows if hit(r['sub'], r['part'], FULL) == (s, p, rho, what)]
        if q: names = sorted({r['part'] for r in q}); w(f"| {', '.join(sorted({r['sub'] for r in q}))} | {', '.join(names[:8])}{' and others' if len(names) > 8 else ''} | {rho} | {what} | {sum(r['sum_kg'] for r in q) / 1000:.2f} |")
    (HERE / 'WEIGHT.md' if abs(S - 1) < 1e-3 else OUT / 'WEIGHT.md').write_text('\n'.join(L) + '\n'); json.dump(dict(rotor_diameter_m=layout.DIAL['rotor_diameter_m'], t=tot, subsystem_t=sub, parts=[dict(r, at=[round(x, 1) for x in r['at']], kg=float(f"{r['kg']:.5g}"), sum_kg=float(f"{r['sum_kg']:.6g}")) for r in rows]), open(OUT / 'weight.json', 'w'))
    print('\n'.join(L[2:34]))
if __name__ == '__main__': main()
