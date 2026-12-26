"""Train and evaluate.  python scripts/train.py [--smoke] [--stage all|url|visual|fusion|evaluate] [--seeds 42 7 123]"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ml.common import dirs  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--smoke", action="store_true")
ap.add_argument("--stage", default="all", choices=["all", "url", "visual", "fusion", "evaluate"])
ap.add_argument("--seeds", type=int, nargs="+", default=[42])
a = ap.parse_args()
d = dirs(a.smoke)

from ml import evaluate, fusion, url_models, visual_models  # noqa: E402

if a.stage == "all":
    for old in (d["results"] / "predictions").glob("*"):
        old.unlink()
if a.stage in ("all", "url") and (d["processed"] / "urls.csv").exists():
    url_models.train(d, a.seeds, a.smoke)
if a.stage in ("all", "visual"):
    visual_models.train(d, a.seeds, a.smoke)
if a.stage in ("all", "fusion"):
    fusion.train(d, a.seeds, a.smoke)
evaluate.run(d)
