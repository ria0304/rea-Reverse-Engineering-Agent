from pathlib import Path


class FileSizeLimitError(Exception):
    """Raised when a file exceeds the configured processing limit."""


class LargeFileProcessor:
    """Safely reads source files within a configured byte limit."""

    def __init__(self, max_bytes: int):
        if max_bytes <= 0:
            raise ValueError("max_bytes must be positive")

        self.max_bytes = max_bytes

    def read_text(self, path: str | Path) -> str:
        path = Path(path)

        with path.open("rb") as file:
            content = file.read(self.max_bytes + 1)

        if len(content) > self.max_bytes:
            raise FileSizeLimitError(
                f"File exceeds processing limit of {self.max_bytes} bytes"
            )

        if b"\x00" in content:
            raise ValueError("Binary-looking file")

        try:
            return content.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError("File is not valid UTF-8 text") from exc
