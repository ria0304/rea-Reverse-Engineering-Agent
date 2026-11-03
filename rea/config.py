from dataclasses import dataclass, field

DEFAULT_IGNORED_DIRS = {
    ".git", ".hg", ".svn", ".idea", ".vscode",
    "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
    ".venv", "venv", "env", "node_modules", "bower_components",
    "dist", "build", "out", "target", "coverage", ".next",
    ".nuxt", ".turbo", ".cache", "vendor",
}

@dataclass(frozen=True)
class ScanConfig:
    max_file_bytes: int = 2 * 1024 * 1024
    max_files: int = 20_000
    ignored_dirs: set[str] = field(default_factory=lambda: set(DEFAULT_IGNORED_DIRS))
