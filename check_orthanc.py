"""Only run against a disposable research PACS. Writes one synthetic image."""

import os, tempfile, secrets
from fastapi.testclient import TestClient

assert os.environ.get("ORTHANC_URL")
with tempfile.TemporaryDirectory() as temp:
    os.environ["OZ_DATA"] = temp
    import app

    c = TestClient(app.app, headers={"X-OZ": "1"})
    body = dict(name="localtest", password=secrets.token_hex(20))
    for path in ("register", "login"):
        c.post("/api/" + path, json=body).raise_for_status()
    print("Orthanc", c.get("/api/pacs").raise_for_status().json())
    c.post("/api/demo").raise_for_status()
    print(c.post("/api/pacs/1").raise_for_status().json())
    app.db.dispose()
