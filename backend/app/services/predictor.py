
"""Loads every model once and runs predictions."""
import json
import time

import joblib
import keras
import numpy as np

from app.explainability.explain import GradCam, UrlExplainer
from app.preprocessing import image as image_pp
from app.preprocessing import url as url_pp


URL_FILES = {
    "U1_logreg": "U1_logreg.joblib",
    "U2_xgboost": "U2_xgboost.joblib",
    "U3_mlp": "U3_mlp.keras",
}

VISUAL = "V2_effnet_finetuned"


class Unavailable(Exception):
    pass


def calibrate(p, temperature):
    p = float(np.clip(p, 1e-6, 1 - 1e-6))
    return float(
        1 / (1 + np.exp(-np.log(p / (1 - p)) / temperature))
    )


class Predictor:
    def __init__(self, directory):
        self.meta = None
        self.visual = None
        self.url = None
        self.url_name = None
        self.fusion = None

        meta = directory / "meta.json"

        if not meta.exists():
            return

        self.meta = json.loads(meta.read_text())

        # Load visual model
        if (
            (directory / "V2_effnet.keras").exists()
            and VISUAL in self.meta["models"]
        ):
            self.visual = keras.models.load_model(
                directory / "V2_effnet.keras",
                compile=False,
            )
            self.gradcam = GradCam(self.visual)

        # Load URL model
        name = self.meta.get("url_model")

        if name:
            path = directory / URL_FILES[name]

            self.url = (
                keras.models.load_model(path, compile=False)
                if path.suffix == ".keras"
                else joblib.load(path)
            )

            self.scaler = joblib.load(
                directory / "url_scaler.joblib"
            )

            self.url_explainer = UrlExplainer(
                name,
                self.url,
                np.load(directory / "url_background.npy"),
            )

            self.url_name = name

    def available(self):
        return {
            "image": self.visual is not None,
            "url": self.url is not None,
            "multimodal": (
                self.visual is not None
                and self.url is not None
            ),
        }

    def _require(self, mode):
        if not self.available()[mode]:
            raise Unavailable(
                f"No trained {mode} model is installed."
            )

    def _result(self, mode, model, p_raw, start, explanation):
        info = self.meta["models"][model]

        p = calibrate(p_raw, info["temperature"])
        phishing = p >= info["threshold"]

        out = {
            "mode": mode,
            "model": model,
            "label": "phishing" if phishing else "legitimate",
            "probabilities": {
                "phishing": p,
                "legitimate": 1 - p,
            },
            "confidence": p if phishing else 1 - p,
            "threshold": info["threshold"],
            "uncertain": abs(p - info["threshold"]) < 0.15,
            "inference_ms": (time.perf_counter() - start) * 1000,
            **explanation,
            "disclaimer": (
                "AI-generated estimate from an educational prototype. "
                "Not a security guarantee."
            ),
        }

        out["message"] = (
            f"The model rates this as {out['label']} "
            f"with {out['confidence']:.0%} confidence."
            + (
                " This is close to the decision limit: treat it as uncertain."
                if out["uncertain"]
                else ""
            )
        )

        if self.meta.get("smoke"):
            out["message"] = (
                "TEST MODELS trained on synthetic data: "
                "this output is meaningless. " + out["message"]
            )

        return out

    def predict_image(self, data: bytes):
        self._require("image")

        img = image_pp.load(data)
        start = time.perf_counter()

        p = float(
            self.visual(img[None], training=False).numpy()[0, 0]
        )

        result = self._result(
            "image", VISUAL, p, start, {}
        )

        result["gradcam"] = self.gradcam(img)

        return result

    def _url_inputs(self, url):
        raw = url_pp.features(url)

        x = self.scaler.transform(
            np.array([list(raw.values())], dtype="float32")
        ).astype("float32")

        return raw, x

    def _predict_url_raw(self, x):
        if self.url_name == "U3_mlp":
            return float(
                self.url(x, training=False).numpy()[0, 0]
            )

        return float(self.url.predict_proba(x)[0, 1])

    def predict_url(self, url: str):
        self._require("url")

        start = time.perf_counter()

        raw, x = self._url_inputs(url)
        p = self._predict_url_raw(x)

        result = self._result(
            "url", self.url_name, p, start, {}
        )

        result["url_explanation"] = self.url_explainer(raw, x)

        return result

    def predict_multimodal(self, data: bytes, url: str):
        """
        Experimental late fusion of independently trained image
        and URL models.

        This fusion has not been trained or validated on paired
        URL-screenshot data.
        """
        self._require("multimodal")

        start = time.perf_counter()

        # 1. Preprocess inputs
        img = image_pp.load(data)
        raw_url, x = self._url_inputs(url)

        # 2. Predict image probability
        p_img_raw = float(
            self.visual(img[None], training=False).numpy()[0, 0]
        )

        # 3. Predict URL probability
        p_url_raw = self._predict_url_raw(x)

        # 4. Calibrate probabilities independently
        image_info = self.meta["models"][VISUAL]
        url_info = self.meta["models"][self.url_name]

        p_img = calibrate(
            p_img_raw,
            image_info["temperature"],
        )

        p_url = calibrate(
            p_url_raw,
            url_info["temperature"],
        )

        # 5. Experimental late fusion
        image_weight = 0.5
        url_weight = 0.5

        p_fused = (
            image_weight * p_img
            + url_weight * p_url
        )

        threshold = 0.5

        phishing = p_fused >= threshold
        label = "phishing" if phishing else "legitimate"

        confidence = (
            p_fused if phishing else 1.0 - p_fused
        )

        uncertain = abs(p_fused - threshold) < 0.15

        # 6. Explanations
        gradcam = self.gradcam(img)
        url_explanation = self.url_explainer(raw_url, x)

        image_contribution = image_weight * (p_img - 0.5)
        url_contribution = url_weight * (p_url - 0.5)

        # 7. Individual modality predictions
        image_label = (
            "phishing"
            if p_img >= image_info["threshold"]
            else "legitimate"
        )

        url_label = (
            "phishing"
            if p_url >= url_info["threshold"]
            else "legitimate"
        )

        # 8. Final response
        result = {
            "mode": "multimodal",
            "model": "M3_late_experimental",
            "label": label,
            "probabilities": {
                "phishing": p_fused,
                "legitimate": 1.0 - p_fused,
            },
            "confidence": confidence,
            "threshold": threshold,
            "uncertain": uncertain,
            "inference_ms": (
                time.perf_counter() - start
            ) * 1000,
            "message": (
                f"The experimental late-fusion system rates "
                f"this as {label} with {confidence:.0%} confidence."
                + (
                    " This result is close to the decision threshold: "
                    "treat it as uncertain."
                    if uncertain
                    else ""
                )
            ),
            "disclaimer": (
                "Experimental late fusion of two independently trained "
                "models. It has not been trained or validated on paired "
                "URL-screenshot data. Not a security guarantee."
            ),
            "modality_contributions": {
                "image": image_contribution,
                "url": url_contribution,
                "baseline_probability": 0.5,
                "raw_probability": p_fused,
                "method": (
                    "Weighted calibrated score contributions relative "
                    "to a neutral 0.5 baseline; not Shapley attribution."
                ),
            },
            "gradcam": gradcam,
            "url_explanation": url_explanation,
            "unimodal": {
                "image": {
                    "label": image_label,
                    "confidence": (
                        p_img
                        if image_label == "phishing"
                        else 1.0 - p_img
                    ),
                    "model": VISUAL,
                },
                "url": {
                    "label": url_label,
                    "confidence": (
                        p_url
                        if url_label == "phishing"
                        else 1.0 - p_url
                    ),
                    "model": self.url_name,
                },
            },
        }

        return result
