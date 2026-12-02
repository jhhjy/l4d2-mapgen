# -*- coding: utf-8 -*-
"""R242 skyscraper_c3 出生装卸区道具只读探测：找出黄色垃圾箱/桶/工具的原点与角度。"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "skyscraper_c3.vmf"
OUT = ROOT / "reports" / "r242_skyscraper_c3_spawn_props.json"
SPAWN = (-1455.39, 2444.98, 392.0)
RADIUS = 1100.0


def balanced(src: str, start: int) -> tuple[int, str]:
    depth = 0
    for i in range(start, len(src)):
        if src[i] == "{":
            depth += 1
        elif src[i] == "}":
            depth -= 1
            if depth == 0:
                return i + 1, src[start:i + 1]
    raise ValueError


def top_keys(block: str) -> dict[str, str]:
    if block.startswith("{") and block.endswith("}"):
        block = block[1:-1]
    out, i, depth = {}, 0, 0
    while i < len(block):
        if block[i] == "{":
            depth += 1
            i += 1
        elif block[i] == "}":
            depth -= 1
            i += 1
        elif depth == 0 and block[i] == '"':
            j = block.find('"', i + 1)
            if j < 0:
                break
            key = block[i + 1:j]
            k = j + 1
            while k < len(block) and block[k].isspace():
                k += 1
            if k < len(block) and block[k] == '"':
                l = block.find('"', k + 1)
                if l < 0:
                    break
                out.setdefault(key, block[k + 1:l])
                i = l + 1
            else:
                i = k
        else:
            i += 1
    return out


def main() -> int:
    src = VMF.read_bytes().decode("utf-8")
    rows = []
    parsed_count = 0
    for m in re.finditer(r"entity\s*\{", src):
        _, block = balanced(src, m.end() - 1)
        kv = top_keys(block)
        cls = kv.get("classname", "")
        if cls not in ("prop_static", "prop_dynamic", "prop_physics", "prop_dynamic_override"):
            continue
        parsed_count += 1
        origin = kv.get("origin", "")
        if not origin:
            continue
        try:
            x, y, z = [float(v) for v in origin.split()[:3]]
        except ValueError:
            continue
        dist = ((x - SPAWN[0]) ** 2 + (y - SPAWN[1]) ** 2 + (z - SPAWN[2]) ** 2) ** 0.5
        if dist <= RADIUS:
            rows.append({
                "dist": round(dist, 1),
                "classname": cls,
                "origin": origin,
                "angles": kv.get("angles"),
                "model": kv.get("model"),
                "skin": kv.get("skin"),
                "solid": kv.get("solid"),
                "spawnflags": kv.get("spawnflags"),
            })
    out = {"map": "skyscraper_c3", "spawn": SPAWN, "radius": RADIUS, "parsed_props": parsed_count, "near_count": len(rows), "props": sorted(rows, key=lambda r: r["dist"])}
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
