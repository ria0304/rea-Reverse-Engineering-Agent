from pathlib import Path

EXTENSION_LANGUAGE = {
    ".py": "Python", ".pyi": "Python",
    ".js": "JavaScript", ".jsx": "JavaScript",
    ".mjs": "JavaScript", ".cjs": "JavaScript",
    ".ts": "TypeScript", ".tsx": "TypeScript",
    ".java": "Java", ".kt": "Kotlin", ".kts": "Kotlin",
    ".go": "Go", ".rs": "Rust",
    ".c": "C", ".h": "C/C++", ".cc": "C++", ".cpp": "C++",
    ".hpp": "C++", ".hh": "C++",
    ".rb": "Ruby", ".php": "PHP", ".cs": "C#",
    ".swift": "Swift", ".scala": "Scala",
    ".html": "HTML", ".htm": "HTML", ".css": "CSS",
    ".scss": "SCSS", ".sass": "Sass",
    ".json": "JSON", ".toml": "TOML", ".yaml": "YAML",
    ".yml": "YAML", ".xml": "XML", ".md": "Markdown",
    ".sh": "Shell", ".bash": "Shell", ".sql": "SQL",
    ".ipynb": "Jupyter Notebook",
}

MANIFEST_NAMES = {
    "package.json", "pyproject.toml", "requirements.txt",
    "Pipfile", "Pipfile.lock", "poetry.lock",
    "Cargo.toml", "go.mod", "pom.xml", "build.gradle",
    "build.gradle.kts", "Gemfile", "composer.json",
    "requirements-dev.txt",
}

def language_for(path: Path) -> str:
    return EXTENSION_LANGUAGE.get(path.suffix.lower(), "Unknown")

def is_manifest(path: Path) -> bool:
    return path.name in MANIFEST_NAMES
