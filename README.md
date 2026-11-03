# REA — Reverse Engineering Agent (Software MVP)

REA analyses a software repository and produces an evidence-based inventory:
- file and directory inventory
- language and file-type distribution
- project manifests and declared dependencies
- source imports and module references
- basic project metadata

**Phase 1 deliberately does not execute target code.** It performs static inspection only.

## Requirements

- Python 3.12+
- Linux, macOS, or Windows

## Install

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -e ".[dev]"
```

## CLI

```bash
rea analyze /path/to/repository
rea analyze /path/to/repository --output report.json
rea analyze /path/to/repository --max-file-mb 2
```

## API

Start the API:

```bash
uvicorn rea.api:app --reload --host 127.0.0.1 --port 8000
```

Then submit a local directory:

```bash
curl -X POST http://127.0.0.1:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{"path":"/absolute/path/to/repository"}'
```

Open `http://127.0.0.1:8000/docs` for the interactive API.

The API accepts local paths on the machine running the server. Keep it bound to
`127.0.0.1`; do not expose this endpoint publicly without authentication and
additional path-access controls.

## What REA reads

REA skips common generated/vendor directories such as `.git`, `node_modules`,
`.venv`, `venv`, `dist`, `build`, and `__pycache__`. It skips symlinks, files
larger than the configured limit, and files that cannot be decoded as text.

It recognises common source formats and manifests including Python, JavaScript,
TypeScript, Java, Kotlin, Go, Rust, C/C++, Ruby, PHP, C#, `package.json`,
`pyproject.toml`, `requirements.txt`, `Cargo.toml`, `go.mod`, and `pom.xml`.

Import extraction is intentionally lightweight in this MVP. It is not a full
compiler-grade parser, so results should be treated as discovered references,
not a complete dependency graph.

## Project layout

```text
rea-mvp/
├── pyproject.toml
├── README.md
├── rea/
│   ├── __init__.py
│   ├── api.py
│   ├── cli.py
│   ├── config.py
│   ├── scanner.py
│   ├── detectors.py
│   ├── manifests.py
│   ├── imports.py
│   ├── analyzer.py
│   └── schemas.py
└── tests/
    ├── test_analyzer.py
    └── test_api.py
```

## Phase roadmap

1. **Core inventory (this MVP):** safe repository scanning, file classification,
   manifests, dependencies, imports, JSON report.
2. **Structural analysis:** AST/Tree-sitter parsing, symbols, functions, classes,
   routes and module relationships.
3. **Behaviour analysis:** opt-in sandboxed execution, logs and runtime traces.
4. **AI investigator:** evidence retrieval, investigation plans and grounded explanations.
5. **Visual interface:** project explorer, dependency graph and investigation workspace.

## Safety model

- No target code is executed in Phase 1.
- No network requests are made by the analyser.
- Symlinks are not followed.
- File-size and directory exclusions limit accidental resource use.
- Treat reports as potentially sensitive: they can contain local file paths and
  imported module names.
