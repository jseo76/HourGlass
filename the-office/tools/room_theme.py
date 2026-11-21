#!/usr/bin/env python3
"""Build a themed room page from the master design.

The Office.html is the master design: one bundled app with a hard-coded green
palette. Every room (office1, office2, cockpit, counsel, lobby) is the same
layout in a different colour, so this script remaps the theme greens and leaves
the semantic accents alone -- a red "LIMIT REACHED" must stay red in every room
or the alarms stop reading as alarms.

Usage:
    python tools/room_theme.py --list
    python tools/room_theme.py --to office1 --palette slate
    python tools/room_theme.py --to office2 --palette plum --src "The Office.html"

The bundler escapes every "</" as "<\\u002F" inside the template JSON. json.dumps
does not, so that substitution is applied before writing or the page breaks.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML_DIR = ROOT / "html"
MASTER = "The Office.html"

# ---------------------------------------------------------------------------
# Palettes
#
# Keys are the roles the master uses. bg/panel/panel2/panel3/line/line2 are
# surfaces, text/dim/dim2 are foreground, accent/accent2 are the highlight pair,
# glow is the brightest tone on active elements.
#
# Only these roles are remapped. Semantic colours are excluded -- see SEMANTIC.
# ---------------------------------------------------------------------------
PALETTES: dict[str, dict[str, str]] = {
    # master: the current green
    "green": {
        "bg": "#08100a", "panel": "#0c1911", "panel2": "#0e1e13", "panel3": "#102116",
        "line": "#162e1e", "line2": "#13281a",
        "text": "#d2ffc8", "dim": "#43ea43", "dim2": "#17cc17",
        "accent": "#39ff14", "accent2": "#37e937", "glow": "#00e05a",
        "soft": "#7ff17f", "soft2": "#d1fad1", "edge": "#09130d",
    },
    # office1: chrome extensions / workspace add-ons -- cool, product-y
    "slate": {
        "bg": "#070b10", "panel": "#0b1219", "panel2": "#0d1620", "panel3": "#0f1a26",
        "line": "#16283a", "line2": "#132335",
        "text": "#cfe6ff", "dim": "#4aa8ff", "dim2": "#2b86e0",
        "accent": "#3ec6ff", "accent2": "#38b6f0", "glow": "#00b4f0",
        "soft": "#8fd4ff", "soft2": "#d6ecff", "edge": "#081019",
    },
    # office2: legal sales + skincare -- warm, commercial
    "plum": {
        "bg": "#100710", "panel": "#160b16", "panel2": "#1b0e1e", "panel3": "#201126",
        "line": "#33193a", "line2": "#2b1531",
        "text": "#f2d9ff", "dim": "#c46bff", "dim2": "#9d4ad6",
        "accent": "#d84fff", "accent2": "#c847ec", "glow": "#b21fe0",
        "soft": "#dfa0ff", "soft2": "#f0d6ff", "edge": "#120818",
    },
    # cockpit: money, quota, accountant -- neutral steel
    "steel": {
        "bg": "#0a0b0d", "panel": "#0f1114", "panel2": "#13161a", "panel3": "#171b20",
        "line": "#262c34", "line2": "#20252c",
        "text": "#e2e8f0", "dim": "#8b98a8", "dim2": "#6b7686",
        "accent": "#c9d4e0", "accent2": "#b4c0cf", "glow": "#eaeff5",
        "soft": "#aab6c4", "soft2": "#e8edf3", "edge": "#0c0e11",
    },
    # counsel: chambers -- charcoal + amber
    "amber": {
        "bg": "#0d0b08", "panel": "#131009", "panel2": "#18140c", "panel3": "#1d1810",
        "line": "#2e2515", "line2": "#282012",
        "text": "#ffeccc", "dim": "#e0a33a", "dim2": "#c08a2c",
        "accent": "#ffb833", "accent2": "#eaa92c", "glow": "#ffc555",
        "soft": "#f0c070", "soft2": "#ffe8bf", "edge": "#100d09",
    },
}

# Colours that mean something and must survive every theme.
#   #ff6b6b LIMIT REACHED / delete        #f0b84c APPROVAL NEEDED / flags
#   #ffb000 pinned goal / links           #5ff3ff code + file references
#   #3ecf8e "LIVE" indicator              #000000 text on bright fills
SEMANTIC = {
    "#ff6b6b", "#f0b84c", "#ffb000", "#5ff3ff", "#3ecf8e", "#000000",
    "#221216", "#1f1a10",  # tinted backgrounds behind those warnings
}


def load_template(html: str) -> tuple[str, str]:
    """Return (template_html, raw_file) with the JSON blob still embedded."""
    m = re.search(r'<script type="__bundler/template">(.*?)</script>', html, re.S)
    if not m:
        raise SystemExit("no __bundler/template block found")
    return json.loads(m.group(1)), html


def remap(template: str, palette: dict[str, str]) -> tuple[str, int]:
    """Swap the master greens for the palette. Returns (new_template, changes)."""
    master = PALETTES["green"]
    role_of = {v.lower(): k for k, v in master.items()}

    changes = 0

    def sub(m: re.Match[str]) -> str:
        nonlocal changes
        token = m.group(0)
        low = token.lower()
        if low in SEMANTIC:
            return token
        role = role_of.get(low)
        if not role:
            return token
        changes += 1
        return palette[role]

    return re.sub(r'#[0-9a-fA-F]{6}\b', sub, template), changes


def write_room(target: str, template: str, raw: str, palette: dict[str, str]) -> Path:
    """Re-embed the template and write the room page."""
    encoded = json.dumps(template)
    # The bundler escapes "</" so the blob can sit inside a <script> tag.
    encoded = encoded.replace("</", "<\\u002F")
    new_html = re.sub(
        r'(<script type="__bundler/template">).*?(</script>)',
        lambda m: m.group(1) + encoded + m.group(2),
        raw,
        count=1,
        flags=re.S,
    )
    # The loading thumbnail sits outside the template, so retheme it too.
    # It paints #08100a / #39ff14 before the bundle unpacks.
    master = PALETTES["green"]
    for role in ("bg", "accent"):
        new_html = re.sub(re.escape(master[role]), palette[role], new_html, flags=re.I)
    out = HTML_DIR / f"The {target.capitalize()}.html"
    out.write_text(new_html, encoding="utf-8")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Theme a room page from the master design.")
    ap.add_argument("--to", help="room name, e.g. office1")
    ap.add_argument("--palette", help="palette name")
    ap.add_argument("--src", default=MASTER, help="source page")
    ap.add_argument("--list", action="store_true", help="show palettes and exit")
    args = ap.parse_args(argv)

    if args.list or not (args.to and args.palette):
        print("palettes:")
        for name, p in PALETTES.items():
            print(f"  {name:8} accent={p['accent']}  bg={p['bg']}")
        return 0

    if args.palette not in PALETTES:
        raise SystemExit(f"unknown palette {args.palette!r}; try --list")

    src = HTML_DIR / args.src
    if not src.exists():
        raise SystemExit(f"source not found: {src}")

    template, raw = load_template(src.read_text(encoding="utf-8"))
    themed, changes = remap(template, PALETTES[args.palette])
    out = write_room(args.to, themed, raw, PALETTES[args.palette])

    print(f"{src.name} -> {out.name}")
    print(f"  palette  : {args.palette}")
    print(f"  recolored: {changes} tokens")
    print(f"  size     : {out.stat().st_size:,} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())