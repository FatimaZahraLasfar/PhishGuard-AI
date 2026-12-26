"""Loads every model once and runs predictions."""
import json
import time

import joblib
import keras
import numpy as np

from app.explainability.explain import GradCam, UrlExplainer
from app.preprocessing import image as image_pp
from app.preprocessing import url as url_pp

URL_FILES = {"U1_logreg": "U1_logreg.joblib", "U2_xgboost": "U2_xgboost.joblib", "U3_mlp": "U3_mlp.keras"}
VISUAL = "V2_effnet_finetuned"
FUSION = "M2_intermediate"


class Unavailable(Exception):
    pass


def calibrate(p, temperature):
    p = float(np.clip(p, 1e-6, 1 - 1e-6))
    return float(1 / (1 + np.exp(-np.log(p / (1 - p)) / temperature)))


class Predictor:
    def __init__(self, directory):
        self.meta, self.visual, self.url, self.fusion = None, None, None, None
        meta = directory / "meta.json"
        if not meta.exists():
            return
        self.meta = json.loads(meta.read_text())
        if (directory / "V2_effnet.keras").exists() and VISUAL in self.meta["models"]:
            self.visual = keras.models.load_model(directory / "V2_effnet.keras", compile=False)
            self.gradcam = GradCam(self.visual)
            self.embed = keras.Model(self.visual.inputs, self.visual.get_layer("embedding").output)
        name = self.meta.get("url_model")
        if name:
            path = directory / URL_FILES[name]
            self.url = (keras.models.load_model(path, compile=False) if path.suffix == ".keras"
                        else joblib.load(path))  # only load model files you trained yourself
            self.scaler = joblib.load(directory / "url_scaler.joblib")
            self.url_explainer = UrlExplainer(name, self.url, np.load(directory / "url_background.npy"))
            self.url_name = name
        if FUSION in self.meta["models"] and self.visual is not None and (directory / f"{FUSION}.keras").exists():
            self.fusion = keras.models.load_model(directory / f"{FUSION}.keras", compile=False)
            z = np.load(directory / "baselines.npz")
            self.base_img, self.base_url = z["embedding"][None], z["url"][None]

    def available(self):
        return {"image": self.visual is not None, "url": self.url is not None, "multimodal": self.fusion is not None}

    def _require(self, mode):
        if not self.available()[mode]:
            raise Unavailable(f"No trained {mode} model is installed. Run the training notebook and copy models/.")

    def _result(self, mode, model, p_raw, start, explanation):
        info = self.meta["models"][model]
        p = calibrate(p_raw, info["temperature"])
        phishing = p >= info["threshold"]
        out = {"mode": mode, "model": model, "label": "phishing" if phishing else "legitimate",
               "probabilities": {"phishing": p, "legitimate": 1 - p},
               "confidence": p if phishing else 1 - p, "threshold": info["threshold"],
               # Near the decision threshold the answer is reported as uncertain.
               "uncertain": abs(p - info["threshold"]) < 0.15,
               "inference_ms": (time.perf_counter() - start) * 1000, **explanation,
               "disclaimer": "AI-generated estimate from an educational prototype. Not a security guarantee."}
        out["message"] = (f"The model rates this as {out['label']} with {out['confidence']:.0%} confidence."
                          + (" This is close to the decision limit: treat it as uncertain." if out["uncertain"] else ""))
        if self.meta.get("smoke"):
            out["message"] = "TEST MODELS trained on synthetic data: this output is meaningless. " + out["message"]
        return out

    def predict_image(self, data: bytes):
        self._require("image")
        img = image_pp.load(data)
        start = time.perf_counter()
        p = float(self.visual(img[None], training=False).numpy()[0, 0])
        result = self._result("image", VISUAL, p, start, {})
        result["gradcam"] = self.gradcam(img)
        return result

    def _url_inputs(self, url):
        raw = url_pp.features(url)
        x = self.scaler.transform(np.array([list(raw.values())], dtype="float32")).astype("float32")
        return raw, x

    def predict_url(self, url: str):
        self._require("url")
        start = time.perf_counter()
        raw, x = self._url_inputs(url)
        if self.url_name == "U3_mlp":
            p = float(self.url(x, training=False).numpy()[0, 0])
        else:
            p = float(self.url.predict_proba(x)[0, 1])
        result = self._result("url", self.url_name, p, start, {})
        result["url_explanation"] = self.url_explainer(raw, x)
        return result

    def predict_multimodal(self, data: bytes, url: str):
        self._require("multimodal")
        img = image_pp.load(data)
        start = time.perf_counter()
        _, x = self._url_inputs(url)
        e = self.embed(img[None], training=False).numpy()

        def f(a, b):
            return float(self.fusion([keras.ops.convert_to_tensor(a), keras.ops.convert_to_tensor(b)],
                                     training=False).numpy()[0, 0])

        full, only_img, only_url, none = f(e, x), f(e, self.base_url), f(self.base_img, x), f(self.base_img, self.base_url)
        result = self._result("multimodal", FUSION, full, start, {})
        # Exact two-player Shapley values; "absent" = mean training input.
        result["modality_contributions"] = {
            "image": 0.5 * ((only_img - none) + (full - only_url)),
            "url": 0.5 * ((only_url - none) + (full - only_img)),
            "baseline_probability": none, "raw_probability": full,
            "method": "Shapley values over the two modalities (before calibration)"}
        result["gradcam"] = self.gradcam(img)  # explains the visual branch's own classifier
        parts = {}
        for key, fn in (("image", lambda: self.predict_image(data)), ("url", lambda: self.predict_url(url))):
            if self.available()[key]:
                r = fn()
                parts[key] = {k: r[k] for k in ("label", "confidence", "probabilities", "model")}
                if key == "url":
                    result["url_explanation"] = r["url_explanation"]
        result["unimodal"] = parts
        return result
