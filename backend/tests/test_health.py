def test_health_ok(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "running"


def test_ready_reports_model_state(client):
    r = client.get("/ready")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] in ("ready", "degraded")
    assert "model_loaded" in body
    assert "model_version" in body
    # In this repo a trained model_v1.joblib ships in models/checkpoints/,
    # so readiness should report ready in a normal checkout.
    assert body["model_loaded"] is True
    assert body["status"] == "ready"
