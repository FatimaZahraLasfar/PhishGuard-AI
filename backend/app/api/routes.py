import csv
import io
from typing import Literal

from fastapi import APIRouter, File, Form, HTTPException, Query, Request, Response, UploadFile

from app.schemas.models import Feedback, UrlRequest

router = APIRouter()
Label = Literal["phishing", "legitimate"]
Mode = Literal["image", "url", "multimodal"]


def read_upload(request: Request, file: UploadFile) -> bytes:
    limit = request.app.state.settings.max_upload
    if file.content_type not in ("image/png", "image/jpeg", "image/webp"):
        raise HTTPException(415, "Upload a PNG, JPEG or WebP image.")
    data = file.file.read(limit + 1)
    if not data:
        raise HTTPException(422, "The uploaded file is empty.")
    if len(data) > limit:
        raise HTTPException(413, f"Image larger than {limit // 1024 // 1024} MB.")
    return data


def save(request, mode, url, result):
    row = request.app.state.repo.add(mode, url, result)
    return {"prediction_id": row.id, **result}


@router.get("/health")
def health(request: Request):
    return {"status": "ok", "models": request.app.state.predictor.available()}


@router.get("/model-info")
def model_info(request: Request):
    p = request.app.state.predictor
    return {"framework": "TensorFlow/Keras, scikit-learn, XGBoost", "classes": ["legitimate", "phishing"],
            "input": "224x224 RGB screenshot (letterboxed, 0-255) and/or a URL string",
            "available": p.available(), "training": p.meta}


@router.post("/predict/image")
def predict_image(request: Request, file: UploadFile = File(...)):
    data = read_upload(request, file)
    return save(request, "image", None, request.app.state.predictor.predict_image(data))


@router.post("/predict/url")
def predict_url(request: Request, body: UrlRequest):
    return save(request, "url", body.url, request.app.state.predictor.predict_url(body.url))


@router.post("/predict/multimodal")
def predict_multimodal(request: Request, file: UploadFile = File(...), url: str = Form(..., max_length=4096)):
    data = read_upload(request, file)
    return save(request, "multimodal", url, request.app.state.predictor.predict_multimodal(data, url))


@router.post("/predict")
def predict(request: Request, file: UploadFile | None = File(None), url: str | None = Form(None, max_length=4096)):
    """Dispatches on what was provided (required by the course brief)."""
    if file and url:
        return predict_multimodal(request, file, url)
    if file:
        return predict_image(request, file)
    if url:
        return save(request, "url", url, request.app.state.predictor.predict_url(url))
    raise HTTPException(422, "Provide a file, a url, or both.")


@router.get("/history")
def history(request: Request, label: Label | None = None, mode: Mode | None = None,
            search: str | None = Query(None, max_length=200),
            limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0)):
    total, items = request.app.state.repo.list(label, mode, search, limit, offset)
    return {"total": total, "items": items}


@router.get("/history/export.csv")
def export_csv(request: Request):
    _, items = request.app.state.repo.list(limit=10000)
    out = io.StringIO()
    fields = ["id", "created_at", "mode", "url", "label", "probability_phishing", "confidence", "inference_ms", "feedback"]
    w = csv.DictWriter(out, fieldnames=fields)
    w.writeheader()
    for row in items:
        if row["url"] and row["url"][0] in "=+-@":  # spreadsheet formula injection
            row["url"] = "'" + row["url"]
        w.writerow(row)
    return Response(out.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=phishguard_history.csv"})


@router.get("/history/{prediction_id}")
def history_item(request: Request, prediction_id: int):
    row = request.app.state.repo.get(prediction_id)
    if not row:
        raise HTTPException(404, "Prediction not found.")
    return row.as_dict(full=True)


@router.delete("/history/{prediction_id}", status_code=204)
def history_delete(request: Request, prediction_id: int):
    if not request.app.state.repo.delete(prediction_id):
        raise HTTPException(404, "Prediction not found.")


@router.get("/statistics")
def statistics(request: Request):
    return request.app.state.repo.statistics()


@router.post("/feedback")
def feedback(request: Request, body: Feedback):
    if not request.app.state.repo.set_feedback(body.prediction_id, body.verdict):
        raise HTTPException(404, "Prediction not found.")
    return {"saved": True}
