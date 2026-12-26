# PhishGuard AI - Application Architecture

## 1. Overview

PhishGuard AI is an educational web application that analyzes URLs and website screenshots to estimate whether they resemble phishing or legitimate websites.

The application consists of a React and TypeScript frontend, a FastAPI backend, machine-learning models, preprocessing and explainability components, and prediction-history persistence.

## 2. Architecture

React + TypeScript (Vite)
        |
        | HTTP / JSON / multipart form data
        v
     FastAPI API
        |
        +-- URL preprocessing
        |      +-- U1 Logistic Regression
        |      +-- U2 XGBoost
        |      +-- U3 MLP (selected URL model)
        |
        +-- Image preprocessing
        |      +-- V2 EfficientNetB0 (selected visual model)
        |      +-- Grad-CAM explanation
        |
        +-- Prediction history and feedback
        +-- Statistics and CSV export
        |
        v
   Repository / Database

## 3. Backend API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Check API and model availability |
| GET | `/model-info` | Retrieve model metadata |
| POST | `/predict` | Dispatch an image, URL, or both |
| POST | `/predict/image` | Analyze a screenshot |
| POST | `/predict/url` | Analyze a URL |
| POST | `/predict/multimodal` | Run multimodal inference |
| GET | `/history` | Retrieve prediction history |
| GET | `/history/{prediction_id}` | Retrieve prediction details |
| DELETE | `/history/{prediction_id}` | Delete a prediction |
| GET | `/history/export.csv` | Export history to CSV |
| GET | `/statistics` | Retrieve prediction statistics |
| POST | `/feedback` | Save user feedback |

Interactive API documentation is available at `/docs`.

## 4. Machine-learning models

### URL analysis

- U1: Logistic Regression.
- U2: XGBoost.
- U3: Multi-Layer Perceptron (MLP).

U3 MLP is the selected URL model used by the application.

### Screenshot analysis

- V0: Custom CNN.
- V1: EfficientNetB0 with frozen pretrained layers.
- V2: Fine-tuned EfficientNetB0.

V2 is the selected visual model used by the application.

The backend loads the selected model weights during initialization.

## 5. Multimodal functionality

The backend implements a multimodal endpoint that accepts a screenshot and a URL. Its prediction path combines visual embeddings and URL features and computes modality contributions.

However, the available URL and screenshot datasets are not paired. Multimodal fusion has therefore not been experimentally validated and cannot be presented as a proven improvement over the independent models.

## 6. Security and input handling

- The API does not visit submitted URLs.
- Image uploads are restricted to PNG, JPEG, and WebP.
- Upload size is limited by backend configuration.
- Empty and oversized image uploads are rejected.
- URL inputs have a maximum length.
- The application is an educational prototype, not a replacement for professional security solutions.

## 7. Repository organization

- `backend/`: FastAPI application, prediction services, preprocessing, explainability, persistence, and routes.
- `frontend/`: React and TypeScript interface.
- `ml/`: model development and training components.
- `models/`: trained model weights and metadata.
- `scripts/`: dataset preparation, verification, and training scripts.
- `notebooks/`: Google Colab training workflow.
- `results/`: evaluation metrics, plots, and experiment outputs.
- `samples/`: demonstration inputs.
- `docs/`: project documentation.
