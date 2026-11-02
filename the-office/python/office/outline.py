"""Goal outlines: objectives → sub-objectives → … as an indented text format (2 spaces per level)."""


def parse(text: str) -> list:
    root = []
    stack = [(-1, root)]
    for line in text.splitlines():
        if not line.strip():
            continue
        depth = (len(line) - len(line.lstrip(" "))) // 2
        title = line.strip().lstrip("-* ").strip()
        while len(stack) > 1 and stack[-1][0] >= depth:
            stack.pop()
        node = {"title": title, "children": []}
        stack[-1][1].append(node)
        stack.append((depth, node["children"]))

    def number(nodes, prefix=""):
        for i, n in enumerate(nodes, 1):
            n["id"] = f"{prefix}{i}" if not prefix else f"{prefix}.{i}"
            number(n["children"], n["id"])
    number(root)
    return root


def dump(tree: list, depth: int = 0) -> str:
    out = []
    for n in tree:
        out.append("  " * depth + n["title"])
        if n["children"]:
            out.append(dump(n["children"], depth + 1))
    return "\n".join(out)


def leaves(tree: list) -> list:
    out = []
    for n in tree:
        out.extend(leaves(n["children"]) if n["children"] else [n["id"]])
    return out


def status(node: dict, leaf_status: dict) -> str:
    if not node["children"]:
        return leaf_status.get(node["id"], "planned")
    s = [status(c, leaf_status) for c in node["children"]]
    if all(x == "done" for x in s):
        return "done"
    return "active" if any(x != "planned" for x in s) else "planned"


def start(tree: list) -> dict:
    ids = leaves(tree)
    return {i: ("active" if n == 0 else "planned") for n, i in enumerate(ids)}


def advance(tree: list, leaf_status: dict) -> dict:
    """Mark the active leaf done and activate the next planned one."""
    ls = dict(leaf_status)
    ids = leaves(tree)
    for i in ids:
        if ls.get(i) == "active":
            ls[i] = "done"
            break
    for i in ids:
        if ls.get(i, "planned") == "planned":
            ls[i] = "active"
            break
    return ls


def find(tree: list, node_id: str):
    for n in tree:
        if n["id"] == node_id:
            return n
        hit = find(n["children"], node_id)
        if hit:
            return hit
    return None
