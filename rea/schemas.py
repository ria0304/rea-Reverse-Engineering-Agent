from typing import Any

from pydantic import BaseModel, Field


class AnalyzeRequest(BaseModel):
    path: str = Field(min_length=1, description="Absolute or relative path to a local repository.")
    max_file_mb: int = Field(default=2, ge=1, le=20)

class FileRecord(BaseModel):
    path: str
    extension: str
    language: str
    size_bytes: int
    is_manifest: bool = False

class ImportRecord(BaseModel):
    file: str
    imported: str
    line: int | None = None
    kind: str

class DependencyRecord(BaseModel):
    manifest: str
    manager: str
    name: str
    version: str | None = None
    dependency_type: str = "runtime"

class AnalysisReport(BaseModel):
    rea_version: str
    project_name: str
    root: str
    generated_at: str
    summary: dict[str, Any]
    languages: dict[str, int]
    file_types: dict[str, int]
    files: list[FileRecord]
    manifests: list[dict[str, Any]]
    dependencies: list[DependencyRecord]
    imports: list[ImportRecord]
    javascript_analysis: dict[str, Any] = Field(default_factory=dict)
    warnings: list[str]
