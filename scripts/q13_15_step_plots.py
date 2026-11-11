"""Step-by-step explanatory figures for Q13 (dimensionality), Q14 (modularity)
and Q15 (signal complexity), drawn from ONE example mouse.

The analysis functions are NOT re-implemented: the code cells that define them
are executed straight out of the question notebooks, so the figures always use
exactly the notebook's code. Run from the repo root:

    python scripts/q13_15_step_plots.py [--mouse 9]

Writes PNGs into plots/q13_dimensionality/steps/, plots/q14_modularity/steps/
and plots/q15_signal_complexity/steps/.
"""
import argparse, json, math, sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from scipy.ndimage import maximum_filter1d
from scipy.signal import butter, sosfiltfilt

ROOT = Path(__file__).resolve().parents[1]
COLORS = {1: '#0072B2', 2: '#D55E00', 3: '#009E73'}
plt.rcParams.update({'figure.dpi': 110, 'axes.spines.top': False, 'axes.spines.right': False,
                     'font.size': 9, 'axes.titlesize': 10, 'axes.titleweight': 'bold'})


def load_namespace(name, cells):
    """Execute the listed code cells of a question notebook; return the namespace."""
    nb = json.loads((ROOT / 'notebooks' / 'questions' / f'{name}.ipynb').read_text())
    ns = {'__name__': 'nbns', 'np': np, 'math': math, 'pd': pd}
    for i in cells:
        src = ''.join(nb['cells'][i]['source'])
        if 'display(pd.Series(versions' in src:       # skip only the version printout
            src = src.replace('display(pd.Series(versions, name=\'version\'))', '')
        exec(compile(src, f'{name}[cell {i}]', 'exec'), ns)
    return ns


def panel(ax, letter, title):
    ax.set_title(f'{letter}  {title}', loc='left')


def paired_panel(ax, est, col, ylabel, title, letter):
    """Per-mouse paired lines across the three areas plus the equal-weight mean."""
    wide = est.pivot(index='mouse', columns='area', values=col)
    for m, row in wide.iterrows():
        ax.plot([1, 2, 3], row.values, color='0.75', lw=.8, zorder=1)
    for a in (1, 2, 3):
        ax.scatter([a] * len(wide), wide[a], s=14, color=COLORS[a], alpha=.7, zorder=2)
    means = wide.mean()
    ax.plot([1, 2, 3], means.values, color='k', lw=2, marker='D', zorder=3)
    for a in (1, 2, 3):
        ax.annotate(f'mean {means[a]:.3g}', (a, 0), xycoords=('data', 'axes fraction'), xytext=(0, 4),
                    textcoords='offset points', ha='center', va='bottom', fontsize=8, weight='bold')
    ax.set_xticks([1, 2, 3], ['Area 1', 'Area 2', 'Area 3'])
    ax.set_ylabel(ylabel)
    panel(ax, letter, title)


# ----------------------------------------------------------------------------- Q13
def q13(mouse):
    ns = load_namespace('q13_dimensionality', [2, 4, 10, 11, 13, 15, 16, 17, 19, 20])
    cfg = ns['Settings']()
    units, trials, duration, trains, arrays = ns['load_trains'](mouse, ns['DATA_DIR'], ns['CACHE_DIR'])
    bins = np.arange(math.floor(duration / cfg.bin_s) + 1) * cfg.bin_s
    counts = ns['interval_counts'](trains, bins[:-1], bins[1:])
    groups = ns['eligible_groups'](units, counts, cfg.min_spikes)
    n_match, rng, sets = ns['matched_subsamples'](groups, cfg.matched_units_cap, cfg.subsamples, cfg.seed, mouse)
    audit, good = ns['validate_trials'](trials, duration)
    stim, outcome = good.stim_start.to_numpy(), good.outcome.to_numpy()
    ep_starts = np.concatenate([s + np.arange(math.floor((o - s) / cfg.bin_s)) * cfg.bin_s
                                for s, o in zip(stim, outcome)])
    ep_counts = ns['interval_counts'](trains, ep_starts, ep_starts + cfg.bin_s)
    PR, corr = ns['participation_ratio'], ns['corr']

    # re-derive the notebook result and check it matches the saved checkpoint table
    saved = pd.read_csv(ROOT / 'output' / 'q13' / 'all_mouse_area_estimates.csv')
    mine = [np.mean([PR(corr(ep_counts[:, s[a - 1]])) for s in sets]) for a in (1, 2, 3)]
    ref = saved[saved.mouse == mouse].sort_values('area').value.to_numpy()
    assert np.allclose(mine, ref), (mine, ref)

    sel = sets[0]
    fig = plt.figure(figsize=(16, 9.5), constrained_layout=True)
    gs = GridSpec(2, 3, figure=fig)
    fig.suptitle(f'Q13 - dimensionality (participation ratio), worked example: mouse {mouse}', fontsize=13, weight='bold')

    # A: timeline of trials + epochs
    ax = fig.add_subplot(gs[0, 0])
    t0 = stim[10] - 3
    show = (good.stim_start > t0) & (good.trial_start < t0 + 40)
    for _, r in good[show].iterrows():
        ax.axvspan(r.trial_start, r.trial_end, color='0.92', lw=0)
        ax.axvspan(r.stim_start, r.outcome, color='#F0E442', alpha=.6, lw=0)
    for k, u in enumerate(sel[0]):
        tr = trains[u]; tr = tr[(tr > t0) & (tr < t0 + 40)]
        ax.vlines(tr, k - .4, k + .4, color=COLORS[1], lw=.7)
    ax.set_xlim(t0, t0 + 40); ax.set_xlabel('time (s)'); ax.set_ylabel('unit (matched subsample, area 1)')
    ax.set_yticks([])
    ax.text(.01, .01, 'grey = trial   yellow = stim -> outcome epoch (only yellow is analysed)',
            transform=ax.transAxes, fontsize=7.5, va='bottom', bbox=dict(fc='w', alpha=.8, lw=0))
    panel(ax, 'A', '1. Keep only stim -> outcome epochs')

    # B: zoom of one epoch with bin grid
    ax = fig.add_subplot(gs[0, 1])
    k0 = int(np.argmax(np.where(np.arange(len(stim)) > 5, outcome - stim, 0))) if False else int(np.argsort(outcome - stim)[len(stim) // 2])
    s0, o0 = stim[k0], outcome[k0]
    ax.axvspan(s0, o0, color='#F0E442', alpha=.4, lw=0)
    for k, u in enumerate(sel[0]):
        tr = trains[u]; tr = tr[(tr >= s0) & (tr < o0)]
        ax.vlines(tr, k - .4, k + .4, color=COLORS[1], lw=1)
    edges = s0 + np.arange(math.floor((o0 - s0) / cfg.bin_s) + 1) * cfg.bin_s
    for e in edges: ax.axvline(e, color='k', lw=.4, alpha=.5)
    ax.axvline(o0, color='r', lw=1, ls='--'); ax.text(o0, n_match - .5, ' outcome', color='r', fontsize=8, va='top')
    ax.set_xlim(s0 - .1, o0 + .3); ax.set_xlabel('time (s)'); ax.set_yticks([]); ax.set_ylabel('unit')
    ax.text(.01, .01, f'one epoch ({o0 - s0:.2f} s) -> {len(edges) - 1} complete {int(cfg.bin_s * 1000)} ms bins (grey lines);\n'
            'trailing partial bin dropped', transform=ax.transAxes, fontsize=7.5, va='bottom', bbox=dict(fc='w', alpha=.8, lw=0))
    panel(ax, 'B', '2. Cut epochs into 100 ms bins')

    # C: count matrix
    ax = fig.add_subplot(gs[0, 2])
    x = ep_counts[:, sel[0]]
    im = ax.imshow(x[:120].T, aspect='auto', cmap='viridis', interpolation='nearest')
    ax.set_xlabel('epoch bin # (first 120 of %d)' % len(x)); ax.set_ylabel('unit'); ax.set_yticks(range(n_match))
    plt.colorbar(im, ax=ax, label='spikes / 100 ms', fraction=.04)
    panel(ax, 'C', f'3. Count matrix: {len(x)} bins x {n_match} units')

    # D: correlation matrix
    ax = fig.add_subplot(gs[1, 0])
    c = corr(x)
    im = ax.imshow(c, vmin=-1, vmax=1, cmap='RdBu_r')
    ax.set_xticks(range(n_match)); ax.set_yticks(range(n_match)); ax.set_xlabel('unit'); ax.set_ylabel('unit')
    plt.colorbar(im, ax=ax, label='Pearson r', fraction=.046)
    off = c[np.triu_indices(n_match, 1)]
    ax.text(.5, -.2, f'mean off-diagonal r = {off.mean():.3f}', transform=ax.transAxes, ha='center', fontsize=8)
    panel(ax, 'D', '4. Correlate units (z-scored columns)')

    # E: eigenvalue spectra
    ax = fig.add_subplot(gs[1, 1])
    for a in (1, 2, 3):
        ev = [np.sort(np.maximum(np.linalg.eigvalsh(corr(ep_counts[:, s[a - 1]])), 0))[::-1] for s in sets]
        ax.plot(range(1, n_match + 1), np.mean(ev, 0), marker='o', color=COLORS[a],
                label=f'Area {a}: PR = {mine[a - 1]:.2f}')
        ax.fill_between(range(1, n_match + 1), np.min(ev, 0), np.max(ev, 0), color=COLORS[a], alpha=.12)
    ax.set_xlabel('eigenvalue rank'); ax.set_ylabel('eigenvalue of correlation matrix')
    ax.legend(frameon=False, loc='upper right')
    ax.text(.97, .55, r'PR = $(\Sigma\lambda)^2 / \Sigma\lambda^2$' + '\nall equal -> PR = n units\none dominant -> PR = 1',
            transform=ax.transAxes, ha='right', fontsize=8.5)
    panel(ax, 'E', '5. Eigenvalues -> PR (band: 20 subsamples)')

    # F: across mice
    ax = fig.add_subplot(gs[1, 2])
    paired_panel(ax, saved, 'value', 'participation ratio (matched units)',
                 '6. All 18 mice (ring = this mouse)', 'F')
    for a in (1, 2, 3):
        ax.scatter([a], [mine[a - 1]], s=90, facecolor='none', edgecolor='k', lw=1.5, zorder=4)
    out = ROOT / 'plots' / 'q13_dimensionality' / 'steps'; out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / f'q13_steps_mouse{mouse}.png', dpi=140); plt.close(fig)
    print('q13 ok', mine)


# ----------------------------------------------------------------------------- Q14
def greedy_trace(correlation, sparse=False):
    """Same algorithm as the notebook's greedy_modularity, but keeps the whole
    merge path. Returns (best_Q, Q_path, partition_at_best, adjacency)."""
    a = np.maximum(correlation.copy(), 0); np.fill_diagonal(a, 0)
    if sparse:
        ii, jj = np.triu_indices(len(a), 1)
        ranking = np.argsort(a[ii, jj], kind='stable')
        rem = ranking[:-max(1, math.ceil(.2 * len(ranking)))]
        a[ii[rem], jj[rem]] = a[jj[rem], ii[rem]] = 0
    total = a.sum(); k = a.sum(0)
    b = (a - np.outer(k, k) / total) / total
    groups = [[i] for i in range(len(a))]
    score = float(np.trace(b)); path = [(len(groups), score)]
    best, best_part = max(0., score), [list(g) for g in groups]
    while len(groups) > 1:
        gain, i, j = max((2 * b[np.ix_(g, h)].sum(), i, j)
                         for i, g in enumerate(groups) for j, h in enumerate(groups) if j > i)
        if gain <= 0: break
        score += gain; groups[i] += groups.pop(j); path.append((len(groups), score))
        if score > best: best, best_part = score, [list(g) for g in groups]
    return best, path, best_part, a


def draw_graph(ax, a, part, color_cycle, title, thresh=0):
    n = len(a); ang = 2 * np.pi * np.arange(n) / n
    pos = np.c_[np.cos(ang), np.sin(ang)]
    wmax = a.max()
    for i in range(n):
        for j in range(i + 1, n):
            if a[i, j] > thresh:
                ax.plot(*pos[[i, j]].T, color='k', lw=.3 + 5 * a[i, j] / wmax, alpha=.2 + .5 * a[i, j] / wmax, zorder=1)
    memb = np.zeros(n, int)
    for c, g in enumerate(part): memb[g] = c
    ax.scatter(pos[:, 0], pos[:, 1], s=260, c=[color_cycle[m % len(color_cycle)] for m in memb],
               edgecolor='k', zorder=2)
    for i in range(n): ax.text(*pos[i], str(i), ha='center', va='center', fontsize=8, zorder=3)
    ax.set_xlim(-1.35, 1.35); ax.set_ylim(-1.35, 1.35); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title(title, loc='left')


def q14(mouse):
    ns = load_namespace('q13_dimensionality', [2, 4, 10, 11, 13, 15, 16, 17, 19, 20])
    nq = load_namespace('q14_modularity', [17])
    cfg = ns['Settings']()
    units, trials, duration, trains, arrays = ns['load_trains'](mouse, ns['DATA_DIR'], ns['CACHE_DIR'])
    bins = np.arange(math.floor(duration / cfg.bin_s) + 1) * cfg.bin_s
    counts = ns['interval_counts'](trains, bins[:-1], bins[1:])
    groups = ns['eligible_groups'](units, counts, cfg.min_spikes)
    n_match, rng, sets = ns['matched_subsamples'](groups, cfg.matched_units_cap, cfg.subsamples, cfg.seed, mouse)
    corr = ns['corr']
    saved = pd.read_csv(ROOT / 'output' / 'q14' / 'all_mouse_area_estimates.csv')
    # verify the traced version reproduces the notebook's greedy_modularity exactly
    mine, mine_sp = [], []
    for a in (1, 2, 3):
        q, qs = [], []
        for s in sets:
            c = corr(counts[:, s[a - 1]])
            q.append(greedy_trace(c)[0]); qs.append(greedy_trace(c, True)[0])
            assert abs(q[-1] - nq['greedy_modularity'](c)) < 1e-12
            assert abs(qs[-1] - nq['greedy_modularity'](c, sparse=True)) < 1e-12
        mine.append(np.mean(q)); mine_sp.append(np.mean(qs))
    ref = saved[saved.mouse == mouse].sort_values('area')
    assert np.allclose(mine, ref.value) and np.allclose(mine_sp, ref['sparse']), (mine, ref)

    pal = ['#E69F00', '#56B4E9', '#CC79A7', '#999999', '#F0E442', '#0072B2', '#D55E00', '#009E73', '#000000', '#8c564b']
    fig = plt.figure(figsize=(16, 9.5), constrained_layout=True)
    gs = GridSpec(2, 4, figure=fig)
    fig.suptitle(f'Q14 - modularity of the count-correlation graph, worked example: mouse {mouse}', fontsize=13, weight='bold')
    traces = {}
    for a in (1, 2, 3):
        c = corr(counts[:, sets[0][a - 1]])
        traces[a] = greedy_trace(c)
        q, path, part, adj = traces[a]
        draw_graph(fig.add_subplot(gs[0, a - 1]), adj, part, pal,
                   f'{"ABC"[a - 1]}  Area {a}: {len(part)} communities, Q = {q:.3f}')
    # D: Q path
    ax = fig.add_subplot(gs[0, 3])
    for a in (1, 2, 3):
        q, path, part, adj = traces[a]
        ncom, sc = zip(*path)
        ax.plot(ncom, sc, marker='o', color=COLORS[a], label=f'Area {a}')
        ax.scatter([len(part)], [q], s=140, facecolor='none', edgecolor='k', zorder=4)
    ax.invert_xaxis(); ax.axhline(0, color='k', lw=.5)
    ax.set_xlabel('number of communities (merging)'); ax.set_ylabel('modularity Q')
    ax.legend(frameon=False); panel(ax, 'D', 'Greedy merging; ring = best Q kept')

    # E: correlation -> graph weights (area 1)
    ax = fig.add_subplot(gs[1, 0])
    c = corr(counts[:, sets[0][0]]); im = ax.imshow(c, vmin=-1, vmax=1, cmap='RdBu_r')
    ax.set_xticks(range(n_match)); ax.set_yticks(range(n_match)); plt.colorbar(im, ax=ax, fraction=.046, label='Pearson r')
    ax.text(.5, -.18, 'graph weight = max(r, 0), diagonal = 0\n(negative r -> no edge)', transform=ax.transAxes,
            ha='center', fontsize=8)
    panel(ax, 'E', f'Area 1 correlation ({len(counts)} bins)')

    # F: sparse graph, area 1
    ax = fig.add_subplot(gs[1, 1])
    q, path, part, adj = greedy_trace(c, True)
    draw_graph(ax, adj, part, pal, f'F  Sparse, Area 1 (top 20%): Q = {q:.3f}')

    # G/H: across mice
    paired_panel(fig.add_subplot(gs[1, 2]), saved, 'value', 'modularity Q (dense graph)',
                 'All 18 mice - main metric', 'G')
    paired_panel(fig.add_subplot(gs[1, 3]), saved, 'sparse', 'modularity Q (top-20% edges)',
                 'All 18 mice - sparse variant', 'H')
    for axx, vals in ((fig.axes[-2], mine), (fig.axes[-1], mine_sp)):
        axx.scatter([1, 2, 3], vals, s=90, facecolor='none', edgecolor='k', lw=1.5, zorder=4)
    out = ROOT / 'plots' / 'q14_modularity' / 'steps'; out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / f'q14_steps_mouse{mouse}.png', dpi=140); plt.close(fig)
    print('q14 ok', mine, mine_sp)


# ----------------------------------------------------------------------------- Q15
def q15(mouse):
    ns = load_namespace('q15_signal_complexity', [2, 4, 9, 11, 14])
    cfg = ns['Settings']()
    units, trials, arrays = ns['load_mouse'](ns['DATA_DIR'], ns['CACHE_DIR'], mouse)
    FS = ns['LFP_FS']
    duration = arrays['lfp_1'].shape[1] / FS
    audit, good = ns['validate_trials'](trials, duration)
    pe = ns['permutation_entropy']
    saved = pd.read_csv(ROOT / 'output' / 'q15' / 'all_mouse_area_estimates.csv')
    res = ns['analyze_mouse'](mouse, ns['DATA_DIR'], ns['CACHE_DIR'], cfg)
    ref = saved[saved.mouse == mouse].sort_values('area')
    assert np.allclose(res.value, ref.value)

    def channel_info(area, which=1):
        lfp = arrays[f'lfp_{area}']
        chans = np.unique(np.rint((lfp.shape[0] - 1) * np.array([.25, .5, .75])).astype(int))
        x = np.asarray(lfp[chans[which]], float)
        med = np.median(x); scale = 1.4826 * np.median(np.abs(x - med))
        bad = np.abs(x - med) > 12 * scale
        valid = ~maximum_filter1d(bad.astype(np.uint8), size=101, mode='nearest').astype(bool)
        valid[:500] = False; valid[-500:] = False
        broad = sosfiltfilt(butter(4, [1, 100], fs=FS, btype='bandpass', output='sos'), x)
        return chans, x, med, scale, bad, valid, broad

    chans, x, med, scale, bad, valid, broad = channel_info(1)
    tr = good.iloc[int(np.argsort((good.trial_end - good.stim_start).to_numpy())[int(.8 * len(good))])]
    t = np.arange(len(x)) / FS
    fig = plt.figure(figsize=(16, 9.5), constrained_layout=True)
    gs = GridSpec(2, 3, figure=fig)
    fig.suptitle(f'Q15 - LFP permutation entropy, worked example: mouse {mouse}, Area 1, channel {int(chans[1])} '
                 f'(middle of 3 fixed depths {[int(c) for c in chans]})', fontsize=13, weight='bold')

    # A: artifact mask over a longer window around the trial (and the worst artifact)
    ax = fig.add_subplot(gs[0, 0])
    worst = int(np.argmax(np.abs(x - med)))
    a0, a1 = max(0, worst - 5 * int(FS)), min(len(x), worst + 5 * int(FS))
    ax.plot(t[a0:a1], x[a0:a1], color='0.3', lw=.5)
    ax.axhline(med + 12 * scale, color='r', lw=.8, ls='--'); ax.axhline(med - 12 * scale, color='r', lw=.8, ls='--')
    ax.fill_between(t[a0:a1], x[a0:a1].min(), x[a0:a1].max(), where=~valid[a0:a1], color='r', alpha=.25, lw=0)
    ax.set_xlabel('time (s)'); ax.set_ylabel('raw LFP (a.u.)')
    ax.set_ylim(med - 13 * scale, med + 13 * scale)
    ax.text(.01, .02, f'dashed = median +/- 12 robust SD; red = excluded (+/-100 ms).\n'
            f'largest excursion in channel: {abs(x[worst] - med) / scale:.1f} robust SD',
            transform=ax.transAxes, fontsize=7.5, bbox=dict(fc='w', alpha=.8, lw=0))
    panel(ax, 'A', '1. Mask artifacts (robust 12-SD rule)')
    frac = 1 - valid.mean()
    ax.text(.99, .88, f'{100 * frac:.2f}% of record masked\n(incl. 1 s at each edge)', transform=ax.transAxes,
            ha='right', va='top', fontsize=8)

    # B: raw vs filtered
    ax = fig.add_subplot(gs[0, 1])
    b0 = int((tr.stim_start + .2) * FS); b1 = b0 + int(3 * FS)
    ax.plot(t[b0:b1], x[b0:b1] - np.mean(x[b0:b1]), color='0.6', lw=.8, label='raw')
    ax.plot(t[b0:b1], broad[b0:b1], color=COLORS[1], lw=1, label='1-100 Hz band-pass (zero-phase)')
    ax.set_xlabel('time (s)'); ax.set_ylabel('LFP (a.u.)'); ax.legend(frameon=False, fontsize=8, loc='upper right')
    panel(ax, 'B', '2. Band-pass 1-100 Hz (3 s zoom)')

    # C: windows inside a trial
    ax = fig.add_subplot(gs[0, 2])
    c0 = int(tr.stim_start * FS) - int(.5 * FS); c1 = int(tr.trial_end * FS) + int(.5 * FS)
    ax.plot(t[c0:c1], broad[c0:c1], color=COLORS[1], lw=.6)
    ax.axvline(tr.stim_start, color='g'); ax.axvline(tr.trial_end, color='r')
    ymax = np.abs(broad[c0:c1]).max()
    ax.text(tr.stim_start, ymax, ' stim', color='g', va='top', fontsize=8)
    ax.text(tr.trial_end, ymax, 'trial end ', color='r', va='top', ha='right', fontsize=8)
    starts = np.arange(tr.stim_start, tr.trial_end - cfg.entropy_window_s + 1e-9, cfg.entropy_window_s)
    for k, s in enumerate(starts):
        st = int(math.ceil(s * FS)); ok = valid[st:st + int(FS)].all()
        ax.axvspan(s, s + cfg.entropy_window_s, color=('#F0E442' if k % 2 == 0 else '#56B4E9') if ok else 'r',
                   alpha=.25, lw=0)
    ax.set_xlabel('time (s)'); ax.set_ylabel('filtered LFP')
    ax.text(.01, .01, f'{len(starts)} complete 1 s windows (yellow/blue);\nmasked windows would be skipped (red)',
            transform=ax.transAxes, fontsize=7.5, bbox=dict(fc='w', alpha=.8, lw=0))
    panel(ax, 'C', '3. Cut stim -> trial_end into 1 s windows')

    # D: ordinal pattern illustration on one window
    ax = fig.add_subplot(gs[1, 0])
    st = int(math.ceil(starts[0] * FS)); w = broad[st:st + int(FS)]
    d = cfg.entropy_delay
    ax.plot(np.arange(16), w[:16], color='0.7', lw=1, marker='.')
    for k in range(4):
        idx = np.arange(0, 4) * d + k * 1
    first = np.arange(4) * d
    ax.plot(first, w[first], 'o-', color=COLORS[1], ms=9, lw=2)
    rank = np.argsort(np.argsort(w[first]))
    for p, rk in zip(first, rank): ax.annotate(f'rank {rk + 1}', (p, w[p]), xytext=(0, 9), textcoords='offset points', ha='center', fontsize=8)
    sec = np.arange(4) * d + 1
    ax.plot(sec, w[sec], 's--', color=COLORS[2], ms=6, lw=1)
    ax.set_xlabel('sample # (500 Hz -> 2 ms each)'); ax.set_ylabel('filtered LFP')
    code = ''.join(str(int(i)) for i in np.argsort(w[first], kind='stable'))
    ax.text(.01, .02, f'4 points spaced delay=2 samples; their rank order is one of 4! = 24 patterns '
            f'(this one: ordering {code}).\nSlide one sample, repeat (squares = next pattern), count how often each of the 24 occurs.',
            transform=ax.transAxes, fontsize=7.5)
    panel(ax, 'D', '4. Ordinal pattern (order 4, delay 2)')

    # E: pattern histograms + entropy per area (pooled over this mouse's windows on the middle channel)
    ax = fig.add_subplot(gs[1, 1])
    for a in (1, 2, 3):
        ch, xx, mm, sc, bd, vl, br = channel_info(a)
        codes_all, ents = [], []
        for _, r in good.iterrows():
            for s in np.arange(r.stim_start, r.trial_end - cfg.entropy_window_s + 1e-9, cfg.entropy_window_s):
                st = int(math.ceil(s * FS)); stp = st + int(FS)
                if stp > math.floor(r.trial_end * FS) or not vl[st:stp].all(): continue
                seg = br[st:stp]
                n = len(seg) - 3 * d
                emb = np.column_stack([seg[k * d:k * d + n] for k in range(4)])
                codes_all.append(np.argsort(emb, 1, kind='stable') @ (4 ** np.arange(4)))
                ents.append(pe(seg, 4, d))
        codes = np.concatenate(codes_all)
        u, cnt = np.unique(codes, return_counts=True)
        p = np.zeros(256); p[u] = cnt / cnt.sum()
        pp = np.sort(p[p > 0])[::-1]
        ax.plot(range(1, len(pp) + 1), pp, marker='o', ms=4, color=COLORS[a],
                label=f'Area {a}: mean window entropy {np.mean(ents):.3f} (n={len(ents)})')
    ax.axhline(1 / 24, color='k', ls=':', lw=1); ax.text(24, 1 / 24, 'uniform = 1/24 (entropy 1) ', ha='right', va='bottom', fontsize=8)
    ax.set_xlabel('ordinal pattern (sorted by frequency)'); ax.set_ylabel('relative frequency')
    ax.legend(frameon=False, fontsize=7.5, loc='upper right'); ax.set_xlim(0, 25); ax.set_ylim(0, .26)
    ax.text(.45, .5, 'entropy = -sum p ln p / ln 24\n(1 = all patterns equally likely,\n 0 = a single pattern)',
            transform=ax.transAxes, fontsize=8)
    panel(ax, 'E', '5. Pattern frequencies -> entropy')

    # F: across mice, order 4 and 5
    ax = fig.add_subplot(gs[1, 2])
    paired_panel(ax, saved, 'value', 'normalized permutation entropy',
                 '6. All 18 mice (ring = this mouse)', 'F')
    for a in (1, 2, 3):
        ax.scatter([a], [res.value.iloc[a - 1]], s=90, facecolor='none', edgecolor='k', lw=1.5, zorder=4)
    m5 = saved.groupby('area').order5.mean()
    ax.text(.98, .98, 'order-5 sensitivity means:\n' + '  '.join(f'A{a} {m5[a]:.3f}' for a in (1, 2, 3)),
            transform=ax.transAxes, fontsize=8, ha='right', va='top')
    out = ROOT / 'plots' / 'q15_signal_complexity' / 'steps'; out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / f'q15_steps_mouse{mouse}.png', dpi=140); plt.close(fig)
    print('q15 ok', list(res.value))


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--mouse', type=int, default=9)
    p.add_argument('--only', choices=['q13', 'q14', 'q15'])
    a = p.parse_args()
    for name, fn in (('q13', q13), ('q14', q14), ('q15', q15)):
        if a.only in (None, name): fn(a.mouse)
