#!/usr/bin/env python3
"""Weighs what cad/nacelle/drive.py draws today (main shaft, rings, rollers, covers) and writes drive_masses.json, which loads.py reads.
Needed because cad/nacelle/parts.csv is only as new as the last build of the whole nacelle. Needs the CAD tools (build123d), about 15 s: python weigh.py"""
import importlib, json, os, sys
OUT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(OUT, '../../../cad/nacelle')); sys.dont_write_bytecode = True
from layout import *
r = Reg(); r.node('nacelle', None); r.node('drive', 'nacelle', M_DRIVE); r.node('spin', 'drive'); importlib.import_module('drive').build(r)
row = {'mb1_roller': L.B.u1, 'mb2_roller': L.B.u2, 'mb1_cage': L.B.u1, 'mb2_cage': L.B.u2}; out = {}
for k, p in r.parts.items():
    c = row.get(k)
    if c is None and p['shape'] is not None: c = p['shape'].center().X
    out[k] = dict(qty=p['qty'], mass_kg=round(p['mass_kg'], 2), station_mm=None if c is None else round(float(c), 0))
json.dump(dict(note='computed: solids of cad/nacelle/drive.py, written by weigh.py; station of the centre of mass along the shaft from the tower axis, upwind negative', scale=S, parts=out), open(os.path.join(OUT, "drive_masses.json"), 'w'), indent=1)
turn = ('main_shaft', 'mb1_cup', 'mb2_cup', 'mb1_roller', 'mb2_roller', 'mb1_cage', 'mb2_cage', 'front_', 'rear_', 'hub_studs', 'inspection_plug')
for k, v in out.items(): print(f'{k:24s}{v["qty"]:5d} x {v["mass_kg"]:9.1f} kg at {v["station_mm"]}', 'turns' if k.startswith(turn) and k != 'rear_frame' else '')
