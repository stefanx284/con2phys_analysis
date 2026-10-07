# CON2PHYS analysis

This repository contains a reproducible Jupyter analysis for the
[CON²PHYS project](https://mchini.github.io/con2phys/index.html). CON²PHYS asks
neuroscientists to analyze the same electrophysiology dataset and answer
deliberately open-ended questions using their own assumptions and methods. The
project studies how those choices affect conclusions; this repository documents
one participant's analysis, not an official or uniquely correct solution.

The notebooks cover data inspection and visualization, draft estimates for
questions 1–3, and a second exploratory look at ripple candidates. The project
website is the authority for participation, data updates, the questionnaire, and
submission. Start with its [project overview](https://mchini.github.io/con2phys/index.html)
and [participation instructions](https://mchini.github.io/con2phys/how_to_participate.html).

Only analysis code, notebooks without saved cell outputs, and documentation are
kept in this GitHub repository. Dataset archives, extracted arrays, the blank or
completed questionnaire, generated results, and executed review notebooks stay
local and are excluded from Git.

## Step-by-step setup

### 1. Read the project instructions and obtain the data

Read the [CON²PHYS overview](https://mchini.github.io/con2phys/index.html),
[How to Participate](https://mchini.github.io/con2phys/how_to_participate.html),
[Data Structure](https://mchini.github.io/con2phys/data_structure.html), and
[Questions](https://mchini.github.io/con2phys/questions.html). Download the
questionnaire and data using the links and access instructions on the project
website; the data host may require the password shown there. The organizers
provide NumPy/MATLAB data (about 29 GB) and an NWB alternative. These notebooks
expect the NumPy archives: 18 ZIP files named `1.zip` through `18.zip`.

Use the current dataset version. The project page identifies v1.1, released
15 July 2026, which corrects mouse 12's LFP. If you downloaded before that date,
replace mouse 12 with the updated archive before analyzing. Keep the archive
contents and filenames intact. The dataset is not distributed through this
GitHub repository.

### 2. Clone the analysis repository

Install Git and Conda (Miniconda or Miniforge are suitable), then clone this
private repository using an account with access:

```bash
git clone https://github.com/stefanx284/con2phys.git
cd con2phys
```

If GitHub access is not available, ask the repository owner to grant access.
Keep the data in a separate directory if desired; the analysis repository does
not need to contain copies of the archives.

### 3. Prepare the `con2phys` Python environment

On the original analysis machine, the existing Conda environment is named
`con2phys`. Reuse it when available:

```bash
conda activate con2phys
python --version
python -c "import numpy, pandas, scipy, matplotlib, jupyterlab, ipykernel, nbformat, nbclient"
```

For a new machine without that environment, create it and install the repository's
pinned direct dependencies:

```bash
conda create -n con2phys python=3.14.8 pip
conda activate con2phys
python -m pip install -r requirements.txt
```

If an existing `con2phys` environment is missing packages, activate it and run
`python -m pip install -r requirements.txt` from the repository root. This file
pins the direct packages used by the notebooks; transitive dependency versions
are not fully locked. Check the notebook's recorded package versions when
comparing results across machines.

### 4. Put the data where the notebooks can find it

The default data directory is `py-files/` inside the cloned repository, containing
`1.zip` through `18.zip`. Either put the downloaded archives in that directory or
link to an existing data directory. For example, if the archives are in
`/data/con2phys/py-files/`:

```bash
ln -s /data/con2phys/py-files py-files
```

Run this from the repository root and only when `py-files` does not already exist.
Replace `/data/con2phys/py-files/` with your actual path. Confirm that
`py-files/1.zip` through `py-files/18.zip` are present before continuing. The
`py-files` path is Git-ignored, so the data will not be committed.

The compressed dataset is about 29–30 GB. Notebook 02 extracts numeric arrays
into `output/data-cache/`; a full run needs roughly another 32–33 GB of disk
space. Keep additional working space available for outputs and temporary files.
The original ZIP files are read-only inputs and are not modified by the loaders.

### 5. Start JupyterLab

From the repository root, with `con2phys` active:

```bash
bash start_notebook.sh
```

The launcher registers a project-local **Python (con2phys)** kernel under the
ignored `output/jupyter/` directory and opens notebook 01. It uses the active
`con2phys` environment, or runs its Python through Conda if the environment is
not currently active; it does not create an environment or install packages.
Select **Python (con2phys)** in JupyterLab if asked to choose a kernel. In VS Code,
select the Python interpreter from the same Conda environment.

### 6. Run the notebooks in order

Run cells from top to bottom, using **Restart Kernel and Run All Cells** for a
clean execution. Read each notebook's method and caveat sections before
interpreting its estimates.

1. **`01_data_exploration.ipynb`** inventories the archives, explains the arrays,
   checks data structure and trial timing, and plots example spikes, waveforms,
   LFP, and spectra. In its setup cell, `MOUSE` selects the mouse (1–18) and
   `TRIAL_POSITION` selects a zero-based row position in that mouse's trial
   table. It initially extracts only the selected mouse's arrays. Inspect the
   QC output before relying on the example plots.
2. **`02_questions_1_3.ipynb`** calculates whole-record firing-rate estimates for
   Q1, broadband LFP power for Q2, and provisional ripple-band candidate rates
   for Q3 across all 18 mice. Its first full run may take several minutes or
   longer and creates large local caches. You can run it directly with:

   ```bash
   bash start_notebook.sh output/jupyter-notebook/02_questions_1_3.ipynb
   ```

   Notebook 02 uses all mice by default. `CFG = Settings()` holds analysis
   parameters, `N_BOOT` sets the number of paired bootstrap draws, and
   `EXAMPLE_MOUSE` selects the illustrative Q3 event plots. A full run processes
   all channels, uses about 32–33 GB of numeric cache, and saves per-mouse
   checkpoints in `output/q123/`. Completed matching mice are reused after an
   interrupted run. Changing code, settings, package versions, or archive
   metadata triggers recomputation; reducing `MICE` is useful for development
   but does not reproduce the full-cohort analysis.

3. **`03_q3_reassessment.ipynb`** performs a second-stage screen of notebook 02's
   Q3 candidates, compares sensitivity choices, and presents waveform examples
   and discussion. Run notebook 02 first; notebook 03 reuses its local candidate
   files. Open it with:

   ```bash
   bash start_notebook.sh output/jupyter-notebook/03_q3_reassessment.ipynb
   ```

The launch command accepts a notebook path as its first argument. When changing
setup variables, restart the kernel and run all cells to avoid stale variables.
The notebooks write results beneath `output/`, which is ignored by Git. Their
tracked source files have cleared cell outputs; local results and figures appear
when you execute them.

To create a local executed review copy of notebook 02 without putting outputs in
the tracked source notebook, run this from the repository root:

```bash
python scripts/execute_notebook.py output/jupyter-notebook/02_questions_1_3.ipynb --output output/executed/02_questions_1_3.ipynb --in-process
```

Use notebook 03's filename in both paths to execute that notebook the same way.
The `--in-process` option runs sequentially with IPython in the active
environment. Executed copies are local and Git-ignored; edit and commit the
source notebooks instead.

The notebooks produce draft estimates and analysis-derived options; they do not
submit anything to CON2PHYS. Add your own judgments for questionnaire ratings.
Before submission, follow the project's
[submission instructions](https://mchini.github.io/con2phys/submissions.html),
which request the completed questionnaire as a single PDF with the online form.

## Analysis scope and interpretation

The notebooks implement explicit operational definitions, exclusions, and
mouse-level comparisons. Their values are analysis-derived drafts for this
participant; questionnaire ratings such as confidence and prior experience must
come from the participant. The notebooks do not submit responses to the project.

Q3 requires particular care. The site asks about ripples associated with
hippocampal sharp-wave ripples, but the recorded areas are anonymized and the
available metadata do not establish hippocampal identity or layer. Notebook 02
detects provisional band-limited candidates; notebook 03 applies additional
spectral, raw-waveform, and channel-agreement checks. The stricter second pass
found no events meeting every gate, while relaxed choices conditionally favor
Area 1. These checks do not validate events as biological sharp-wave ripples.
Read the notebooks' citations, sensitivity results, and limitations before
using any Q3 ranking. The project deliberately emphasizes how analytical choices
can change interpretations, as described on the
[CON²PHYS project site](https://mchini.github.io/con2phys/index.html).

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

## Where results are written

All generated content is local and ignored by Git:

| Directory | Contents |
| --- | --- |
| `output/data-cache/<mouse>/` | Extracted numeric arrays used by the loaders |
| `output/data-exploration/` | Notebook 01 QC tables, plots, and run metadata |
| `output/q123/` | Notebook 02 checkpoints, estimates, candidate events, and plots |
| `output/q3-review/` | Notebook 03 features, exposure, sensitivity tables, and plots |
| `output/executed/` | Local copies of notebooks containing their executed outputs |
| `output/jupyter/` | Machine-specific Jupyter kernel registration |

The cache names include the ZIP member CRC and byte size. On fresh extraction,
the loader verifies the archive member; a reused cache is checked for size. If a
cache appears damaged, remove only that specific extracted cache file and rerun
the relevant notebook to recreate it from the unchanged ZIP.

### Optional: run Jupyter on a remote machine

On the machine holding the data, start Jupyter bound to its loopback address:

```bash
bash start_notebook.sh --no-browser --ip=127.0.0.1 --port=8888
```

On your local computer, forward the port over SSH (replace the example login):

```bash
ssh -N -L 8888:127.0.0.1:8888 USER@SERVER
```

Open the localhost URL and token printed by Jupyter. If port 8888 is already
used, choose another port in both commands.

## Commit analysis changes safely

The repository ignores the dataset, questionnaire PDFs, generated output, and
environment files. Notebook source files are tracked without saved outputs.
Before committing notebook edits, clear outputs and review what Git will include:

```bash
python -m jupyter nbconvert --clear-output --inplace output/jupyter-notebook/01_data_exploration.ipynb
python -m jupyter nbconvert --clear-output --inplace output/jupyter-notebook/02_questions_1_3.ipynb
python -m jupyter nbconvert --clear-output --inplace output/jupyter-notebook/03_q3_reassessment.ipynb
git status --short
git diff --stat
```

Stage only the intended source and documentation files, then inspect the staged
diff. Do not force-add ignored files. No Git LFS setup is required.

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
