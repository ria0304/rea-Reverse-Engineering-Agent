from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import tree_sitter_javascript
from tree_sitter import Language, Parser


JS_LANGUAGE = Language(tree_sitter_javascript.language())
SUPPORTED_EXTENSIONS = {".js", ".jsx", ".mjs", ".cjs"}

_parser = Parser(JS_LANGUAGE)


def _walk(node):
    """Yield a syntax-tree node and all its descendants."""
    yield node
    for child in node.children:
        yield from _walk(child)


def _text(node, source: bytes) -> str:
    return source[node.start_byte:node.end_byte].decode("utf-8", errors="replace")


def _name_for_node(node, source: bytes) -> str | None:
    """Find the declared name associated with a function or class node."""
    if node.type in {"function_declaration", "generator_function_declaration",
                     "class_declaration"}:
        name_node = node.child_by_field_name("name")
        return _text(name_node, source) if name_node else None

    if node.type == "method_definition":
        name_node = node.child_by_field_name("name")
        return _text(name_node, source) if name_node else None

    if node.type == "variable_declarator":
        name_node = node.child_by_field_name("name")
        return _text(name_node, source) if name_node else None

    return None


def _contains_type(node, types: set[str]) -> bool:
    return any(descendant.type in types for descendant in _walk(node))


def _hook_calls(node, source: bytes) -> list[dict[str, Any]]:
    hooks = []
    seen = set()

    for descendant in _walk(node):
        if descendant.type != "call_expression":
            continue

        function = descendant.child_by_field_name("function")
        if function is None or function.type != "identifier":
            continue

        name = _text(function, source)
        if re.fullmatch(r"use[A-Z0-9][A-Za-z0-9]*", name):
            key = (name, descendant.start_point.row + 1)
            if key not in seen:
                seen.add(key)
                hooks.append({
                    "name": name,
                    "line": descendant.start_point.row + 1,
                })

    return hooks


def _is_exported(node) -> bool:
    parent = node.parent
    while parent is not None:
        if parent.type == "export_statement":
            return True
        if parent.type in {"program", "statement_block"}:
            break
        parent = parent.parent
    return False


def _function_records(root, source: bytes, file_path: str) -> list[dict[str, Any]]:
    records = []

    function_types = {
        "function_declaration",
        "generator_function_declaration",
        "method_definition",
    }

    for node in _walk(root):
        name = None
        kind = None
        body = None

        if node.type in function_types:
            name = _name_for_node(node, source)
            kind = "method" if node.type == "method_definition" else "function"
            body = node.child_by_field_name("body")

        elif node.type == "variable_declarator":
            value = node.child_by_field_name("value")
            if value is not None and value.type in {
                "arrow_function", "function_expression", "generator_function",
            }:
                name = _name_for_node(node, source)
                kind = "arrow_function" if value.type == "arrow_function" else "function"
                body = value

        if not name:
            continue

        is_component = (
            bool(re.fullmatch(r"[A-Z][A-Za-z0-9]*", name))
            and body is not None
            and _contains_type(body, {"jsx_element", "jsx_self_closing_element"})
        )

        records.append({
            "name": name,
            "kind": kind,
            "file": file_path,
            "line": node.start_point.row + 1,
            "end_line": node.end_point.row + 1,
            "exported": _is_exported(node),
            "is_react_component": is_component,
            "hooks": _hook_calls(body, source) if body is not None else [],
        })

    return records


def _class_records(root, source: bytes, file_path: str) -> list[dict[str, Any]]:
    records = []

    for node in _walk(root):
        if node.type not in {"class_declaration", "class"}:
            continue

        name = _name_for_node(node, source)
        if not name:
            continue

        methods = []
        for child in _walk(node):
            if child.type != "method_definition":
                continue
            method_name = _name_for_node(child, source)
            if method_name:
                methods.append({
                    "name": method_name,
                    "line": child.start_point.row + 1,
                    "end_line": child.end_point.row + 1,
                })

        records.append({
            "name": name,
            "file": file_path,
            "line": node.start_point.row + 1,
            "end_line": node.end_point.row + 1,
            "exported": _is_exported(node),
            "methods": methods,
        })

    return records


def parse_javascript(source: str, file_path: str = "<memory>") -> dict[str, Any]:
    """Parse JavaScript/JSX source and extract structural symbols."""
    source_bytes = source.encode("utf-8")
    tree = _parser.parse(source_bytes)
    root = tree.root_node

    functions = _function_records(root, source_bytes, file_path)
    classes = _class_records(root, source_bytes, file_path)

    errors = []
    for node in _walk(root):
        if node.type == "ERROR" or node.is_missing:
            errors.append({
                "file": file_path,
                "line": node.start_point.row + 1,
                "column": node.start_point.column + 1,
                "type": "syntax_error" if node.type == "ERROR" else "missing_syntax",
            })

    return {
        "file": file_path,
        "functions": functions,
        "classes": classes,
        "components": [
            item for item in functions if item["is_react_component"]
        ],
        "syntax_errors": errors,
        "summary": {
            "function_count": len(functions),
            "class_count": len(classes),
            "component_count": sum(
                item["is_react_component"] for item in functions
            ),
            "syntax_error_count": len(errors),
        },
    }


def parse_javascript_file(path: str | Path, root: str | Path | None = None) -> dict[str, Any]:
    """Parse one JavaScript file and report its path relative to root when supplied."""
    path = Path(path)
    display_path = str(path.relative_to(root)) if root else str(path)

    try:
        source = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        return {
            "file": display_path,
            "functions": [],
            "classes": [],
            "components": [],
            "syntax_errors": [],
            "warnings": [f"Could not read file: {exc}"],
            "summary": {
                "function_count": 0,
                "class_count": 0,
                "component_count": 0,
                "syntax_error_count": 0,
            },
        }

    result = parse_javascript(source, display_path)
    result["warnings"] = []
    return result
