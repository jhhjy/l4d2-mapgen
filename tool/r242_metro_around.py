# -*- coding: utf-8 -*-
"""R242 metro_c3 出生点三维邻域只读探测：找出脚下地板、平台边缘与近邻道具。"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "metro_c3.vmf"
OUT = ROOT / "reports" / "r242_metro_c3_around_spawn.json"
PLANE_RE = re.compile(r'"plane" "\(([^)]+)\) \(([^)]+)\) \(([^)]+)\)"')
MAT_RE = re.compile(r'"material" "([^"]+)"')
SPAWN = (-794.39, -2019.36, -736.0)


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


def bbox(block: str):
    planes = PLANE_RE.findall(block)
    if len(planes) != 6:
        return None
    pts = [tuple(float(v) for v in p.split()) for triple in planes for p in triple]
    if len(pts) != 18:
        return None
    return (min(p[0] for p in pts), max(p[0] for p in pts),
            min(p[1] for p in pts), max(p[1] for p in pts),
            min(p[2] for p in pts), max(p[2] for p in pts))


def top_keys(block: str):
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
            k = block.find('"', j + 1)
            if j < 0 or k < 0:
                break
            out.setdefault(block[i + 1:j], block[j + 1:k])
            i = k + 1
        else:
            i += 1
    return out


def main() -> int:
    raw = VMF.read_bytes()
    src = raw.decode("utf-8")
    ents = []
    for m in re.finditer(r"entity\s*\{", src):
        end, block = balanced(src, m.end() - 1)
        ents.append((m.start(), end, block))
    ranges = [(a, b) for a, b, _ in ents]

    hits = []
    for m in re.finditer(r"solid\s*\{", src):
        s = m.start()
        if any(a <= s < b for a, b in ranges):
            continue
        end, block = balanced(src, m.end() - 1)
        bb = bbox(block)
        if not bb:
            continue
        # 与出生点小立方体相交（含超大刷子）
        pad = 320
        if (bb[0] <= SPAWN[0] + pad and bb[1] >= SPAWN[0] - pad and
                bb[2] <= SPAWN[1] + pad and bb[3] >= SPAWN[1] - pad and
                bb[4] <= SPAWN[2] + pad and bb[5] >= SPAWN[2] - pad):
            hits.append({"bbox": [round(v, 1) for v in bb], "mats": sorted(set(MAT_RE.findall(block)))})

    props = []
    for _, _, block in ents:
        kv = top_keys(block)
        if kv.get("classname") in ("prop_static", "prop_dynamic", "prop_physics"):
            o = kv.get("origin", "")
            if o:
                try:
                    x, y, z = [float(v) for v in o.split()[:3]]
                except ValueError:
                    continue
                d = ((x - SPAWN[0]) ** 2 + (y - SPAWN[1]) ** 2 + (z - SPAWN[2]) ** 2) ** 0.5
                if d < 1500:
                    props.append({"dist": round(d, 1), "origin": o, "model": kv.get("model"), "classname": kv.get("classname")})

    lights = []
    for _, _, block in ents:
        kv = top_keys(block)
        if kv.get("classname") in ("light", "light_spot", "light_dynamic"):
            o = kv.get("origin", "")
            if o:
                try:
                    x, y, z = [float(v) for v in o.split()[:3]]
                except ValueError:
                    continue
                d = ((x - SPAWN[0]) ** 2 + (y - SPAWN[1]) ** 2 + (z - SPAWN[2]) ** 2) ** 0.5
                if d < 1500:
                    lights.append({"dist": round(d, 1), "origin": o, "classname": kv.get("classname"), "brightness": kv.get("_light"), "color": kv.get("_lightcolor")})

    out = {"map": "metro_c3", "spawn": SPAWN, "brush_hits": sorted(hits, key=lambda h: (h["bbox"][4], h["bbox"][0])), "props_1500": sorted(props, key=lambda p: p["dist"]), "lights_1500": sorted(lights, key=lambda p: p["dist"])}
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "brush_hits"}, ensure_ascii=False, indent=2))
    print("BRUSH_HITS:")
    for h in out["brush_hits"][:60]:
        print(json.dumps(h, ensure_ascii=False))
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
