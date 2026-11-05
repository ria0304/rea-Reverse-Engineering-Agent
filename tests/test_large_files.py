import pytest

from rea.config import ScanConfig
from rea.large_files import LargeFileProcessor, FileSizeLimitError
from rea.scanner import scan_repository


def test_reads_file_above_normal_limit(tmp_path):
    source = tmp_path / "large.js"
    content = "const value = 123;\n" * 15

    source.write_text(content)

    config = ScanConfig(
        max_file_bytes=100,
        max_large_file_bytes=1024,
    )

    records, contents, warnings = scan_repository(tmp_path, config)

    assert "large.js" in contents
    assert contents["large.js"] == content
    assert records[0]["is_large_file"] is True
    assert records[0]["content_status"] == "read_large"
    assert warnings == []


def test_skips_file_above_hard_limit(tmp_path):
    source = tmp_path / "oversized.js"
    source.write_text("x" * 1200)

    config = ScanConfig(
        max_file_bytes=100,
        max_large_file_bytes=1024,
    )

    records, contents, warnings = scan_repository(tmp_path, config)

    assert "oversized.js" not in contents
    assert records[0]["content_status"] == "skipped_size_limit"
    assert len(warnings) == 1


def test_processor_enforces_limit(tmp_path):
    source = tmp_path / "large.txt"
    source.write_text("x" * 100)

    processor = LargeFileProcessor(max_bytes=50)

    with pytest.raises(FileSizeLimitError):
        processor.read_text(source)


def test_config_rejects_invalid_limits():
    with pytest.raises(ValueError):
        ScanConfig(max_file_bytes=1024, max_large_file_bytes=512)


def test_analyzer_reports_large_file_counts(tmp_path):
    from rea.analyzer import analyze_repository

    (tmp_path / "large.js").write_text("const value = 1;\n" * 15)
    (tmp_path / "oversized.js").write_text("x" * 1200)

    report = analyze_repository(
        tmp_path,
        max_file_mb=0.0001,
        max_large_file_mb=0.001,
    )

    assert report["summary"]["large_files_processed"] == 1
    assert report["summary"]["large_files_skipped"] == 1
