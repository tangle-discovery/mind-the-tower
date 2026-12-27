#!/usr/bin/env python3
"""Open a STEP file of machine/export.py with a reader we did not write (Open CASCADE, through build123d's OCP) and count what comes out.
  python machine/read_step.py build/export/gen_rotor.step          exit 1 when pieces, triangles or the box differ from build/machine/<name>.npz
Needs build123d (requirements.txt). Coordinates are written to 0.01 mm, so boxes may differ by that."""
import json, pathlib, sys, time
import numpy as np
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS
from OCP.XCAFDoc import XCAFDoc_DocumentTool
def read(f):
    r = STEPCAFControl_Reader(); r.SetNameMode(True); r.SetColorMode(True); r.ReadFile(str(f)); d = TDocStd_Document(TCollection_ExtendedString('x')); r.Transfer(d); s = XCAFDoc_DocumentTool.ShapeTool_s(d.Main()); return s.GetOneShape() if hasattr(s, 'GetOneShape') else r.ChangeReader().OneShape()
def count(shape):
    """pieces, triangles, box: every face with its place"""
    x = TopExp_Explorer(shape, TopAbs_FACE); seen = {}; lo, hi = np.full(3, 1e30), np.full(3, -1e30); n = tri = 0
    while x.More():
        l = TopLoc_Location(); face = x.Current(); T = BRep_Tool.Triangulation_s(TopoDS.Face_s(face) if hasattr(TopoDS, 'Face_s') else TopoDS.Face(face), l); n += 1; x.Next()
        if T is None: continue
        tri += T.NbTriangles(); k = hash(face.Located(TopLoc_Location()))
        if k not in seen: seen[k] = np.array([(p.X(), p.Y(), p.Z()) for p in (T.Node(i) for i in range(1, T.NbNodes() + 1))])
        t = l.Transformation(); M = np.array([[t.Value(i, j) for j in range(1, 5)] for i in range(1, 4)]); w = seen[k] @ M[:, :3].T + M[:, 3]; lo, hi = np.minimum(lo, w.min(0)), np.maximum(hi, w.max(0))
    return n, tri, len(seen), lo, hi
def ours(names):
    lo, hi = np.full(3, 1e30), np.full(3, -1e30); n = tri = 0
    for q in names:
        d = np.load(pathlib.Path(__file__).resolve().parent.parent / 'build/machine' / f'{q}.npz'); n += int(d['aoff'][-1]); tri += int((np.diff(d['foff']) * np.diff(d['aoff'])).sum())
        for k in range(len(d['names'])):
            v = d['V'][d['voff'][k]:d['voff'][k + 1]].astype(float)
            for a in d['AT'][d['aoff'][k]:d['aoff'][k + 1]]: w = v @ a[:3, :3].T + a[:3, 3]; lo, hi = np.minimum(lo, w.min(0)), np.maximum(hi, w.max(0))
    return n, tri, lo, hi
if __name__ == '__main__':
    bad = 0
    for f in map(pathlib.Path, sys.argv[1:]):
        t = time.time(); n, tri, kinds, lo, hi = count(read(f)); a = ours([f.stem] if f.stem != 'machine' else sorted(p.stem for p in (f.parent.parent / 'machine').glob('*.npz'))); off = max(np.abs(lo - a[2]).max(), np.abs(hi - a[3]).max()); ok = n == a[0] and tri == a[1] and off < .05; bad += not ok
        j = f.parent / 'read.json'; J = json.loads(j.read_text()) if j.exists() else {}; J[f.name] = dict(ok=bool(ok), bytes=f.stat().st_size, words=f'{n:,} pieces, {tri:,} triangles, box within {off:.2f} mm'); j.write_text(json.dumps(J, indent=1))
        print(f"{f.name}: {'agrees' if ok else 'DIFFERS'}: {n:,} pieces ({a[0]:,}), {tri:,} triangles ({a[1]:,}), {kinds:,} different solids, box within {off:.3f} mm, {time.time() - t:.0f} s", flush=True)
    sys.exit(bad > 0)
