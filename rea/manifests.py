import json
import re
import tomllib
import xml.etree.ElementTree as ET
from pathlib import PurePosixPath

def _add(output, manifest, manager, name, version=None, dep_type="runtime"):
    if not name:
        return
    output.append({
        "manifest": manifest,
        "manager": manager,
        "name": str(name),
        "version": str(version) if version is not None else None,
        "dependency_type": dep_type,
    })

def parse_manifests(contents: dict[str, str]):
    manifests, dependencies, warnings = [], [], []

    for path, text in contents.items():
        name = PurePosixPath(path).name
        try:
            if name == "package.json":
                data = json.loads(text)
                manifests.append({"path": path, "type": "npm", "name": data.get("name")})
                for section, dep_type in (
                    ("dependencies", "runtime"),
                    ("devDependencies", "development"),
                    ("peerDependencies", "peer"),
                    ("optionalDependencies", "optional"),
                ):
                    for dep, version in (data.get(section) or {}).items():
                        _add(dependencies, path, "npm", dep, version, dep_type)

            elif name == "pyproject.toml":
                data = tomllib.loads(text)
                project = data.get("project", {})
                manifests.append({"path": path, "type": "pyproject.toml", "name": project.get("name")})
                for item in project.get("dependencies", []):
                    dep = re.split(r"[<>=!~;\[]", item, maxsplit=1)[0].strip()
                    _add(dependencies, path, "pip", dep, item, "runtime")
                optional = project.get("optional-dependencies", {})
                for group, items in optional.items():
                    for item in items:
                        dep = re.split(r"[<>=!~;\[]", item, maxsplit=1)[0].strip()
                        _add(dependencies, path, "pip", dep, item, f"optional:{group}")

            elif name.startswith("requirements") and name.endswith(".txt"):
                manifests.append({"path": path, "type": "requirements.txt", "name": None})
                for line in text.splitlines():
                    line = line.strip()
                    if not line or line.startswith("#") or line.startswith(("-", "http:", "https:")):
                        continue
                    dep = re.split(r"[<>=!~;\[]", line, maxsplit=1)[0].strip()
                    _add(dependencies, path, "pip", dep, line, "runtime")

            elif name == "Cargo.toml":
                data = tomllib.loads(text)
                manifests.append({"path": path, "type": "cargo", "name": data.get("package", {}).get("name")})
                for section, dep_type in (("dependencies", "runtime"), ("dev-dependencies", "development"), ("build-dependencies", "build")):
                    for dep, value in data.get(section, {}).items():
                        version = value.get("version") if isinstance(value, dict) else value
                        _add(dependencies, path, "cargo", dep, version, dep_type)

            elif name == "go.mod":
                manifests.append({"path": path, "type": "go.mod", "name": None})
                in_block = False
                for line in text.splitlines():
                    stripped = line.strip()
                    if stripped.startswith("module "):
                        manifests[-1]["name"] = stripped.split(maxsplit=1)[1]
                    if stripped.startswith("require ("):
                        in_block = True
                        continue
                    if in_block and stripped == ")":
                        in_block = False
                        continue
                    if stripped.startswith("require "):
                        parts = stripped.split()
                        if len(parts) >= 3:
                            _add(dependencies, path, "go", parts[1], parts[2])
                    elif in_block and stripped and not stripped.startswith("//"):
                        parts = stripped.split()
                        if len(parts) >= 2:
                            _add(dependencies, path, "go", parts[0], parts[1])

            elif name == "pom.xml":
                root = ET.fromstring(text)
                ns_uri = root.tag.split("}")[0].lstrip("{") if "}" in root.tag else ""
                ns = {"m": ns_uri} if ns_uri else {}
                def find_text(parent, tag):
                    node = parent.find(f"m:{tag}", ns) if ns else parent.find(tag)
                    return node.text.strip() if node is not None and node.text else None
                group = find_text(root, "groupId")
                artifact = find_text(root, "artifactId")
                manifests.append({"path": path, "type": "maven", "name": artifact})
                deps_node = root.find("m:dependencies", ns) if ns else root.find("dependencies")
                if deps_node is not None:
                    for dep in list(deps_node):
                        group_id = find_text(dep, "groupId")
                        artifact_id = find_text(dep, "artifactId")
                        version = find_text(dep, "version")
                        if group_id and artifact_id:
                            _add(dependencies, path, "maven", f"{group_id}:{artifact_id}", version)
        except Exception as exc:
            warnings.append(f"Could not parse manifest {path}: {type(exc).__name__}: {exc}")

    return manifests, dependencies, warnings
