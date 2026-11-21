"""Template library on disk: data/templates/<agent>/<folder>/<template>.json
One folder per agent type, any number of sub-folders. Plugins can add more roots (plugins/<id>/templates/).
Plain JSON so humans and models can edit it."""
import json
import re

from . import config

EXTRA_ROOTS: list = []   # filled by the plugin manager


def roots() -> list:
    return [config.TEMPLATES] + list(EXTRA_ROOTS)


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "untitled"


def _files(pattern: str):
    for r in roots():
        if r.exists():
            for f in sorted(r.glob(pattern)):
                yield r, f


def tree() -> dict:
    """{agent: {folder_name: [ {path, name, description} ]}}"""
    out = {}
    for root, f in _files("*/*/*.json"):
        t = json.loads(f.read_text(encoding="utf-8"))
        prefix = "" if root == config.TEMPLATES else f"@{root.parent.name}/"
        out.setdefault(f.parts[-3], {}).setdefault(t.get("folder", f.parts[-2]), []).append(
            {"path": prefix + str(f.relative_to(root)), "name": t.get("name"), "description": t.get("description", "")})
    return out


def _path(path: str):
    if path.startswith("@"):
        pid, rest = path[1:].split("/", 1)
        for r in EXTRA_ROOTS:
            if r.parent.name == pid:
                return r / rest
        raise FileNotFoundError(path)
    return config.TEMPLATES / path


def load(path: str) -> dict:
    return json.loads(_path(path).read_text(encoding="utf-8"))


def save(t: dict) -> str:
    """t needs at least: agent, folder, name. Saved under data/templates. Returns the relative path."""
    rel = f"{t['agent']}/{slug(t['folder'])}/{slug(t['name'])}.json"
    f = config.TEMPLATES / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(t, indent=2))
    return rel


def delete(path: str) -> None:
    _path(path).unlink(missing_ok=True)


def find(agent: str, **match) -> list:
    out = []
    for _, f in _files(f"{agent}/*/*.json"):
        t = json.loads(f.read_text(encoding="utf-8"))
        if all(t.get(k) == v for k, v in match.items()):
            out.append(t)
    return out


def fill(text: str, values: dict) -> str:
    """Replace {placeholders}; unknown ones are left as-is."""
    return re.sub(r"\{(\w+)\}", lambda m: str(values.get(m.group(1), m.group(0))), text or "")
