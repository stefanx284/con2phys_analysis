# CON2PHYS project reference and working memory

Researched: 2026-10-07. Workspace: `/mnt/live3/svintila/con2phys`.
Purpose: persistent context for the user's participation and subsequent Jupyter notebook analyses. This is a dated reference, not a claim that every linked resource was accessible. Notebooks 02–04 now compute draft analyses for all 15 questions, including provisional Q3 candidate screening; see the progress log for status and limitations.

## Project purpose

CON²PHYS expands to CONceptual CONsistency in ePHYS. It studies how scientists' interpretations and analytical implementations of electrophysiology concepts affect conclusions on a shared dataset. Participants receive deliberately underspecified questions and apply their usual methods. Different results are part of the object of study; most questions have no established ground-truth answer. Do not seek an expected winning area or reverse-engineer anatomical identities.

Participation targets researchers with substantial systems neuroscience experience. The main pages estimate 30–50 hours. The current advertised submission deadline is **30 November 2026**; recheck before submission. [Project home](https://mchini.github.io/con2phys/index.html).

## Participation and dataset version

Download data and questionnaire, analyze using familiar tools and assumptions, complete the questionnaire, then submit it with the online form. Answer concepts for which the participant has prior experience; skipping others is acceptable. LLM assistance is permitted when part of normal practice, but the organizers may reject contributions lacking substantive intellectual input.

The participation page identifies **v1.1, released 15 July 2026**, correcting **mouse 12 LFP**. Mouse 12 downloaded before that date must be replaced. It offers NumPy/MATLAB data (about 29 GB) and an updated NWB alternative on DANDI. IBL provides hosting; that does not establish the data as an IBL dataset. [Participation instructions](https://mchini.github.io/con2phys/how_to_participate.html).

## Published data specification

There are 18 mice, three simultaneously recorded anonymized areas, Neuropixels SUA/LFP, and minimally described behavior. The site reports 1,449 units, at least five per area per recording, and roughly 55–101 minutes per recording.

Trial event times (`trial_start`, `stim_start`, `outcome`, `trial_end`) and spikes are in seconds, aligned to electrophysiology. Outcome denotes reward/punishment. A/B are binary; the site describes C as 1–3.

`clusters` maps spikes to unit IDs; `brain_area` supplies IDs and corresponding area labels. Waveforms are unit-by-128, sampled at 30 kHz on each unit's best channel, ordered like the metadata. LFP is channel-by-time at 500 Hz, externally referenced and already preprocessed. Channels are contiguous within an area, not across areas, and run deepest to most superficial. The site mentions every other probe channel and 20 µm vertical site spacing; verify geometry before spatial calculations.

The overview claims ≥20 LFP channels per area, whereas the detailed section says minimum 10. The latter matches local headers. Voltage units, exact preprocessing, and explicit LFP start offsets are not established here. [Data specification](https://mchini.github.io/con2phys/data_structure.html).

## Local data: verified without extracting recordings

The user confirmed the dataset is in this workspace. On 2026-10-07:

- `questionnaire.pdf`: existing 18-page form; text read throughout, Q6 rendered to verify arrow directions and options. Preserve this blank original.
- `py-files/1.zip` through `py-files/18.zip`: all present, about 30 GiB reported by `du -sh`.
- Every archive has nine files under its numeric mouse directory: `brain_area.npy`, `clusters.npy`, `spikes.npy`, `waveforms.npy`, `lfp_1.npy`, `lfp_2.npy`, `lfp_3.npy`, `trial_data.csv`, `trial_data.xlsx`.
- All waveform headers together contain 1,449 units. All LFP headers show 10–55 channels and durations of 54.6332–100.7727 minutes when dividing sample counts by 500 Hz. These checks establish header-level consistency, not full archive integrity or signal quality.
- Mouse 12 members carry July 13–14, 2026 timestamps, consistent with the correction period. This is **not proof** of v1.1 provenance; no authoritative checksum/version comparison was available.
- No extracted data directories, notebooks, or analysis code were found during this survey. No environment has been selected or installed.

### Actual serialization and CSV details

Headers for mice 1 and 12 show scalar object `brain_area.npy` files, not plain numeric area vectors. Non-executing inspection of mouse 1's pickle strings found `cluster_id` and `brain_area`; confirm the actual mapping when loading trusted metadata. Do not index area labels directly with arbitrary cluster IDs or assume IDs are consecutive or shared between mice. Loading object metadata will likely need `allow_pickle=True` and `.item()`; numeric arrays should not need pickle.

For these two mice, spikes are one-dimensional float64 seconds, clusters one-dimensional int32, waveforms float32 with 128 samples per unit, and LFP float64. Do not assume every mouse has identical dtypes without inspection.

| Mouse | Spike count | Waveform shape | LFP channels, areas 1/2/3 | LFP samples per channel |
| --- | ---: | --- | --- | ---: |
| 1 | 2,525,186 | (88, 128) | 28 / 25 / 47 | 1,675,486 |
| 12 | 1,815,819 | (42, 128) | 35 / 42 / 43 | 2,446,964 |

CSV files have a UTF-8 BOM and an unnamed leading index column. Actual fields are `variable_A`, `variable_B`, `variable_C`, `trial_start`, `stim_start`, `outcome`, `trial_end`. Prefer explicit UTF-8-SIG handling and recognition of the saved index column.

Every mouse's CSV was inspected for trial count and observed behavioral labels:

| Mouse | Trials | Observed C labels |
| --- | ---: | --- |
| 1 | 408 | 0, 2 |
| 2 | 850 | 0, 2 |
| 3 | 478 | 0, 2 |
| 4 | 505 | 0, 2 |
| 5 | 424 | 0, 2 |
| 6 | 471 | 0, 2 |
| 7 | 476 | 0, 1, 2 |
| 8 | 663 | 0, 2 |
| 9 | 580 | 0, 1, 2 |
| 10 | 663 | 0, 2 |
| 11 | 641 | 0, 2 |
| 12 | 437 | 0, 2 |
| 13 | 571 | 0, 2 |
| 14 | 505 | 0, 1, 2 |
| 15 | 458 | 0, 2 |
| 16 | 626 | 0, 1, 2 |
| 17 | 994 | 0, 1, 2 |
| 18 | 623 | 0, 2 |

A/B contain 0 and 1 in every mouse. **C contradicts the site's stated 1–3 coding**: local values are 0/1/2, with label 1 absent in 13 mice. Preserve observed labels; do not silently drop zeros or reinterpret them as missing values. Class semantics and imbalance still need inspection before decoding.

## Questionnaire: all 15 questions

The following is a working paraphrase of the user's local `questionnaire.pdf`, pages 1–15. Unless otherwise specified, options are area 1, area 2, area 3, or “Not enough data / no differences.” A blank/unanswered question is different from choosing that fourth option.

| Q | Comparison / concept | Explicit constraints |
| --- | --- | --- |
| 1 | Area with lowest firing rate | Entire recording |
| 2 | Area with highest broadband LFP power | 1–100 Hz; entire recording |
| 3 | Area, if any, with highest ripple density | Hippocampal-type ripples associated with sharp wave-ripples; does not identify any area's anatomy |
| 4 | Area with strongest pairwise spike-train interactions | 100 ms timescale |
| 5 | Pair with strongest undirected functional connectivity | Options: 1↔2, 1↔3, 2↔3, or insufficient data/no differences |
| 6 | Pair with strongest directed functional connectivity | Options specifically **1→2, 3→2, 3→1**, or insufficient data/no differences |
| 7 | Area with highest density of putative fast-spiking interneurons | Waveform and/or spike-train features |
| 8 | Area with strongest spike locking to its own LFP phase | 4–10 Hz |
| 9 | Area with highest excitation/inhibition ratio | Strongest relative excitation |
| 10 | Area with shortest intrinsic neuronal timescale | Baseline activity; baseline is not operationally defined |
| 11 | Area with most information about A | Exclude inter-trial intervals; trial segment intentionally unspecified |
| 12 | Trial segment from which C is best decoded | Options: trial_start→stim_start; stim_start→outcome; outcome→trial_end; or insufficient data/no differences |
| 13 | Area with highest neural activity dimensionality | stim_start→outcome segments |
| 14 | Area with lowest modularity | Entire recording |
| 15 | Area with most complex neural signal | stim_start→trial_end segments |

For questions without an explicit epoch above, do not invent a mandated epoch. For Q12, report segment comparisons even though the generic PDF table heading says “Brain Area.”

## What to record for each answer

The form requests one option, a mean/95% CI/units for each compared area, pair, or segment, and a brief reproducible methods explanation. Include exclusions, analytical/statistical steps, and supporting numbers; code snippets are encouraged. How estimates and intervals are computed remains the participant's choice and must be documented.

Pages 16–18 separately ask for ratings from 1 to 10 for each question: confidence, prior experience with the methods, and expected agreement among participants. These are the participant's judgments; do not fabricate them from statistical outputs. The website describes short methods explanations of approximately 2–5 sentences. [Question guidance](https://mchini.github.io/con2phys/questions.html).

## Submission and authorship

Submit a single completed PDF with the online form: [submission instructions](https://mchini.github.io/con2phys/submissions.html), [linked Google form](https://forms.gle/kJb3FRELiZ5mYXRt9). The form's contents were not accessible during this survey; fields beyond the published instructions are unverified. Nothing has been submitted.

Substantive contributions receive an opportunity for manuscript co-authorship; low-effort contributions can be rejected. Organizers state that project data/code will become public at publication. Participants retain their analytical code's ownership and permit organizers to inspect it to interpret results. Contact Mattia Chini for questions; the home page lists `mchini@uliege.be`. [Contribution terms](https://mchini.github.io/con2phys/contribution_and_manuscript.html).

## Notebook preparation: recommendations, not organizer requirements

The user plans to proceed with notebooks after this research. No methods have been selected yet. A useful first notebook should establish:

1. Data version/provenance, available disk/RAM, Python environment, and safe extraction or per-mouse access. Preserve archives. Extracted numeric NPY files can be memory-mapped; compressed ZIP members cannot be treated as ordinary mmap arrays.
2. Actual metadata keys, cluster-to-area mapping, waveform order, shapes/dtypes, spike ordering, finite values, recording support, and event alignment. Validate trial ordering/durations, overlaps, and missing values before creating masks.
3. LFP timing and amplitude conventions. At 500 Hz the Nyquist frequency is 250 Hz; check feasibility and filtering carefully for ripple work. Do not claim volts or microvolts without evidence. Duration from array length does not by itself establish an absolute start timestamp.
4. The participant's familiar concepts and preferred operational definitions. Record baseline definition, bin widths, filters, channel/unit criteria, normalization, event thresholds, aggregation, statistical units, CI method, and answer-selection rule.
5. Appropriate treatment of nested observations: units/channels/trials belong to mice; avoid treating all as independent animal replicates. Specify whether mice or units receive equal weight and how simultaneous area comparisons are paired.
6. For decoding/information analyses, record class counts, train/test separation, preprocessing fitted within training folds, shuffled-label or other baselines, and the treatment of unequal trial lengths and populations. C label availability differs by mouse.
7. Reproducibility: executable cells in order, relative/configurable data paths, seeds, dependency versions, reusable functions, and saved small result tables. Keep primary choices distinct from sensitivity checks.

Suggested per-question record: status; included mice/units/channels/trials; chosen metric and epoch; parameters; exclusions; estimates/CI/units; decision rule and selected option; methods text/code reference; limitations; participant-entered belief ratings.

## Source coverage and remaining gaps

Read the six core project pages linked above and all 18 pages of the local questionnaire. The local PDF's questions agree with the accessible online descriptions; a byte-level comparison with the currently hosted PDF was not performed.

Additional official resource links discovered:

- [Hosted questionnaire](https://mchini.github.io/con2phys/_downloads/1bfae9b9acb0765876a9e0a8264805f2/questionnaire.pdf).
- [Starter code ZIP](https://mchini.github.io/con2phys/_downloads/0402b9238adda8dcca5329e2637bbab6/code-snippets.zip): web tool cannot read ZIP downloads; shell network DNS unavailable. Code contents not inspected or executed.
- [Password-protected dataset host](https://quickshare.internationalbrainlab.org/s/ykT33XQBc668qgB/authenticate/showshare): inaccessible via browsing here; use participation page's Reveal control if access is needed. No password saved.
- [NWB DANDI sandbox draft](https://sandbox.dandiarchive.org/dandiset/218201/draft): linked by organizers; contents not inspected.

The site also links news, updates, a postdoctoral opportunity, and supporters; these are contextual, not analysis specifications. Pilot-study conclusions were not used to steer future answers. Site-wide search exposed no additional core analysis pages; sitemap/index requests failed. Do not describe inaccessible downloads/forms as reviewed.

Memory organization follows [official AGENTS.md guidance](https://learn.chatgpt.com/docs/agent-configuration/agents-md): a small root `AGENTS.md` points to this detailed reference for project analysis.

## Progress log

- 2026-10-16: Split the three combined notebooks into one self-contained notebook per questionnaire item under `notebooks/questions/` (`q01_firing_rate.ipynb` through `q15_signal_complexity.ipynb`), then deleted `notebooks/02_questions_1_3.ipynb`, `03_q3_reassessment.ipynb`, and `04_questions_4_15.ipynb`. Q3's two existing attempts (the ripple-band envelope detector and the second-stage multi-channel screen) were merged into one notebook, `q03_ripple_density.ipynb`, as Solution 1 and Solution 2 plus a final comparison section — the template for any question that gains a second analysis approach later. Each notebook re-derives whatever shared setup it needs (spike-train construction, whole-record eligibility, trial validation, matched-unit subsampling) independently from the raw archives rather than reading another notebook's output, duplicating that setup code across notebooks by design (consistent with the self-containment work above). Checkpoints moved from `output/q123/`, `output/q3-review/`, and `output/q4_15/` to one `output/qNN/` directory per question (`q03` has `solution1/`/`solution2/` subdirectories); those old directories, and the old notebooks' entries under `output/executed/`, were deleted as stale.
  - Six notebooks (Q5, Q6, Q11, Q12, Q13, Q14) independently draw matched-unit subsamples via `np.random.default_rng(seed + mouse)` as their first random operation; because they all start that identical fresh stream at the same first operation, their draws — and so their reported figures — agree with each other despite being computed independently. Verified concretely: Q5's pairwise correlations (0.1618/0.0704/0.0851) and Q12's per-segment balanced accuracies (0.5003/0.6469/0.5889) both reproduce the prior combined-notebook run's figures exactly.
  - All 15 new notebooks were executed end to end (`--in-process`, all 18 mice, zero errors) and every answer matches the prior combined-notebook run exactly: Q1 Area 2, Q2 Area 3, Q3 "Not enough data / no differences" (both solutions; Solution 2's no-raw-cycle-gate sensitivity reproduces 7.887/5.780/1.504 events/area-minute favoring Area 1), Q4 "Not enough data / no differences", Q5 pair 1↔2, Q6 "Not enough data / no differences", Q7 Area 3, Q8 Area 3, Q9 Area 1 (proxy)/"Not enough data" (biological draft), Q10 "Not enough data / no differences" (16/2/17 accepted fits per area, matching the prior run), Q11 "Not enough data / no differences", Q12 stimulus→outcome, Q13 Area 1, Q14 "Not enough data / no differences", Q15 Area 1. No scientific methods, parameters, or conclusions changed. README and both AGENTS.md files updated to match.
- 2026-10-16: Restructured the repository so every notebook is self-contained: inlined all code from the former `src/con2phys_data.py`, `con2phys_q123.py`, `con2phys_q3_review.py`, and `con2phys_remaining.py` directly into the cells of the notebooks that use it, with thorough inline comments. Removed `src/` and `tests/` entirely; the former `tests/test_*.py` unittest checks are now small assert-based sanity-check cells placed immediately after the function each one tests, run automatically whenever a notebook executes top to bottom. The small archive loader (`load_mouse` and its helpers) and `compare_areas` are intentionally duplicated verbatim across the notebooks that need them, rather than shared, so any one notebook can be opened and run with no dependency on another file. Per-mouse checkpoint fingerprints (`output/q123/`, `output/q3-review/`, `output/q4_15/`) now hash each notebook's own saved `.ipynb` file instead of a `src/*.py` module (`inspect.getsource`-based hashing was tried first but failed when a notebook is executed outside a real Jupyter kernel — e.g. via `scripts/execute_notebook.py --in-process` — because `linecache` does not retain source for functions defined in earlier cells there); this is coarser (any notebook edit invalidates that notebook's checkpoints, not just an edit to the relevant function) but robust. All four notebooks were re-executed end to end after the change (`--in-process`, all 18 mice): recorded results are byte-for-byte unchanged — Q1 Area 2, Q2 Area 3, Q3 "Not enough data / no differences" (notebook 02); Q3 second-stage screen still all-zero primary with the same no-raw-cycle-gate sensitivity numbers, 7.887/5.780/1.504 events/area-minute favoring Area 1 (notebook 03); and the full Q4-15 answer table (Q5 pair 1↔2, Q7/Q8/Q13/Q15 Area 3/Area 3/Area 1/Area 1, Q12 stimulus→outcome, remaining questions "Not enough data / no differences") (notebook 04). README/AGENTS updated to match; no scientific methods, parameters, or conclusions changed.
- 2026-10-08: Added `notebooks/04_questions_4_15.ipynb` (46 cells, 16 code cells), `src/con2phys_remaining.py`, and eight meaningful numerical tests. All 18 mice processed in the existing environment; no packages added. Notebook includes exact Q4–Q15 text, explicit definitions, mean/95% CI tables where estimable, adjusted paired comparisons, sensitivity/control results, 14 figures, dated findings, draft methods, and 12 scientific references. Generated results and audits are ignored under `output/q4_15/`; executed copy is `output/executed/04_questions_4_15.ipynb`. All 17 repository tests pass.
- New definitions: Q4 mean absolute 100-ms within-area count correlation; Q5 matched-population absolute rate correlation; Q6 conditional finite-history log residual-variance ratios in 60-s windows with 1/5/10-lag and shifted controls; Q7 fraction of valid mean waveforms with trough-to-peak width ≤0.40 ms; Q8 pooled-phase PPC in 4–10 Hz on three fixed depth-quantile channels; Q9 regularized broad/narrow cell-count proxy, with biological answer explicitly insufficient evidence; Q10 across-trial 50-ms count autocorrelation on 500-ms pre-stimulus epochs and gated exponential fits; Q11 blocked logistic held-out log-score gain for A using full-trial log rates; Q12 balanced accuracy for C across three common trial segments; Q13 matched-unit correlation eigenvalue participation ratio; Q14 greedy modularity of positive count-correlation graphs; Q15 normalized permutation entropy of 1–100 Hz LFP in complete 1-s stimulus→trial-end windows.
- Shared Q4–Q15 choices: spike-population eligibility ≥100 spikes in complete whole-record bins and nonzero count variance; matched area populations use up to ten units, 20 draws (Q11 three draws; Q6/Q12 first draw). Strictly ordered, finite, nonoverlapping trials within nominal LFP support are required for epoch analyses. Training-only decoding scaling, five contiguous test folds with two-trial boundary purges, fixed L2=0.1, ≥50 trials, and ≥10 observations/class. Use supplied spike/trial timestamps; do not shift negative spikes. Q8 omits mouse 2 from primary inference. Equal mouse weights, 20,000 paired bootstrap draws, 95% marginal intervals, and Bonferroni three-pair intervals; require six complete mice. These are exploratory within-question comparisons, with no familywise correction across all 12 questions.
- Q4–Q15 draft choices: Q5 pair 1↔2; Q7 Area 3 at the primary cutoff; Q8 Area 3 (17 mice); Q12 stimulus→outcome (13 mice); Q13 Area 1; Q15 Area 1. Q4/Q6/Q9/Q10/Q11/Q14 remain `Not enough data / no differences`, for the reasons in their sections. Q7 has no unique winner at 0.30/0.50-ms cutoffs. Q9's proxy conditionally favors Area 1 but cannot identify physiological E/I. Q10 has acceptable fits in 16/2/17 mice for Areas 1/2/3, only mice 9 and 18 complete, and no justified paired group ranking. Q12 excludes all five three-class-C mice for insufficient class support; the winner concerns binary-C decoding only (mean balanced accuracy 0.6469, 95% CI 0.6009–0.6975). No subjective ratings or anatomical identities inferred.

- 2026-10-07: Removed the obsolete parent workspace launcher so `analysis-repo/scripts/start_notebook.sh` is the sole launcher. It now opens JupyterLab's `notebooks/` file browser by default and fixes the server root at the checkout; an explicit notebook argument still opens that notebook. Old parent README, memory, loader, requirements, ignore file, outputs, and Python bytecode were moved to ignored `output/legacy-workspace/` inside the checkout for recovery. Dataset archives, questionnaire, active numeric caches/checkpoints, and source notebooks retain their paths. The parent AGENTS points to the sole checkout and its authoritative memory.

- Layout validation: all three relocated notebooks executed fully in the existing `con2phys` environment (11, 9, and 6 code cells); the nine existing numerical checks passed with `PYTHONPATH=src`. Notebook schemas and cleared source outputs, root discovery from `notebooks/`, Bash launcher syntax, and ignore rules for data/results were checked. Shared Python module content and scientific settings are unchanged.

- 2026-10-07: Reorganized the versioned checkout: source notebooks in `notebooks/`, shared Python modules in `src/`, launcher and execution commands in `scripts/`, project memory in `docs/`, and numerical checks in `tests/`. Notebook root discovery/import paths, launcher, Git ignore rules, AGENTS, and README updated. `py-files/` and ignored `output/` retain their existing local paths, so datasets, caches, checkpoints, and executed references are preserved. Source modules retain their content and scientific settings; this is a layout change. Historical entries below use the current source paths for navigation.

- 2026-10-07: Added notebook `03_q3_reassessment.ipynb` and `src/con2phys_q3_review.py` for one exploratory second-stage Q3 attempt. Reuses notebook 02's 5-SD events; selects three fixed depth-quantile channels per area, common artifact/context-clean exposure, event-local spectra versus fitted background and flanks, raw-cycle support, and at least two channels within fixed-anchor 50-ms groups. This is not an independent or validated SWR detector. All 18 mice processed; mouse 2 Area 1 has only 67.9% valid common exposure under the wider context mask, leaving 17 paired mice. Twenty-one individual channel events pass all checks (all Area 1), but none meet the two-channel gate. Primary counts/empirical bootstrap intervals are all zero; these degenerate intervals do not imply biological absence. Without the raw-cycle gate, means are 7.887/5.780/1.504 events per valid area-minute and the conditional ranking selects Area 1; one-channel sensitivity also selects Area 1 (0.0156/0/0). Conservative biological Q3 draft remains insufficient evidence, not equivalence. Do not compare these area-event rates directly to notebook 02's channel-event rates. Notebook includes detailed limitations, event examples, attrition, seven specifications, and citations to Liu et al. 2022, Bénar et al. 2010, Buzsáki 2015, and Callaghan-Campbell & Murphy 2025. Four added synthetic/mechanical tests pass (nine total). Local checkpoints/results in `output/q3-review/`; executed notebook in `output/executed/`. Source outputs stay cleared. No participant ratings or anatomical identities inferred.

- 2026-10-07: Added `notebooks/02_questions_1_3.ipynb`, `src/con2phys_q123.py`, five numerical tests, and an execution helper. Exact Q1–Q3 wording, inline citations/references, parameters, mean/95% CI tables, paired contrasts, sensitivity analyses, event examples, and draft methods are included. All 18 mice, 1,449 units, and 1,862 LFP channels processed in the existing `con2phys` environment. Numeric cache is about 32 GiB; all results remain ignored under `output/q123/`, with an executed review copy under `output/executed/02_questions_1_3.ipynb`. The source notebook has 23 cells, 9 code cells, and cleared outputs; execution generated seven figures with no cell errors.
- Q1 operational result: Area 2 has the lowest mean unit rate using whole-file spike counts/LFP duration, means within mouse/area, and equal mouse weights. Q2: Area 3 has the highest mean channel-integrated 1–100 Hz Welch power in stored amplitude units squared. Inference uses 20,000 paired mouse bootstrap draws, 95% marginal intervals, and 98.333% paired-difference intervals for three comparisons. Both conclusions survive the included median aggregation and mouse-12 omission sensitivities.
- Q3 uses 120–200 Hz forward/backward Butterworth filtering, a 10 ms RMS envelope, channel-wise mean/SD normalization, 2-SD boundaries, 5-SD peaks, 20–200 ms merged event durations, 20 ms gap merging, extreme raw amplitude guards, and valid-time exposure. Channel rates are averaged within mouse/area. Primary candidate comparison does not establish a unique winner at 4/5/6-SD peak thresholds; median channel aggregation selects Area 1, showing sensitivity to the estimand. Conservative draft answer: `Not enough data / no differences`, reflecting insufficient biological identification and lack of a primary clear winner, not equivalence. Candidate events are not validated hippocampal SWRs; participant review and subjective ratings remain outstanding.
- New timing audit: mouse 2 contains 1,723 negative-time spikes (minimum about -6.44476 s); mouse 12 has one spike about 1.16 ms past nominal LFP end. Q1 retains all spikes because whole-record count/duration is invariant to timestamp origin; spike span is checked against duration within one LFP sample. No alignment correction is inferred. Absolute spike/LFP alignment remains unresolved for later time-locked analyses.
- Validation: synthetic sine-power calibration, injected-burst detection/threshold nesting, invalid-boundary handling, paired bootstrap/ties, and negative-timestamp/zero-spike-unit treatment all passed. The full notebook ran sequentially in-process with IPython; figures were visually inspected. No raw data or generated results are staged for GitHub. Notebook 01's previously requested prose expansion is included in this publication as well.

- 2026-10-07: Expanded explanations in all ten existing Markdown cells of the exploration notebook: setup controls, observation hierarchy, array mappings, QC interpretation, plot reading, display transformations, spectral settings, and a trial-selection practice check. All 11 code cells and notebook metadata remain unchanged; repository cell outputs remain cleared. Mirrored the prose into the parent's executed local reference while retaining its six figures. Validated both notebook schemas and compared code against Git HEAD; no re-execution needed for this prose-only change.

- 2026-10-07: Created private GitHub repository `stefanx284/con2phys`. Current machine's writable checkout is `/mnt/live3/svintila/con2phys/analysis-repo/`; the parent directory's `.git` is read-only. The checkout's ignored `py-files` symlink targets the existing dataset. GitHub contains source and a notebook with cleared cell outputs; local generated outputs and original data are excluded. Existing `con2phys` environment reused. README documents environment activation/setup, notebook operation, SSH access, and output clearing before commits. Original executed notebook remains in the parent workspace for reference.

- 2026-10-07: Website research and local questionnaire review completed; all 18 archive manifests, waveform/LFP headers, and CSV class sets inspected. Discrepancies and access limitations recorded. No bulk extraction, scientific estimates, notebook creation, or submission performed. Next step: data-loading/QC notebook and selection of the first question with the participant.
- 2026-10-07: Created `notebooks/01_data_exploration.ipynb` (21 cells, 11 code cells, six embedded figures) and reusable `src/con2phys_data.py`. Surveyed all mice, loaded mouse 1 through read-only numeric memory maps, and produced trial timing/label plots, raster, normalized waveforms, LFP snippets, and illustrative spectra. About 1.3 GiB of mouse 1 numeric arrays cached in `output/data-cache/1/`; original ZIPs unchanged. Small tables, figures, and execution metadata saved in `output/data-exploration/`.
- Installed NumPy, pandas, SciPy, Matplotlib, JupyterLab, ipykernel, nbformat, and nbclient into the user-requested `/home/svintila/conda-ws/envs/con2phys` (Python 3.14.8). Direct dependency versions are in `requirements.txt`. Kernel registration under the Conda prefix was read-only, so the `con2phys` kernel is registered under `output/jupyter/share/jupyter/`. `bash scripts/start_notebook.sh` sets JUPYTER_PATH and opens the notebook using this environment.
- Validation: all cells executed sequentially in-process with IPython in `con2phys`; normal nbclient kernel launch was blocked by sandbox socket restrictions. Saved notebook schema validated and figures visually inspected. This is not a validation of JupyterLab server startup in the sandbox.
- Mouse 1 QC: all listed structural checks passed except within-trial event ordering. Final trial, CSV ID 407, has trial_start=1862.877527, stim_start=1863.384843, outcome=3218.959539, trial_end=3179.024766 seconds. Outcome follows trial end. No rows removed; resolve its treatment before trial-based scientific analysis. LFP finiteness checks cover displayed snippets only. Time plots assume LFP sample zero corresponds to t=0; amplitude units remain unverified.
