"""Shared paths, metrics, calibration and plots for the training scripts."""
import json
import random
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import minimize_scalar
from sklearn import metrics as sk

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))


def dirs(smoke: bool):
    """Smoke runs write to separate folders so fake data never mixes with real results."""
    base = ROOT / "smoke" if smoke else ROOT
    d = {"processed": base / "data" / "processed", "models": base / "models", "results": base / "results"}
    for p in [*d.values(), d["results"] / "figures", d["results"] / "predictions"]:
        p.mkdir(parents=True, exist_ok=True)
    return d


def seed_all(seed: int):
    random.seed(seed)
    np.random.seed(seed)
    try:
        import keras
        keras.utils.set_random_seed(seed)
    except ImportError:
        pass


def logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def sigmoid(z):
    return 1 / (1 + np.exp(-z))


def calibrate(y_val, p_val):
    """Temperature and F1-optimal threshold, both fitted on VALIDATION only."""
    z = logit(p_val)
    t = minimize_scalar(lambda t: sk.log_loss(y_val, sigmoid(z / t), labels=[0, 1]),
                        bounds=(0.05, 20), method="bounded").x
    p = sigmoid(z / t)
    grid = np.linspace(0.05, 0.95, 91)
    thr = max(grid, key=lambda g: (sk.f1_score(y_val, p >= g, zero_division=0), -abs(g - 0.5)))
    return float(t), float(thr)


def score(y, p, thr):
    pred = (p >= thr).astype(int)
    tn, fp, fn, tp = sk.confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {
        "accuracy": sk.accuracy_score(y, pred),
        "precision": sk.precision_score(y, pred, zero_division=0),
        "recall": sk.recall_score(y, pred, zero_division=0),
        "f1": sk.f1_score(y, pred, zero_division=0),
        "roc_auc": sk.roc_auc_score(y, p),
        "pr_auc": sk.average_precision_score(y, p),
        "fpr": fp / max(fp + tn, 1), "fnr": fn / max(fn + tp, 1),
        "tp": int(tp), "fp": int(fp), "tn": int(tn), "fn": int(fn),
    }


def record(d, name, y_val, p_val, y_test, p_test, ms, seed, ids_test):
    """Calibrate on validation, score on test, save everything needed by evaluate.py."""
    t, thr = calibrate(y_val, p_val)
    pt = sigmoid(logit(p_test) / t)
    m = score(y_test, pt, thr)
    m.update(model=name, seed=seed, temperature=t, threshold=thr, inference_ms=ms,
             val_pr_auc=float(sk.average_precision_score(y_val, p_val)), n_test=int(len(y_test)))
    np.savez(d["results"] / "predictions" / f"{name}_s{seed}.npz", y=y_test, p=pt, thr=thr, ids=ids_test)
    (d["results"] / "predictions" / f"{name}_s{seed}.json").write_text(json.dumps(m, indent=2))
    print(f"{name:<22} F1={m['f1']:.4f} recall={m['recall']:.4f} PR-AUC={m['pr_auc']:.4f} FNR={m['fnr']:.4f}")
    return m


def plot_history(history: dict, path: Path, title: str):
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.2))
    for ax, key in zip(axes, ("loss", "accuracy")):
        ax.plot(history[key], label="train")
        ax.plot(history["val_" + key], label="validation")
        ax.set(title=f"{title}: {key}", xlabel="epoch")
        ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
