# CON2PHYS analysis

Jupyter notebooks and Python helpers for participation in
[CON²PHYS](https://mchini.github.io/con2phys/index.html), a project studying how
analytical choices affect interpretations of a shared electrophysiology dataset.
These notebooks document one participant's methods and draft answers for
questions 1–15. Read the [participation instructions](https://mchini.github.io/con2phys/how_to_participate.html)
and [data specification](https://mchini.github.io/con2phys/data_structure.html)
alongside the notebook methods.

This private repository contains analysis source, documentation, and a
curated copy of the latest result plots (`plots/`). Dataset archives,
questionnaire PDFs, extracted arrays, generated tables, and executed notebook
outputs stay local.

Each notebook is **self-contained**: every loading/analysis function it uses is
defined directly in its own cells (commented throughout), immediately followed,
where applicable, by a small assert-based sanity check against a synthetic
signal. There is no shared `src/` module and no separate `tests/` suite —
opening one notebook and running it top to bottom is enough; nothing else in
the repository needs to be imported.

## Repository structure

```text
con2phys/
├── README.md                        # Setup, notebook workflow, and file guide
├── AGENTS.md                        # Instructions for coding assistants
├── requirements.txt                 # Pinned direct Python dependencies
├── notebooks/
│   ├── 01_data_exploration.ipynb    # Dataset-wide survey; self-contained
│   └── questions/                   # One self-contained notebook per questionnaire item
│       ├── q01_firing_rate.ipynb
│       ├── q02_lfp_power.ipynb
│       ├── q03_ripple_density.ipynb        # Two solutions in one notebook
│       ├── q04_spike_interactions.ipynb
│       ├── q05_functional_connectivity.ipynb
│       ├── q06_directed_connectivity.ipynb
│       ├── q07_fast_spiking_density.ipynb
│       ├── q08_phase_locking.ipynb
│       ├── q09_ei_ratio.ipynb
│       ├── q10_intrinsic_timescale.ipynb
│       ├── q11_decode_variable_a.ipynb
│       ├── q12_decode_variable_c.ipynb
│       ├── q13_dimensionality.ipynb
│       ├── q14_modularity.ipynb
│       └── q15_signal_complexity.ipynb
├── plots/                           # Latest result plots, tracked so they can be pulled on other devices
│   └── <notebook>/...png            # one folder per notebook (q03 has solution1/ and solution2/)
├── scripts/                         # Commands for launching and executing notebooks
│   ├── start_notebook.sh
│   ├── execute_notebook.py
│   └── collect_plots.py             # Copies latest plots from output/ into plots/
├── docs/
│   └── CON2PHYS_MEMORY.md            # Project reference, decisions, and progress
├── py-files/                        # Local data directory or symlink; ignored
│   ├── 1.zip
│   ├── ...
│   └── 18.zip
└── output/                          # Generated locally; ignored
    ├── data-cache/
    ├── data-exploration/
    ├── q01/ ... q15/                # One checkpoint directory per question (q03 has solution1/ and solution2/)
    ├── executed/
    └── jupyter/
```

`notebooks/01_data_exploration.ipynb` and each notebook under
`notebooks/questions/` are self-contained and independently runnable; open
and edit whichever one answers the question you're working on. `docs/` holds
the detailed project reference. `py-files/` and `output/` appear only after
local setup or execution.

The notebooks find the repository root by locating `scripts/start_notebook.sh`
upward from the current working directory. They do not require installing this
repository as a Python package or importing anything beyond the standard
library and the `con2phys` environment's packages. Commands below assume a
Bash shell and a working directory at the repository root.

## Step-by-step setup

### 1. Obtain the current dataset and questionnaire

Use the downloads and access instructions on the official
[How to Participate page](https://mchini.github.io/con2phys/how_to_participate.html).
The organizers offer NumPy/MATLAB files and an NWB alternative. This analysis
expects the NumPy ZIP archives named `1.zip` through `18.zip`, keeping the
numeric mouse folders inside each archive intact. The questionnaire is also
available from that page.

The page identifies dataset v1.1, released 15 July 2026, which corrects mouse 12's
LFP. If you downloaded before that date, obtain the corrected mouse 12 archive.
Archive timestamps alone do not establish the version.

Keep about 65–70 GB of disk space available for the full workflow: the compressed
data is about 29–30 GB and extracted numeric caches use another 32–33 GB, with
additional space needed for generated results. Notebook 01 initially caches only
the selected mouse (roughly 1–3 GB). The original archives are preserved.

### 2. Clone the repository

Use a GitHub account with access to this private repository:

```bash
git clone https://github.com/stefanx284/con2phys_analysis.git
cd con2phys_analysis
```

Install Git and Conda if they are not available. If cloning reports that the
repository cannot be found, confirm that your GitHub account has access.

### 3. Activate or prepare the environment

Reuse the existing `con2phys` Conda environment when available:

```bash
conda activate con2phys
python -c "import sys; print(sys.executable)"
python -c "import numpy, pandas, scipy, matplotlib, jupyterlab, ipykernel, nbformat, nbclient"
```

On the original machine, the environment's Python is
`/home/svintila/conda-ws/envs/con2phys/bin/python` (3.14.8).

For a new machine without this environment, create it once:

```bash
conda create -n con2phys python=3.14.8 pip
conda activate con2phys
python -m pip install -r requirements.txt
```

If packages are missing in an existing environment, activate it and install from
`requirements.txt`. The file pins direct dependencies; transitive dependencies
are not fully locked. Each notebook records the package versions used by its run.

### 4. Connect the local data

Put the 18 archives directly inside `py-files/`, or link to their existing
directory. From the repository root, for example:

```bash
ln -s /data/con2phys/py-files py-files
```

Replace the example path with your actual directory and run the command only if
`py-files` does not already exist. On the original machine, the data is at
`/mnt/live3/svintila/con2phys/py-files/` and the checkout is
`/mnt/live3/svintila/con2phys/analysis-repo/`.

Confirm that `py-files/1.zip` through `py-files/18.zip` exist. The loaders extract
selected numeric arrays as read-only memory maps under `output/data-cache/`.
Both local paths are ignored by Git.

### 5. Start JupyterLab

```bash
conda activate con2phys
bash scripts/start_notebook.sh
```

The launcher opens the `notebooks/` file browser, showing all source notebooks,
and registers **Python (con2phys)** under the
project-local `output/jupyter/` directory. It sets `JUPYTER_PATH` to find that
kernel. Select **Python (con2phys)** when prompted. The launcher uses the existing
environment and does not install packages. In VS Code, choose the same Conda
environment as the notebook kernel.

To open a particular notebook, give its path as the first argument:

```bash
bash scripts/start_notebook.sh notebooks/questions/q01_firing_rate.ipynb
bash scripts/start_notebook.sh notebooks/questions/q03_ripple_density.ipynb
```

Run one launch command at a time; other notebooks can also be opened through
JupyterLab's file browser.

On the original machine, the single launcher is
`/mnt/live3/svintila/con2phys/analysis-repo/scripts/start_notebook.sh`.
Run it from that checkout as shown above, or use its absolute path from any
working directory. The obsolete launcher in the parent workspace was removed.

### 6. Run the analysis

Use **Restart Kernel and Run All Cells** to execute from a clean state. Every
notebook runs independently of every other notebook (each reuses the shared
`output/data-cache/` extraction, but re-derives any spike/trial setup it
needs from the raw archives) and checkpoints per mouse under its own
`output/qNN/` directory.

| Notebook | Question | What it produces |
| --- | --- | --- |
| [01: Data exploration](notebooks/01_data_exploration.ipynb) | — | Dataset-wide survey; choose `MOUSE`/`TRIAL_POSITION`, inspect trial timing, QC, and example plots. |
| [questions/q01_firing_rate](notebooks/questions/q01_firing_rate.ipynb) | Q1 | Lowest whole-record unit firing rate. |
| [questions/q02_lfp_power](notebooks/questions/q02_lfp_power.ipynb) | Q2 | Highest 1–100 Hz broadband LFP power. |
| [questions/q03_ripple_density](notebooks/questions/q03_ripple_density.ipynb) | Q3 | **Two solutions**: a ripple-band envelope detector, and a second-stage multi-channel screen of its candidates, with a final comparison. |
| [questions/q04_spike_interactions](notebooks/questions/q04_spike_interactions.ipynb) | Q4 | Strongest 100-ms pairwise spike-train interactions. |
| [questions/q05_functional_connectivity](notebooks/questions/q05_functional_connectivity.ipynb) | Q5 | Strongest undirected (population-correlation) connectivity pair. |
| [questions/q06_directed_connectivity](notebooks/questions/q06_directed_connectivity.ipynb) | Q6 | Strongest directed (Granger-style) connectivity direction. |
| [questions/q07_fast_spiking_density](notebooks/questions/q07_fast_spiking_density.ipynb) | Q7 | Highest density of narrow-waveform (putative fast-spiking) units. |
| [questions/q08_phase_locking](notebooks/questions/q08_phase_locking.ipynb) | Q8 | Strongest spike–LFP theta (4–10 Hz) phase locking. |
| [questions/q09_ei_ratio](notebooks/questions/q09_ei_ratio.ipynb) | Q9 | Excitation/inhibition cell-count proxy (biological ratio not identifiable). |
| [questions/q10_intrinsic_timescale](notebooks/questions/q10_intrinsic_timescale.ipynb) | Q10 | Shortest intrinsic timescale from baseline autocorrelation. |
| [questions/q11_decode_variable_a](notebooks/questions/q11_decode_variable_a.ipynb) | Q11 | Most decodable information about variable A. |
| [questions/q12_decode_variable_c](notebooks/questions/q12_decode_variable_c.ipynb) | Q12 | Trial segment that best decodes variable C. |
| [questions/q13_dimensionality](notebooks/questions/q13_dimensionality.ipynb) | Q13 | Highest participation-ratio dimensionality (stimulus→outcome). |
| [questions/q14_modularity](notebooks/questions/q14_modularity.ipynb) | Q14 | Lowest whole-record network modularity. |
| [questions/q15_signal_complexity](notebooks/questions/q15_signal_complexity.ipynb) | Q15 | Highest LFP permutation entropy (stimulus→trial end). |

Each question notebook defines its own `Settings` dataclass with just the
parameters that question needs; keep the defaults and the full 18-mouse
cohort to reproduce the recorded analysis. After changing a setting, restart
and run all cells to avoid stale state.

The first full run of any notebook may take several minutes, depending on
disk and CPU speed; each checkpoints per mouse and reuses matching completed
results after interruption. A checkpoint's fingerprint includes that
notebook's own settings, package versions, archive metadata, and a hash of
the notebook's own saved file (since the analysis code lives in its cells,
not a separate module) — so editing a notebook's code and resaving
invalidates only that notebook's own checkpoints.

Several notebooks draw reproducible matched-size unit subsamples via
`np.random.default_rng(seed + mouse)` as their very first random operation
(Q5, Q6, Q11, Q12, Q13, Q14); because they all start that same fresh stream
at the same first operation, their matched subsamples — and so their
reported figures — agree with each other even though each notebook computes
them independently.

### 7. Save a local executed review copy

The tracked source notebooks have cleared outputs. To execute while preserving
that clean source, use the existing environment from the repository root:

```bash
python scripts/execute_notebook.py notebooks/questions/q01_firing_rate.ipynb --output output/executed/questions/q01_firing_rate.ipynb --in-process
# ... repeat for any other notebooks/questions/*.ipynb, or loop over all of them:
for f in notebooks/questions/*.ipynb; do
    python scripts/execute_notebook.py "$f" --output "output/executed/questions/$(basename "$f")" --in-process
done
```

`--in-process` runs sequentially with IPython and does not launch a separate
kernel process. Omit it to use the registered Jupyter kernel through nbclient;
for project-local registration, set
`JUPYTER_PATH="$PWD/output/jupyter/share/jupyter"` when running that command.
Edit the source in `notebooks/`; executed copies under `output/` are for review.

## Results, assumptions, and project submission

The recorded full-cohort definitions select Area 2 for the lowest firing rate
(Q1) and Area 3 for the highest 1–100 Hz LFP power (Q2). These are conditional on
the documented aggregation, recording support, and amplitude-scaling assumptions.

Q3 remains a biological identification question. Solution 1's primary candidate
comparison has no unique winner; median-channel aggregation changes that choice.
Solution 2's strict two-channel screen has no qualifying events, while relaxed
raw-cycle or spatial requirements conditionally favor Area 1. Candidate rankings
do not establish biological sharp-wave ripples, and all-zero bootstrap intervals
do not establish biological absence. Read the event examples and cited discussion
in `questions/q03_ripple_density.ipynb`.

Known data issues include mouse 1's final trial having outcome after trial end,
local C labels of 0/1/2 despite the website's 1–3 description, negative spike
timestamps in mouse 2, and one mouse 12 spike beyond the nominal LFP endpoint.
LFP physical units and the absolute start offset remain unverified. Notebook 01
assumes `LFP_START_S = 0.0` for plots. Whole-record Q1 counts retain all supplied
spikes; resolve time alignment before later analyses locked to LFP events.

The detailed [project memory](docs/CON2PHYS_MEMORY.md) records definitions,
exclusions, uncertainty, citations, and outstanding decisions. The website's
[question guidance](https://mchini.github.io/con2phys/questions.html) and local
questionnaire give the submission wording. Confidence, prior experience, and
expected-consensus ratings belong to the participant.

Questions 4-15's answers are conditional on each notebook's own operational
definitions. Q9 does not identify a biological synaptic E/I ratio. Q10 has
only two mice with accepted fits in all three areas. Q12's eligible
comparison includes 13 binary-C mice; all five mice with three observed
classes fail the minimum class-count rule. Q7's primary Area 3 ranking is
sensitive to the waveform cutoff. These limits are explained alongside the
quantitative estimates in each question's own notebook, rather than hidden
in an answer table.

No notebook sends results to the organizers. Follow the official
[submission instructions](https://mchini.github.io/con2phys/submissions.html)
to upload the completed questionnaire as one PDF with the online form.

## Descriptive reports (tracked)

`output/reports/` holds one Word document per notebook, tracked in git even though the rest
of `output/` is ignored: `Q00_data_overview_and_structure.docx` (notebook 01: dataset, file
structure, quality checks, repository layout) and `Q01_…` to `Q15_…` (each question’s concepts,
step-by-step method, results and limitations; Q3 covers both solutions). `Q03_candidate_events_passing_all_checks.docx` shows the 21 Q3
Solution 2 candidates that pass every single-channel check, one figure per event (regenerate the
figures with `python scripts/q3_event_review.py`).

## Latest plots (tracked)

Generated plots are written under the ignored `output/` tree. To publish the
latest ones to Git, run from the repository root after re-executing notebooks:

```bash
python scripts/collect_plots.py   # mirrors output/**/*.png into plots/<notebook>/
git add plots && git commit -m "Update plots" && git push
```

The script replaces `plots/` with the current set (stale files are removed).
Plots are small PNGs; no other generated files are tracked.

## Local generated files

| Directory | Contents |
| --- | --- |
| `output/data-cache/<mouse>/` | Extracted numeric arrays, shared by every notebook |
| `output/data-exploration/` | Notebook 01 tables, plots, and run metadata |
| `output/q01/` ... `output/q15/` | Each question's own per-mouse checkpoints, estimates, figures, and `answer.csv`/`run_metadata.json` (`q03` has `solution1/` and `solution2/` subdirectories) |
| `output/executed/questions/` | Executed review copies of the question notebooks |
| `output/jupyter/` | Machine-specific kernel registration |

Cache filenames include ZIP member CRC and size. Fresh extraction checks archive
integrity; reuse checks file size. To regenerate a damaged cache, remove only
that specific extracted file and rerun from the unchanged archive.

## Remote access and refreshing notebooks

On the server:

```bash
bash scripts/start_notebook.sh --no-browser --ip=127.0.0.1 --port=8888
```

On your computer, substitute your SSH login:

```bash
ssh -N -L 8888:127.0.0.1:8888 USER@SERVER
```

Open the localhost URL and token printed by Jupyter. If port 8888 is occupied,
choose another port in both commands.

After a notebook is changed on disk, close its JupyterLab tab and discard any
stale unsaved copy, then reopen the source from the file browser. Restart its
kernel and run all cells so the in-memory variables also reflect the new version.
Save any independent edits you want to retain before reloading.

## Checks and committing source

Each notebook carries its own numerical checks as inline cells, placed
immediately after the function they check, asserting against a synthetic
signal with a known expected result (e.g. a sine wave of known power, an
injected spike train with a known correlation). Running a notebook top to
bottom runs these checks as a side effect; a failed assertion stops execution
at that cell instead of silently continuing. They check numerical and counting
mechanics with known signals; they do not validate the biological identity of
ripple candidates.

Before committing notebook edits, clear saved outputs:

```bash
python -m jupyter nbconvert --clear-output --inplace notebooks/01_data_exploration.ipynb notebooks/questions/*.ipynb
git status --short
git diff --stat
```

Stage specific source and documentation files, then inspect the staged diff.
Keep archives, PDFs, caches, generated results, and executed notebook copies
local. Do not force-add ignored files; no Git LFS setup is required.

## Updating an older checkout

Run `git pull` after saving your own edits. Earlier versions stored notebooks
under `output/jupyter-notebook/`, modules at the root, and the launcher as
`start_notebook.sh`. A later layout kept shared code in `src/` with checks in
`tests/`; that code is now inlined directly into each notebook (with the
checks moved to assert-based cells alongside it), so `src/` and `tests/` no
longer exist. A further layout combined Q1-3 in `notebooks/02_questions_1_3.ipynb`,
a Q3 reassessment in `notebooks/03_q3_reassessment.ipynb`, and Q4-15 in
`notebooks/04_questions_4_15.ipynb`; those three are now split into one
notebook per question under `notebooks/questions/` (Q3's two attempts merged
into one notebook as two labeled solutions), so checkpoints moved from
`output/q123/`, `output/q3-review/`, and `output/q4_15/` to `output/q01/`
through `output/q15/`. Use `notebooks/` and `bash scripts/start_notebook.sh`
with this layout. Existing `py-files/` links and numeric caches under
`output/data-cache/` keep their paths; old checkpoint/executed-copy
directories from a previous layout are safe to delete once you've confirmed
the new notebooks reproduce the results you need.
