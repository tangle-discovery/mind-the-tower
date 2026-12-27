#!/usr/bin/env python
"""Two pictures for analysis/nacelle/bedplate_mass.md: the section that goes oval, and the stress along the elbow. Reads elbow_runs.jsonl and the shape file, solves nothing."""
import json, math
from pathlib import Path
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy.interpolate import CubicSpline
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]; plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'svg.fonttype': 'none', 'svg.hashsalt': 'x', 'axes.edgecolor': '#c4c4c4', 'text.color': '#191919', 'axes.labelcolor': '#666666', 'xtick.color': '#666666', 'ytick.color': '#666666'})
INK, GREY, BLUE, ORANGE = '#191919', '#a8a8a8', '#257de0', '#f47230'
J = json.loads((ROOT / 'cad/nacelle/bedplate_shape.json').read_text())['elbows']; runs = [json.loads(l) for l in (HERE / 'elbow_runs.jsonl').read_text().splitlines()]
def half(k):          # rest and movement at rest, 16 x 13 x 3, and the frame of every station
    e = J[k]; m = e['move']['weight']; mv = np.array(m['xyz'], float).reshape(16, 13, 3) * m['mm_per_step']; a = np.radians(np.arange(13) * 15); st = e['stations']; c = np.array([[s['c'][0], 0, s['c'][1]] for s in st]); o = np.array([[s['out'][0], 0, s['out'][1]] for s in st]); r = np.array([s['r'] for s in st]); return c[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * o[:, None] + np.sin(a)[None, :, None] * np.array([0, 1, 0])), mv, c, o, r
fig, ax = plt.subplots(1, 3, figsize=(10.6, 4.3), gridspec_kw=dict(width_ratios=[1.25, 1, 1])); P, U, c, o, r = half('published_50_mm')
for g, col, lw, lab in ((0, GREY, 1.2, 'as drawn'), (20, BLUE, 2, 'at rest, movement x 20')):
    Q = P + g * U
    for i in (0, 12): ax[0].plot(Q[:, i, 0] / 1e3, Q[:, i, 2] / 1e3, color=col, lw=lw, label=lab if i == 0 else None)
    for s in (0, 5, 10, 13, 15): ax[0].plot(Q[s, [0, 12], 0] / 1e3, Q[s, [0, 12], 2] / 1e3, color=col, lw=.7)
s = int(np.argmax(np.abs(((U[:, 0] - U[:, 12]) * o).sum(1)))); q = s / 15; d = 2 * r[s] + 50
ax[0].annotate('section shown right', xy=(P[s, 0, 0] / 1e3, P[s, 0, 2] / 1e3), xytext=(-4.9, 6.9), color='#666666', fontsize=8, arrowprops=dict(arrowstyle='-', color=GREY, lw=.7)); ax[0].set_title('The elbow from the side, metres', fontsize=9, loc='left', color=INK); ax[0].set_aspect('equal'); ax[0].set_ylim(-.4, 7.4); ax[0].legend(frameon=False, fontsize=8, loc='upper right')
u = U[s] - .5 * (U[s, 0] + U[s, 12]); h, w = (U[s, 0] - U[s, 12]) @ o[s], 2 * U[s, 6, 1]; H = P[s] - c[s]
for k, (g, t) in enumerate(((1, 'The section, movement true to size'), (10, 'The same, movement x 10'))):
    for gg, col, lw in ((0, GREY, 1.2), (g, BLUE, 2)): V = H + gg * u; y = np.r_[V[:, 1], -V[-2::-1, 1]]; z = np.r_[V @ o[s], (V @ o[s])[-2::-1]]; y[-1], z[-1] = y[0], z[0]; f = CubicSpline(np.arange(25), np.c_[y, z], bc_type='periodic')(np.linspace(0, 24, 361)); ax[k + 1].plot(f[:, 0], f[:, 1], color=col, lw=lw)
    ax[k + 1].set_aspect('equal'); ax[k + 1].set_xlim(-1900, 1900); ax[k + 1].set_ylim(-1750, 1750); ax[k + 1].axis('off'); ax[k + 1].set_title(t, fontsize=9, loc='left', color=INK); ax[k + 1].text(0, 0, f'height {h:+.0f} mm\nwidth {w:+.0f} mm\nof {d:.0f}', ha='center', va='center', color=INK, fontsize=9)
for a in (ax[0],): a.spines[['top', 'right']].set_visible(False); a.tick_params(length=0)
fig.suptitle('The published bedplate under dead weight alone, no wind', x=.01, ha='left', fontsize=11, color=INK, weight='bold'); fig.tight_layout(rect=(0, 0, 1, .96)); fig.savefig(HERE / 'oval.svg', metadata={'Date': None}); fig.savefig('/tmp/oval.png', dpi=110)

pub = [r_ for r_ in runs if r_['case'] == 'published' and 'along' in r_][-1]; rnd = [r_ for r_ in runs if r_['case'] == 'round' and 'along' in r_][-1]; al = pub['along']; fig, a = plt.subplots(figsize=(7.6, 4.1)); x = np.array(al['q'])
smooth = lambda y: np.convolve(np.pad(np.array(y, float), 1, mode='edge'), [.25, .5, .25], 'valid')
a.plot(x, al['shell'], color=ORANGE, lw=2); a.plot(x, rnd['along']['shell'], color=BLUE, lw=2); a.plot(x, al['beam'], color=INK, lw=1.4)
a.axhline(200, color=GREY, lw=1, ls=(0, (4, 3))); a.text(.03, 207, "the report's own limit, 200 MPa, meant for the worst gust", color='#666666', fontsize=8)
a.text(.52, 292, 'free to go oval (shell)', color=INK, fontsize=8.5, ha='right'); a.text(.40, 92, 'held round (same shell)', color=INK, fontsize=8.5, ha='right'); a.text(.40, 24, 'straight beam sum', color=INK, fontsize=8.5, ha='right')
a.set_xlim(0, 1); a.set_ylim(0, 480); a.set_xticks([0, .5, 1]); a.set_xticklabels(['tower top', 'middle of the bend', 'nose flange']); a.set_ylabel('von Mises stress at rest, MPa'); a.spines[['top', 'right']].set_visible(False); a.tick_params(length=0); a.grid(axis='y', color='#ececec', lw=.8); a.set_axisbelow(True); a.set_title('Hold it round and the beam is right. Let go and it is wrong three times over', loc='left', fontsize=10, color=INK, weight='bold'); fig.tight_layout(); fig.savefig(HERE / 'along.svg', metadata={'Date': None}); fig.savefig('/tmp/along.png', dpi=110); print('station', s, 'height', round(h, 1), 'width', round(w, 1))
