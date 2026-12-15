import io, os, tempfile
import pytest
import numpy as np
from fastapi.testclient import TestClient

tmp = tempfile.TemporaryDirectory()
os.environ["OZ_DATA"] = tmp.name
os.environ.pop("ORTHANC_URL", None)
import app, engine, imaging


def client():
    return TestClient(app.app, headers={"X-OZ": "1"})


@pytest.fixture(scope="module")
def admin():
    c = client()
    a = dict(name="owner", password="temporary-test-only")
    assert c.post("/api/register", json=a).json() == "Administrator"
    assert c.post("/api/login", json=a).status_code == 200
    assert c.post("/api/demo").status_code == 200
    return c


def test_access(admin):
    c = client()
    assert c.get("/api/image/1").status_code == 401
    a = dict(name="reader", password="temporary-test-only", role="Administrator")
    assert c.post("/api/register", json=a).json() == "Pending"
    assert c.post("/api/login", json=a).status_code == 403
    assert admin.put("/api/users/2?role=Researcher").is_success
    assert c.post("/api/login", json=a).is_success
    assert c.get("/api/image/1").is_success
    assert c.post("/api/demo").status_code == 403
    assert c.delete("/api/source/Synthetic").status_code == 403
    c.post("/api/logout")
    assert c.get("/api/image/1").status_code == 401


def test_holdout(admin):
    url = "/api/run?source=Synthetic&hidden=C"
    r = admin.post(url).json()
    assert r == admin.post(url).json()
    assert len(r["training"]) == 16
    assert set(r["training"]).isdisjoint(x["patient"] for x in r["points"])
    assert sum(x["category"] == "C" for x in r["points"]) == 12
    assert admin.get("/api/run/1").json() == r
    assert admin.post("/api/run?source=Synthetic&hidden=Z").status_code == 422


def test_map(admin):
    m = admin.get("/api/map?source=Synthetic&selected=1").json()
    assert len(m["points"]) == 36
    assert all(p["patient"] != "SIM-001" for p in m["matches"])
    assert admin.post(
        "/api/reviews/1", json={"status": "Reject", "note": "test"}
    ).is_success
    assert admin.get("/api/reviews/1").json()[0]["status"] == "Reject"


def test_dicom(admin):
    raw = admin.get("/api/image/1?dicom=true").content

    def send(raw):
        j = admin.post(
            "/api/upload", files={"files": ("x.dcm", raw)}, data={"approved": "true"}
        ).json()
        return admin.get("/api/jobs/" + j).json()

    assert "Rejected" in send(b"garbage")
    assert "Indexed" in send(raw)
    assert "duplicate" in send(raw)
    data = admin.get("/api/archive?source=Imported").json()["rows"]
    assert len(data) == 1 and data[0]["patient"].startswith("R-")
    d = imaging.dicom.dcmread(io.BytesIO(raw))
    d.BurnedInAnnotation = "YES"
    b = io.BytesIO()
    d.save_as(b)
    assert "Burned" in send(b.getvalue())
    assert admin.delete("/api/source/Imported").is_success
    assert not admin.get("/api/archive?source=Imported").json()["rows"]


def test_features():
    with pytest.raises(ValueError):
        engine.features(np.zeros((64, 64)))
    r = dict(patient="x", category="A", id=1, scanner="S", vector=[0, 1])
    assert len(engine.patients([r, r])) == 1
    with pytest.raises(ValueError):
        engine.patients([r, dict(r, category="B")])


def test_pacs(admin, monkeypatch):
    assert admin.get("/api/pacs").status_code == 503
    saved = {}

    def mock(method, path, data=None):
        if method == "POST":
            saved["raw"] = data
            return app.httpx.Response(200, json={"ID": "test"})
        assert path == "/instances/test/file"
        return app.httpx.Response(200, content=saved["raw"])

    monkeypatch.setattr(app, "pacs", mock)
    assert admin.post("/api/pacs/1").is_success


def test_window(admin):
    assert (
        admin.get("/api/window/1?width=1&level=0.5").content
        == admin.get("/api/image/1").content
    )
    assert admin.get("/api/window/1?width=0&level=1").status_code == 422


def test_hidden_independence(admin):
    rows = app.rows("Synthetic", True)
    first = engine.experiment(rows, "C")
    for row in rows:
        if row["category"] == "C":
            row["vector"] = [0.0] * 144
    second = engine.experiment(rows, "C")
    assert first["training"] == second["training"]
    assert first["cutoff"] == second["cutoff"]
    assert first["composition"]["C"] == dict(train=0, test=12)
    assert sum(g["total"] for g in first["strata"]) == len(first["points"])
    assert all(
        a["score"] == b["score"]
        for a, b in zip(first["points"], second["points"])
        if a["category"] != "C"
    )
