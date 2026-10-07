"""Explicit exploratory estimators for CON2PHYS Q4--Q15; notebook 04 explains scope."""
from dataclasses import dataclass, asdict
from pathlib import Path
import hashlib
import json
import math
import zipfile
import numpy as np
import pandas as pd
import scipy
from scipy.ndimage import maximum_filter1d
from scipy.optimize import curve_fit, minimize
from scipy.signal import butter, sosfiltfilt, hilbert
from scipy.special import logsumexp
from con2phys_data import load_mouse, LFP_FS, WAVEFORM_FS


@dataclass(frozen=True)
class Settings:
    seed: int = 284
    bin_s: float = .1
    min_spikes: int = 100
    matched_units_cap: int = 10
    subsamples: int = 20
    decode_subsamples: int = 3
    decode_folds: int = 5
    decode_l2: float = .1
    min_trials: int = 50
    min_class_trials: int = 10
    waveform_cutoff_ms: float = .4
    baseline_s: float = .5
    baseline_bin_s: float = .05
    gc_window_s: float = 60
    gc_orders: tuple = (1, 5, 10)
    primary_gc_order: int = 5
    max_phase_spikes: int = 10000
    entropy_window_s: float = 1.
    entropy_order: int = 4
    entropy_delay: int = 2


def interval_counts(trains, starts, stops):
    """Half-open intervals [start, stop); no event joins or spike timestamp shifts."""
    starts, stops = np.asarray(starts), np.asarray(stops)
    if starts.shape != stops.shape or np.any(stops <= starts):
        raise ValueError('Invalid counting intervals')
    return np.column_stack([np.searchsorted(t, stops, side='left') -
                            np.searchsorted(t, starts, side='left') for t in trains])


def validate_trials(trials, duration):
    """Audit before filtering; remove invalid rows and both sides of any overlap."""
    audit = trials.copy()
    names = ['trial_start', 'stim_start', 'outcome', 'trial_end']
    time = trials[names].to_numpy()
    finite = np.isfinite(time).all(axis=1)
    ordered = finite & (np.diff(time, axis=1) > 0).all(axis=1)
    support = finite & (time[:, 0] >= 0) & (time[:, -1] <= duration)
    overlap = np.zeros(len(trials), dtype=bool)
    candidates = np.flatnonzero(ordered & support)
    candidates = candidates[np.argsort(time[candidates, 0], kind='stable')]
    for i, left in enumerate(candidates):
        for right in candidates[i+1:]:
            if time[right, 0] >= time[left, -1]:
                break
            overlap[left] = overlap[right] = True
    audit['finite_times'] = finite
    audit['ordered_times'] = ordered
    audit['within_lfp_support'] = support
    audit['overlapping_trial'] = overlap
    audit['usable'] = ordered & support & ~overlap
    return audit, audit.loc[audit.usable].sort_values('trial_start')


def standardize(x):
    x = np.asarray(x, dtype=float)
    scale = x.std(axis=0)
    return (x - x.mean(axis=0)) / np.where(scale > 0, scale, 1.)


def corr(x):
    z = standardize(x)
    return np.clip(z.T @ z / len(z), -1, 1)


def matched_sets(groups, count, repeats, rng):
    return [[rng.choice(g, count, replace=False) for g in groups] for _ in range(repeats)]


def waveform_width(w):
    w = np.asarray(w, dtype=float)
    if not np.isfinite(w).all():
        return np.nan
    w = w - w[:10].mean()
    trough = int(w.argmin())
    stop = min(len(w), trough + 31)
    if trough < 10 or stop - trough < 10 or -w[trough] <= max(0., w.max()):
        return np.nan
    peak = trough + 1 + int(w[trough+1:stop].argmax())
    if w[peak] <= 0 or peak == stop-1:
        return np.nan
    return (peak-trough) / WAVEFORM_FS * 1000


def ppc(phases):
    """Unbiased under independent phase observations; temporal dependence remains."""
    n = len(phases)
    return (abs(np.exp(1j*np.asarray(phases)).sum())**2 - n) / (n*(n-1)) if n >= 2 else np.nan


def fit_timescale(acf, dt=.05):
    lags = np.arange(1, len(acf)+1)*dt
    valid = np.isfinite(acf)
    if valid.sum() < 6 or np.ptp(np.asarray(acf)[valid]) < .005:
        return dict(tau_ms=np.nan, r2=np.nan, status='insufficient_ACF')
    def model(t, a, tau, b):
        return a*np.exp(-t/tau)+b
    try:
        fit, _ = curve_fit(model, lags[valid], np.asarray(acf)[valid],
                           p0=[max(.01, np.ptp(np.asarray(acf)[valid])), .1, 0],
                           bounds=([0, .01, -.5], [2, 2, .5]), maxfev=5000)
        pred = model(lags[valid], *fit)
        sst = np.square(np.asarray(acf)[valid]-np.mean(np.asarray(acf)[valid])).sum()
        r2 = 1-np.square(np.asarray(acf)[valid]-pred).sum()/sst
        usable = r2 >= .5 and .0101 < fit[1] < min(1.99, lags[valid].max()) and fit[0] > .005
        return dict(tau_ms=float(fit[1]*1000) if usable else np.nan,
                    fitted_tau_ms=float(fit[1]*1000), r2=float(r2),
                    amplitude=float(fit[0]), offset=float(fit[2]),
                    status='ok' if usable else 'poor_boundary_or_extrapolated_fit')
    except (ValueError, RuntimeError):
        return dict(tau_ms=np.nan, r2=np.nan, status='fit_failed')


def baseline_acf(counts):
    """Trials x time bins x units; correlate across trials at each pair of bins."""
    curves = []
    for unit in range(counts.shape[2]):
        x = counts[:, :, unit]
        good = x.std(axis=0) > 0
        c = corr(x)
        curve = []
        for lag in range(1, x.shape[1]):
            keep = good[:-lag] & good[lag:]
            curve.append(np.diag(c, lag)[keep].mean() if keep.any() else np.nan)
        curves.append(curve)
    curves = np.asarray(curves)
    valid = np.isfinite(curves)
    return np.divide(np.nansum(curves, axis=0), valid.sum(axis=0),
                     out=np.full(curves.shape[1], np.nan), where=valid.sum(axis=0)>0)


def finite_history_gc(x, order):
    """Conditional finite-history log residual-variance ratio, with an intercept."""
    n, d = x.shape
    design = np.column_stack([np.ones(n-order)] +
                            [x[order-k:n-k] for k in range(1, order+1)])
    target = x[order:]
    beta = np.linalg.lstsq(design, target, rcond=None)[0]
    residual = target-design@beta
    full = np.mean(residual**2, axis=0)
    values = {}
    for source in range(d):
        retain = [i for i in range(design.shape[1])
                  if i == 0 or (i-1) % d != source]
        reduced = design[:, retain]
        r = target-reduced@np.linalg.lstsq(reduced, target, rcond=None)[0]
        variance = np.mean(r*r, axis=0)
        for destination in range(d):
            if source != destination:
                values[(source+1, destination+1)] = float(np.log(variance[destination]/full[destination]))
    lag1 = max(abs(np.corrcoef(residual[:-1, j], residual[1:, j])[0, 1]) for j in range(d))
    return values, lag1


def greedy_modularity(correlation, sparse=False):
    """Weighted undirected positive-correlation graph; greedy modularity merging."""
    a = np.maximum(correlation.copy(), 0)
    np.fill_diagonal(a, 0)
    if sparse:
        ii, jj = np.triu_indices(len(a), 1)
        ranking = np.argsort(a[ii, jj], kind='stable')
        remove = ranking[:-max(1, math.ceil(.2*len(ranking)))]
        a[ii[remove], jj[remove]] = a[jj[remove], ii[remove]] = 0
    total = a.sum()
    if total <= 0:
        return np.nan
    k = a.sum(axis=0)
    b = (a-np.outer(k, k)/total)/total
    groups = [[i] for i in range(len(a))]
    score = float(np.trace(b))
    best = max(0., score)  # The single-community partition has Q=0.
    while len(groups)>1:
        merges = [(2*b[np.ix_(g,h)].sum(), i, j)
                  for i,g in enumerate(groups) for j,h in enumerate(groups) if j>i]
        gain, i, j = max(merges)
        if gain <= 0:
            break
        score += gain
        best = max(best, score)
        groups[i] += groups.pop(j)
    return best


def participation_ratio(covariance):
    eigen = np.maximum(np.linalg.eigvalsh(covariance), 0)
    return float(eigen.sum()**2/np.square(eigen).sum()) if eigen.sum()>0 else np.nan


def permutation_entropy(x, order=4, delay=2):
    """Normalized ordinal-pattern entropy; ties broken by sample order."""
    x = np.asarray(x)
    n = len(x)-(order-1)*delay
    if n < 1:
        return np.nan
    embedded = np.column_stack([x[k*delay:k*delay+n] for k in range(order)])
    ranks = np.argsort(embedded, axis=1, kind='stable')
    codes = ranks @ (order**np.arange(order))
    _, counts = np.unique(codes, return_counts=True)
    prob = counts/counts.sum()
    return float(-(prob*np.log(prob)).sum()/np.log(math.factorial(order)))


def decode_cv(features, labels, cfg):
    """Blocked 5-fold softmax decoding, training-only scaling and class prior."""
    x = np.asarray(features, dtype=float)
    classes, y = np.unique(labels, return_inverse=True)
    n, k = len(y), len(classes)
    if n < cfg.min_trials or k < 2 or np.bincount(y).min() < cfg.min_class_trials:
        return dict(bits=np.nan, balanced_accuracy=np.nan, status='insufficient_classes_or_trials')
    probability = np.full((n,k), np.nan)
    priors = np.full((n,k), np.nan)
    iterations = []
    for test in np.array_split(np.arange(n), cfg.decode_folds):
        # Purge two adjacent trials at the boundary of each held-out block.
        train = np.setdiff1d(np.arange(n), np.arange(max(0,test[0]-2),min(n,test[-1]+3)))
        if len(np.unique(y[train])) != k:
            return dict(bits=np.nan, balanced_accuracy=np.nan, status='training_class_missing')
        center, scale = x[train].mean(0), x[train].std(0)
        scale = np.where(scale>0, scale, 1.)
        tr = np.column_stack([np.ones(len(train)), (x[train]-center)/scale])
        te = np.column_stack([np.ones(len(test)), (x[test]-center)/scale])
        target = np.eye(k)[y[train]]
        def objective(flat):
            weight = flat.reshape(tr.shape[1],k)
            logit = tr@weight
            lp = logit-logsumexp(logit,axis=1)[:,None]
            loss = -(target*lp).sum()/len(train)+cfg.decode_l2/2*np.square(weight[1:]).sum()
            grad = tr.T@(np.exp(lp)-target)/len(train)
            grad[1:] += cfg.decode_l2*weight[1:]
            return loss, grad.ravel()
        fit = minimize(objective, np.zeros(tr.shape[1]*k), jac=True, method='L-BFGS-B',
                       options=dict(maxiter=500, ftol=1e-10))
        if not fit.success:
            return dict(bits=np.nan, balanced_accuracy=np.nan, status='optimizer_failed')
        logits = te@fit.x.reshape(tr.shape[1],k)
        probability[test] = np.exp(logits-logsumexp(logits,axis=1)[:,None])
        priors[test] = (np.bincount(y[train],minlength=k)+1)/(len(train)+k)
        iterations.append(fit.nit)
    bits = np.log2(np.maximum(probability[np.arange(n),y],1e-12)/priors[np.arange(n),y]).mean()
    pred = probability.argmax(1)
    balanced = np.mean([(pred[y==c]==c).mean() for c in range(k)])
    return dict(bits=float(bits), balanced_accuracy=float(balanced), n_trials=n, n_classes=k,
                status='ok', max_optimizer_iterations=max(iterations))


def analyze_mouse(root, mouse, cfg):
    units, trials, arrays = load_mouse(root/'py-files', root/'output/data-cache', mouse)
    duration = arrays['lfp_1'].shape[1]/LFP_FS
    if any(arrays[f'lfp_{a}'].shape[1] != arrays['lfp_1'].shape[1] for a in (2,3)):
        raise ValueError('LFP durations differ across areas')
    spikes, clusters = arrays['spikes'], arrays['clusters']
    # Sort once by unit; individual trains are then sorted in their supplied timebase.
    ordering = np.argsort(clusters, kind='stable')
    sorted_ids, sorted_times = np.asarray(clusters)[ordering], np.asarray(spikes)[ordering]
    trains = [np.sort(sorted_times[np.searchsorted(sorted_ids,c,'left'):np.searchsorted(sorted_ids,c,'right')])
              for c in units.cluster_id]
    bins = np.arange(math.floor(duration/cfg.bin_s)+1)*cfg.bin_s
    counts = interval_counts(trains, bins[:-1], bins[1:])
    eligible = (counts.sum(0) >= cfg.min_spikes) & (counts.std(0)>0)
    groups = [np.flatnonzero((units.brain_area.to_numpy()==a)&eligible) for a in (1,2,3)]
    n_match = min(cfg.matched_units_cap, *(len(g) for g in groups))
    if n_match < 3:
        raise ValueError(f'Mouse {mouse}: fewer than 3 eligible units in an area')
    rng = np.random.default_rng(cfg.seed+mouse)
    sets = matched_sets(groups,n_match,cfg.subsamples,rng)
    audit, good_trials = validate_trials(trials, duration)
    audit = audit.reset_index()
    audit.insert(0,'mouse',mouse)
    rows, detail, wave_rows, gc_rows, acf_rows, decode_rows = [],[],[],[],[],[]
    def record(q, entity, value, **extra):
        rows.append(dict(mouse=mouse,question=q,entity=entity,value=float(value),**extra))
    widths = np.array([waveform_width(w) for w in arrays['waveforms']])
    for i,u in enumerate(units.itertuples()):
        wave_rows.append(dict(mouse=mouse,area=u.brain_area,cluster_id=u.cluster_id,
                              width_ms=widths[i], rate_hz=len(trains[i])/duration,
                              n_spikes=len(trains[i]), waveform_valid=bool(np.isfinite(widths[i]))))
    for area,g in enumerate(groups,1):
        c = corr(counts[:,g]); pairs=c[np.triu_indices(len(g),1)]
        shifted = np.column_stack([np.roll(counts[:,j],rng.integers(len(counts)//5,4*len(counts)//5)) for j in g])
        null = corr(shifted)[np.triu_indices(len(g),1)]
        record(4,area,np.abs(pairs).mean(),signed_mean=pairs.mean(),shifted=np.abs(null).mean(),n_units=len(g))
        all_area = units.brain_area.to_numpy()==area
        valid = all_area & np.isfinite(widths)
        narrow = int((valid & (widths<=cfg.waveform_cutoff_ms)).sum())
        broad = int(valid.sum()-narrow)
        record(7,area,narrow/valid.sum() if valid.any() else np.nan,
               cutoff_03=float((widths[valid]<=.3).mean()) if valid.any() else np.nan,
               cutoff_05=float((widths[valid]<=.5).mean()) if valid.any() else np.nan,
               n_waveforms=int(valid.sum()),n_narrow=narrow,n_broad=broad)
        record(9,area,(broad+.5)/(narrow+.5) if valid.any() else np.nan,
               n_narrow=narrow,n_broad=broad,interpretation='cell-count proxy only')
        mods, sparse_mods = [], []
        for selected in sets:
            sub = corr(counts[:,selected[area-1]])
            mods.append(greedy_modularity(sub))
            sparse_mods.append(greedy_modularity(sub,sparse=True))
        record(14,area,np.nanmean(mods),sparse=np.nanmean(sparse_mods),matched_units=n_match)
    connections = {(1,2):[],(1,3):[],(2,3):[]}
    for selected in sets:
        population=np.column_stack([standardize(counts[:,g]).mean(1) for g in selected])
        c = corr(population)
        for a,b in connections:
            connections[(a,b)].append(abs(c[a-1,b-1]))
    population=np.column_stack([standardize(counts[:,g]).mean(1) for g in sets[0]])
    for entity,(a,b) in enumerate(connections,1):
        record(5,entity,np.mean(connections[(a,b)]),pair=f'{a}<->{b}',matched_units=n_match,
               signed_first_draw=corr(population)[a-1,b-1])
    window=round(cfg.gc_window_s/cfg.bin_s)
    for order in cfg.gc_orders:
        for start in range(0,len(population)-window+1,window):
            x=standardize(population[start:start+window])
            values,lag1=finite_history_gc(x,order)
            null=x.copy()
            # Independently shift each area's window, retaining within-area temporal structure.
            for j in range(3):
                null[:,j]=np.roll(null[:,j],int(rng.integers(window//5,4*window//5)))
            null_values,_=finite_history_gc(null,order)
            for (a,b),v in values.items():
                gc_rows.append(dict(mouse=mouse,order=order,start_s=start*cfg.bin_s,
                                    source=a,target=b,value=v,shifted=null_values[(a,b)],residual_lag1=lag1))
    gc=pd.DataFrame(gc_rows)
    for entity,(a,b) in enumerate([(1,2),(3,2),(3,1)],1):
        subset=gc.loc[(gc.source==a)&(gc.target==b)]
        primary=subset.loc[subset.order==cfg.primary_gc_order]
        record(6,entity,primary.value.mean(),direction=f'{a}->{b}',shifted=primary.shifted.mean(),
               lag1=subset.loc[subset.order==1,'value'].mean(),
               lag10=subset.loc[subset.order==10,'value'].mean(),
               residual_lag1=primary.residual_lag1.mean(),n_windows=len(primary))
    # Epoch-based spike analyses use supplied spike/trial timestamps directly.
    starts=good_trials.trial_start.to_numpy(); stim=good_trials.stim_start.to_numpy()
    outcome=good_trials.outcome.to_numpy(); ends=good_trials.trial_end.to_numpy()
    baseline=stim-starts>=cfg.baseline_s
    base_starts=(stim[baseline,None]-cfg.baseline_s+
                 np.arange(round(cfg.baseline_s/cfg.baseline_bin_s))*cfg.baseline_bin_s)
    base=interval_counts(trains,base_starts.ravel(),base_starts.ravel()+cfg.baseline_bin_s)
    base=base.reshape(len(base_starts),base_starts.shape[1],len(trains))
    # Full 100-ms bins wholly contained in stimulus-to-outcome epochs.
    epoch_starts=np.concatenate([s+np.arange(math.floor((o-s)/cfg.bin_s))*cfg.bin_s for s,o in zip(stim,outcome)])
    epoch_counts=interval_counts(trains,epoch_starts,epoch_starts+cfg.bin_s)
    for area,g in enumerate(groups,1):
        acf=baseline_acf(base[:,:,g]) if len(base)>=cfg.min_trials else np.full(9,np.nan)
        fit=fit_timescale(acf,cfg.baseline_bin_s)
        record(10,area,fit['tau_ms'],n_baseline_trials=len(base),**{k:v for k,v in fit.items() if k!='tau_ms'})
        for lag,value in enumerate(acf,1):
            acf_rows.append(dict(mouse=mouse,area=area,lag_s=lag*cfg.baseline_bin_s,acf=value))
        prs,cov_prs=[],[]
        for selected in sets:
            x=epoch_counts[:,selected[area-1]]
            prs.append(participation_ratio(corr(x)))
            cov_prs.append(participation_ratio(np.cov(x,rowvar=False)))
        record(13,area,np.nanmean(prs),covariance_pr=np.nanmean(cov_prs),matched_units=n_match,
               normalized_pr=np.nanmean(prs)/n_match,n_bins=len(epoch_counts))
    whole_rates=interval_counts(trains,starts,ends)/(ends-starts)[:,None]
    a=good_trials.variable_A.to_numpy()
    valid_a=np.isfinite(a)
    duration_a=decode_cv(np.log1p((ends-starts)[valid_a,None]),a[valid_a],cfg)
    for area in (1,2,3):
        measured=[]; shifted=[]
        for repeat,selected in enumerate(sets[:cfg.decode_subsamples]):
            x=np.log1p(whole_rates[valid_a][:,selected[area-1]])
            result=decode_cv(x,a[valid_a],cfg)
            null=decode_cv(x,np.roll(a[valid_a],max(1,round(len(x)*(.23+.17*repeat)))),cfg)
            decode_rows.append(dict(mouse=mouse,question=11,entity=area,repeat=repeat,**result,
                                    shifted_bits=null['bits'],shifted_accuracy=null['balanced_accuracy']))
            measured.append(result); shifted.append(null)
        record(11,area,np.mean([v['bits'] for v in measured]),
               balanced_accuracy=np.mean([v['balanced_accuracy'] for v in measured]),
               shifted=np.mean([v['bits'] for v in shifted]),duration_only=duration_a['bits'],
               n_trials=int(valid_a.sum()),matched_units=n_match)
    segment_starts=np.column_stack([starts,stim,outcome])
    segment_stops=np.column_stack([stim,outcome,ends])
    valid_c=(segment_stops-segment_starts>=.1).all(1)&np.isfinite(good_trials.variable_C.to_numpy())
    c_labels=good_trials.variable_C.to_numpy()[valid_c]
    pooled=np.concatenate(sets[0])
    for segment in range(3):
        s=segment_starts[valid_c,segment]; e=segment_stops[valid_c,segment]
        rates=interval_counts([trains[i] for i in pooled],s,e)/(e-s)[:,None]
        x=np.log1p(rates)
        result=decode_cv(x,c_labels,cfg)
        duration_control=decode_cv(np.log1p(e-s)[:,None],c_labels,cfg)
        nulls=[decode_cv(x,np.roll(c_labels,max(1,round(len(x)*shift))),cfg)
               for shift in (.23,.40,.57)]
        decode_rows.append(dict(mouse=mouse,question=12,entity=segment+1,repeat=0,**result,
                                shifted_accuracy=np.mean([v['balanced_accuracy'] for v in nulls])))
        record(12,segment+1,result['balanced_accuracy'],
               shifted=np.mean([v['balanced_accuracy'] for v in nulls]),
               duration_only=duration_control['balanced_accuracy'],
               bits=result['bits'],n_classes=len(np.unique(c_labels)),n_trials=len(x))
    # LFP features: three fixed depth quantiles, no search for a maximally coupled site.
    for area in (1,2,3):
        lfp=arrays[f'lfp_{area}']
        channels=np.unique(np.rint((lfp.shape[0]-1)*np.array([.25,.5,.75])).astype(int))
        unit_ppc={int(i):[] for i in groups[area-1]}
        channel_entropy=[]; channel_entropy5=[]
        for channel in channels:
            x=np.asarray(lfp[channel])
            if not np.isfinite(x).all():
                raise ValueError('Nonfinite selected LFP channel')
            median=np.median(x); scale=1.4826*np.median(abs(x-median))
            if scale<=0:
                continue
            valid=~maximum_filter1d((abs(x-median)>12*scale).astype(np.uint8),
                                    size=101,mode='nearest').astype(bool)
            valid[:500]=False; valid[-500:]=False
            theta=sosfiltfilt(butter(4,[4,10],fs=LFP_FS,btype='bandpass',output='sos'),x)
            phase=np.angle(hilbert(theta))
            for i in groups[area-1]:
                t=trains[i]
                t=t[(t>=1)&(t<(len(x)/LFP_FS-1))]
                samples=np.floor(t*LFP_FS).astype(int)
                samples=samples[valid[samples]]
                if len(samples)>=cfg.min_spikes:
                    if len(samples)>cfg.max_phase_spikes:
                        samples=samples[np.linspace(0,len(samples)-1,cfg.max_phase_spikes,dtype=int)]
                    value=ppc(phase[samples])
                    unit_ppc[int(i)].append(value)
                    detail.append(dict(mouse=mouse,area=area,channel=int(channel),cluster_id=int(units.iloc[i].cluster_id),
                                       ppc=value,n_spikes=len(samples),valid_fraction=valid.mean()))
            broad=sosfiltfilt(butter(4,[1,100],fs=LFP_FS,btype='bandpass',output='sos'),x)
            trial_values=[]; trial_values5=[]
            for s,e in zip(stim,ends):
                ent=[]; ent5=[]
                for beginning in np.arange(s,e-cfg.entropy_window_s+1e-9,cfg.entropy_window_s):
                    start=int(math.ceil(beginning*LFP_FS)); stop=start+round(cfg.entropy_window_s*LFP_FS)
                    if stop>math.floor(e*LFP_FS) or not valid[start:stop].all():
                        continue
                    signal=broad[start:stop]
                    ent.append(permutation_entropy(signal,cfg.entropy_order,cfg.entropy_delay))
                    ent5.append(permutation_entropy(signal,5,cfg.entropy_delay))
                if ent:
                    trial_values.append(np.mean(ent));trial_values5.append(np.mean(ent5))
            channel_entropy.append(np.mean(trial_values) if trial_values else np.nan)
            channel_entropy5.append(np.mean(trial_values5) if trial_values5 else np.nan)
        phase_mean=np.mean([np.mean(v) for v in unit_ppc.values() if v]) if any(unit_ppc.values()) else np.nan
        record(8,area,phase_mean if mouse!=2 else np.nan,including_alignment_uncertain=phase_mean,
               n_units=sum(bool(v) for v in unit_ppc.values()),
               status='alignment_uncertain' if mouse==2 else 'conditional_on_zero_LFP_origin')
        record(15,area,np.nanmean(channel_entropy),order5=np.nanmean(channel_entropy5),
               n_channels=int(np.isfinite(channel_entropy).sum()))
    return dict(estimates=pd.DataFrame(rows),trial_audit=audit,waveforms=pd.DataFrame(wave_rows),
                phase=pd.DataFrame(detail),gc=pd.DataFrame(gc_rows),acf=pd.DataFrame(acf_rows),
                decoding=pd.DataFrame(decode_rows),
                audit=pd.DataFrame([dict(mouse=mouse,n_units=len(units),matched_units=n_match,
                    n_trials=len(trials),n_valid_trials=len(good_trials),duration_s=duration,
                    spikes_before_zero=int((spikes<0).sum()),spikes_after_lfp=int((spikes>=duration).sum()),
                    n_baseline_trials=len(base),n_stim_outcome_bins=len(epoch_counts))]))


def run_dataset(root, cfg=Settings(), mice=range(1,19)):
    root=Path(root); results=[]
    code=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    loader=hashlib.sha256(Path(__file__).with_name('con2phys_data.py').read_bytes()).hexdigest()
    names=['estimates','trial_audit','waveforms','phase','gc','acf','decoding','audit']
    for mouse in mice:
        folder=root/'output/q4_15'/f'mouse_{mouse:02d}'
        with zipfile.ZipFile(root/'py-files'/f'{mouse}.zip') as archive:
            manifest=[(i.filename,i.CRC,i.file_size) for i in archive.infolist()]
        meta=dict(settings=asdict(cfg),code_sha256=code,loader_sha256=loader,archive=manifest,
                  versions=dict(numpy=np.__version__,pandas=pd.__version__,scipy=scipy.__version__))
        fingerprint=hashlib.sha256(json.dumps(meta,sort_keys=True).encode()).hexdigest()
        marker=folder/'complete.json'
        cached=marker.exists() and all((folder/f'{name}.csv').exists() for name in names)
        if cached and json.loads(marker.read_text()).get('fingerprint')==fingerprint:
            print(f'Mouse {mouse:02d}: reuse Q4--Q15 checkpoint',flush=True)
        else:
            print(f'Mouse {mouse:02d}: Q4--Q15 analysis',flush=True)
            result=analyze_mouse(root,mouse,cfg)
            folder.mkdir(parents=True,exist_ok=True)
            for name,frame in result.items():
                frame.to_csv(folder/f'{name}.csv',index=False)
            marker.write_text(json.dumps(dict(fingerprint=fingerprint,**meta),indent=2))
        results.append({name:pd.read_csv(folder/f'{name}.csv') for name in names})
    return {name:pd.concat([r[name] for r in results],ignore_index=True) for name in names}


LABELS={q:{1:'Brain area 1',2:'Brain area 2',3:'Brain area 3'} for q in range(4,16)}
LABELS[5]={1:'Brain area 1 ↔ 2',2:'Brain area 1 ↔ 3',3:'Brain area 2 ↔ 3'}
LABELS[6]={1:'Brain area 1 → 2',2:'Brain area 3 → 2',3:'Brain area 3 → 1'}
LABELS[12]={1:'Trial start → Stim start',2:'Stim start → Outcome',3:'Outcome → Trial end'}


def compare(estimates, question, metric='value', exclude=(), n_boot=20000, seed=284):
    from con2phys_q123 import compare_areas
    frame=estimates.loc[(estimates.question==question)&~estimates.mouse.isin(exclude)].copy()
    frame=frame.rename(columns={'entity':'area'})
    complete=frame.pivot(index='mouse',columns='area',values=metric).dropna()
    if len(complete)<6:
        # Do not offer group inference from a very small selected subset of mice.
        return dict(answer='Not enough data / no differences',table=pd.DataFrame(),pairs=pd.DataFrame(),
                    mice=complete.index.tolist(),excluded_incomplete=sorted(set(frame.mouse)-set(complete.index)),
                    reason='Fewer than six complete mice',wide=complete)
    result=compare_areas(frame,metric,'lowest' if question in (10,14) else 'highest',
                         n_boot=n_boot,seed=seed)
    result['table']['label']=result['table'].area.map(LABELS[question])
    if result['answer'].startswith('Brain area '):
        result['answer']=LABELS[question][int(result['answer'].split()[-1])]
    result['reason']='Conditional on the specified estimator'
    return result
