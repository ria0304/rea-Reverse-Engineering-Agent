from pathlib import Path
from .config import ScanConfig
from .detectors import language_for, is_manifest

TEXT_SUFFIXES = {
    ".py", ".pyi", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx",
    ".java", ".kt", ".kts", ".go", ".rs", ".c", ".h", ".cc", ".cpp",
    ".hpp", ".hh", ".rb", ".php", ".cs", ".swift", ".scala", ".html",
    ".htm", ".css", ".scss", ".sass", ".json", ".toml", ".yaml", ".yml",
    ".xml", ".md", ".sh", ".bash", ".sql", ".txt", ".ipynb",
}
TEXT_NAMES = {
    "Dockerfile", "Makefile", ".gitignore", ".dockerignore",
    "requirements.txt", "requirements-dev.txt", "Pipfile",
    "Gemfile", "go.mod",
}

def scan_repository(root: Path, config: ScanConfig):
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError(f"Repository path is not a directory: {root}")

    records = []
    text_contents: dict[str, str] = {}
    warnings: list[str] = []
    visited = 0

    for current, dirs, filenames in __import__("os").walk(root, followlinks=False):
        current_path = Path(current)
        dirs[:] = sorted(
            d for d in dirs
            if d not in config.ignored_dirs
            and not (current_path / d).is_symlink()
        )

        for filename in sorted(filenames):
            path = current_path / filename
            if path.is_symlink() or not path.is_file():
                continue

            visited += 1
            if visited > config.max_files:
                warnings.append(f"File scan stopped at configured limit ({config.max_files}).")
                return records, text_contents, warnings

            try:
                size = path.stat().st_size
            except OSError as exc:
                warnings.append(f"Could not stat {path.relative_to(root)}: {exc}")
                continue

            relative = path.relative_to(root).as_posix()
            ext = path.suffix.lower()
            lang = language_for(path)
            manifest = is_manifest(path)

            records.append({
                "path": relative,
                "extension": ext or "[no extension]",
                "language": lang,
                "size_bytes": size,
                "is_manifest": manifest,
            })

            is_text_candidate = ext in TEXT_SUFFIXES or filename in TEXT_NAMES or manifest
            if not is_text_candidate:
                continue
            if size > config.max_file_bytes:
                warnings.append(f"Skipped oversized file: {relative} ({size} bytes).")
                continue

            try:
                content = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                warnings.append(f"Skipped non-UTF-8 text candidate: {relative}")
                continue
            except OSError as exc:
                warnings.append(f"Could not read {relative}: {exc}")
                continue

            if "\x00" in content:
                warnings.append(f"Skipped binary-looking file: {relative}")
                continue
            text_contents[relative] = content

    return records, text_contents, warnings
