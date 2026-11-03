from pathlib import Path
from typing import Any

from tree_sitter import Language, Parser
import tree_sitter_javascript


JS_LANGUAGE = Language(tree_sitter_javascript.language())


def _walk(node: Any):
    yield node
    for child in node.children:
        yield from _walk(child)


def _text(node: Any, source: bytes) -> str:
    return source[node.start_byte:node.end_byte].decode("utf-8").strip()


def extract_controller_exports(
    controller_root: str | Path,
    project_root: str | Path | None = None,
) -> dict[str, dict]:
    """Extract named controller exports and their source locations."""
    root = Path(controller_root).resolve()
    project = (
        Path(project_root).resolve()
        if project_root is not None
        else root.parent.parent
    )

    parser = Parser(JS_LANGUAGE)
    exports = {}

    if not root.exists():
        return exports

    for path in sorted(root.glob("*.js")):
        source = path.read_bytes()
        tree = parser.parse(source)

        try:
            relative_file = path.relative_to(project).as_posix()
        except ValueError:
            relative_file = path.relative_to(root.parent.parent).as_posix()

        for node in _walk(tree.root_node):
            if node.type != "export_statement":
                continue

            declaration = node.child_by_field_name("declaration")

            if declaration is None or declaration.type != "lexical_declaration":
                continue

            for declarator in declaration.named_children:
                if declarator.type != "variable_declarator":
                    continue

                name_node = declarator.child_by_field_name("name")
                value_node = declarator.child_by_field_name("value")

                if name_node is None or value_node is None:
                    continue

                if value_node.type not in {
                    "arrow_function",
                    "function_expression",
                    "function",
                    "generator_function",
                }:
                    continue

                name = _text(name_node, source)

                exports[name] = {
                    "controller_export": name,
                    "controller_file": relative_file,
                    "controller_line": node.start_point.row + 1,
                    "controller_resolved": True,
                }

    return exports
