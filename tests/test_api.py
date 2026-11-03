from fastapi.testclient import TestClient
from rea.api import app

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["phase"] == 1

def test_analyze_path(tmp_path):
    (tmp_path / "main.py").write_text("import json\n")
    response = client.post("/analyze", json={"path": str(tmp_path)})
    assert response.status_code == 200
    assert response.json()["summary"]["total_files"] == 1

def test_missing_path():
    response = client.post("/analyze", json={"path": "/this/path/should/not/exist/rea"})
    assert response.status_code == 404
