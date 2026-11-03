import ast
import re
from pathlib import PurePosixPath

JS_IMPORT = re.compile(
    r"""(?:import\s+(?:[^;]*?\s+from\s+)?|export\s+[^;]*?\s+from\s+)['"]([^'"]+)['"]"""
)
JS_REQUIRE = re.compile(r"""require\(\s*['"]([^'"]+)['"]\s*\)""")
JAVA_IMPORT = re.compile(r"^\s*import\s+(?:static\s+)?([\w.*]+)\s*;", re.M)
GO_IMPORT = re.compile(r'^\s*"([^"]+)"\s*$', re.M)
RUST_USE = re.compile(r"^\s*use\s+([\w:]+)", re.M)

def extract_imports(contents: dict[str, str]):
    results = []
    for path, text in contents.items():
        suffix = PurePosixPath(path).suffix.lower()
        try:
            if suffix in {".py", ".pyi"}:
                tree = ast.parse(text)
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            results.append({"file": path, "imported": alias.name, "line": node.lineno, "kind": "python-import"})
                    elif isinstance(node, ast.ImportFrom):
                        module = "." * node.level + (node.module or "")
                        results.append({"file": path, "imported": module, "line": node.lineno, "kind": "python-from"})
            elif suffix in {".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx"}:
                for pattern, kind in ((JS_IMPORT, "js-import"), (JS_REQUIRE, "commonjs-require")):
                    for match in pattern.finditer(text):
                        line = text.count("\n", 0, match.start()) + 1
                        results.append({"file": path, "imported": match.group(1), "line": line, "kind": kind})
            elif suffix in {".java", ".kt", ".kts"}:
                for match in JAVA_IMPORT.finditer(text):
                    results.append({"file": path, "imported": match.group(1), "line": text.count("\n", 0, match.start()) + 1, "kind": "jvm-import"})
            elif suffix == ".go":
                for match in GO_IMPORT.finditer(text):
                    results.append({"file": path, "imported": match.group(1), "line": text.count("\n", 0, match.start()) + 1, "kind": "go-import"})
            elif suffix == ".rs":
                for match in RUST_USE.finditer(text):
                    results.append({"file": path, "imported": match.group(1), "line": text.count("\n", 0, match.start()) + 1, "kind": "rust-use"})
        except (SyntaxError, ValueError):
            # A partially edited or generated source file should not abort the scan.
            continue
    return results
