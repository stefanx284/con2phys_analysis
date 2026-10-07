"""Exploratory second-stage screening, NOT a validated biological SWR detector."""
from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd
from scipy.ndimage import maximum_filter1d
from scipy.signal import butter, detrend, find_peaks, periodogram, sosfiltfilt
from con2phys_data import load_mouse

FS = 500
PARAMETERS = dict(fs=FS, channel_quantiles=[.25, .5, .75], context_half_samples=64,
                  flank_offset_samples=200, peak_band_hz=[140, 200],
                  background_fit_hz=[[65, 110], [210, 240]],
                  primary_prominence_ratio=3, transient_power_ratio=2,
                  raw_min_cycles=4, raw_peak_gap_samples=[2, 4],
                  coincidence_s=.05, slow_band_hz=[1, 30], slow_z=2,
                  raw_artifact_mad=12, artifact_padding_samples=314)


def features(x, peak):
    """Unfiltered 256-ms spectrum, flanking power, and raw-cycle diagnostic.

    The fitted log-log background is a heuristic, not a validated aperiodic fit.
    Raw cycles: five prominent maxima with consecutive gaps of 2--4 samples.
    """
    snippets = [np.asarray(x[peak + offset - 64:peak + offset + 64])
                for offset in (0, -200, 200)]
    if any(len(y) != 128 for y in snippets):
        raise ValueError('Event lacks complete spectral context')
    f, p = periodogram(np.stack(snippets), fs=FS, window='hann', detrend='linear')
    tiny = np.finfo(float).tiny
    fit = ((f >= 65) & (f <= 110)) | ((f >= 210) & (f <= 240))
    slope, intercept = np.polyfit(np.log(f[fit]), np.log(np.maximum(p[0, fit], tiny)), 1)
    bg = np.exp(intercept + slope * np.log(np.maximum(f, 1)))
    peaks, _ = find_peaks(p[0])
    peaks = peaks[(f[peaks] >= 140) & (f[peaks] <= 200)]
    ix = peaks[np.argmax(p[0, peaks] / np.maximum(bg[peaks], tiny))] if len(peaks) else None
    prominence = float(p[0, ix] / max(bg[ix], tiny)) if ix is not None else 0.
    band = (f >= 120) & (f <= 200)
    powers = p[:, band].sum(axis=1)
    transient = float(powers[0] / max(powers[1:].mean(), tiny))
    # Check 100 ms around peak, with only linear detrending; no ripple filtering.
    raw = detrend(np.asarray(x[peak - 25:peak + 26]))
    maxima, _ = find_peaks(raw, prominence=.1 * np.ptp(raw))
    longest = run = 0
    for gap in np.diff(maxima):
        run = run + 1 if 2 <= gap <= 4 else 0
        longest = max(longest, run)
    return dict(spectral_ratio=prominence, peak_hz=float(f[ix]) if ix is not None else np.nan,
                transient_ratio=transient, raw_cycles=longest)


def deduplicate(frame, min_channels=2):
    """Fixed-anchor 50-ms groups; count distinct channels, never chained gaps."""
    groups = []
    ordered = frame.sort_values('peak_s')
    records = ordered.to_dict('records')
    i = 0
    while i < len(records):
        j = i + 1
        while j < len(records) and records[j]['peak_s'] - records[i]['peak_s'] <= .05:
            j += 1
        group = records[i:j]
        if len({r['channel'] for r in group}) >= min_channels:
            best = max(group, key=lambda r: r['spectral_ratio'])
            groups.append(dict(best, coincident_channels=len({r['channel'] for r in group})))
        i = j
    return pd.DataFrame(groups, columns=list(frame.columns) + ['coincident_channels'])


def summarize(features_frame, exposure, ratio=3, cycles=True, min_channels=2, slow=False):
    rows, events = [], []
    for row in exposure.itertuples(index=False):
        f = features_frame.loc[(features_frame.mouse == row.mouse) & (features_frame.area == row.area)]
        keep = (f.spectral_ratio >= ratio) & (f.transient_ratio >= 2)
        if cycles:
            keep &= f.raw_cycles >= 4
        if slow:
            keep &= f.slow_z >= 2
        accepted = deduplicate(f.loc[keep], min_channels)
        baseline = deduplicate(f, min_channels)
        valid = row.valid_fraction >= .8
        rows.append(dict(mouse=row.mouse, area=row.area, valid_s=row.valid_s,
                         valid_fraction=row.valid_fraction, eligible_channel_events=len(f),
                         screened_channel_events=int(keep.sum()), count=len(accepted),
                         rate=len(accepted) / (row.valid_s / 60) if valid else np.nan,
                         baseline_rate=len(baseline) / (row.valid_s / 60) if valid else np.nan))
        events.append(accepted)
    return pd.DataFrame(rows), pd.concat(events, ignore_index=True)


def run_review(root, mice=range(1, 19)):
    root = Path(root)
    output = root / 'output/q3-review'
    output.mkdir(parents=True, exist_ok=True)
    all_features, all_exposure = [], []
    code_hash = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    for mouse in mice:
        previous = root / f'output/q123/mouse_{mouse:02d}'
        if not (previous / 'complete.json').exists():
            raise FileNotFoundError('Run notebook 02 first: missing Q3 candidates')
        provenance = dict(parameters=PARAMETERS, code_hash=code_hash,
                          previous=json.loads((previous / 'complete.json').read_text()))
        fingerprint = hashlib.sha256(json.dumps(provenance, sort_keys=True).encode()).hexdigest()
        folder = output / f'mouse_{mouse:02d}'
        marker = folder / 'complete.json'
        cached = marker.exists() and all((folder / f).exists() for f in ['features.csv.gz', 'exposure.csv'])
        if cached and json.loads(marker.read_text()).get('fingerprint') == fingerprint:
            print(f'Mouse {mouse:02d}: reuse review checkpoint', flush=True)
        else:
            print(f'Mouse {mouse:02d}: screen fixed channels', flush=True)
            _, _, arrays = load_mouse(root / 'py-files', root / 'output/data-cache', mouse)
            candidates = pd.read_csv(previous / 'events.csv.gz')
            rows, exposure = [], []
            for area in (1, 2, 3):
                lfp = arrays[f'lfp_{area}']
                channels = np.unique(np.rint((lfp.shape[0] - 1) * np.array([.25, .5, .75])).astype(int))
                assert len(channels) == 3
                common = np.ones(lfp.shape[1], dtype=bool)
                for channel in channels:
                    x = lfp[channel]
                    if not np.isfinite(x).all():
                        raise ValueError('Nonfinite fixed channel')
                    center = np.median(x)
                    scale = 1.4826 * np.median(np.abs(x - center))
                    if scale <= 0:
                        common[:] = False
                        break
                    # 100-ms artifact guard + 528-ms spectral/flank context.
                    invalid = maximum_filter1d((np.abs(x - center) > 12 * scale).astype(np.uint8),
                                               size=629, mode='nearest').astype(bool)
                    common &= ~invalid
                common[:500] = False
                common[-500:] = False
                exposure.append(dict(mouse=mouse, area=area, channels=','.join(map(str, channels)),
                                     valid_s=common.sum() / FS, valid_fraction=common.mean()))
                if common.mean() < .8:
                    continue
                for channel in channels:
                    x = lfp[channel]
                    slow = sosfiltfilt(butter(4, [1, 30], fs=FS, btype='bandpass', output='sos'), x)
                    slow = (slow - slow[common].mean()) / slow[common].std()
                    chosen = candidates.loc[(candidates.area == area) & (candidates.channel == channel)]
                    for event in chosen.itertuples(index=False):
                        peak = round(event.peak_s * FS)
                        if not common[peak]:
                            continue
                        feat = features(x, peak)
                        rows.append(dict(mouse=mouse, area=area, channel=int(channel), peak_s=event.peak_s,
                                         peak_z=event.peak_z, **feat,
                                         slow_z=float(np.abs(slow[peak - 25:peak + 26]).max())))
            folder.mkdir(parents=True, exist_ok=True)
            columns = ['mouse', 'area', 'channel', 'peak_s', 'peak_z', 'spectral_ratio',
                       'peak_hz', 'transient_ratio', 'raw_cycles', 'slow_z']
            pd.DataFrame(rows, columns=columns).to_csv(folder / 'features.csv.gz', index=False)
            pd.DataFrame(exposure).to_csv(folder / 'exposure.csv', index=False)
            marker.write_text(json.dumps(dict(fingerprint=fingerprint, **provenance), indent=2))
        all_features.append(pd.read_csv(folder / 'features.csv.gz'))
        all_exposure.append(pd.read_csv(folder / 'exposure.csv'))
    return pd.concat(all_features, ignore_index=True), pd.concat(all_exposure, ignore_index=True)
