#!/usr/bin/env bash
set -euo pipefail
PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export JUPYTER_PATH="$PROJECT_DIR/output/jupyter/share/jupyter${JUPYTER_PATH:+:$JUPYTER_PATH}"
cd "$PROJECT_DIR"
NOTEBOOK_PATH=""
if [[ "${1:-}" == *.ipynb ]]; then
    NOTEBOOK_PATH="$1"
    shift
fi
if [[ -n "$NOTEBOOK_PATH" && ! -f "$NOTEBOOK_PATH" ]]; then
    echo "Notebook not found: $NOTEBOOK_PATH" >&2
    exit 1
fi
# Resolve the existing environment; do not create or modify its packages here.
if [[ "${CONDA_DEFAULT_ENV:-}" == "con2phys" ]]; then
    NOTEBOOK_PYTHON="$(command -v python)"
else
    NOTEBOOK_PYTHON="$(conda run -n con2phys python -c 'import sys; print(sys.executable)')"
fi
"$NOTEBOOK_PYTHON" -m ipykernel install --prefix "$PROJECT_DIR/output/jupyter" --name con2phys --display-name 'Python (con2phys)'
if [[ -n "$NOTEBOOK_PATH" ]]; then
    exec "$NOTEBOOK_PYTHON" -m jupyterlab --ServerApp.root_dir="$PROJECT_DIR" "$NOTEBOOK_PATH" "$@"
fi
exec "$NOTEBOOK_PYTHON" -m jupyterlab --ServerApp.root_dir="$PROJECT_DIR" --LabApp.default_url=/lab/tree/notebooks "$@"
