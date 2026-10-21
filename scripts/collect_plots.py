"""Copy the latest generated plots from the ignored output/ tree into the
git-tracked plots/ folder, one subfolder per notebook, so they can be pulled
on other devices. Re-run after re-executing notebooks, then commit plots/.

    python scripts/collect_plots.py
"""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT, DEST = ROOT / "output", ROOT / "plots"

# output/<dir> -> plots/<notebook name>
NAMES = {"data-exploration": "01_data_exploration"}
for nb in sorted((ROOT / "notebooks" / "questions").glob("q*.ipynb")):
    NAMES[nb.name.split("_")[0]] = nb.stem  # "q01" -> "q01_firing_rate"

wanted = {}
for src_dir, name in NAMES.items():
    base = OUT / src_dir
    for png in sorted(base.rglob("*.png")) if base.is_dir() else []:
        wanted[DEST / name / png.relative_to(base)] = png

for dst, src in wanted.items():
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)

removed = [p for p in DEST.rglob("*.png") if p not in wanted] if DEST.is_dir() else []
for p in removed:
    p.unlink()
for d in sorted(DEST.rglob("*"), reverse=True):
    if d.is_dir() and not any(d.iterdir()):
        d.rmdir()
print(f"Copied {len(wanted)} plots into {DEST.relative_to(ROOT)}/ (removed {len(removed)} stale)")
