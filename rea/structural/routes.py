from pathlib import Path
from rea.structural.controllers import extract_controller_exports
from typing import Any

import tree_sitter_javascript
from tree_sitter import Language, Parser


JS_LANGUAGE = Language(tree_sitter_javascript.language())


def _text(node: Any, source: bytes) -> str:
    return source[node.start_byte:node.end_byte].decode("utf-8").strip()


def _walk(node: Any):
    yield node
    for child in node.children:
        yield from _walk(child)


def _call_parts(node: Any, source: bytes):
    """Return the function expression and arguments of a call."""
    if node.type != "call_expression":
        return None, []

    function = node.child_by_field_name("function")
    arguments = node.child_by_field_name("arguments")

    if function is None or arguments is None:
        return None, []

    args = [
        child for child in arguments.named_children
        if child.type not in {"comment"}
    ]

    return function, args


def _imports(root: Any, source: bytes) -> dict[str, str]:
    """Map imported local identifiers to their source modules."""
    result = {}

    for node in _walk(root):
        if node.type != "import_statement":
            continue

        module_node = node.child_by_field_name("source")
        if module_node is None:
            continue

        module = _text(module_node, source).strip("'\"")

        for child in _walk(node):
            if child.type == "import_specifier":
                name = child.child_by_field_name("name")
                alias = child.child_by_field_name("alias")
                if name is not None:
                    local_name = _text(alias, source) if alias else _text(name, source)
                    result[local_name] = module

            elif child.type == "identifier":
                parent = child.parent
                if parent and parent.type == "import_clause":
                    result[_text(child, source)] = module

    return result


def _join_paths(prefix: str, route: str) -> str:
    combined = f"{prefix.rstrip('/')}/{route.lstrip('/')}"
    return combined or "/"


def _route_registrations(root: Any, source: bytes, file_path: str):
    routes = []

    for node in _walk(root):
        if node.type != "call_expression":
            continue

        function, args = _call_parts(node, source)

        if function is None or function.type != "member_expression":
            continue

        object_node = function.child_by_field_name("object")
        property_node = function.child_by_field_name("property")

        if object_node is None or property_node is None:
            continue

        if _text(object_node, source) != "router":
            continue

        method = _text(property_node, source).lower()

        if method not in {
            "get", "post", "put", "patch", "delete",
            "options", "head", "all",
        }:
            continue

        if len(args) < 2 or args[0].type not in {"string", "template_string"}:
            continue

        route_path = _text(args[0], source).strip("'\"`")

        handlers = [_text(arg, source) for arg in args[1:]]

        routes.append({
            "method": method.upper(),
            "path": route_path,
            "handlers": handlers,
            "file": file_path,
            "line": node.start_point.row + 1,
        })

    return routes


def _router_mounts(root: Any, source: bytes):
    mounts = {}

    for node in _walk(root):
        if node.type != "call_expression":
            continue

        function, args = _call_parts(node, source)

        if function is None or _text(function, source) != "app.use":
            continue

        if len(args) < 2:
            continue

        if args[0].type not in {"string", "template_string"}:
            continue

        prefix = _text(args[0], source).strip("'\"`")
        router_name = _text(args[1], source)

        mounts[router_name] = prefix

    return mounts


def analyze_express_routes(project_root: str | Path) -> dict:
    """Statically extract Express route registrations and mounted paths."""
    root_path = Path(project_root).resolve()
    backend = root_path / "Backend"

    if not backend.exists():
        raise FileNotFoundError(f"Backend directory not found: {backend}")

    entry_path = backend / "index.js"

    if not entry_path.exists():
        raise FileNotFoundError(f"Express entrypoint not found: {entry_path}")

    parser = Parser(JS_LANGUAGE)

    entry_source = entry_path.read_bytes()
    entry_tree = parser.parse(entry_source)
    mounts = _router_mounts(entry_tree.root_node, entry_source)

    controller_exports = extract_controller_exports(backend / "Controller")

    results = []

    for route_file in sorted((backend / "Routes").glob("*.js")):
        source = route_file.read_bytes()
        tree = parser.parse(source)

        imports = _imports(tree.root_node, source)

        relative_file = route_file.relative_to(root_path).as_posix()
        registrations = _route_registrations(
            tree.root_node, source, relative_file
        )

        router_name = route_file.name.replace(".route.js", "Router")
        prefix = mounts.get(router_name)

        for route in registrations:
            route["full_path"] = (
                _join_paths(prefix, route["path"])
                if prefix is not None
                else None
            )

            route["middleware"] = [
                handler for handler in route["handlers"]
                if handler in imports
                and "Middleware" in imports[handler]
            ]

            route["controllers"] = [
                handler for handler in route["handlers"]
                if handler not in route["middleware"]
            ]

            route["controller_modules"] = {
                handler: imports[handler]
                for handler in route["controllers"]
                if handler in imports
            }

            resolved_controllers = []
            unresolved_controllers = []

            for handler in route["controllers"]:
                module_path = imports.get(handler)
                export = controller_exports.get(handler)

                if module_path is None or export is None:
                    unresolved_controllers.append(handler)
                    continue

                controller_path = (
                    route_file.parent / module_path
                ).resolve()

                try:
                    relative_controller_path = (
                        controller_path.relative_to(root_path).as_posix()
                    )
                except ValueError:
                    unresolved_controllers.append(handler)
                    continue

                if (
                    relative_controller_path != export["controller_file"]
                    or not controller_path.is_file()
                ):
                    unresolved_controllers.append(handler)
                    continue

                resolved_controllers.append({
                    "handler": handler,
                    **export,
                })

            route["resolved_controllers"] = resolved_controllers
            route["unresolved_controllers"] = unresolved_controllers
            route["router_prefix"] = prefix
            results.append(route)

    return {
        "entrypoint": entry_path.relative_to(root_path).as_posix(),
        "router_mounts": mounts,
        "total_routes": len(results),
        "routes": results,
    }
