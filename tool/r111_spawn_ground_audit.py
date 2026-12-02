#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R111：只读定位 wheat_c1 出生点附近的水平地面材质。"""
from __future__ import annotations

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

    def parse_block(stop=False):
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
                node["children"].append(parse_block(True))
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
                child = parse_block(True)
                child["name"] = key
                node["children"].append(child)
                continue
            if typ2 in {"str", "bare"}:
                node["props"].append((key, val2))
                pos += 1
                continue
            pos += 1
        return node

    return parse_block(False)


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
    found = []
    for solid in nodes(root, "solid"):
        for side in nodes(solid, "side"):
            pts = [tuple(float(v) for v in m) for m in PLANE_RE.findall(prop(side, "plane"))]
            if len(pts) != 3:
                continue
            zs = [p[2] for p in pts]
            if max(zs) - min(zs) > 0.01:
                continue
            z = sum(zs) / 3.0
            if not (535 <= z <= 570):
                continue
            xmin, xmax = min(p[0] for p in pts), max(p[0] for p in pts)
            ymin, ymax = min(p[1] for p in pts), max(p[1] for p in pts)
            if xmin - 40 <= SPAWN[0] <= xmax + 40 and ymin - 40 <= SPAWN[1] <= ymax + 40:
                found.append({
                    "z": round(z, 1), "material": prop(side, "material"),
                    "uaxis": prop(side, "uaxis"), "vaxis": prop(side, "vaxis"),
                    "bbox": [round(xmin, 1), round(ymin, 1), round(xmax, 1), round(ymax, 1)],
                })
    print(f"SPAWN={SPAWN} candidates={len(found)}")
    for item in found:
        print(item)


if __name__ == "__main__":
    main()
