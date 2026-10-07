"""Explicit, reproducible Q1-Q3 estimators; see notebook 02 for their interpretation."""
from dataclasses import asdict, dataclass
from pathlib import Path
import hashlib
import json
import platform
import zipfile

import numpy as np
import pandas as pd
import scipy
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import butter, sosfiltfilt, welch

from con2phys_data import LFP_FS, load_mouse


@dataclass(frozen=True)
class Settings:
    fs: float = LFP_FS
    lfp_start_s: float = 0.0
    welch_window_s: float = 4.0
    ripple_low_hz: float = 120.0
    ripple_high_hz: float = 200.0
    filter_order: int = 4
    rms_window_ms: float = 10.0
    boundary_z: float = 2.0
    peak_thresholds: tuple = (4.0, 5.0, 6.0)
    primary_peak_z: float = 5.0
    min_duration_ms: float = 20.0
    max_duration_ms: float = 200.0
    merge_gap_ms: float = 20.0
    edge_exclusion_s: float = 1.0
    raw_artifact_mad: float = 12.0
    artifact_pad_ms: float = 100.0
    min_valid_fraction: float = 0.8


def band_power(x, cfg):
    """Welch on the complete finite channel, integrating endpoints 1 and 100 Hz."""
    nperseg = round(cfg.welch_window_s * cfg.fs)
    if len(x) < nperseg or not np.isfinite(x).all():
        raise ValueError('Welch requires a finite channel at least one window long')
    f, p = welch(x, fs=cfg.fs, window='hann', nperseg=nperseg,
                 noverlap=nperseg // 2, detrend='constant', scaling='density', average='mean')
    keep = (f >= 1) & (f <= 100)
    power = np.trapezoid(p[keep], f[keep])
    covered = nperseg + ((len(x) - nperseg) // (nperseg // 2)) * (nperseg // 2)
    return float(power), f, p, (len(x) - covered) / cfg.fs


def excursions(z, valid, cfg):
    """Merge low-threshold excursions, reject edges/artifacts, return event bounds.

    Stop indices are exclusive. Threshold-independent duration filtering is done
    before applying the 4/5/6-SD peak criteria, so those counts are nested.
    """
    active = (z >= cfg.boundary_z) & valid
    transitions = np.diff(np.r_[False, active, False].astype(np.int8))
    starts, stops = np.flatnonzero(transitions == 1), np.flatnonzero(transitions == -1)
    merged = []
    gap = round(cfg.merge_gap_ms / 1000 * cfg.fs)
    for start, stop in zip(starts, stops):
        if merged and start - merged[-1][1] <= gap and valid[merged[-1][1]:start].all():
            merged[-1][1] = int(stop)
        else:
            merged.append([int(start), int(stop)])
    events = []
    for start, stop in merged:
        duration_ms = (stop - start) / cfg.fs * 1000
        # Reject incomplete excursions abutting an invalid interval or record edge.
        if start == 0 or stop == len(z) or not valid[start - 1:stop + 1].all():
            continue
        if cfg.min_duration_ms <= duration_ms <= cfg.max_duration_ms:
            peak = start + int(np.argmax(z[start:stop]))
            events.append((start, stop, peak, float(z[peak])))
    return events


def ripple_candidates(x, cfg):
    """Screen candidates, not confirmed hippocampal sharp-wave ripples."""
    if not 0 < cfg.ripple_low_hz < cfg.ripple_high_hz < cfg.fs / 2:
        raise ValueError('Ripple band must lie strictly below Nyquist')
    if not np.isfinite(x).all():
        raise ValueError('Nonfinite channel cannot be filtered')
    # Full-channel robust location/scale; no pooled normalization between areas.
    median = np.median(x)
    raw_scale = 1.4826 * np.median(np.abs(x - median))
    if raw_scale <= 0:
        return {'status': 'zero_raw_MAD', 'valid_s': 0.0}, [], None
    artifact = np.abs(x - median) > cfg.raw_artifact_mad * raw_scale
    pad = round(cfg.artifact_pad_ms / 1000 * cfg.fs)
    artifact = maximum_filter1d(artifact.astype(np.uint8), size=2 * pad + 1, mode='nearest').astype(bool)
    valid = ~artifact
    edge = round(cfg.edge_exclusion_s * cfg.fs)
    if edge:
        valid[:edge] = False
        valid[-edge:] = False
    info = {'valid_s': float(valid.sum() / cfg.fs),
            'valid_fraction': float(valid.mean()), 'raw_scale': float(raw_scale)}
    if valid.mean() < cfg.min_valid_fraction:
        return dict(info, status='too_little_valid_time'), [], None
    sos = butter(cfg.filter_order, [cfg.ripple_low_hz, cfg.ripple_high_hz],
                 btype='bandpass', fs=cfg.fs, output='sos')
    filtered = sosfiltfilt(sos, x)
    smooth_samples = max(1, round(cfg.rms_window_ms / 1000 * cfg.fs))
    rms = np.sqrt(np.maximum(uniform_filter1d(filtered * filtered, size=smooth_samples), 0))
    center, scale = float(rms[valid].mean()), float(rms[valid].std())
    if scale <= 0:
        return dict(info, status='zero_envelope_SD'), [], None
    z = (rms - center) / scale
    events = excursions(z, valid, cfg)
    info.update(status='ok', envelope_mean=center, envelope_sd=scale)
    for threshold in cfg.peak_thresholds:
        count = sum(e[3] >= threshold for e in events)
        info[f'count_z{threshold:g}'] = count
        info[f'rate_z{threshold:g}'] = count / (info['valid_s'] / 60)
    return info, events, (filtered, z)


def summarize_mouse(mouse, data_dir, cache_dir, cfg):
    units, trials, arrays = load_mouse(data_dir, cache_dir, mouse)
    lengths = {arrays[f'lfp_{area}'].shape[1] for area in (1, 2, 3)}
    if len(lengths) != 1:
        raise ValueError(f'Mouse {mouse}: unequal recording lengths')
    duration = lengths.pop() / cfg.fs
    spikes, clusters = arrays['spikes'], arrays['clusters']
    if len(spikes) != len(clusters) or not np.isfinite(spikes).all():
        raise ValueError(f'Mouse {mouse}: malformed spike arrays')
    if not np.isin(clusters, units.cluster_id).all():
        raise ValueError(f'Mouse {mouse}: unknown unit ID')
    inside = (spikes >= cfg.lfp_start_s) & (spikes < cfg.lfp_start_s + duration)
    # Whole-file count / duration is invariant to timestamp origin. Do not discard
    # negative timestamps; retain an explicit audit for future time-aligned work.
    if np.ptp(spikes) > duration + 1 / cfg.fs:
        raise ValueError(f'Mouse {mouse}: spike span exceeds LFP duration by more than one sample')
    ids, counts = np.unique(clusters, return_counts=True)
    units = units.copy()
    units['mouse'] = mouse
    units['duration_s'] = duration
    units['spike_count'] = units.cluster_id.map(pd.Series(counts, index=ids)).fillna(0).astype(int)
    units['rate_hz'] = units.spike_count / duration
    channel_rows, event_rows, spectra, examples = [], [], {}, {}
    for area in (1, 2, 3):
        lfp = arrays[f'lfp_{area}']
        psds = []
        for channel in range(lfp.shape[0]):
            x = np.asarray(lfp[channel], dtype=float)
            row = {'mouse': mouse, 'area': area, 'channel': channel, 'duration_s': duration}
            if not np.isfinite(x).all():
                channel_rows.append(dict(row, q2_status='nonfinite', q3_status='nonfinite'))
                continue
            if np.ptp(x) == 0:
                channel_rows.append(dict(row, q2_status='flat', q3_status='flat'))
                continue
            power, f, p, tail_s = band_power(x, cfg)
            row.update(q2_status='ok', power_1_100=power, welch_tail_s=tail_s)
            psds.append(p)
            info, events, processed = ripple_candidates(x, cfg)
            row.update({('q3_status' if key == 'status' else key): value for key, value in info.items()})
            channel_rows.append(row)
            primary = [e for e in events if e[3] >= cfg.primary_peak_z]
            for start, stop, peak, zpeak in primary:
                event_rows.append({'mouse': mouse, 'area': area, 'channel': channel,
                                   'start_s': cfg.lfp_start_s + start / cfg.fs,
                                   'stop_s': cfg.lfp_start_s + stop / cfg.fs,
                                   'peak_s': cfg.lfp_start_s + peak / cfg.fs, 'peak_z': zpeak})
            # Fixed central channel; typical and strongest surviving event, no winner selection.
            if channel == lfp.shape[0] // 2 and primary and processed is not None:
                ranked = sorted(primary, key=lambda e: e[3])
                for label, event in [('typical', ranked[len(ranked) // 2]), ('strongest', ranked[-1])]:
                    start, stop, peak, zpeak = event
                    half = round(.5 * cfg.fs)
                    lo, hi = max(0, peak - half), min(len(x), peak + half + 1)
                    key = f'a{area}_{label}'
                    examples[key + '_signals'] = np.vstack([
                        (np.arange(lo, hi) - peak) / cfg.fs, x[lo:hi],
                        processed[0][lo:hi], processed[1][lo:hi]])
                    examples[key + '_info'] = np.array([mouse, area, channel,
                        cfg.lfp_start_s + peak / cfg.fs, (start - peak) / cfg.fs,
                        (stop - peak) / cfg.fs, zpeak])
        if psds:
            spectra[f'area_{area}'] = np.mean(psds, axis=0)
            spectra['frequency'] = f
    channels = pd.DataFrame(channel_rows)
    rows = []
    for area in (1, 2, 3):
        u = units.loc[units.brain_area == area]
        c = channels.loc[channels.area == area]
        q2 = c.loc[c.q2_status == 'ok']
        q3 = c.loc[c.q3_status == 'ok']
        row = {'mouse': mouse, 'area': area, 'duration_s': duration, 'n_units': len(u),
               'spike_min_s': float(spikes.min()), 'spike_max_s': float(spikes.max()),
               'spikes_outside_zero_based_lfp': int((~inside).sum()),
               'rate_hz': u.rate_hz.mean(), 'median_unit_rate_hz': u.rate_hz.median(),
               'n_channels': len(c), 'q2_n_channels': len(q2), 'q3_n_channels': len(q3),
               'power_1_100': q2.power_1_100.mean() if len(q2) else np.nan,
               'median_channel_power': q2.power_1_100.median() if len(q2) else np.nan}
        for threshold in cfg.peak_thresholds:
            key = f'rate_z{threshold:g}'
            row[key] = q3[key].mean() if len(q3) else np.nan
            row[f'median_{key}'] = q3[key].median() if len(q3) else np.nan
        rows.append(row)
    return pd.DataFrame(rows), units, channels, pd.DataFrame(event_rows,
        columns=['mouse', 'area', 'channel', 'start_s', 'stop_s', 'peak_s', 'peak_z']), spectra, examples


def run_dataset(data_dir, cache_dir, output_dir, cfg=Settings(), mice=range(1, 19)):
    """Per-mouse checkpoints keyed by source, parameters, versions and archive CRCs."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    summary, all_units, all_channels = [], [], []
    for mouse in mice:
        with zipfile.ZipFile(Path(data_dir) / f'{mouse}.zip') as archive:
            archive_id = [(i.filename, i.CRC, i.file_size) for i in archive.infolist()]
        provenance = {'settings': asdict(cfg), 'archive': archive_id,
                      'code_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                      'loader_sha256': hashlib.sha256(Path(__file__).with_name('con2phys_data.py').read_bytes()).hexdigest(),
                      'numpy': np.__version__, 'scipy': scipy.__version__,
                      'pandas': pd.__version__, 'python': platform.python_version()}
        fingerprint = hashlib.sha256(json.dumps(provenance, sort_keys=True).encode()).hexdigest()
        folder = output_dir / f'mouse_{mouse:02d}'
        marker = folder / 'complete.json'
        expected = ['summary.csv', 'units.csv', 'channels.csv', 'events.csv.gz', 'spectra.npz', 'examples.npz']
        cached = marker.exists() and all((folder / f).exists() for f in expected)
        cached = cached and json.loads(marker.read_text()).get('fingerprint') == fingerprint
        if cached:
            print(f'Mouse {mouse:02d}: reuse matching analysis checkpoint', flush=True)
        else:
            print(f'Mouse {mouse:02d}: loading and analyzing all units/channels', flush=True)
            result, units, channels, events, spectra, examples = summarize_mouse(mouse, data_dir, cache_dir, cfg)
            folder.mkdir(parents=True, exist_ok=True)
            result.to_csv(folder / 'summary.csv', index=False)
            units.to_csv(folder / 'units.csv', index=False)
            channels.to_csv(folder / 'channels.csv', index=False)
            events.to_csv(folder / 'events.csv.gz', index=False, compression='gzip')
            np.savez_compressed(folder / 'spectra.npz', **spectra)
            np.savez_compressed(folder / 'examples.npz', **examples)
            marker.write_text(json.dumps({'fingerprint': fingerprint, **provenance}, indent=2) + '\n')
            print(f'Mouse {mouse:02d}: complete; {len(channels)} channels, {len(events)} channel-events', flush=True)
        summary.append(pd.read_csv(folder / 'summary.csv'))
        all_units.append(pd.read_csv(folder / 'units.csv'))
        all_channels.append(pd.read_csv(folder / 'channels.csv'))
    return pd.concat(summary, ignore_index=True), pd.concat(all_units, ignore_index=True), pd.concat(all_channels, ignore_index=True)


def compare_areas(summary, metric, direction, seed=284, n_boot=20_000, exclude_mice=()):
    """Paired mouse bootstrap, marginal 95% and Bonferroni three-pair intervals."""
    frame = summary.loc[~summary.mouse.isin(exclude_mice)]
    wide = frame.pivot(index='mouse', columns='area', values=metric).reindex(columns=[1, 2, 3])
    complete = wide.dropna()
    if len(complete) < 3:
        raise ValueError(f'Not enough complete mice for {metric}')
    values = complete.to_numpy(dtype=float)
    if not np.isfinite(values).all():
        raise ValueError('Nonfinite mouse-level estimates')
    rng = np.random.default_rng(seed)
    bootstrap = values[rng.integers(0, len(values), size=(n_boot, len(values)))].mean(axis=1)
    marginal = np.quantile(bootstrap, [.025, .975], axis=0)
    means = values.mean(axis=0)
    table = pd.DataFrame({'area': [1, 2, 3], 'mean': means, 'ci_low': marginal[0],
                          'ci_high': marginal[1], 'n_mice': len(values)})
    pairs = []
    for a, b in [(1, 2), (1, 3), (2, 3)]:
        draws = bootstrap[:, a - 1] - bootstrap[:, b - 1]
        low, high = np.quantile(draws, [.05 / 6, 1 - .05 / 6])
        pairs.append({'area_a': a, 'area_b': b, 'difference_a_minus_b': means[a - 1] - means[b - 1],
                      'simultaneous_ci_low': low, 'simultaneous_ci_high': high})
    pairs = pd.DataFrame(pairs)
    candidate = int(np.argmin(means) + 1 if direction == 'lowest' else np.argmax(means) + 1)
    separates = True
    for other in (1, 2, 3):
        if other == candidate:
            continue
        diff = bootstrap[:, candidate - 1] - bootstrap[:, other - 1]
        low, high = np.quantile(diff, [.05 / 6, 1 - .05 / 6])
        separates &= (high < 0) if direction == 'lowest' else (low > 0)
    answer = f'Brain area {candidate}' if separates else 'Not enough data / no differences'
    return {'table': table, 'pairs': pairs, 'answer': answer, 'descriptive_extreme': candidate,
            'mice': complete.index.tolist(), 'excluded_incomplete': wide.index[wide.isna().any(axis=1)].tolist(),
            'wide': complete}
