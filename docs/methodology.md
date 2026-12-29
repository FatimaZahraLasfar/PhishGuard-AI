# Scientific methodology (to be approved before Phase 2)

## Questions
- RQ1: how well does each modality alone detect phishing?
- RQ2: does fusion beat the best single modality on the same test samples?
- RQ3: how much of each score comes from dataset artefacts?
- H0 for RQ2: the fused model and the best unimodal model have the same error rate.

A negative answer to RQ2 is a valid result.

## Data protocol
- RQ1 and RQ2 use Phish360 only, with identical splits for every model.
- Primary split 70/15/15, grouped: samples sharing a registered domain (public + private suffix list)
  or a screenshot dHash stay together (connected components), stratified by label.
- Also report the publisher's 80/20 split for comparison with the paper.
- Run `verify_datasets.py` before training; if a one-rule baseline is high, treat it as a confound.
- Fit scalers, class weights, thresholds and calibration on train/validation only.
- Phishing is the positive class everywhere.

## Preprocessing
- Image: RGB, letterbox to 224x224. Keras EfficientNetB0 expects 0-255 input (it rescales internally);
  the custom CNN has its own Rescaling layer. Augmentation: small translation, zoom, brightness,
  contrast. No flips (mirrored text is unrealistic).
- URL: strip scheme and `www.`, then lengths, subdomain count, digits, special characters, IP host,
  keywords, path length, host entropy. HTTPS is tested only as an ablation. Redirect count is excluded
  unless the data contains it.
- One shared Python module serves training and the API.
- Imbalance (about 60/40): class weights; no synthetic oversampling.

## Models
| Id | Model |
|---|---|
| V0 | Custom CNN |
| V1 | EfficientNetB0, frozen backbone |
| V2 | EfficientNetB0, top blocks fine-tuned, BatchNorm frozen |
| U1-U3 | Logistic regression, XGBoost, Keras MLP |
| M1 early | concatenated frozen image embedding + URL feature vector -> dense head |
| M2 intermediate | image branch + URL MLP branch -> concatenation -> dense -> sigmoid (the brief's architecture) |
| M3 late | weighted average of V2 and U3 probabilities, weight chosen on validation |

The brief's "concatenation" is strictly intermediate fusion; naming all three avoids ambiguity.

## Evaluation
Accuracy, precision, recall, F1, ROC-AUC, PR-AUC, confusion matrix, FPR, FNR, inference time (CPU).
- Decision threshold: chosen on validation, never on test.
- Calibration: temperature scaling on validation; the UI shows calibrated probability.
- 5 seeds, mean +/- standard deviation.
- Paired bootstrap 95% CI on the F1 and recall differences; McNemar test for M2 vs best unimodal.
- Secondary: V2 on Phish-IRIS (external); U-models on PhiUSIIL (artefact study).

## Explainability
- Visual: Grad-CAM on the last convolutional layer.
- URL: SHAP (TreeExplainer for XGBoost; Kernel/Deep explainer for the MLP).
- Multimodal: exact two-player Shapley values over modalities, using the mean training embedding v0, u0
  as the "absent" baseline:
  phi_img = 1/2 [f(v,u0) - f(v0,u0) + f(v,u) - f(v0,u)], and symmetrically for the URL.
  The two values sum to f(v,u) - f(v0,u0). Grad-CAM shows where the image branch looked.
- Explanations describe model behaviour; they do not prove a site is malicious.

## Limits known in advance
About 10.7k paired samples; data ends in 2024; screenshot capture conditions differ from user uploads;
no adversarial robustness claim.

## Related work to build on
CrossPhire (Almakhamreh & Bozkir 2026) already fuses URL, text and screenshot on Phish360. Its text reports
97.71% fused and 82.7% URL-only accuracy on that dataset. Our contribution is therefore not novelty of
fusion but a controlled, leakage-audited, explainable comparison with a working application.
Also to review in Phase 2: VisualPhishNet, Phishpedia, PhishIntention, URLNet.

## Changes made during implementation
- Deep models run with one seed by default (deadline); `--seeds` allows more.
- Phish360 is preferred; Zenodo 23477065 is the backup. Its URL/screenshot pairing is unconfirmed, so fusion runs only if found.
- PhiUSIIL was not used for training.
