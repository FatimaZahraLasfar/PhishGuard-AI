"""Aggregate saved test predictions into tables, figures, statistics and models/meta.json."""
import json
import platform
import shutil

import keras
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
import tensorflow as tf
import xgboost
from scipy.stats import binomtest
from sklearn import metrics as sk

COLS = ["accuracy", "precision", "recall", "f1", "roc_auc", "pr_auc", "fpr", "fnr", "inference_ms"]


def bootstrap_diff(y, a, b, ta, tb, fn, n=2000):
    rng = np.random.default_rng(0)
    out = []
    for _ in range(n):
        i = rng.integers(0, len(y), len(y))
        out.append(fn(y[i], a[i] >= ta, zero_division=0) - fn(y[i], b[i] >= tb, zero_division=0))
    return [float(np.percentile(out, q)) for q in (2.5, 97.5)]


def run(d):
    pred_dir, fig = d["results"] / "predictions", d["results"] / "figures"
    runs = pd.DataFrame([json.loads(p.read_text()) for p in pred_dir.glob("*.json")])
    report = json.loads((d["results"] / "dataset_report.json").read_text())
    grouped = runs.groupby("model")
    table = grouped[COLS].mean()
    table["runs"] = grouped.size()
    for c in ("f1", "recall", "pr_auc"):
        table[c + "_std"] = grouped[c].std()
    table.to_csv(d["results"] / "comparison.csv", float_format="%.4f")
    print(table.round(4).to_string())
    first = {m: int(g.seed.iloc[0]) for m, g in grouped}
    seed0 = 42 if 42 in set(runs.seed) else first[next(iter(first))]
    preds = {m: np.load(pred_dir / f"{m}_s{seed0}.npz", allow_pickle=True) for m in table.index
             if (pred_dir / f"{m}_s{seed0}.npz").exists()}
    paired = bool(report.get("paired"))
    # Models are only drawn on shared axes when they were tested on the same samples.
    families = {"all": list(preds)} if paired else {
        "visual": [m for m in preds if m.startswith("V")], "url": [m for m in preds if m.startswith("U")]}
    for fam, names in families.items():
        if not names:
            continue
        for kind in ("roc", "pr"):
            plt.figure(figsize=(5.5, 4.5))
            for m in names:
                z = preds[m]
                if kind == "roc":
                    x, yy, _ = sk.roc_curve(z["y"], z["p"])
                else:
                    yy, x, _ = sk.precision_recall_curve(z["y"], z["p"])
                plt.plot(x, yy, label=m)
            plt.xlabel("False positive rate" if kind == "roc" else "Recall")
            plt.ylabel("True positive rate" if kind == "roc" else "Precision")
            plt.title(f"{kind.upper()} curves ({fam}, test set)")
            plt.legend(fontsize=7)
            plt.tight_layout()
            plt.savefig(fig / f"{kind}_{fam}.png", dpi=150)
            plt.close()
    n = len(preds)
    f, axes = plt.subplots((n + 2) // 3, 3, figsize=(10, 3.1 * ((n + 2) // 3)), squeeze=False)
    for ax in axes.ravel():
        ax.axis("off")
    for ax, (m, z) in zip(axes.ravel(), preds.items()):
        ax.axis("on")
        sk.ConfusionMatrixDisplay.from_predictions(z["y"], (z["p"] >= z["thr"]).astype(int), labels=[0, 1],
                                                   display_labels=["legit", "phishing"], ax=ax, colorbar=False)
        ax.set_title(m, fontsize=9)
    f.tight_layout()
    f.savefig(d["results"] / "confusion_matrix.png", dpi=150)
    plt.close(f)
    ax = table.inference_ms.dropna().plot.barh(figsize=(6, 3.5))
    ax.set_xlabel("ms per sample")
    plt.tight_layout()
    plt.savefig(fig / "inference_time.png", dpi=150)
    plt.close()

    stats = {}
    best = lambda prefix: max((m for m in preds if m[0] in prefix),  # noqa: E731
                              key=lambda m: runs[runs.model == m].val_pr_auc.mean(), default=None)
    uni = best("VU")
    if paired and "M2_intermediate" in preds and uni:
        a, b = preds["M2_intermediate"], preds[uni]
        assert list(a["ids"]) == list(b["ids"]), "models were tested on different samples"
        y = a["y"]
        ca, cb = (a["p"] >= a["thr"]) == y, (b["p"] >= b["thr"]) == y
        only_a, only_b = int((ca & ~cb).sum()), int((~ca & cb).sum())
        stats = {"compared": ["M2_intermediate", uni], "only_M2_correct": only_a, "only_unimodal_correct": only_b,
                 "mcnemar_exact_p": float(binomtest(only_a, only_a + only_b, 0.5).pvalue) if only_a + only_b else 1.0,
                 "f1_diff_ci95": bootstrap_diff(y, a["p"], b["p"], a["thr"], b["thr"], sk.f1_score),
                 "recall_diff_ci95": bootstrap_diff(y, a["p"], b["p"], a["thr"], b["thr"], sk.recall_score)}
    (d["results"] / "statistics.json").write_text(json.dumps(stats, indent=2))

    # Deployment choices are made on VALIDATION scores, not on test scores.
    val = runs[runs.seed == seed0].set_index("model").val_pr_auc
    url_name = max((m for m in val.index if m[0] == "U"), key=val.get, default=None)
    keras_files = {"V0_cnn": "V0_cnn", "V2_effnet_finetuned": "V2_effnet", "U3_mlp": "U3_mlp",
                   "M2_intermediate": "M2_intermediate", "M1_early": "M1_early"}
    pool = [m for m in val.index if m in keras_files and (not paired or m[0] == "M")]
    if pool:
        shutil.copy(d["models"] / f"{keras_files[max(pool, key=val.get)]}.keras", d["models"] / "best_model.keras")
    meta = {"smoke": report["source"] == "smoke", "dataset": report, "url_model": url_name,
            "models": {r.model: {k: (None if pd.isna(getattr(r, k)) else getattr(r, k))
                                 for k in [*COLS, "temperature", "threshold", "n_test"]}
                       for r in runs[runs.seed == seed0].itertuples()},
            "best_model": max(pool, key=val.get) if pool else None,
            "versions": {"python": platform.python_version(), "tensorflow": tf.__version__,
                         "keras": keras.__version__, "scikit-learn": sklearn.__version__,
                         "xgboost": xgboost.__version__}}
    (d["models"] / "meta.json").write_text(json.dumps(meta, indent=2))
