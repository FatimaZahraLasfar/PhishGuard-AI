# PhishGuard AI - Dataset and Experimental Data

## 1. Dataset source

The project uses the Phishing Dataset V2.0 published on Zenodo.

- Source: https://zenodo.org/records/23477065
- Dataset identifier: 23477065
- License: Creative Commons Attribution 4.0 International (CC BY 4.0)
- Modalities: URLs and website screenshots.

According to the project's dataset metadata:
- Raw URL records: 154,209.
- Raw screenshot records: 21,311.
- The URL and screenshot datasets are not paired (`paired: false`).

The two modalities were therefore evaluated independently.

## 2. Preprocessing

### URL data

- URL schemes and the `www` prefix were removed during preprocessing.
- Eighteen URL features were extracted.
- Features were standardized using the fitted preprocessing pipeline.
- The URL data was divided into training, validation, and test subsets.

### Screenshot data

- Empty and duplicate images were removed.
- Screenshots were resized and letterboxed to 224 x 224 pixels.
- Images were prepared as RGB inputs for the visual models.
- The image data was divided into training, validation, and test subsets.

## 3. Test-set composition

| Modality | Test samples | Phishing | Legitimate |
|---|---:|---:|---:|
| URL | 16,339 | 12,453 | 3,886 |
| Screenshot | 1,852 | 250 | 1,602 |

The two test sets are separate and must not be interpreted as paired observations.

## 4. Selected model performance

The following results correspond to the selected models recorded in the project evaluation metadata.

| Metric | U3 - URL MLP | V2 - Fine-tuned EfficientNetB0 |
|---|---:|---:|
| F1-score | 99.19% | 52.79% |
| Precision | 99.26% | 44.72% |
| Recall | 99.12% | 64.40% |
| PR-AUC | 99.94% | 59.01% |
| Test samples | 16,339 | 1,852 |

These results come from different test sets and different class distributions. Direct performance comparisons between the two modalities are therefore not appropriate.

## 5. Experimental limitations

- Each reported model evaluation corresponds to one experimental run. Multi-seed stability and confidence intervals were not established.
- The URL dataset exhibits patterns that may make classification easier than real-world phishing detection.
- A simple URL rule based on the absence of a path achieved approximately 83.7% accuracy in the evaluated URL data. This baseline highlights the possibility of dataset-specific shortcuts.
- The visual model still has substantial room for improvement.
- The modalities are not paired, so multimodal fusion has not been trained and experimentally validated as a reliable improvement.
- The reported metrics should not be interpreted as guaranteed performance on unseen real-world websites.

## 6. Data availability and reproducibility

Raw datasets are not included in this repository. They are excluded from version control to avoid committing large third-party datasets.

The repository includes model artifacts, metadata, preprocessing and training code, and available evaluation outputs.

## 7. Responsible use

PhishGuard AI is an educational research prototype. Its predictions are estimates and should not be treated as definitive security decisions. The application does not need to visit submitted URLs to perform URL-based analysis.
