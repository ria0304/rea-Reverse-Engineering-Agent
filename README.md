<div align="center">

[![GitHub](https://img.shields.io/badge/GitHub-REA-black?style=flat-square&logo=github)](https://github.com/ria0304/rea-Reverse-Engineering-Agent)
<img src="https://img.shields.io/badge/Python-3.12+-blue?style=flat-square&logo=python" />
<img src="https://img.shields.io/badge/FastAPI-Python-green?style=flat-square&logo=fastapi" />
<img src="https://img.shields.io/badge/Parsing-Tree--sitter%20%2B%20ast-purple?style=flat-square" />
<img src="https://img.shields.io/badge/Execution-None%20(static%20only)-red?style=flat-square" />


# REA — Reverse Engineering Agent

**Point it at a repository. Get an evidence-based map of what's inside — without running a single line of it.**

REA statically inspects a codebase and produces a structured JSON report: file inventory, language mix, manifests, declared dependencies, and import references. A second, tree-sitter-based layer extracts functions, React components, Express routes and Mongoose schemas — every finding tied back to a file and line number.

</div>

---

## The Problem

Inheriting an unfamiliar codebase is slow and risky.

**Engineers** spend the first days of a handover grepping for entry points, guessing which dependencies are real, and working out how routes, controllers and models connect.

**Auditors and reviewers** can't safely run unknown code just to find out what it does — and a README is a claim, not evidence.

---

## The Solution

REA answers "what is actually in this repo?" from the source itself.

You give it a local directory in one of two ways:

- **CLI** — `rea analyze <path>`
- **API** — `POST /analyze` with a local path

The system outputs:

- A **file inventory** (path, extension, language, size, manifest flag)
- A **language and file-type distribution**
- **Parsed manifests** and **declared dependencies** (runtime / dev / peer / optional / build)
- **Import references** with file, line and kind
- **Warnings** for everything it skipped or couldn't parse — nothing fails silently
- *(Library layer)* **Structural facts** for JavaScript projects: functions, classes, React components + hooks, Express route → middleware → controller chains, Mongoose models

**Phase 1 never executes target code.** Static inspection only.

---

## Core Flow

```
Local repository path (CLI / API)
        ↓
Scanner — walk tree, skip vendor/generated dirs + symlinks, read text files only
        ↓
Detectors — extension → language, filename → manifest flag
        ↓
┌───────────────────────┬──────────────────────────┐
│ Manifest parser       │ Import extractor         │
│ npm · pip · cargo ·   │ Python (ast) · JS/TS ·   │
│ go · maven            │ Java/Kotlin · Go · Rust  │
└───────────────────────┴──────────────────────────┘
        ↓
Analyzer — assemble summary, languages, file types, warnings
        ↓
JSON report (stdout / file / HTTP response)
```

The structural layer (`rea/parsers/`, `rea/structural/`) runs **alongside** this flow as an importable library — see [Structural Analysis](#structural-analysis-library-layer).

---

## Features

| Feature | Status |
|---|---|
| Safe repository scan (no symlinks, size cap, file-count cap, ignored dirs) | ✅ |
| Language + file-type distribution | ✅ |
| Manifest parsing: `package.json`, `pyproject.toml`, `requirements*.txt`, `Cargo.toml`, `go.mod`, `pom.xml` | ✅ |
| Dependency extraction with type (runtime / development / peer / optional / build) | ✅ |
| Import extraction: Python (real AST), JS/TS, Java/Kotlin, Go, Rust | ✅ |
| JSON report via CLI (`--output`) | ✅ |
| FastAPI endpoint with typed response model + OpenAPI docs | ✅ |
| Per-file warnings (oversized, non-UTF-8, binary-looking, unparsable manifest) | ✅ |
| JS/JSX function, class, React component and hook extraction (tree-sitter) | ⚙️ library only |
| Express route extraction + controller resolution | ⚙️ library only |
| Mongoose model/schema extraction | ⚙️ library only |
| Structural layer exposed through CLI / API | ❌ not wired yet |
| Behaviour analysis, AI investigator, UI | 🗺️ roadmap |

---

## What REA Reads

**Skipped directories:** `.git`, `.hg`, `.svn`, `.idea`, `.vscode`, `__pycache__`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache`, `.venv`, `venv`, `env`, `node_modules`, `bower_components`, `dist`, `build`, `out`, `target`, `coverage`, `.next`, `.nuxt`, `.turbo`, `.cache`, `vendor`.

**Skipped files:** symlinks (never followed), files over the size limit (default 2 MB), non-UTF-8 files, and files containing NUL bytes. Oversized and unreadable files **still appear in the inventory** — they just aren't parsed, and a warning says why.

**Hard cap:** scanning stops at 20,000 files and records a warning.

**Languages recognised by extension:** Python, JavaScript, TypeScript, Java, Kotlin, Go, Rust, C, C++, Ruby, PHP, C#, Swift, Scala, HTML, CSS/SCSS/Sass, JSON, TOML, YAML, XML, Markdown, Shell, SQL, Jupyter.

**Manifests flagged:** `package.json`, `pyproject.toml`, `requirements.txt`, `requirements-dev.txt`, `Pipfile`, `Pipfile.lock`, `poetry.lock`, `Cargo.toml`, `go.mod`, `pom.xml`, `build.gradle`, `build.gradle.kts`, `Gemfile`, `composer.json`.

> Flagged ≠ parsed. Only `package.json`, `pyproject.toml`, `requirements*.txt`, `Cargo.toml`, `go.mod` and `pom.xml` have dependency parsers. The rest are marked as manifests in the inventory and nothing more.

---

## Output

```json
{
  "rea_version": "0.1.0",
  "project_name": "demo-app",
  "root": "/abs/path/to/demo-app",
  "generated_at": "2026-11-05T09:00:00+00:00",
  "summary": {
    "total_files": 3,
    "text_files_read": 3,
    "source_files": 2,
    "total_size_bytes": 412,
    "manifest_count": 1,
    "dependency_count": 2,
    "import_reference_count": 4
  },
  "languages":  { "Python": 1, "JavaScript": 1 },
  "file_types": { ".py": 1, ".js": 1, ".json": 1 },
  "files":        [ { "path": "app.py", "extension": ".py", "language": "Python", "size_bytes": 58, "is_manifest": false } ],
  "manifests":    [ { "path": "package.json", "type": "npm", "name": "demo-app" } ],
  "dependencies": [ { "manifest": "package.json", "manager": "npm", "name": "vite", "version": "^5.0.0", "dependency_type": "development" } ],
  "imports":      [ { "file": "app.py", "imported": "pathlib", "line": 2, "kind": "python-from" } ],
  "warnings": []
}
```

`project_name` comes from the first manifest that declares a name, otherwise the directory name.

---

## Structural Analysis (library layer)

Built on [tree-sitter](https://tree-sitter.github.io/) with the JavaScript grammar. Each extractor returns plain dicts with **file + line evidence**.

| Module | Function | Extracts |
|---|---|---|
| `rea.parsers.javascript` | `parse_javascript(source, path)` / `parse_javascript_file(path, root)` | Functions, methods, arrow functions, classes + methods, React components (capitalised + returns JSX), `use*` hook calls, export status, syntax errors |
| `rea.structural.routes` | `analyze_express_routes(project_root)` | `router.<verb>(path, ...handlers)` registrations, `app.use` mount prefixes, full paths, middleware vs controller split, controller → source-file/line resolution |
| `rea.structural.controllers` | `extract_controller_exports(dir)` | Named `export const x = () => {}` handlers and their locations |
| `rea.structural.schemas` | `extract_mongoose_models(project_root)` | `mongoose.model(...)` names, schema fields (type, required, unique, default, enum, ref), schema options |

```python
from rea.structural.routes import analyze_express_routes
from rea.structural.schemas import extract_mongoose_models
from rea.parsers.javascript import parse_javascript_file

routes = analyze_express_routes("/path/to/mern-project")
for r in routes["routes"]:
    print(r["method"], r["full_path"], r["controllers"], f'{r["file"]}:{r["line"]}')

models = extract_mongoose_models("/path/to/mern-project")
```

**These extractors assume a project convention** — see [Known Limitations](#known-limitations). They are not general-purpose.

---

## Architecture

```mermaid
flowchart LR
    A["👤 User<br/>CLI / HTTP"]:::gray
    B["⌨️ rea.cli<br/>rea analyze"]:::teal
    C["⚡ rea.api<br/>FastAPI :8000"]:::blue
    D["🧭 analyzer.py<br/>orchestrator"]:::green
    E["🔎 scanner.py<br/>safe walk"]:::amber
    F["📦 manifests.py<br/>npm·pip·cargo·go·maven"]:::amber
    G["🔗 imports.py<br/>ast + regex"]:::amber
    H["📄 JSON report"]:::gray
    I["🌳 structural/ + parsers/<br/>tree-sitter (library only)"]:::purple

    A --> B
    A --> C
    B --> D
    C --> D
    D --> E
    D --> F
    D --> G
    D --> H
    I -. "not yet wired" .-> D

    classDef gray   fill:#e8e6e1,stroke:#9c9a92,color:#2C2C2A
    classDef teal   fill:#E1F5EE,stroke:#0F6E56,color:#085041
    classDef blue   fill:#E6F1FB,stroke:#185FA5,color:#0C447C
    classDef amber  fill:#FAEEDA,stroke:#854F0B,color:#633806
    classDef purple fill:#EEEDFE,stroke:#534AB7,color:#26215C
    classDef green  fill:#EAF3DE,stroke:#3B6D11,color:#173404
```

---

## Tech Stack

**Core**
- Python 3.12+
- `pydantic` v2 for request/response models
- `ast` (stdlib) for Python imports, `tomllib` / `json` / `xml.etree` for manifests

**Service**
- FastAPI + Uvicorn

**Structural parsing**
- `tree-sitter` + `tree-sitter-javascript`

**Dev**
- `pytest`, `httpx` (API tests), `ruff` (line length 100, target `py312`)

---

## Project Structure

```
rea-Reverse-Engineering-Agent/
│
├── rea/                              # Python package
│   ├── __init__.py                   # Version
│   ├── analyzer.py                   # analyze_repository() — builds the report
│   ├── api.py                        # FastAPI app: /health, /analyze
│   ├── cli.py                        # `rea analyze` entry point
│   ├── config.py                     # ScanConfig: size cap, file cap, ignored dirs
│   ├── detectors.py                  # Extension → language, manifest filenames
│   ├── imports.py                    # Import extraction per language
│   ├── manifests.py                  # Manifest + dependency parsers
│   ├── scanner.py                    # Safe repository walker
│   ├── schemas.py                    # Pydantic request/response models
│   ├── parsers/
│   │   └── javascript.py             # tree-sitter: functions, classes, components, hooks
│   └── structural/
│       ├── controllers.py            # Express controller export extraction
│       ├── routes.py                 # Express route + mount + controller resolution
│       └── schemas.py                # Mongoose model/schema extraction
│
├── tests/
│   ├── test_analyzer.py              # End-to-end inventory on a synthetic project
│   ├── test_api.py                   # /health, /analyze, 404 on missing path
│   ├── test_javascript_parser.py     # Functions, classes, React components, syntax errors
│   ├── test_express_routes.py        # Mounts, full paths, middleware, controller resolution
│   └── test_mongoose_schemas.py      # Fields, refs, array types, options
│
├── pyproject.toml                    # Dependencies, `rea` script, pytest + ruff config
├── .gitignore
└── README.md
```

---

## Run Locally

**Step 1 — Clone and install**

```bash
git clone https://github.com/ria0304/rea-Reverse-Engineering-Agent.git
cd rea-Reverse-Engineering-Agent

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -e ".[dev]"
```

No API keys, no environment variables, no database.

**Step 2 — Analyse a repository (CLI)**

```bash
rea analyze /path/to/repository
rea analyze /path/to/repository --output report.json
rea analyze /path/to/repository --max-file-mb 5
```

**Step 3 — Or start the API**

```bash
uvicorn rea.api:app --reload --host 127.0.0.1 --port 8000
```

```bash
curl -X POST http://127.0.0.1:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{"path": "/absolute/path/to/repository", "max_file_mb": 2}'
```

Interactive docs: `http://127.0.0.1:8000/docs`

> **Security:** the API reads **any local path the server process can access**. Keep it bound to `127.0.0.1`. Do not expose it publicly without authentication and a path allow-list.

---

## Verify It's Working

```bash
curl http://127.0.0.1:8000/health
# {"status":"ok","service":"rea","phase":1}
```

**Run the tests**

```bash
pytest
```

16 tests, no network, no external services. Verified passing on Python 3.12.

Quick self-check — REA analysing itself:

```bash
rea analyze . | head -40
```

---

## Common Issues

| Problem | Fix |
|---|---|
| `rea: command not found` | Activate the venv, and run `pip install -e ".[dev]"` from the repo root |
| `requires-python` / install error | REA needs Python 3.12+ |
| API returns `404` | The path doesn't exist **on the machine running the server** |
| API returns `403` | The server process lacks read permission on that path |
| API returns `400` | The path is a file, not a directory — or another `OSError` (message included) |
| API returns `422` | `max_file_mb` must be 1–20 and `path` must be non-empty |
| Files missing from `imports` | Check `warnings` — the file may be oversized, non-UTF-8, or in a skipped directory |
| `analyze_express_routes` raises `FileNotFoundError` | The project must have `Backend/index.js` — see Known Limitations |

---

## Configuration

There are no environment variables. Limits live in `rea/config.py`:

| Setting | Default | Where to change |
|---|---|---|
| Max file size read | 2 MB | `--max-file-mb` (CLI) / `max_file_mb` (API, 1–20) |
| Max files scanned | 20,000 | `ScanConfig.max_files` |
| Ignored directories | see [What REA Reads](#what-rea-reads) | `ScanConfig.ignored_dirs` |

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Service status and current phase |
| `POST` | `/analyze` | Analyse a local directory; returns the full report. Body: `{"path": str, "max_file_mb": int = 2}` |
| `GET` | `/docs` | Interactive OpenAPI UI |

Error mapping: `FileNotFoundError → 404`, `PermissionError → 403`, `ValueError / OSError → 400`.

---

## Safety Model

- No target code is executed.
- The analyser makes no network requests.
- Symlinks are not followed.
- File-size, file-count and directory exclusions bound resource use.
- Reports can contain absolute local paths and module names — treat them as potentially sensitive.

---

## Known Limitations

- **Imports are discovered references, not a dependency graph.** Python uses the real `ast` module; JS/TS, Java/Kotlin, Go and Rust use regular expressions. Dynamic imports, aliased paths and generated code will be missed or mis-read.
- **Go import matching can over-match.** The pattern accepts any line that is only a quoted string, not just lines inside an `import (...)` block.
- **No import extraction for C/C++, Ruby, PHP, C#, Swift or Scala.** Files are inventoried and classified by language, nothing more.
- **`go.mod`, `Cargo.toml` and friends are parsed shallowly.** Replace directives, workspaces, indirect markers and feature flags are not modelled.
- **pip `version` is the full requirement string.** For `fastapi>=0.115,<1.0` the `version` field holds that whole string, not a normalised version.
- **Only 6 manifest types are parsed.** `Pipfile`, `Gemfile`, `composer.json`, Gradle files and lockfiles are flagged but not read.
- **The structural layer is not part of `/analyze` or the CLI.** It's importable code with tests, not a user-facing feature yet.
- **The Express and Mongoose extractors are convention-bound.** They require:
  - a top-level **`Backend/`** directory (case-sensitive on Linux/macOS), with `index.js`, `Routes/`, `Controller/` and `Models/`
  - route files named `<name>.route.js`, mounted in `Backend/index.js` as `app.use('/prefix', <name>Router)`
  - routes registered on an object literally called `router`
  - middleware imported from a module path containing `Middleware`
  - controllers as named `export const` arrow/function expressions in `Controller/*.js` (not recursive, not `function` declarations)
  - Anything else is reported as unresolved or simply not found.
- **JavaScript only.** No TypeScript grammar is installed, so `.ts` / `.tsx` are not structurally parsed.
- **Truncation is silent in the data, loud in the warnings.** If the 20,000-file cap is hit, the report is partial and says so only in `warnings`.
- **No authentication on the API.** By design for local use only.

---

## Phase Roadmap

| Phase | Scope | Status |
|---|---|---|
| 1 | Core inventory — safe scan, classification, manifests, dependencies, imports, JSON report | ✅ Shipped |
| 2 | Structural analysis — AST/tree-sitter symbols, routes, schemas, module relationships | 🚧 JS extractors built; not wired into the report; no other languages |
| 3 | Behaviour analysis — opt-in sandboxed execution, logs, runtime traces | 🗺️ Planned |
| 4 | AI investigator — evidence retrieval, investigation plans, grounded explanations | 🗺️ Planned |
| 5 | Visual interface — project explorer, dependency graph, investigation workspace | 🗺️ Planned |

---

## Future Scope

| Feature | Why |
|---|---|
| Wire structural extractors into `analyze_repository` | Make routes, models and components part of the one report |
| Convention-free Express/Mongoose detection | Remove the `Backend/…` layout assumption |
| TypeScript grammar | Most modern JS projects are TS |
| Tree-sitter for Python, Go, Java | Replace regex imports with real parsing |
| Parse `Pipfile`, `Gemfile`, `composer.json`, Gradle | Close the "flagged but not read" gap |
| Module-level dependency graph | Turn import references into resolved edges |
| Path allow-list + auth for the API | Required before any non-local deployment |
