# The figures of this folder. Sound files go to a temporary folder and are not kept.  python3 analysis/sound/figures.py [power places pass bearing meter crumbs]
import json, os, subprocess, sys, tempfile, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from scipy import signal; from scipy.io import wavfile
H = os.path.dirname(os.path.abspath(__file__)); TMP = tempfile.mkdtemp(prefix='snd_'); INK, SOFT, GRID, S1, S2, S3 = '#191919', '#666666', '#e4e4e4', '#257de0', '#f47230', '#00b894'
plt.rcParams.update({'font.size': 9, 'axes.edgecolor': GRID, 'axes.labelcolor': SOFT, 'xtick.color': SOFT, 'ytick.color': SOFT, 'text.color': INK, 'axes.titlesize': 9.5, 'axes.titlelocation': 'left', 'axes.spines.top': False, 'axes.spines.right': False, 'svg.hashsalt': 'sound'})
def make(place, *kv): # the page's own code writes the file
    f = os.path.join(TMP, place + '_' + '_'.join(kv).replace(':', '-') + '.wav'); subprocess.run(['nice', '-n', '10', 'node', os.path.join(H, 'render.mjs'), place, f, *kv], check=True, stdout=subprocess.DEVNULL, timeout=500); fs, x = wavfile.read(f); os.remove(f); return fs, x.astype(float).mean(1) / 32768
def spec(a, fs, x, t0=0, top=16000):
    F, T, S = signal.spectrogram(x, fs, nperseg=2048, noverlap=1536); k = max(1, len(T) // 700); T = T[:len(T) // k * k].reshape(-1, k).mean(1); S = S[:, :len(T) * k].reshape(len(F), -1, k).mean(2); m = a.pcolormesh(T + t0, np.maximum(F, 15), 10 * np.log10(S + 1e-14), vmin=-110, vmax=-45, cmap='Blues_r', shading='nearest', rasterized=True); a.set_yscale('log'); a.set_ylim(30, top); a.set_yticks([100, 1000, 10000], ['100', '1k', '10k']); a.minorticks_off(); return m
def save(f, name, dpi=80): f.savefig(os.path.join(H, name), dpi=dpi, facecolor='white', bbox_inches='tight', metadata={'Date': None} if name.endswith('svg') else None); plt.close(f); print(name, os.path.getsize(os.path.join(H, name)) // 1024, 'kB')
def power():
    d = json.load(open(H + '/power.json')); b = 1000 * 10 ** (np.arange(-15, 11) / 10); o = next(v for v in d['ours'] if v['V'] == 11); v = np.array(d['v236_118']); m = np.array(d['moller_pedersen_10MW']); u = np.array(o['bands_dBA']); e = d['error']
    f, a = plt.subplots(2, 1, figsize=(7.2, 5.4), height_ratios=[2.2, 1], sharex=True); L10 = 10 * np.log10(np.sum(10 ** (m / 10)))
    for y, c, n in ((v, S2, 'V236-15 MW, noise report, set to 118 dB(A)'), (m, S3, f'mean large turbine at 10 MW, Moller and Pedersen 2011, {L10:.0f} dB(A)'), (u, S1, f"this machine, computed, 11 m/s, {o['LWA']} dB(A)")): a[0].semilogx(b, y, color=c, lw=2, label=n)
    a[0].set_ylabel('sound power, dB(A) per third octave'); a[0].legend(frameon=False, loc='lower center', fontsize=8.5); a[0].set_ylim(55, 112); a[0].set_title('Whole rotor, computed with nothing tuned, beside published spectra')
    a[1].axhline(0, color=SOFT, lw=1); a[1].semilogx(b, u - v, color=S1, lw=2, marker='o', ms=4); a[1].set_ylabel('ours minus V236, dB'); a[1].set_ylim(-11, 3); a[1].set_title(f"Too quiet in every band: mean {e['against_V236_absolute']['mean_dB']} dB, worst {e['against_V236_absolute']['worst_dB']} dB", fontsize=9)
    a[1].set_xlabel('frequency, Hz'); a[1].set_xticks([31.5, 63, 125, 250, 500, 1000, 2000, 4000, 8000], ['31', '63', '125', '250', '500', '1k', '2k', '4k', '8k']); a[1].minorticks_off(); [x.grid(color=GRID, lw=.6) for x in a]; save(f, 'fig_power.svg')
def places():
    P = ['tip', 'plate', 'blade', 'root', 'pitch', 'hub', 'mainbearing', 'airgap', 'bedplate', 'yaw', 'tower', 'flange', 'waterline', 'seabed']; f, a = plt.subplots(7, 2, figsize=(10, 13), sharex=True, sharey=True); m = None
    for x, p in zip(a.flat, P): fs, y = make(p, 'sec=10.5', 'V=12', *(['hand=3', 'handAt=3', 'handFor=3'] if p == 'pitch' else [])); m = spec(x, fs, y[int(.6 * fs):]); x.set_title(p + (' (the pitch is turned by hand after 2.4 s)' if p == 'pitch' else ''))
    [x.set_xlabel('seconds') for x in a[-1]]; [x.set_ylabel('Hz') for x in a[:, 0]]; f.subplots_adjust(hspace=.32, wspace=.06); f.colorbar(m, ax=a, shrink=.3, label='dB below full scale, per Hz', aspect=30); save(f, 'fig_places.png', 75)
def turn():
    fs, y = make('tip', 'sec=17', 'slow=ride'); f, a = plt.subplots(2, 1, figsize=(9, 5), sharex=True, height_ratios=[1.6, 1]); spec(a[0], fs, y); a[0].set_ylabel('Hz'); a[0].set_title('The pass from the tip, with the ride slowing time near the tower'); h = signal.sosfilt(signal.butter(4, 300, 'high', fs=fs, output='sos'), y); n = fs // 200; q = np.abs(h[:len(h) // n * n]).reshape(-1, n).max(1); a[1].fill_between(np.arange(len(q)) / 200, q, color=S1, lw=0); a[1].set_ylabel('peak above 300 Hz\n(what a phone plays)'); a[1].set_xlabel('seconds of listening'); a[1].grid(color=GRID, lw=.6); save(f, 'fig_pass.png')
def bearing():
    f, a = plt.subplots(3, 1, figsize=(9, 5), sharex=True, sharey=True); C = (('good bearing', []), ('pit in the turning ring: struck only while it passes under the load', ['fault=mainbearing:outer_ring_spall:0.5']), ('pit in the still ring: struck all the time', ['fault=mainbearing:inner_ring_spall:0.5']))
    for x, (t, k) in zip(a, C): fs, y = make('mainbearing', 'sec=25', 'V=12', *k); y = y[fs:]; n = fs // 100; q = np.abs(y[:len(y) // n * n]).reshape(-1, n).max(1); x.fill_between(np.arange(len(q)) / 100, q, color=S1, lw=0); x.set_title(t); x.grid(color=GRID, lw=.6); x.set_ylim(0, .7)
    a[1].set_ylabel('peak, share of full scale'); a[2].set_xlabel('seconds (one turn = 8 s)'); f.subplots_adjust(hspace=.4); save(f, 'fig_bearing.png')
def meter():
    d = json.load(open(H + '/ear_beat_the_meter.json'))['damaged']; f, a = plt.subplots(1, 2, figsize=(9, 3.4))
    for k, c, n in (('outer_ring_spall', S1, 'turning ring'), ('inner_ring_spall', S2, 'still ring')):
        x = [r['pit_mm'] for r in d[k]]; a[0].plot(x, [r['dBA_more'] for r in d[k]], color=c, lw=2, marker='o', ms=4, label=n); a[1].plot(x, [r['beat_over_floor_dB'] for r in d[k]], color=c, lw=2, marker='o', ms=4, label=n)
    a[0].set_title('What the meter sees: level over a good bearing, dB(A)'); a[1].set_title('What gives it away: the beat over its neighbours, dB'); [(x.set_ylim(0, None), x.grid(color=GRID, lw=.6), x.set_xlabel('length of the pit, mm'), x.legend(frameon=False, loc='lower right')) for x in a]; f.tight_layout(); save(f, 'fig_meter.svg')
def crumbs():
    f, a = plt.subplots(2, 1, figsize=(9, 4.6), sharex=True); 
    for x, V, t in zip(a, (12, 4), ('12 m/s, 7.5 rpm: crumbs further out than 15.9 m are pinned, no rattle', '4 m/s, about 5 rpm: two rattles a turn')): fs, y = make('blade', 'sec=25', f'V={V}', 'warm=40', 'fault=blade:crumbs:1'); spec(x, fs, y[fs:]); x.set_title(t); x.set_ylabel('Hz')
    a[1].set_xlabel('seconds'); f.subplots_adjust(hspace=.3); save(f, 'fig_crumbs.png')
A = {'power': power, 'places': places, 'pass': turn, 'bearing': bearing, 'meter': meter, 'crumbs': crumbs}
for k in sys.argv[1:] or A: A[k]()
os.rmdir(TMP)
