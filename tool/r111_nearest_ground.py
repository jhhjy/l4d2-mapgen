#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R111：只读列出离 spawn 最近的 wheat_stubble / wheat_soil 水平面。"""
from __future__ import annotations

import math
import re
from pathlib import Path

VMF = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\wheat_c1.vmf")
SPAWN = (-7146.49, -7061.85, 551.0)
TOKEN_RE = re.compile(r'"([^"]*)"|([{}])|([^\s{}"]+)')
PLANE_RE = re.compile(r'\(\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*\)')


def parse_vmf(text: str):
    tokens = []
    for m in TOKEN_RE.finditer(text):
        if m.group(2) is not None:
            tokens.append(("brace", m.group(2)))
        elif m.group(1) is not None:
            tokens.append(("str", m.group(1)))
        elif m.group(3) is not None:
            tokens.append(("bare", m.group(3)))
    pos = 0

    def block(stop=False):
        nonlocal pos
        node = {"props": [], "children": []}
        while pos < len(tokens):
            typ, val = tokens[pos]
            if typ == "brace" and val == "}":
                pos += 1
                if stop:
                    return node
                continue
            if typ == "brace" and val == "{":
                pos += 1
                node["children"].append(block(True))
                continue
            if typ not in {"str", "bare"}:
                pos += 1
                continue
            key = val
            pos += 1
            if pos >= len(tokens):
                break
            typ2, val2 = tokens[pos]
            if typ2 == "brace" and val2 == "{":
                pos += 1
                child = block(True)
                child["name"] = key
                node["children"].append(child)
                continue
            if typ2 in {"str", "bare"}:
                node["props"].append((key, val2))
                pos += 1
                continue
            pos += 1
        return node

    return block(False)


def prop(node, key, default=""):
    vals = [v for k, v in node.get("props", []) if k == key]
    return vals[-1] if vals else default


def nodes(node, name):
    if node.get("name") == name:
        yield node
    for c in node.get("children", []):
        yield from nodes(c, name)


def main() -> None:
    root = parse_vmf(VMF.read_text(encoding="utf-8", errors="replace"))
    items = []
    for solid in nodes(root, "solid"):
        for side in nodes(solid, "side"):
            mat = prop(side, "material")
            if mat not in {"coord2map/wheat_stubble", "coord2map/wheat_soil"}:
                continue
            pts = [tuple(float(v) for v in m) for m in PLANE_RE.findall(prop(side, "plane"))]
            if len(pts) != 3:
                continue
            zs = [p[2] for p in pts]
            if max(zs) - min(zs) > 0.01:
                continue
            if sum(zs) / 3.0 < 500:
                continue
            cx = sum(p[0] for p in pts) / 3.0
            cy = sum(p[1] for p in pts) / 3.0
            dist = math.hypot(cx - SPAWN[0], cy - SPAWN[1])
            items.append((dist, mat, round(sum(zs) / 3.0, 1),
                          [round(min(p[0] for p in pts), 1), round(min(p[1] for p in pts), 1),
                           round(max(p[0] for p in pts), 1), round(max(p[1] for p in pts), 1)]))
    items.sort(key=lambda x: x[0])
    print(f"nearest horizontal faces to spawn {SPAWN}:")
    for item in items[:16]:
        print(item)


if __name__ == "__main__":
    main()
