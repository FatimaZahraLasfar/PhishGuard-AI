"""Explanations describe model behaviour. They do not prove that a site is malicious."""
import base64

import cv2
import keras
import numpy as np
import tensorflow as tf
import xgboost

from app.preprocessing import url as url_pp


def png(rgb: np.ndarray) -> str:
    ok, buf = cv2.imencode(".png", cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
    return "data:image/png;base64," + base64.b64encode(buf.tobytes()).decode()


class GradCam:
    def __init__(self, model):
        self.model = keras.Model(model.inputs, [model.get_layer("top_activation").output, model.output])

    def __call__(self, image: np.ndarray) -> dict:
        x = tf.convert_to_tensor(image[None].astype("float32"))
        with tf.GradientTape() as tape:
            maps, out = self.model(x, training=False)
            out = out[0] if isinstance(out, (list, tuple)) else out
            p = tf.clip_by_value(out[:, 0], 1e-6, 1 - 1e-6)
            score = tf.math.log(p / (1 - p))  # logit avoids vanishing gradients
        weights = tf.reduce_mean(tape.gradient(score, maps), axis=(1, 2), keepdims=True)
        cam = tf.nn.relu(tf.reduce_sum(weights * maps, axis=-1))[0].numpy()
        cam = cv2.resize(cam / (cam.max() + 1e-8), image.shape[1::-1])
        heat = cv2.cvtColor(cv2.applyColorMap(np.uint8(255 * cam), cv2.COLORMAP_JET), cv2.COLOR_BGR2RGB)
        overlay = np.uint8(0.6 * image + 0.4 * heat)
        return {"original": png(image), "heatmap": png(heat), "overlay": png(overlay),
                "target": "evidence toward the phishing class"}


class UrlExplainer:
    """Exact contributions for logistic regression and XGBoost, SHAP (kernel) for the MLP."""

    def __init__(self, name, model, background):
        self.name, self.model, self.background, self._shap = name, model, background, None

    def __call__(self, raw: dict, x: np.ndarray, top=6) -> dict:
        if self.name == "U2_xgboost":
            values = self.model.get_booster().predict(xgboost.DMatrix(x), pred_contribs=True)[0][:-1]
            method, unit = "TreeSHAP", "log-odds"
        elif self.name == "U1_logreg":
            values = self.model.coef_[0] * x[0]  # relative to the standardised mean (zero)
            method, unit = "linear contribution", "log-odds"
        else:
            import shap
            if self._shap is None:
                self._shap = shap.KernelExplainer(
                    lambda z: self.model(z.astype("float32"), training=False).numpy().ravel(), self.background)
            values = np.asarray(self._shap.shap_values(x, nsamples=200, silent=True)).reshape(-1)
            method, unit = "Kernel SHAP", "probability"
        order = np.argsort(-np.abs(values))[:top]
        return {"method": method, "unit": unit, "features": [
            {"name": n, "label": url_pp.FEATURES[n], "value": round(raw[n], 3), "contribution": float(values[i])}
            for i in order for n in [url_pp.NAMES[i]]]}
