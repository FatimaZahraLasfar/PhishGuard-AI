import pytest


def upload(png):
    return {"file": ("page.png", png, "image/png")}


def test_health_and_docs_without_models(empty_client):
    assert empty_client.get("/health").json()["models"] == {"image": False, "url": False, "multimodal": False}
    assert empty_client.get("/docs").status_code == 200
    assert empty_client.get("/model-info").json()["training"] is None


def test_missing_model_is_503_not_a_fake_answer(empty_client, png):
    assert empty_client.post("/predict/url", json={"url": "http://a.test/x"}).status_code == 503
    assert empty_client.post("/predict/image", files=upload(png)).status_code == 503


def test_input_validation(client, png):
    assert client.post("/predict/url", json={"url": "not a url"}).status_code == 422
    assert client.post("/predict/url", json={}).status_code == 422
    assert client.post("/predict/image", files={"file": ("a.txt", b"x", "text/plain")}).status_code == 415
    assert client.post("/predict/image", files=upload(b"not an image")).status_code == 422
    assert client.post("/predict/image", files=upload(b"0" * (6 * 1024 * 1024))).status_code == 413
    assert client.post("/predict/multimodal", files=upload(png)).status_code == 422
    assert client.post("/predict").status_code == 422


@pytest.mark.parametrize("mode", ["image", "url", "multimodal"])
def test_predictions(client, png, mode):
    url = "http://secure-login.test/verify?id=1"
    if mode == "url":
        r = client.post("/predict/url", json={"url": url})
    else:
        r = client.post(f"/predict/{mode}", files=upload(png), data={"url": url} if mode == "multimodal" else {})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["label"] in ("phishing", "legitimate")
    assert abs(sum(body["probabilities"].values()) - 1) < 1e-6
    assert body["inference_ms"] > 0
    assert ("gradcam" in body) == (mode != "url")
    assert ("url_explanation" in body) == (mode != "image")
    if mode == "multimodal":
        c = body["modality_contributions"]
        assert c["image"] + c["url"] == pytest.approx(c["raw_probability"] - c["baseline_probability"], abs=1e-5)


def test_history_feedback_statistics_export(client):
    pid = client.post("/predict", data={"url": "http://a.test/login"}).json()["prediction_id"]
    assert client.get("/history", params={"search": "a.test"}).json()["total"] == 1
    assert client.get("/history", params={"search": "%"}).json()["total"] == 0
    assert client.get(f"/history/{pid}").json()["details"]["mode"] == "url"
    assert client.post("/feedback", json={"prediction_id": pid, "verdict": "correct"}).status_code == 200
    assert client.post("/feedback", json={"prediction_id": 999, "verdict": "correct"}).status_code == 404
    assert client.get("/statistics").json()["feedback"] == {"correct": 1}
    assert "a.test" in client.get("/history/export.csv").text
    assert client.delete(f"/history/{pid}").status_code == 204
    assert client.get(f"/history/{pid}").status_code == 404
