import json
from rea.analyzer import analyze_repository

def test_analyse_small_project(tmp_path):
    (tmp_path / "package.json").write_text(json.dumps({
        "name": "demo-app",
        "dependencies": {"fastapi-client": "^1.2.0"},
        "devDependencies": {"vite": "^5.0.0"}
    }))
    (tmp_path / "app.py").write_text(
        "import os\nfrom pathlib import Path\n\nVALUE = 3\n"
    )
    (tmp_path / "src.js").write_text(
        "import React from 'react';\nconst fs = require('node:fs');\n"
    )
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "ignored.js").write_text("secret = true")

    report = analyze_repository(tmp_path)

    assert report["project_name"] == "demo-app"
    assert report["summary"]["total_files"] == 3
    assert report["languages"]["Python"] == 1
    assert report["summary"]["dependency_count"] == 2
    imported = {item["imported"] for item in report["imports"]}
    assert {"os", "pathlib", "react", "node:fs"} <= imported
