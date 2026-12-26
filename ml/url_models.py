"""U1 logistic regression, U2 XGBoost, U3 Keras MLP."""
import json
import time

import joblib
import keras
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from ml.common import plot_history, record, seed_all
from app.preprocessing import url as url_pp


def matrix(urls):
    return np.stack([url_pp.vector(u) for u in urls])


def timed(fn, x, n=30):
    fn(x[:1])
    t = time.perf_counter()
    for i in range(min(n, len(x))):
        fn(x[i:i + 1])
    return (time.perf_counter() - t) / min(n, len(x)) * 1000


def build_mlp(n_features):
    m = keras.Sequential([keras.Input((n_features,)),
                          keras.layers.Dense(64, activation="relu"), keras.layers.Dropout(0.3),
                          keras.layers.Dense(32, activation="relu"),
                          keras.layers.Dense(1, activation="sigmoid")])
    m.compile(keras.optimizers.Adam(1e-3), "binary_crossentropy", metrics=["accuracy"])
    return m


def class_weights(y):
    return {c: len(y) / (2 * max((y == c).sum(), 1)) for c in (0, 1)}


def train(d, seeds, smoke):
    df = pd.read_csv(d["processed"] / "urls.csv")
    parts = {s: df[df.split == s] for s in ("train", "val", "test")}
    scaler = StandardScaler().fit(matrix(parts["train"].url))
    X = {s: scaler.transform(matrix(p.url)).astype("float32") for s, p in parts.items()}
    y = {s: p.label.to_numpy() for s, p in parts.items()}
    ids = parts["test"].id.astype(str).to_numpy()
    joblib.dump(scaler, d["models"] / "url_scaler.joblib")
    for seed in seeds:
        seed_all(seed)
        lr = LogisticRegression(max_iter=3000, class_weight="balanced").fit(X["train"], y["train"])
        xgb = XGBClassifier(n_estimators=20 if smoke else 400, max_depth=6, learning_rate=0.05,
                            subsample=0.8, colsample_bytree=0.8, random_state=seed,
                            scale_pos_weight=(y["train"] == 0).sum() / max((y["train"] == 1).sum(), 1))
        xgb.fit(X["train"], y["train"])
        mlp = build_mlp(X["train"].shape[1])
        h = mlp.fit(X["train"], y["train"], validation_data=(X["val"], y["val"]), verbose=0,
                    epochs=3 if smoke else 100, batch_size=64, class_weight=class_weights(y["train"]),
                    callbacks=[keras.callbacks.EarlyStopping(patience=8, restore_best_weights=True)])
        probs = {"U1_logreg": lambda x: lr.predict_proba(x)[:, 1], "U2_xgboost": lambda x: xgb.predict_proba(x)[:, 1],
                 "U3_mlp": lambda x: mlp(x, training=False).numpy().ravel()}
        for name, f in probs.items():
            record(d, name, y["val"], f(X["val"]), y["test"], f(X["test"]), timed(f, X["test"]), seed, ids)
        if seed == seeds[0]:
            joblib.dump(lr, d["models"] / "U1_logreg.joblib")
            joblib.dump(xgb, d["models"] / "U2_xgboost.joblib")
            mlp.save(d["models"] / "U3_mlp.keras")
            plot_history(h.history, d["results"] / "figures" / "curves_U3_mlp.png", "URL MLP")
            rng = np.random.default_rng(seed)
            idx = rng.choice(len(X["train"]), min(50, len(X["train"])), replace=False)
            np.save(d["models"] / "url_background.npy", X["train"][idx])
            imp = dict(zip(url_pp.NAMES, map(float, xgb.feature_importances_)))
            (d["results"] / "url_feature_importance.json").write_text(json.dumps(imp, indent=2))
