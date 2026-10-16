# CON2PHYS analysis

Jupyter notebooks and Python helpers for participation in
[CON²PHYS](https://mchini.github.io/con2phys/index.html), a project studying how
analytical choices affect interpretations of a shared electrophysiology dataset.
These notebooks document one participant's methods and draft answers for
questions 1–15. Read the [participation instructions](https://mchini.github.io/con2phys/how_to_participate.html)
and [data specification](https://mchini.github.io/con2phys/data_structure.html)
alongside the notebook methods.

This private repository contains analysis source and documentation. Dataset
archives, questionnaire PDFs, extracted arrays, generated figures and tables,
and executed notebook outputs stay local.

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
├── notebooks/                       # Source notebooks; self-contained, saved outputs cleared
│   ├── 01_data_exploration.ipynb
│   ├── 02_questions_1_3.ipynb
│   ├── 03_q3_reassessment.ipynb
│   └── 04_questions_4_15.ipynb
├── scripts/                         # Commands for launching and executing notebooks
│   ├── start_notebook.sh
│   └── execute_notebook.py
├── docs/
│   └── CON2PHYS_MEMORY.md            # Project reference, decisions, and progress
├── py-files/                        # Local data directory or symlink; ignored
│   ├── 1.zip
│   ├── ...
│   └── 18.zip
└── output/                          # Generated locally; ignored
    ├── data-cache/
    ├── data-exploration/
    ├── q123/
    ├── q3-review/
    ├── q4_15/
    ├── executed/
    └── jupyter/
```

`notebooks/` contains the files to open and edit, each one self-contained, and
`docs/` holds the detailed project reference. `py-files/` and `output/` appear
only after local setup or execution.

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
git clone https://github.com/stefanx284/con2phys.git
cd con2phys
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
bash scripts/start_notebook.sh notebooks/02_questions_1_3.ipynb
bash scripts/start_notebook.sh notebooks/03_q3_reassessment.ipynb
bash scripts/start_notebook.sh notebooks/04_questions_4_15.ipynb
```

Run one launch command at a time; other notebooks can also be opened through
JupyterLab's file browser.

On the original machine, the single launcher is
`/mnt/live3/svintila/con2phys/analysis-repo/scripts/start_notebook.sh`.
Run it from that checkout as shown above, or use its absolute path from any
working directory. The obsolete launcher in the parent workspace was removed.

### 6. Run the analysis

Use **Restart Kernel and Run All Cells** to execute from a clean state.

| Notebook | What to do and what it produces |
| --- | --- |
| [01: Data exploration](notebooks/01_data_exploration.ipynb) | Read the array and QC explanations; choose `MOUSE` (1–18) and `TRIAL_POSITION` (zero-based row position). Inspect trial timing and plots before analysis. Produces local inventory/QC tables and six figures. |
| [02: Questions 1–3](notebooks/02_questions_1_3.ipynb) | Run all 18 mice for whole-record firing rates, 1–100 Hz LFP power, and provisional ripple candidates. Read the estimates, paired comparisons, examples, and sensitivity results. |
| [03: Q3 reassessment](notebooks/03_q3_reassessment.ipynb) | Run notebook 02 first. This notebook screens its existing candidates with spectral, raw-cycle, and spatial checks, and includes discussion with ripple-paper citations. |
| [04: Questions 4–15](notebooks/04_questions_4_15.ipynb) | Computes the remaining 12 questions, with exact wording, methods, bootstrap comparisons, controls, diagnostic plots, discussion, and citations. Runs independently of notebooks 01–03 using the same archives/cache. |

Notebook 02 can run independently of notebook 01. Its setup includes
`CFG = Settings()`, `MICE`, `N_BOOT`, and `EXAMPLE_MOUSE`. Keep the default
full cohort and documented settings to reproduce the recorded analysis.
Reducing the cohort is useful for development but changes the comparison.
After changing setup variables, restart and run all cells to avoid stale state.

The first full run may take several minutes or longer, depending on disk and
CPU speed. Notebook 02 checkpoints each mouse in `output/q123/` and reuses
matching completed results after interruption. Its fingerprint includes code,
settings, package versions, and archive metadata. Notebook 03 reuses the first
pass and stores its own review checkpoints under `output/q3-review/`.
Changes to relevant inputs or methods can trigger recomputation.

Notebook 04 uses its own inlined `Settings()` and all 18 mice by
default. It covers count correlations, predictive connectivity, waveform classes,
theta phase locking, a descriptive E/I proxy, baseline timescales, blocked trial
decoding, dimensionality, graph modularity, and LFP permutation entropy.
No additional packages are required. Its per-mouse checkpoints and results are
under `output/q4_15/`. Keep the default settings for the documented run, and
review its eligibility tables before comparing areas or trial segments.

### 7. Save a local executed review copy

The tracked source notebooks have cleared outputs. To execute while preserving
that clean source, use the existing environment from the repository root:

```bash
python scripts/execute_notebook.py notebooks/02_questions_1_3.ipynb --output output/executed/02_questions_1_3.ipynb --in-process
python scripts/execute_notebook.py notebooks/03_q3_reassessment.ipynb --output output/executed/03_q3_reassessment.ipynb --in-process
python scripts/execute_notebook.py notebooks/04_questions_4_15.ipynb --output output/executed/04_questions_4_15.ipynb --in-process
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

Q3 remains a biological identification question. Notebook 02's primary candidate
comparison has no unique winner; median-channel aggregation changes that choice.
Notebook 03's strict two-channel screen has no qualifying events, while relaxed
raw-cycle or spatial requirements conditionally favor Area 1. Candidate rankings
do not establish biological sharp-wave ripples, and all-zero bootstrap intervals
do not establish biological absence. Read the event examples and cited discussion.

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

Notebook 04's answers are conditional on its operational definitions. Q9 does
not identify a biological synaptic E/I ratio. Q10 has only two mice with accepted
fits in all three areas. Q12's eligible comparison includes 13 binary-C mice;
all five mice with three observed classes fail the minimum class-count rule.
Q7's primary Area 3 ranking is sensitive to the waveform cutoff. These limits
are explained alongside the quantitative estimates rather than hidden in an
answer table.

No notebook sends results to the organizers. Follow the official
[submission instructions](https://mchini.github.io/con2phys/submissions.html)
to upload the completed questionnaire as one PDF with the online form.

## Local generated files

| Directory | Contents |
| --- | --- |
| `output/data-cache/<mouse>/` | Extracted numeric arrays |
| `output/data-exploration/` | Notebook 01 tables, plots, and run metadata |
| `output/q123/` | Notebook 02 checkpoints, estimates, candidate events, and plots |
| `output/q3-review/` | Notebook 03 features, exposure, sensitivity tables, and plots |
| `output/q4_15/` | Notebook 04 estimates, trial/unit audits, decoding and model diagnostics, figures, answer drafts, and provenance |
| `output/executed/` | Notebooks containing local execution outputs |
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
python -m jupyter nbconvert --clear-output --inplace notebooks/01_data_exploration.ipynb
python -m jupyter nbconvert --clear-output --inplace notebooks/02_questions_1_3.ipynb
python -m jupyter nbconvert --clear-output --inplace notebooks/03_q3_reassessment.ipynb
python -m jupyter nbconvert --clear-output --inplace notebooks/04_questions_4_15.ipynb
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
longer exist. Use `notebooks/` and `bash scripts/start_notebook.sh` with this
layout. Existing `py-files/` links, numeric caches, analysis checkpoints, and
local executed copies keep their paths.
