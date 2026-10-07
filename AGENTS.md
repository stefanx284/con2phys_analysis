# CON2PHYS workspace memory

The user is participating in CON2PHYS and intends to work through its questionnaire using Jupyter notebooks. Before project analysis, read `CON2PHYS_MEMORY.md` for the researched project reference, local data inventory, question constraints, and unresolved details. Consult `questionnaire.pdf` for exact submission wording.

Dataset location: `/mnt/live3/svintila/con2phys/py-files/`, with mouse archives `1.zip` through `18.zip`. Preserve original archives and the blank questionnaire. The introductory notebook is `output/jupyter-notebook/01_data_exploration.ipynb`; reusable loaders are in `con2phys_data.py`. Notebook `02_questions_1_3.ipynb` and `con2phys_q123.py` implement draft Q1/Q2 estimates and provisional Q3 candidate detection. Use the user's existing `con2phys` Conda environment. Keep raw data, generated results, and notebook outputs out of Git; executed review copies belong under ignored `output/executed/`. Q3 candidate detection must not be represented as validated biological ripple identification.

Use the participant's scientific choices and prior experience; record operational definitions, parameters, exclusions, uncertainty, and reasons for conclusions. Do not invent subjective confidence/experience/consensus ratings or infer anonymized brain-area/task identities. Distinguish site requirements from our methodological choices. Update the memory with meaningful decisions and completed work as notebooks progress.

Notebook `03_q3_reassessment.ipynb` screens notebook 02's candidates using fixed channels, spectral/raw-cycle checks, and deduplicated area-event counts. The strict screen is empty; relaxed variants conditionally favor Area 1. Neither establishes biological SWR identity. See its discussion and memory before extending Q3.
