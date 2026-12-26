"""V0 custom CNN, V1 frozen EfficientNetB0, V2 fine-tuned EfficientNetB0."""
import time

import keras
import numpy as np
import pandas as pd
from keras import layers

from ml.common import plot_history, record, seed_all
from ml.url_models import class_weights
from app.preprocessing import image as image_pp


def load_split(d, table="images"):
    df = pd.read_csv(d["processed"] / f"{table}.csv")
    out = {}
    for s in ("train", "val", "test"):
        p = df[df.split == s]
        out[s] = (np.stack([image_pp.load(f) for f in p.image]), p.label.to_numpy(), p)
    return out


def augmentation():
    # No flips: mirrored text never occurs on real pages.
    return keras.Sequential([layers.RandomTranslation(0.05, 0.05), layers.RandomZoom(0.1),
                             layers.RandomContrast(0.15),
                             layers.RandomBrightness(0.1, value_range=(0, 255))], name="augment")


def build_cnn():
    inp = keras.Input((image_pp.SIZE, image_pp.SIZE, 3))
    x = layers.Rescaling(1 / 255)(augmentation()(inp))
    for filters in (32, 64, 128, 256):
        x = layers.Conv2D(filters, 3, padding="same", use_bias=False)(x)
        x = layers.BatchNormalization()(x)
        x = layers.ReLU()(x)
        x = layers.MaxPooling2D()(x)
    x = layers.Dropout(0.4)(layers.GlobalAveragePooling2D()(x))
    return keras.Model(inp, layers.Dense(1, activation="sigmoid")(x), name="V0_cnn")


def build_efficientnet(weights):
    """Layers are inlined (not a nested model) so Grad-CAM can reach them. Pretrained weights are
    loaded into a plain copy first, then transferred, so the augmentation block cannot upset loading."""
    make = keras.applications.EfficientNetB0
    plain = make(include_top=False, weights=weights, input_shape=(image_pp.SIZE, image_pp.SIZE, 3))
    inp = keras.Input((image_pp.SIZE, image_pp.SIZE, 3))
    base = make(include_top=False, weights=None, input_tensor=augmentation()(inp))  # expects 0-255
    inner = [l for l in base.layers if l.name != "augment"]
    source = [l for l in plain.layers if l.weights]
    target = [l for l in inner if l.weights]
    assert len(source) == len(target), "EfficientNet layer mismatch"
    for src, dst in zip(source, target):
        dst.set_weights(src.get_weights())
    x = layers.GlobalAveragePooling2D(name="embedding")(base.output)
    x = layers.Dropout(0.3)(x)
    model = keras.Model(inp, layers.Dense(1, activation="sigmoid")(x))
    return model, [model.get_layer(l.name) for l in inner]


def fit(model, data, lr, epochs, patience, path):
    model.compile(keras.optimizers.Adam(lr), "binary_crossentropy", metrics=["accuracy"])
    (xt, yt, _), (xv, yv, _) = data["train"], data["val"]
    return model.fit(xt, yt, validation_data=(xv, yv), epochs=epochs, batch_size=32, verbose=2,
                     class_weight=class_weights(yt), callbacks=[
                         keras.callbacks.EarlyStopping(patience=patience, restore_best_weights=True),
                         keras.callbacks.ReduceLROnPlateau(patience=2, factor=0.3),
                         keras.callbacks.ModelCheckpoint(path, save_best_only=True)]).history


def evaluate(d, name, model, data, seed):
    (xv, yv, _), (xt, yt, pt) = data["val"], data["test"]
    pv = model.predict(xv, verbose=0).ravel()
    p = model.predict(xt, verbose=0).ravel()
    model(xt[:1], training=False)
    t = time.perf_counter()
    for i in range(min(20, len(xt))):
        model(xt[i:i + 1], training=False)
    ms = (time.perf_counter() - t) / min(20, len(xt)) * 1000
    record(d, name, yv, pv, yt, p, ms, seed, pt.id.astype(str).to_numpy())


def train(d, seeds, smoke):
    data = load_split(d)
    ep = (lambda n: 1) if smoke else (lambda n: n)
    fig = d["results"] / "figures"
    for i, seed in enumerate(seeds):
        seed_all(seed)
        suffix = "" if i == 0 else f"_s{seed}"
        cnn = build_cnn()
        h = fit(cnn, data, 1e-3, ep(30), 6, d["models"] / f"V0_cnn{suffix}.keras")
        evaluate(d, "V0_cnn", cnn, data, seed)
        model, base = build_efficientnet(None if smoke else "imagenet")
        for layer in base:
            layer.trainable = False
        h1 = fit(model, data, 1e-3, ep(15), 4, d["models"] / f"V1_effnet{suffix}.keras")
        evaluate(d, "V1_effnet_frozen", model, data, seed)
        for layer in base[-40:]:
            layer.trainable = not isinstance(layer, layers.BatchNormalization)
        h2 = fit(model, data, 1e-5, ep(15), 4, d["models"] / f"V2_effnet{suffix}.keras")
        evaluate(d, "V2_effnet_finetuned", model, data, seed)
        if i == 0:
            model.save(d["models"] / "V2_effnet.keras")
            cnn.save(d["models"] / "V0_cnn.keras")
            for name, hist in (("V0_cnn", h), ("V1_effnet", h1), ("V2_effnet", h2)):
                plot_history(hist, fig / f"curves_{name}.png", name)
