#!/usr/bin/env bash
set -euo pipefail
PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
export JUPYTER_PATH="$PROJECT_DIR/output/jupyter/share/jupyter${JUPYTER_PATH:+:$JUPYTER_PATH}"
cd "$PROJECT_DIR"
# Resolve the existing environment; do not create or modify its packages here.
if [[ "${CONDA_DEFAULT_ENV:-}" == "con2phys" ]]; then
    NOTEBOOK_PYTHON="$(command -v python)"
else
    NOTEBOOK_PYTHON="$(conda run -n con2phys python -c 'import sys; print(sys.executable)')"
fi
"$NOTEBOOK_PYTHON" -m ipykernel install --prefix "$PROJECT_DIR/output/jupyter" --name con2phys --display-name 'Python (con2phys)'
exec "$NOTEBOOK_PYTHON" -m jupyterlab output/jupyter-notebook/01_data_exploration.ipynb "$@"
