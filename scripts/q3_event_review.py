"""Figures and metrics for the Q3 Solution 2 candidates that pass every single-channel check
(spectral ratio >= 3, transient ratio >= 2, raw cycles >= 4).

Needs the Solution 2 outputs in output/q03/solution2 and the cached LFP in output/data-cache.
Writes output/q03/event_review/ev01.png ... and events.json (consumed by the Word report).

    python scripts/q3_event_review.py
"""
import glob
import json
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from scipy.signal import butter, periodogram, sosfiltfilt

matplotlib.use("Agg")
import matplotlib.pyplot as plt

FS = 500
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "q03" / "event_review"
OUT.mkdir(parents=True, exist_ok=True)
RIP = butter(4, [120, 200], fs=FS, btype="bandpass", output="sos")
SLOW = butter(4, [1, 30], fs=FS, btype="bandpass", output="sos")
BLUE, NAVY, GR = "#0072B2", "#14233A", "#3A4A5E"
plt.rcParams.update({"font.size": 7, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": GR,
                     "text.color": NAVY, "axes.labelcolor": NAVY, "xtick.color": GR, "ytick.color": GR})

feat = pd.concat([pd.read_csv(p) for p in sorted(glob.glob(str(ROOT / "output/q03/solution2/mouse_*/features.csv.gz")))])
expo = pd.concat([pd.read_csv(p) for p in sorted(glob.glob(str(ROOT / "output/q03/solution2/mouse_*/exposure.csv")))])
gates = (feat.spectral_ratio >= 3) & (feat.transient_ratio >= 2)
sel = feat[gates & (feat.raw_cycles >= 4)].sort_values(["mouse", "peak_s"]).reset_index(drop=True)
rest = feat[(feat.raw_cycles >= 4) & ~gates].sort_values(["mouse", "peak_s"])

_lfp = {}
def lfp(mouse, area):
    key = (mouse, area)
    if key not in _lfp:
        _lfp[key] = np.load(next((ROOT / "output/data-cache" / str(mouse)).glob(f"lfp_{area}-*.npy")), mmap_mode="r")
    return _lfp[key]

def window(x, pk, half=1500):
    return np.asarray(x[pk - half:pk + half + 1], float)

events = []
for i, r in sel.iterrows():
    m, a, ch, pk = int(r.mouse), int(r.area), int(r.channel), int(round(r.peak_s * FS))
    x = lfp(m, a)
    fixed = [int(c) for c in expo[(expo.mouse == m) & (expo.area == a)].channels.iloc[0].split(",")]
    t = (np.arange(3001) - 1500) / FS
    seg = window(x[ch], pk)
    slow, rip = sosfiltfilt(SLOW, seg), sosfiltfilt(RIP, seg)
    zoom = (t >= -.06) & (t <= .06)
    fig, ax = plt.subplots(2, 2, figsize=(6.5, 3.7))
    p = ax[0, 0]; p.plot(t, seg - np.median(seg), color=BLUE, lw=.8, label="stored"); p.plot(t, slow, color="#D55E00", lw=1, label="1-30 Hz")
    p.axvline(0, color="gray", ls=":"); p.set(xlim=(-.25, .25), xlabel="Time from peak (s)", ylabel="Stored units", title="±250 ms context"); p.legend(frameon=False, fontsize=6)
    p = ax[0, 1]; p.plot(t[zoom], (seg - np.median(seg))[zoom], ".-", color=BLUE, ms=3, lw=.7, label="stored, centered")
    p.plot(t[zoom], rip[zoom], ".-", color="#E69F00", ms=2, lw=.7, label="120-200 Hz")
    p.set(xlabel="Time from peak (s)", title=f"±60 ms zoom (raw cycles = {int(r.raw_cycles)})"); p.legend(frameon=False, fontsize=6)
    snips = np.stack([np.asarray(x[ch][pk + o - 64:pk + o + 64]) for o in (0, -200, 200)])
    fr, ps = periodogram(snips, fs=FS, window="hann", detrend="linear")
    p = ax[1, 0]; p.semilogy(fr, ps[0], color=BLUE, label="event"); p.semilogy(fr, ps[1:].mean(0), color=GR, label="flanks")
    p.axvspan(140, 200, color="gray", alpha=.15); p.axvline(r.peak_hz, color="#D55E00", ls="--", lw=.8)
    p.set(xlim=(50, 245), xlabel="Frequency (Hz)", ylabel="Units²/Hz", title=f"Spectrum (peak {r.peak_hz:.0f} Hz, ratio {r.spectral_ratio:.1f})"); p.legend(frameon=False, fontsize=6)
    segs = {c: sosfiltfilt(RIP, window(x[c], pk)) for c in fixed}
    sc = max(np.abs(v[zoom]).max() for v in segs.values()) * 2.2
    p = ax[1, 1]
    for j, c in enumerate(fixed):
        p.plot(t[zoom], segs[c][zoom] + j * sc, color=BLUE if c == ch else "#9AA5B1", lw=.9 if c == ch else .7)
    p.set_yticks([j * sc for j in range(len(fixed))]); p.set_yticklabels([f"ch {c}" + (" <" if c == ch else "") for c in fixed])
    p.set(xlabel="Time from peak (s)", title="Fixed channels, 120-200 Hz, same time")
    fig.suptitle(f"Event {i + 1}: mouse {m}, Area {a}, channel {ch}, t = {r.peak_s:.2f} s", fontsize=8.5, fontweight="bold", x=.02, ha="left")
    fig.tight_layout(rect=(0, 0, 1, .95)); fig.savefig(OUT / f"ev{i + 1:02d}.png", dpi=200); plt.close(fig)
    others = [c for c in fixed if c != ch]
    ref = segs[ch][1500 - 30:1500 + 31]
    corr = [float(np.corrcoef(ref, segs[o][1500 - 30:1500 + 31])[0, 1]) for o in others]
    amp = [float(np.sqrt((segs[o][1500 - 30:1500 + 31] ** 2).mean() / (ref ** 2).mean())) for o in others]
    near = feat[(feat.mouse == m) & (feat.area == a) & (feat.channel != ch) & ((feat.peak_s - r.peak_s).abs() <= .05)]
    nl = []
    for _, q in near.iterrows():
        fails = [n for n, bad in (("spectral", q.spectral_ratio < 3), ("transient", q.transient_ratio < 2), ("cycles", q.raw_cycles < 4)) if bad]
        nl.append(dict(channel=int(q.channel), dt_ms=round(float((q.peak_s - r.peak_s) * 1000), 1), spectral=round(float(q.spectral_ratio), 2),
                       transient=round(float(q.transient_ratio), 2), cycles=int(q.raw_cycles), fails=fails))
    events.append(dict(n=i + 1, mouse=m, area=a, channel=ch, peak_s=float(r.peak_s), peak_z=float(r.peak_z), spectral=float(r.spectral_ratio),
                       peak_hz=float(r.peak_hz), transient=float(r.transient_ratio), cycles=int(r.raw_cycles), slow=float(r.slow_z),
                       fixed=fixed, corr=corr, amp=amp, near=nl))
json.dump(dict(events=events, rest=rest.round(3).to_dict("records")), open(OUT / "events.json", "w"))
print(f"{len(events)} events passing all single-channel checks; {len(rest)} more pass only the raw-cycle gate")
