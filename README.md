# CON2PHYS analysis

Jupyter notebooks and Python loaders for participation in
[CON2PHYS](https://mchini.github.io/con2phys/index.html), a study of how analytical
choices affect interpretations of a common electrophysiology dataset.

This repository contains analysis source and documentation only. Dataset archives,
extracted arrays, questionnaire PDFs, generated figures/tables, and notebook cell
outputs are not published. Obtain data separately using the
[participation instructions](https://mchini.github.io/con2phys/how_to_participate.html).

## Files

| Path | Purpose |
| --- | --- |
| `output/jupyter-notebook/01_data_exploration.ipynb` | Inventory, data structure, QC, and visualization |
| `output/jupyter-notebook/02_questions_1_3.ipynb` | Q1 firing rates, Q2 LFP power, and Q3 ripple candidates with cited methods |
| `output/jupyter-notebook/03_q3_reassessment.ipynb` | Second-pass Q3 screening, sensitivity checks, waveform review, and cited discussion |
| `con2phys_data.py` | ZIP inventory, explicit unit mappings, and memory-mapped loading |
| `con2phys_q123.py` | Whole-record estimators, candidate detector, and paired mouse bootstrap |
| `con2phys_q3_review.py` | Fixed-channel spectral/raw-cycle screening and area-event counting |
| `tests/test_q123.py` | Numerical checks against synthetic known signals |
| `scripts/execute_notebook.py` | Execute a notebook into a separate local review copy |
| `start_notebook.sh` | Register a project-local kernel and launch JupyterLab |
| `requirements.txt` | Validated direct dependency versions |
| `CON2PHYS_MEMORY.md` | Project reference, decisions, and scientific caveats |
| `AGENTS.md` | Context for coding assistants |

## Use the existing con2phys environment

The existing environment already has the required packages. Do not recreate it:

```bash
conda activate con2phys
python -c "import sys; print(sys.executable)"
python -c "import numpy, pandas, scipy, matplotlib, jupyterlab, ipykernel"
```

On the current machine its Python is
`/home/svintila/conda-ws/envs/con2phys/bin/python` (Python 3.14.8).
If dependencies are missing in another existing `con2phys` environment, install
them from the repository root while that environment is active:

```bash
python -m pip install -r requirements.txt
```

For a different machine that has no such environment, create it once, then follow
the same activation and dependency-installation steps:

```bash
conda create -n con2phys python=3.14.8 pip
conda activate con2phys
python -m pip install -r requirements.txt
```

The requirements pin direct packages, not every transitive dependency. Each
notebook run records the scientific package versions actually used.

## Provide the data locally

The notebook expects `py-files/1.zip` through `py-files/18.zip` under the repository
root. Keep the numeric directories inside the original archives unchanged.
On this machine the existing dataset is `/mnt/live3/svintila/con2phys/py-files/`.
From a new checkout, link it instead of copying or downloading it again:

```bash
ln -s /mnt/live3/svintila/con2phys/py-files py-files
```

Only run that command if `py-files` does not already exist. On another machine,
replace the path with your own archive directory or put the archives directly
in `py-files/`. The symlink/directory is ignored by Git.

The full archive collection is about 30 GiB. The notebook surveys all mice using
headers and small metadata, then caches only the selected mouse's numeric arrays
(roughly 1–3 GB additional disk space). Original ZIPs remain unchanged.

The organizers corrected mouse 12 LFP in v1.1 on 15 July 2026. Confirm its
provenance before scientific use; archive timestamps alone do not prove version.

## Launch and operate the notebook

From the repository root:

```bash
conda activate con2phys
bash start_notebook.sh
```

The launcher uses the existing environment, registers **Python (con2phys)** under
the ignored `output/jupyter/` directory, and sets `JUPYTER_PATH` so JupyterLab can
find that kernel. It does not install packages or create a Conda environment.

1. Open `output/jupyter-notebook/01_data_exploration.ipynb` in JupyterLab.
2. Select **Python (con2phys)** as the kernel.
3. In the setup cell, choose `MOUSE` (1–18) and `TRIAL_POSITION` (zero-based CSV row position).
4. Use **Restart Kernel and Run All Cells**. The first run extracts the selected
   mouse; later runs reuse its cache.
5. Read the structural-check table before interpreting the plots. When changing
   the mouse or trial, restart and run all to avoid stale variables.

The setup cell also defines `DATA_DIR`, `CACHE_DIR`, and `OUT_DIR`.
`LFP_START_S = 0.0` is an explicit timing assumption, not independently verified
metadata. Launch Jupyter inside the repository so automatic root discovery works.
In VS Code, select the existing `con2phys` Python interpreter as the notebook kernel.

### Questions 1–3 notebook

Open the second notebook from JupyterLab's file browser, or launch it directly:

```bash
bash start_notebook.sh output/jupyter-notebook/02_questions_1_3.ipynb
```

It runs independently of notebook 01. The primary analysis uses all 18 mice;
`CFG = Settings()` exposes its parameters, `N_BOOT` controls the bootstrap draws,
and `EXAMPLE_MOUSE` controls the ripple-review examples. Read the methods before
changing settings. The first complete run processes every channel and may take
several minutes or longer, with about 33 GB of numeric cache. It reuses the same
`output/data-cache/` as notebook 01 and checkpoints results per mouse under
`output/q123/`. Matching completed mouse results are reused after an interrupted run.
Changing settings, code, package versions, or input archive metadata triggers
recomputation. Reducing `MICE` is useful for development but does not reproduce the
full-cohort answers.

Q1 and Q2 generate analysis-derived draft options. Q3 generates a **conditional
ripple-candidate ranking**, event plots, and sensitivity results, with a conservative
insufficient-evidence draft for biological ripples pending participant review. Subjective questionnaire ratings
are not supplied. All questions and method sources are included in the notebook.
No results are sent to the organizers.

To execute without adding cell outputs to tracked source:

```bash
python scripts/execute_notebook.py output/jupyter-notebook/02_questions_1_3.ipynb --output output/executed/02_questions_1_3.ipynb --in-process
```

`--in-process` runs sequentially with IPython in the current `con2phys` environment
and needs no kernel sockets. Omit it to use a registered `con2phys` Jupyter kernel
through nbclient; when using the project-local registration, set
`JUPYTER_PATH="$PWD/output/jupyter/share/jupyter"` for that command. The executed
review copy is ignored by Git. Do not edit it as the source of record.

Run the focused estimator checks from the repository root:

```bash
python -m unittest discover -s tests -v
```

### Remote server

On the server:

```bash
bash start_notebook.sh --no-browser --ip=127.0.0.1 --port=8888
```

On your computer, replace `USER@SERVER` with your SSH login:

```bash
ssh -N -L 8888:127.0.0.1:8888 USER@SERVER
```

Open the localhost URL/token printed by Jupyter in your browser. If port 8888 is
occupied, choose an unused port and update both commands.

## Notebook contents and generated files

The introductory notebook explains array layouts and spike-to-cluster-to-area
mappings; checks trial timing, unit IDs, waveform alignment, and recording bounds;
and plots recording sizes, behavioral labels, trial durations, a raster, waveform
examples, LFP snippets, and illustrative spectra. Numeric arrays are read-only
memory maps. It does not select questionnaire answers.

| Local directory | Contents |
| --- | --- |
| `output/data-cache/<mouse>/` | Extracted numeric arrays |
| `output/data-exploration/` | CSV summaries, QC, figures, and run metadata |
| `output/q123/` | Per-mouse analysis checkpoints, estimates, candidate event lists, and plots |
| `output/q3-review/` | Second-pass feature checkpoints, exposure, sensitivity tables, and figures |
| `output/executed/` | Local review notebooks with outputs |
| `output/jupyter/` | Machine-specific kernel registration |

All these generated directories are ignored. Cache filenames include ZIP member CRC and
size. Fresh extraction checks ZIP integrity; cache reuse checks size only. Remove
a specific damaged cache file and rerun to regenerate it from the archive.

Run notebook 02 before notebook 03: the latter screens the former's local 5-SD
candidate lists rather than detecting independently. Open it with:

```bash
bash start_notebook.sh output/jupyter-notebook/03_q3_reassessment.ipynb
```

Notebook 03 was executed in the existing `con2phys` environment. Its stricter
two-channel screen yielded no events; relaxing raw-cycle or spatial criteria
conditionally ranks Area 1. This sensitivity does not validate biological SWRs.
See its discussion and four ripple-paper citations before interpreting Q3.
All-zero bootstrap intervals are not evidence of biological absence.

## Commit analysis without data

`.gitignore` excludes archives, signal arrays, questionnaire PDFs, generated
output directories, and environment files. It cannot remove outputs embedded
inside a tracked notebook. Before committing, clear all notebook outputs and save,
or use:

```bash
python -m jupyter nbconvert --clear-output --inplace output/jupyter-notebook/01_data_exploration.ipynb
python -m jupyter nbconvert --clear-output --inplace output/jupyter-notebook/02_questions_1_3.ipynb
git status --short
git diff --stat
```

This removes saved cell results, not code or local generated figures/tables.
Stage specific analysis files and review `git diff --cached` before committing.
Do not force-add ignored datasets. No Git LFS setup is needed.

## Validation and current caveats

All 11 code cells of notebook 01 ran sequentially with IPython in the existing `con2phys`
environment; six figures were generated and the notebook schema was validated.
The agent sandbox blocks Jupyter kernel sockets, so normal server startup was
not validated there. The GitHub notebook has cleared outputs; run it locally to
regenerate them.

Mouse 1's final trial (CSV ID 407) has an outcome after its trial end; the notebook
flags it without dropping it. C is locally encoded 0/1/2 despite the website's
1–3 description; only five mice contain all three labels. LFP physical units and
start offset remain unverified. In notebook 01, LFP finiteness checks cover plotted
snippets and example spectra are not whole-recording power estimates.

Notebook 02 completed all nine code cells across 18 mice, 1,449 units, and 1,862
channels, producing seven figures. It checks every channel for finite values and
computes whole-recording Q2 spectra. Five numerical tests passed. Q1 selects Area 2
and Q2 Area 3 under the documented definitions. The primary Q3 candidate comparison
does not establish a unique winner, and median-channel aggregation changes its
choice. Its conservative draft is therefore insufficient evidence, not proof of
equal biological ripple rates. See the notebook for the separate event-identity
limitations and the local review copy under `output/executed/` for saved figures.

Notebook 02 also found negative spike times in mouse 2 and one mouse 12 spike just
past the nominal LFP endpoint. Whole-record firing rates retain all supplied spikes;
absolute spike/LFP alignment must be resolved before subsequent time-locked analyses.
