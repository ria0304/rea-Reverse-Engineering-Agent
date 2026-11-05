from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from . import __version__
from .config import ScanConfig
from .detectors import language_for
from .imports import extract_imports
from .manifests import parse_manifests
from .scanner import scan_repository

def analyze_repository(
    root: str | Path,
    max_file_mb: int = 2,
    max_large_file_mb: int = 10,
):
    root = Path(root).expanduser().resolve(strict=True)
    config = ScanConfig(
        max_file_bytes=int(max_file_mb * 1024 * 1024),
        max_large_file_bytes=int(max_large_file_mb * 1024 * 1024),
    )
    records, contents, warnings = scan_repository(root, config)

    languages = Counter(
        item["language"] for item in records if item["language"] != "Unknown"
    )
    file_types = Counter(item["extension"] for item in records)
    manifests, dependencies, manifest_warnings = parse_manifests(contents)
    imports = extract_imports(contents)
    warnings.extend(manifest_warnings)

    total_bytes = sum(item["size_bytes"] for item in records)
    source_count = sum(1 for item in records if item["language"] not in {"Unknown", "JSON", "TOML", "YAML", "XML", "Markdown"})
    project_name = root.name

    for manifest in manifests:
        if manifest.get("name"):
            project_name = manifest["name"]
            break

    return {
        "rea_version": __version__,
        "project_name": project_name,
        "root": str(root),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "total_files": len(records),
            "text_files_read": len(contents),
            "large_files_processed": sum(
                item["content_status"] == "read_large"
                for item in records
            ),
            "large_files_skipped": sum(
                item["content_status"] == "skipped_size_limit"
                for item in records
            ),
            "source_files": source_count,
            "total_size_bytes": total_bytes,
            "manifest_count": len(manifests),
            "dependency_count": len(dependencies),
            "import_reference_count": len(imports),
        },
        "languages": dict(languages.most_common()),
        "file_types": dict(file_types.most_common()),
        "files": records,
        "manifests": manifests,
        "dependencies": dependencies,
        "imports": imports,
        "warnings": warnings,
    }
