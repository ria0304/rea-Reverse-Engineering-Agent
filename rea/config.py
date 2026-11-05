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
    max_large_file_bytes: int = 10 * 1024 * 1024
    max_files: int = 20_000
    ignored_dirs: set[str] = field(
        default_factory=lambda: set(DEFAULT_IGNORED_DIRS)
    )

    def __post_init__(self):
        if self.max_file_bytes <= 0:
            raise ValueError("max_file_bytes must be positive")

        if self.max_large_file_bytes < self.max_file_bytes:
            raise ValueError(
                "max_large_file_bytes must be greater than or equal "
                "to max_file_bytes"
            )

        if self.max_files <= 0:
            raise ValueError("max_files must be positive")
