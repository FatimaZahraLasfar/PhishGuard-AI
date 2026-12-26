"""M1 early (feature concatenation), M2 intermediate (learned branches), M3 late (probabilities)."""
import json
import time

import joblib
import keras
import numpy as np
from keras import layers
from sklearn.metrics import log_loss

from ml.common import plot_history, record, seed_all
from ml.url_models import class_weights, matrix
from ml.visual_models import load_split


def heads(n_url, n_img):
    img = keras.Input((n_img,), name="embedding_in")
    url = keras.Input((n_url,), name="url_in")
    # M1: raw concatenation straight into one classifier layer
    x = layers.Dense(128, activation="relu")(layers.Dropout(0.3)(layers.Concatenate()([img, url])))
    m1 = keras.Model([img, url], layers.Dense(1, activation="sigmoid")(x))
    # M2: each modality has its own branch before concatenation
    a = layers.Dense(64, activation="relu")(layers.Dropout(0.4)(img))
    b = layers.Dense(64, activation="relu")(layers.Dense(64, activation="relu")(url))
    x = layers.Dense(64, activation="relu")(layers.Concatenate()([a, b]))
    m2 = keras.Model([img, url], layers.Dense(1, activation="sigmoid")(layers.Dropout(0.3)(x)))
    return m1, m2


def train(d, seeds, smoke):
    if not (d["processed"] / "paired.csv").exists():
        print("No paired URL+screenshot data: fusion skipped (pairs are never invented).")
        return
    data = load_split(d, "paired")
    visual = keras.models.load_model(d["models"] / "V2_effnet.keras")
    embed = keras.Model(visual.input, visual.get_layer("embedding").output, name="visual_branch")
    scaler = joblib.load(d["models"] / "url_scaler.joblib")
    E = {s: embed.predict(v[0], verbose=0) for s, v in data.items()}
    U = {s: scaler.transform(matrix(v[2].url)).astype("float32") for s, v in data.items()}
    y = {s: v[1] for s, v in data.items()}
    ids = data["test"][2].id.astype(str).to_numpy()
    mlp = keras.models.load_model(d["models"] / "U3_mlp.keras")
    for i, seed in enumerate(seeds):
        seed_all(seed)
        m1, m2 = heads(U["train"].shape[1], E["train"].shape[1])
        for name, m in (("M1_early", m1), ("M2_intermediate", m2)):
            m.compile(keras.optimizers.Adam(1e-3), "binary_crossentropy", metrics=["accuracy"])
            h = m.fit([E["train"], U["train"]], y["train"], validation_data=([E["val"], U["val"]], y["val"]),
                      epochs=2 if smoke else 60, batch_size=64, verbose=0, class_weight=class_weights(y["train"]),
                      callbacks=[keras.callbacks.EarlyStopping(patience=8, restore_best_weights=True)])
            f = lambda s: m.predict([E[s], U[s]], verbose=0).ravel()  # noqa: E731
            t = time.perf_counter()
            for k in range(min(20, len(y["test"]))):
                e = embed(data["test"][0][k:k + 1], training=False)
                m([e, keras.ops.convert_to_tensor(U["test"][k:k + 1])], training=False)
            ms = (time.perf_counter() - t) / min(20, len(y["test"])) * 1000
            record(d, name, y["val"], f("val"), y["test"], f("test"), ms, seed, ids)
            if i == 0:
                m.save(d["models"] / f"{name}.keras")
                plot_history(h.history, d["results"] / "figures" / f"curves_{name}.png", name)
        # M3: weight chosen on validation
        pv = {"i": visual.predict(data["val"][0], verbose=0).ravel(), "u": mlp.predict(U["val"], verbose=0).ravel()}
        pt = {"i": visual.predict(data["test"][0], verbose=0).ravel(), "u": mlp.predict(U["test"], verbose=0).ravel()}
        w = min(np.linspace(0, 1, 101), key=lambda w: log_loss(y["val"], w * pv["i"] + (1 - w) * pv["u"], labels=[0, 1]))
        record(d, "M3_late", y["val"], w * pv["i"] + (1 - w) * pv["u"], y["test"],
               w * pt["i"] + (1 - w) * pt["u"], float("nan"), seed, ids)
        if i == 0:
            (d["models"] / "late_weight.json").write_text(json.dumps({"image_weight": float(w)}))
    np.savez(d["models"] / "baselines.npz", embedding=E["train"].mean(0), url=U["train"].mean(0))
