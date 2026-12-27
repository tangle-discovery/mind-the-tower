"""Spectrogram, loudness curve and third octaves of WAV files. python look.py out.png a.wav [b.wav ...]"""
import sys, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy.io import wavfile; from scipy import signal
def aw(f): f2 = np.maximum(f, 1.) ** 2; return 20 * np.log10(12194 ** 2 * f2 ** 2 / ((f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194 ** 2))) + 2.0
def main(out, files):
    fig, ax = plt.subplots(len(files), 2, figsize=(15, 2.6 * len(files)), squeeze=False, gridspec_kw=dict(width_ratios=[3, 1]))
    for i, f in enumerate(files):
        fs, x = wavfile.read(f); x = x.astype(float) / 32768; m = x.mean(1) if x.ndim > 1 else x
        F, T, S = signal.spectrogram(m, fs, nperseg=4096, noverlap=3072); ax[i, 0].pcolormesh(T, np.maximum(F, 10), 10 * np.log10(S + 1e-14), vmin=-110, vmax=-35, cmap='magma', shading='auto'); ax[i, 0].set_yscale('log'); ax[i, 0].set_ylim(20, 20000); ax[i, 0].set_ylabel(f.split('/')[-1][:-4])
        F1, T1, S1 = signal.spectrogram(m, fs, nperseg=1024, noverlap=512); A = 10 * np.log10((S1 * 10 ** (aw(F1)[:, None] / 10)).sum(0) * F1[1] + 1e-14); b = ax[i, 0].twinx(); b.plot(T1, A, 'c', lw=.6); b.set_ylim(-90, 0)
        F2, W = signal.welch(m, fs, nperseg=16384); c = 10 ** (1.3 + np.arange(31) / 10); L = [10 * np.log10(W[(F2 > k * .891) & (F2 <= k * 1.122)].sum() * F2[1] + 1e-14) for k in c]; ax[i, 1].step(c, L, where='mid'); ax[i, 1].step(c, np.array(L) + aw(c), where='mid', color='c'); ax[i, 1].set_xscale('log'); ax[i, 1].set_ylim(-100, -10); ax[i, 1].grid(alpha=.3)
        ph = signal.sosfilt(signal.butter(2, 350, 'high', fs=fs, output='sos'), m); print(f.split('/')[-1], 'rms %.1f  A %.1f  what a phone speaker keeps (above 350 Hz) %.1f  peak %.2f  A-level range 5..95%%: %.1f..%.1f' % (10 * np.log10((m ** 2).mean() + 1e-14), 10 * np.log10(np.mean(10 ** (A / 10))), 10 * np.log10((ph ** 2).mean() + 1e-14), np.abs(x).max(), *np.percentile(A, [5, 95])))
    plt.tight_layout(); plt.savefig(out, dpi=70)
main(sys.argv[1], sys.argv[2:])
