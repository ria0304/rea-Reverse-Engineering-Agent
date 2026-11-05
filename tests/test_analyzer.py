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


def test_analyzes_six_and_eight_mb_javascript_files(tmp_path):
    mb = 1024 * 1024

    six_mb_source = (
        b"/*" + b"x" * (6 * mb - 2) + b"*/\n"
        b"export function sixMbFunction() { return true; }\n"
    )

    eight_mb_source = (
        b"/*" + b"x" * (8 * mb - 2) + b"*/\n"
        b"export class EightMbService { find() { return true; } }\n"
    )

    (tmp_path / "six.js").write_bytes(six_mb_source)
    (tmp_path / "eight.js").write_bytes(eight_mb_source)

    report = analyze_repository(tmp_path)

    analysis = report["javascript_analysis"]

    assert analysis["summary"]["files_analyzed"] == 2
    assert analysis["summary"]["function_count"] == 2
    assert analysis["summary"]["class_count"] == 1

    function_names = {item["name"] for item in analysis["functions"]}
    class_names = {item["name"] for item in analysis["classes"]}

    assert "sixMbFunction" in function_names
    assert "find" in function_names
    assert "EightMbService" in class_names

    assert report["summary"]["large_files_processed"] == 2
    assert report["summary"]["javascript_files_analyzed"] == 2


def test_skipped_large_javascript_file_is_not_parsed(tmp_path):
    source = tmp_path / "oversized.js"
    source.write_bytes(
        b" " * (1024 * 1024 + 1)
        + b"function shouldNotAppear() { return true; }\n"
    )

    report = analyze_repository(
        tmp_path,
        max_file_mb=1,
        max_large_file_mb=1,
    )

    assert report["javascript_analysis"]["summary"]["files_analyzed"] == 0
    assert report["javascript_analysis"]["summary"]["function_count"] == 0
