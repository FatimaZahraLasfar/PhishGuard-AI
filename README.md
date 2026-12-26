# PhishGuard AI
Détection multimodale et explicable du phishing Web (capture d'écran + URL).
**Prototype pédagogique, pas une solution de sécurité.**

## État
Le projet comprend plusieurs modèles entraînés pour l'analyse des URLs et des captures d'écran.
Les poids des modèles sont versionnés séparément avec Git LFS.
Les résultats d'évaluation disponibles sont issus des exécutions documentées dans `results/`.

Le modèle de référence sélectionné est `U3_mlp` pour l'analyse des URLs.
L'application reste un prototype pédagogique et ne constitue pas une solution de sécurité.

## 1. Entraîner (Google Colab, GPU T4)
Ouvrir `notebooks/PhishGuard_Colab.ipynb`, importer `PhishGuard-AI.zip`, exécuter les cellules,
télécharger `phishguard_export.zip` et le décompresser **à la racine du projet** (remplace `models/`, `results/`, `docs/`).

En local : `python scripts/prepare_data.py --source phish360 --root <dossier>` puis `python scripts/train.py`.
Options : `--stage url|visual|fusion|evaluate`, `--seeds 42 7 123`. Voir `data/README.md`.

## 2. Lancer l'API
    python -m venv .venv && source .venv/bin/activate      # Windows : .venv\Scripts\activate
    pip install -r requirements.txt
Installer la **même version** de TensorFlow, Keras, scikit-learn et XGBoost que l'entraînement
(voir `models/meta.json`, clé `versions`), par exemple `pip install tensorflow==X.Y.Z`. Puis :

    uvicorn app.main:app --app-dir backend --port 8000     # documentation : http://127.0.0.1:8000/docs

## 3. Lancer l'interface (Node 18+)
    cd frontend && npm install && npm run dev              # http://localhost:5173

## 4. Tests (avec des modèles synthétiques, pour vérifier le logiciel seulement)
    python scripts/prepare_data.py --source smoke
    python scripts/train.py --smoke
    pytest -q backend/tests
    cd frontend && npm run build

Pour essayer l'application sans données : `MODELS_DIR=smoke/models` avant `uvicorn` (bannière « test models »).

## 5. Rapport et présentation
    python scripts/make_deliverables.py                    # docs/rapport.pdf, docs/presentation.pptx
Noms de l'équipe : `docs/report/team.json`. Captures d'interface : `docs/screenshots/`.

## Livrables du cahier des charges
| Demandé | Emplacement |
|---|---|
| Application (API + interface) | `backend/`, `frontend/` |
| Modèle de référence et amélioré | `ml/visual_models.py` |
| Modèle sauvegardé | `models/best_model.keras` (après entraînement) |
| Notebook d'entraînement et d'évaluation | `notebooks/PhishGuard_Colab.ipynb` |
| Tests, exemples | `backend/tests/`, `samples/` |
| Matrice de confusion, comparaison | `results/confusion_matrix.png`, `results/comparison.csv` (après entraînement) |
| Rapport, présentation | `docs/` |
| Vidéo 2-3 min | à enregistrer, script : `docs/demo_script.md` |

## Variables d'environnement
`MODELS_DIR`, `DATABASE_URL`, `MAX_UPLOAD_MB`, `CORS_ORIGINS` (voir `.env.example`) ; `VITE_API_URL` pour l'interface.
