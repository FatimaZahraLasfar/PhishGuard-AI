# Team plan and Git strategy

| Phase | Student 1 | Student 2 | Student 3 |
|---|---|---|---|
| 1 | Request Phish360, run the audit | Review methodology | Review architecture |
| 2 | Splits, image pipeline, V0-V2 | URL features, U1-U3, M1-M3 | API contract, UI mock data for tests only |
| 3 | Training, metrics, plots | Grad-CAM, SHAP, fusion analysis | Database schema |
| 4 | Model export, model card | FastAPI | React, history, dashboard |
| 5 | Model tests | API tests | Frontend build, integration |
| 6 | Report: data, visual, results | Report: URL, fusion, XAI, API | Report: UI, tests; 2-3 min video |

Everyone: methodology, discussion, slides, rehearsal.

## Git
- `main`: protected, demo-ready, tagged at the end of each phase.
- `develop`: integration.
- `feature/<area>-<topic>` (data-, visual-, url-, fusion-, api-, ui-), merged into `develop` by pull request
  with one review and passing tests.
- Never commit data, weights (use Git LFS or releases) or `.env`.
