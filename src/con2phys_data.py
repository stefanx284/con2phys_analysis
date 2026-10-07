"""Small loaders for the trusted local CON2PHYS NumPy archives."""
from pathlib import Path
import shutil
import tempfile
import zipfile

import numpy as np
import pandas as pd

LFP_FS = 500.0
WAVEFORM_FS = 30_000.0
EVENTS = ['trial_start', 'stim_start', 'outcome', 'trial_end']


def read_npy_header(stream):
    version = np.lib.format.read_magic(stream)
    if version == (1, 0):
        shape, fortran, dtype = np.lib.format.read_array_header_1_0(stream)
    elif version == (2, 0):
        shape, fortran, dtype = np.lib.format.read_array_header_2_0(stream)
    else:
        raise ValueError(f'Unsupported NPY header version: {version}')
    return shape, dtype


def read_small(archive, mouse):
    """Read trusted pickled unit metadata plus the small trial CSV only."""
    with archive.open(f'{mouse}/brain_area.npy') as stream:
        metadata = np.load(stream, allow_pickle=True).item()
    units = pd.DataFrame({
        'cluster_id': np.asarray(metadata['cluster_id']).reshape(-1),
        'brain_area': np.asarray(metadata['brain_area']).reshape(-1),
    })
    units.index.name = 'waveform_row'
    if units.cluster_id.duplicated().any():
        raise ValueError(f'Mouse {mouse}: duplicate cluster IDs')
    if not units.brain_area.isin([1, 2, 3]).all():
        raise ValueError(f'Mouse {mouse}: unexpected area labels')
    with archive.open(f'{mouse}/trial_data.csv') as stream:
        trials = pd.read_csv(stream, encoding='utf-8-sig', index_col=0)
    trials.index.name = 'trial_id'
    return units, trials


def inventory(data_dir):
    """Read all headers and small metadata, without loading LFP or spikes."""
    rows, classes, files = [], [], []
    for mouse in range(1, 19):
        path = Path(data_dir) / f'{mouse}.zip'
        with zipfile.ZipFile(path) as archive:
            units, trials = read_small(archive, mouse)
            shapes = {}
            for name in ['spikes', 'clusters', 'waveforms', 'lfp_1', 'lfp_2', 'lfp_3']:
                member = f'{mouse}/{name}.npy'
                with archive.open(member) as stream:
                    shape, dtype = read_npy_header(stream)
                shapes[name] = shape
                files.append(dict(mouse=mouse, file=name, shape=str(shape),
                                  dtype=str(dtype), bytes=archive.getinfo(member).file_size))
            assert shapes['spikes'] == shapes['clusters']
            assert shapes['waveforms'] == (len(units), 128)
            lengths = {shapes[f'lfp_{a}'][1] for a in (1, 2, 3)}
            assert len(lengths) == 1, f'Mouse {mouse}: inconsistent LFP lengths'
            row = dict(mouse=mouse, trials=len(trials), units=len(units),
                       duration_min=lengths.pop() / LFP_FS / 60)
            for area in (1, 2, 3):
                row[f'units_{area}'] = int((units.brain_area == area).sum())
                row[f'channels_{area}'] = shapes[f'lfp_{area}'][0]
            rows.append(row)
            for variable in ['variable_A', 'variable_B', 'variable_C']:
                for label, count in trials[variable].value_counts(dropna=False).items():
                    classes.append(dict(mouse=mouse, variable=variable, label=label, count=count))
    return pd.DataFrame(rows).set_index('mouse'), pd.DataFrame(classes), pd.DataFrame(files)


def cache_numeric(archive, member, cache_dir):
    """Extract one explicitly selected array atomically; reuse unchanged archives.

    Cache keys include the ZIP member's CRC and size. Fresh extraction reads the
    complete member (ZIP CRC checked by zipfile). Reused caches receive a size
    check only; remove the specific cache file to force a fresh integrity check.
    """
    info = archive.getinfo(member)
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    target = cache_dir / f'{Path(member).stem}-{info.CRC:08x}-{info.file_size}.npy'
    if target.exists() and target.stat().st_size == info.file_size:
        return target
    if shutil.disk_usage(cache_dir).free < info.file_size + 100_000_000:
        raise OSError(f'Not enough disk space to cache {member}')
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=cache_dir, suffix='.partial', delete=False) as out:
            temporary = Path(out.name)
            with archive.open(member) as source:
                shutil.copyfileobj(source, out, length=8 * 1024 * 1024)
        temporary.replace(target)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return target


def load_mouse(data_dir, cache_dir, mouse=1):
    """Cache numeric arrays for one mouse and open read-only memory maps."""
    mouse = int(mouse)
    with zipfile.ZipFile(Path(data_dir) / f'{mouse}.zip') as archive:
        units, trials = read_small(archive, mouse)
        arrays = {}
        for name in ['spikes', 'clusters', 'waveforms', 'lfp_1', 'lfp_2', 'lfp_3']:
            path = cache_numeric(archive, f'{mouse}/{name}.npy', Path(cache_dir) / str(mouse))
            arrays[name] = np.load(path, mmap_mode='r', allow_pickle=False)
    return units, trials, arrays
