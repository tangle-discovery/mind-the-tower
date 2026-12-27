"""Five static SVG plots, dark neutral. python plots.py [map|wave|cogging|eff|demag]"""
import json, math, os, sys
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from design import *

BG, INK, MUTE, GRID = '#191919', '#efefef', '#9c9c9c', '#333333'
BLUE, ORANGE, AQUA, YEL = '#338ced', '#e76624', '#00a888', '#d28e05'
SEQ = LinearSegmentedColormap.from_list('seq', ['#1f2328', '#0e3d7e', '#1757ac', '#2370cd', '#338ced', '#84b9f3', '#cce3fd'])
plt.rcParams.update({'svg.fonttype': 'none', 'font.family': 'sans-serif', 'font.sans-serif': ['Inter', 'Helvetica', 'Arial', 'DejaVu Sans'], 'font.size': 11, 'text.color': INK, 'axes.labelcolor': MUTE, 'xtick.color': MUTE, 'ytick.color': MUTE,
                     'figure.facecolor': BG, 'axes.facecolor': BG, 'savefig.facecolor': BG, 'axes.edgecolor': GRID, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.8,
                     'axes.titlesize': 12.5, 'axes.titleweight': 'semibold', 'axes.titlelocation': 'left', 'lines.linewidth': 2, 'lines.solid_capstyle': 'round', 'xtick.major.size': 0, 'ytick.major.size': 0, 'legend.frameon': False})
OUT = os.path.join(HERE, 'plots'); os.makedirs(OUT, exist_ok=True)


def load(n):
    with open(os.path.join(HERE, n + '.json')) as f: return json.load(f)


def save(fig, n): fig.savefig(os.path.join(OUT, n + '.svg'), dpi=140, metadata={'Date': None}); fig.savefig(os.path.join('/tmp', 'gen_' + n + '.png'), dpi=110); plt.close(fig)


def plot_map():
    from fe import Unit, SEC
    from em2d import rated, SQ2
    g = ours(); I = rated(g); U = Unit(g, 240, 2, 1.6); U.solve(0, 0); U.solve(0, -1j * SQ2 * I)
    nx, ny = 1300, 330; th = (np.arange(nx) + .5) / nx * SEC; r = np.linspace(g['r_si'] + 1e-4, g['r_ro'] - 1e-4, ny); R, T = np.meshgrid(r, th, indexing='ij')
    b, _ = U.at(U.B, R, T); a, _ = U.at(U.gf, R, T); B = np.hypot(b[:, 0], b[:, 1]).reshape(ny, nx); A = a.reshape(ny, nx)
    x = (T - SEC / 2) * g['rg'] * 1e3; y = (R - g['r_so']) * 1e3
    fig, ax = plt.subplots(figsize=(11.6, 3.15)); fig.subplots_adjust(left=.065, right=.86, top=.87, bottom=.17)
    im = ax.imshow(B, origin='lower', extent=[x.min(), x.max(), y.min(), y.max()], cmap=SEQ, vmin=0, vmax=2.0, aspect='equal', interpolation='bilinear')
    ax.contour(x[::4, ::5], y[::4, ::5], A[::4, ::5], levels=np.linspace(A.min(), A.max(), 27), colors='#efefef', linewidths=.55, alpha=.75, linestyles='solid')
    for yy in (0, g['gap'] * 1e3, (g['gap'] + g['hm']) * 1e3): ax.axhline(yy, color=INK, lw=.5, alpha=.5)
    for k in ('left', 'bottom'): ax.spines[k].set_visible(False)
    ax.grid(False); ax.set_xlabel('distance along the gap, mm'); ax.set_ylabel('height from stator surface, mm')
    ax.set_title('Flux density and flux lines at rated torque, one 18 degree unit (12 slots, 10 poles)', pad=10)
    for yy, nm in ((g['gap'] + g['hm'] + g['hyr'] / 2, 'rotor yoke'), (g['gap'] + g['hm'] / 2, 'magnets'), (-g['hs'] / 2, 'teeth, coils'), (-g['hs'] - g['hys'] / 2, 'stator yoke')): ax.text(x.max() + 12, yy * 1e3, nm, color=INK, fontsize=9.5, va='center')
    cax = fig.add_axes([.935, .2, .011, .62]); cb = fig.colorbar(im, cax=cax, ticks=[0, .5, 1, 1.5, 2]); cb.outline.set_visible(False); cb.set_label('flux density, T'); save(fig, 'flux_map')


def plot_wave():
    p, n = load('fe_period_1'), load('fe_noload'); d = np.array(p['theta_deg']); e = np.array(n['emf_phase']); T = -np.array(p['T']) / 1e6
    x = np.append(d, 360); fig, ax = plt.subplots(2, 1, figsize=(8.6, 6), sharex=True, gridspec_kw=dict(height_ratios=[1.35, 1], hspace=.32)); fig.subplots_adjust(left=.1, right=.93, top=.93, bottom=.1)
    for k, (c, nm) in enumerate(zip((BLUE, ORANGE, AQUA), ('phase A', 'phase B', 'phase C'))): ax[0].plot(x, np.append(e[:, k], e[0, k]) / 1e3, color=c, label=nm)
    ax[0].set_title(f"Back EMF of one system at rated speed, {n['emf_rms1']:.0f} V rms per phase"); ax[0].set_ylabel('kV'); ax[0].legend(loc='upper right', ncol=3, bbox_to_anchor=(1, 1.02), fontsize=9.5)
    ax[0].set_ylim(-2.9, 2.9); m = T.mean()
    ax[1].plot(x, np.append(T, T[0]), color=BLUE); ax[1].axhline(T_RATED / 1e6, color=MUTE, lw=1.5, ls=(0, (6, 4)), zorder=1)
    ax[1].set_title(f"Gap torque at rated current, mean {m:.2f} MNm, ripple {np.ptp(T) / m * 100:.1f} % peak to peak"); ax[1].set_ylabel('MNm'); ax[1].set_ylim(m * .97, m * 1.03); ax[1].text(359, T_RATED / 1e6 * 1.021, f'dashed: rated shaft torque {T_RATED / 1e6:.2f}', color=MUTE, ha='right', fontsize=9.5)
    ax[1].set_xlabel('electrical angle, degrees'); ax[1].set_xlim(0, 360); ax[1].set_xticks(range(0, 361, 60)); save(fig, 'emf_torque')


def plot_cogging():
    c = load('fe_cogging'); f = c['960']; fig, ax = plt.subplots(figsize=(7.6, 3.9)); fig.subplots_adjust(left=.12, right=.95, top=.87, bottom=.15)
    ax.plot(f['deg'], np.array(f['T']) / 1e3, color=BLUE, marker='o', ms=6, mec=BG, mew=1.5, label='1.7 mm steps on the gap circle'); s = c['480']; ax.plot(s['deg'], np.array(s['T']) / 1e3, color=ORANGE, ls='none', marker='o', ms=8, mec=BG, mew=1.5, label='3.3 mm steps'); ax.legend(fontsize=9.5, loc='lower right')
    ax.set_title(f"Cogging torque over one period, peak {f['peak'] / 1e3:.0f} kNm = {f['peak'] / T_RATED * 100:.2f} % of rated"); ax.set_xlabel('rotor turn, degrees'); ax.set_ylabel('kNm'); save(fig, 'cogging')


def plot_eff():
    r = load('losses'); P = np.array([q['P_el_MW'] for q in r]); eta = np.array([q['eta'] for q in r]) * 100
    fig, ax = plt.subplots(2, 1, figsize=(8.6, 7), sharex=True, gridspec_kw=dict(hspace=.28)); fig.subplots_adjust(left=.1, right=.8, top=.94, bottom=.08); ax[0].plot(P, eta, color=BLUE, marker='o', ms=5, mec=BG, mew=1)
    for v, n in ((96.55, 'table 5-4: 96.55'), (95.756, 'controller file: 95.756')): ax[0].axhline(v, color=MUTE, lw=1.5, ls=(0, (6, 4)), zorder=1); ax[0].annotate(n, (1.01, v), xycoords=('axes fraction', 'data'), color=MUTE, fontsize=9.5, va='center')
    ax[0].set_ylim(90, 98); ax[0].set_ylabel('%'); ax[0].set_title(f'Generator efficiency, shaft to terminals with fans, {eta[-1]:.2f} % at rated'); b = np.zeros(len(P))
    groups = (('copper, resistance', ('cu_dc',), BLUE), ('copper, eddy', ('cu_ac',), ORANGE), ('stator iron', ('teeth', 'yoke'), AQUA), ('magnets, rotor yoke', ('magnet', 'ryoke'), YEL), ('fans', ('fan', 'windage'), '#8a8a8a'))
    for nm, ks, c in groups:
        v = np.array([sum(q[k] for k in ks) for q in r]); ax[1].fill_between(P, b, b + v, color=c, lw=0); ax[1].plot(P, b + v, color=BG, lw=2); ax[1].annotate(f'{nm}, {v[-1]:.0f}', (1.01, b[-1] + v[-1] / 2), xycoords=('axes fraction', 'data'), fontsize=9.5, va='center', color=INK); b += v
    ax[1].set_title(f'Losses, {b[-1]:.0f} kW at rated'); ax[1].set_ylabel('kW'); ax[1].set_xlabel('electrical power at the generator terminals, MW'); ax[1].set_xlim(P[0], P[-1]); ax[1].set_ylim(0, b[-1] * 1.03); save(fig, 'efficiency')


def plot_demag():
    d = load('fe_demag'); m = d['map']; B = np.array(m['B']); g = ours(); ext = [-g['bm'] / 2 * 1e3, g['bm'] / 2 * 1e3, 0, g['hm'] * 1e3]
    fig, ax = plt.subplots(figsize=(8.6, 4.6)); fig.subplots_adjust(left=.09, right=.88, top=.86, bottom=.13); im = ax.imshow(B, origin='lower', extent=ext, cmap=SEQ, aspect='equal', interpolation='bilinear', vmin=min(0, B.min()), vmax=B.max())
    x, y = np.linspace(ext[0] + 1, ext[1] - 1, B.shape[1]), np.linspace(1, ext[3] - 1, B.shape[0]); lv = [('N40', m['knee_N40'], ORANGE)]
    if B.min() < m['knee_N40SH']: lv.append(('N40SH', m['knee_N40SH'], '#eb6263'))
    for nm, k, c in lv: ax.contour(x, y, B, levels=[k], colors=[c], linewidths=2, linestyles='solid')
    f = [q for q in d['fault'] if q['T'] == 100.0][0]; ax.grid(False); ax.set_xlabel('across the magnet, mm'); ax.set_ylabel('from the gap face, mm')
    ax.set_title(f"Lowest field in the worst magnet, terminal short circuit, 100 C\npeak {-f['id_peak'] / 1e3:.1f} kA against the magnets; plain N40 loses strength inside the orange line ({m['knee_N40']:.2f} T)", fontsize=11)
    cb = fig.colorbar(im, ax=ax, fraction=.022, pad=.02); cb.outline.set_visible(False); cb.set_label('field along the magnetisation, T'); save(fig, 'demag_map')


if __name__ == '__main__':
    for k in (sys.argv[1:] or ('map', 'wave', 'cogging', 'eff', 'demag')): globals()['plot_' + k]()
