from pathlib import Path
from typing import Any

import tree_sitter_javascript
from tree_sitter import Language, Parser

JS_LANGUAGE = Language(tree_sitter_javascript.language())


def _walk(node: Any):
    yield node
    for child in node.children:
        yield from _walk(child)


def _text(node: Any, source: bytes) -> str:
    return source[node.start_byte:node.end_byte].decode("utf-8").strip()


def _property_map(node: Any, source: bytes) -> dict:
    properties = {}

    if node is None or node.type != "object":
        return properties

    for child in node.named_children:
        if child.type != "pair":
            continue

        key = child.child_by_field_name("key")
        value = child.child_by_field_name("value")

        if key is None or value is None:
            continue

        key_name = _text(key, source).strip("'\"")
        properties[key_name] = value

    return properties


def _literal(node: Any, source: bytes):
    if node is None:
        return None

    value = _text(node, source)

    if node.type == "string":
        return value[1:-1]

    if value == "true":
        return True

    if value == "false":
        return False

    if value == "null":
        return None

    if node.type == "number":
        try:
            return int(value) if "." not in value else float(value)
        except ValueError:
            return value

    return value


def _field_type(node: Any, source: bytes) -> str:
    value = _text(node, source)

    if node.type == "array":
        elements = node.named_children
        inner = _field_type(elements[0], source) if elements else "Unknown"
        return f"Array[{inner}]"

    if value == "Schema.Types.ObjectId":
        return "ObjectId"

    return value


def _extract_fields(fields_node: Any, source: bytes) -> dict:
    fields = {}

    for child in fields_node.named_children:
        if child.type != "pair":
            continue

        key_node = child.child_by_field_name("key")
        value_node = child.child_by_field_name("value")

        if key_node is None or value_node is None:
            continue

        field_name = _text(key_node, source).strip("'\"")

        if value_node.type == "object":
            properties = _property_map(value_node, source)

            field_type = properties.get("type")
            ref = properties.get("ref")

            fields[field_name] = {
                "type": _field_type(field_type, source)
                if field_type is not None else "Mixed",
                "required": _literal(properties.get("required"), source),
                "unique": _literal(properties.get("unique"), source),
                "default": _literal(properties.get("default"), source),
                "enum": (
                    [
                        _literal(item, source)
                        for item in properties["enum"].named_children
                    ]
                    if properties.get("enum") is not None
                    and properties["enum"].type == "array"
                    else None
                ),
                "ref": _literal(ref, source),
            }
        else:
            fields[field_name] = {
                "type": _field_type(value_node, source),
                "required": None,
                "unique": None,
                "default": None,
                "enum": None,
                "ref": None,
            }

    return fields


def _extract_schema_options(options_node: Any, source: bytes) -> dict:
    properties = _property_map(options_node, source)

    return {
        key: _literal(value, source)
        for key, value in properties.items()
    }


def extract_mongoose_models(project_root: str | Path) -> dict:
    """Extract Mongoose model schemas using Tree-sitter."""
    root = Path(project_root).resolve()
    model_root = root / "Backend" / "Models"

    if not model_root.exists():
        raise FileNotFoundError(f"Models directory not found: {model_root}")

    parser = Parser(JS_LANGUAGE)
    models = []

    for path in sorted(model_root.glob("*.js")):
        source = path.read_bytes()
        tree = parser.parse(source)
        schema_variables = {}

        for node in _walk(tree.root_node):
            if node.type != "variable_declarator":
                continue

            name_node = node.child_by_field_name("name")
            value_node = node.child_by_field_name("value")

            if (
                name_node is None
                or value_node is None
                or value_node.type != "new_expression"
            ):
                continue

            constructor = value_node.child_by_field_name("constructor")
            arguments = value_node.child_by_field_name("arguments")

            if (
                constructor is None
                or _text(constructor, source).split(".")[-1] != "Schema"
                or arguments is None
            ):
                continue

            args = arguments.named_children

            if not args or args[0].type != "object":
                continue

            schema_name = _text(name_node, source)
            schema_variables[schema_name] = {
                "fields": _extract_fields(args[0], source),
                "options": (
                    _extract_schema_options(args[1], source)
                    if len(args) > 1 and args[1].type == "object"
                    else {}
                ),
                "line": node.start_point.row + 1,
            }

        for node in _walk(tree.root_node):
            if node.type != "call_expression":
                continue

            function = node.child_by_field_name("function")
            arguments = node.child_by_field_name("arguments")

            if (
                function is None
                or arguments is None
                or _text(function, source) != "mongoose.model"
            ):
                continue

            args = arguments.named_children

            if len(args) < 2:
                continue

            model_name = _literal(args[0], source)
            schema_variable = _text(args[1], source)

            schema = schema_variables.get(schema_variable)

            if schema is None:
                continue

            models.append({
                "model": model_name,
                "schema_variable": schema_variable,
                "file": path.relative_to(root).as_posix(),
                "line": node.start_point.row + 1,
                "fields": schema["fields"],
                "options": schema["options"],
                "schema_line": schema["line"],
            })

    return {
        "total_models": len(models),
        "models": models,
    }
