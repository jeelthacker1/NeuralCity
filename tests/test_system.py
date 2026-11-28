import json, math
import pytest
from datasets.synthetic import generate
from services.streaming.processor import ingest
from services.api.db import rows, migrate
from services.simulation.engine import simulate, route
from services.vision.pipeline import CentroidTracker, analyze_video


def test_auth_and_csrf(client):
    assert client.get("/api/overview").status_code == 401
    assert (
        client.post(
            "/api/auth/setup",
            json=dict(
                username="abc",
                password="long-password-123",
                setup_token="wrong-token-12345678900",
            ),
        ).status_code
        == 403
    )


def test_setup_once_and_password_hash(admin):
    assert rows("SELECT password FROM users")[0]["password"].startswith("$argon2id$")
    assert (
        admin.post(
            "/api/auth/setup",
            json=dict(
                username="other",
                password="long-password-123",
                setup_token="test-only-setup-token-12345",
            ),
        ).status_code
        == 409
    )
    csrf = admin.headers.pop("x-csrf-token")
    assert admin.post("/api/synthetic/advance").status_code == 403
    admin.headers["x-csrf-token"] = csrf
    assert (
        admin.post(
            "/api/synthetic/advance", headers={"origin": "https://evil.example"}
        ).status_code
        == 403
    )


def test_role_authorization(admin):
    assert (
        admin.post(
            "/api/admin/users",
            json=dict(username="viewer", password="Viewer-password-123", role="viewer"),
        ).status_code
        == 200
    )
    r = admin.post(
        "/api/auth/login", json=dict(username="viewer", password="Viewer-password-123")
    )
    admin.headers["x-csrf-token"] = r.json()["csrf"]
    assert admin.get("/api/overview").status_code == 200
    assert admin.post("/api/models/train").status_code == 403
    assert admin.get("/api/admin/users").status_code == 403


def test_ingestion_and_recovery(admin):
    batch = list(generate(1, seed=999))
    assert ingest(batch)["accepted"] == 12
    assert ingest(batch)["duplicates"] == 12
    assert ingest([{"malformed": True}])["rejected"] == 1
    assert rows("SELECT COUNT(*) n FROM dead_letters")[0]["n"] == 1
    assert (
        admin.post("/api/events", json=[dict(batch[0], volume=-10)]).json()["rejected"]
        == 1
    )
    assert admin.get("/api/health").status_code == 200


def test_determinism():
    assert list(generate(3)) == list(generate(3))
    assert simulate(seed=10) == simulate(seed=10)
    assert simulate(demand=0.2) != simulate(demand=2)
    path = route()["path"]
    assert path[0] == "S000" and path[-1] == "S011"
    with pytest.raises(ValueError):
        route(0, 11, [1, 4])


def test_forecast_training_and_promotion(admin):
    baseline = admin.get("/api/forecast").json()
    assert baseline["model"] == "persistence baseline"
    trained = admin.post("/api/models/train")
    assert trained.status_code == 200, trained.text
    model = trained.json()
    assert set(model["metrics"]) == {"15", "30", "60"}
    assert all(
        math.isfinite(m["rmse"]) and m["test_samples"] > 20
        for m in model["metrics"].values()
    )
    assert admin.get("/api/forecast").json()["model"] == "persistence baseline"
    assert admin.post(f"/api/models/{model['id']}/promote").status_code == 200
    pred = admin.get("/api/forecast").json()
    assert pred["model"] == model["id"]
    assert all(f["lower"] <= f["value"] <= f["upper"] for f in pred["forecasts"])
    assert admin.get("/api/forecast?sensor_id=unknown").status_code == 422


def test_workflow_and_exports(admin):
    r = admin.post(
        "/api/incidents",
        json=dict(title="Pothole inspection", severity="high", sensor_id="S000"),
    )
    assert r.status_code == 200
    assert admin.post(f"/api/incidents/{r.json()['id']}/resolve").status_code == 200
    assert admin.get("/api/incidents").json()[0]["status"] == "resolved"
    for fmt in ("csv", "json", "pdf"):
        report = admin.get("/api/export/" + fmt)
        assert report.status_code == 200
        if fmt == "pdf":
            assert report.content.startswith(b"%PDF")
    assert admin.post("/api/simulate", json={"demand": 1.2}).json()["synthetic"]
    assert admin.post("/api/simulate", json={"demand": 100}).status_code == 422
    assert admin.get("/api/audit").json()


def test_migrations_repeatable(admin):
    migrate()
    migrate()
    assert len(rows("SELECT * FROM migrations")) == 1
    assert len(rows("SELECT * FROM users")) == 1


def test_preferences_and_camera(admin):
    p = dict(saved_views=["Central"], notifications=True, congestion_threshold=0)
    assert admin.put("/api/preferences", json=p).json() == p
    assert len(admin.get("/api/notifications").json()) == 12
    cam = admin.post(
        "/api/cameras",
        json=dict(name="Camera one", sensor_id="S000", source="synthetic"),
    ).json()
    assert admin.post(f"/api/cameras/{cam['id']}/toggle").status_code == 200
    assert admin.get("/api/cameras").json()[0]["enabled"] == 0
    assert (
        admin.post(
            "/api/cameras",
            json=dict(
                name="Unsafe source", sensor_id="S000", source="http://169.254.169.254/"
            ),
        ).status_code
        == 422
    )


def test_corrupt_upload(admin):
    r = admin.post(
        "/api/vision/analyze", files={"file": ("bad.mp4", b"not a video", "video/mp4")}
    )
    assert r.status_code == 422
    r = admin.post(
        "/api/vision/analyze",
        files={"file": ("bad.exe", b"not a video", "application/octet-stream")},
    )
    assert r.status_code == 422


def test_motion_pipeline(tmp_path):
    import cv2, numpy as np

    path = str(tmp_path / "synthetic.avi")
    writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"MJPG"), 10, (320, 180))
    assert writer.isOpened()
    for i in range(60):
        frame = np.zeros((180, 320, 3), dtype=np.uint8)
        cv2.rectangle(frame, (i * 3, 70), (i * 3 + 25, 90), (255, 255, 255), -1)
        writer.write(frame)
    writer.release()
    result = analyze_video(path)
    assert result["processed_frames"] == 20
    assert result["tracks"] > 0
    tracker = CentroidTracker()
    a = tracker.update([(0, 0, 20, 20)])
    b = tracker.update([(2, 2, 20, 20)])
    assert a[0]["id"] == b[0]["id"]


def test_logout_and_contract(admin):
    spec = admin.get("/api/openapi.json").json()
    assert "/api/simulate" in spec["paths"]
    assert admin.post("/api/auth/logout").status_code == 200
    assert admin.get("/api/overview").status_code == 401


def test_invalid_replay_does_not_multiply_dead_letters(admin):
    ingest([{'malformed': True}])
    before = rows('SELECT COUNT(*) n FROM dead_letters')[0]['n']
    for _ in range(3):
        assert admin.post('/api/admin/replay').json()['rejected'] == before
    assert rows('SELECT COUNT(*) n FROM dead_letters')[0]['n'] == before
