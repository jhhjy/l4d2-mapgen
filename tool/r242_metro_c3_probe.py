# -*- coding: utf-8 -*-
"""R242 metro_c3 站台细节只读探测：刷子包围盒、黄色警示线、灯位与道具落点。"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "metro_c3.vmf"
OUT = ROOT / "reports" / "r242_metro_c3_platform_probe.json"

PLANE_RE = re.compile(r'"plane" "\(([^)]+)\) \(([^)]+)\) \(([^)]+)\)"')
MAT_RE = re.compile(r'"material" "([^"]+)"')


def balanced(src: str, start: int) -> tuple[int, str]:
    depth = 0
    for i in range(start, len(src)):
        if src[i] == "{":
            depth += 1
        elif src[i] == "}":
            depth -= 1
            if depth == 0:
                return i + 1, src[start:i + 1]
    raise ValueError("unbalanced")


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
            k = block.find('"', j + 1)
            if j < 0 or k < 0:
                break
            out.setdefault(block[i + 1:j], block[j + 1:k])
            i = k + 1
        else:
            i += 1
    return out


def entities(src: str):
    for m in re.finditer(r"entity\s*\{", src):
        end, block = balanced(src, m.end() - 1)
        yield m.start(), end, block


def world_solids(src: str):
    ranges = [(a, b) for a, b, _ in entities(src)]
    for m in re.finditer(r"solid\s*\{", src):
        s = m.start()
        if any(a <= s < b for a, b in ranges):
            continue
        end, block = balanced(src, m.end() - 1)
        yield s, end, block


def main() -> int:
    raw = VMF.read_bytes()
    src = raw.decode("utf-8")
    all_brushes, stripes, floors = [], [], []
    for _, _, block in world_solids(src):
        bb = bbox(block)
        mats = MAT_RE.findall(block)
        if not bb or not mats:
            continue
        row = {"bbox": [round(v, 1) for v in bb], "mats": sorted(set(mats))}
        all_brushes.append(row)
        if any("parkingstripe" in m.lower() for m in mats):
            stripes.append(row)
        if any(("metro_floor" in m.lower() or "sidewalk" in m.lower()) for m in mats):
            floors.append(row)

    props = []
    for _, _, block in entities(src):
        kv = top_keys(block)
        if kv.get("classname") == "prop_static":
            props.append({
                "origin": kv.get("origin"),
                "model": kv.get("model"),
                "angles": kv.get("angles"),
            })

    # 出生点附近区域 x ±1600 / y ±2600 / z -900..100
    region = (-794.39 - 1600, -2019.36 - 2600, -900, -794.39 + 1600, -2019.36 + 2600, 100)
    near = [b for b in all_brushes if (b["bbox"][0] >= region[0] and b["bbox"][2] >= region[1] and b["bbox"][4] >= region[2]
            and b["bbox"][1] <= region[3] and b["bbox"][3] <= region[4] and b["bbox"][5] <= region[5])]
    near_mats = Counter(m for b in near for m in b["mats"])

    out = {
        "round": "R242",
        "map": "metro_c3",
        "spawn": "-794.39 -2019.36 -736",
        "world_brushes": len(all_brushes),
        "stripes": stripes,
        "stripe_count": len(stripes),
        "floor_count": len(floors),
        "near_region": region,
        "near_brush_count": len(near),
        "near_materials": near_mats.most_common(),
        "near_floor_brushes": [b for b in floors if (b["bbox"][0] >= region[0] and b["bbox"][2] >= region[1] and b["bbox"][4] >= region[2] and b["bbox"][1] <= region[3] and b["bbox"][3] <= region[4] and b["bbox"][5] <= region[5])][:80],
        "props_near": [p for p in props if p["origin"] and all(abs(float(x) - c) < 2000 for x, c in zip(p["origin"].split(), (-794.39, -2019.36, -736)) )][:80],
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k not in ("stripes", "near_floor_brushes", "props_near")}, ensure_ascii=False, indent=2))
    print("STRIPES:")
    for s in stripes[:40]:
        print(json.dumps(s, ensure_ascii=False))
    print("NEAR_FLOORS:")
    for s in out["near_floor_brushes"][:25]:
        print(json.dumps(s, ensure_ascii=False))
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
