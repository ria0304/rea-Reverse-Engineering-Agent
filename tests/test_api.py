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


def test_analyze_returns_javascript_structure(tmp_path):
    (tmp_path / "app.js").write_text(
        "export function getUser() { return true; }\n"
    )

    response = client.post("/analyze", json={"path": str(tmp_path)})

    assert response.status_code == 200

    data = response.json()
    analysis = data["javascript_analysis"]

    assert analysis["summary"]["files_analyzed"] == 1
    assert analysis["summary"]["function_count"] == 1
    assert analysis["functions"][0]["name"] == "getUser"
