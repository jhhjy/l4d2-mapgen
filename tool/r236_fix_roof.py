# 说明：修复 c2 被拼坏的天顶/底板 id，并把两块都扩到 ±10064。
# -*- coding: utf-8 -*-
"""R236 修复：天顶/底板坐标与 id。

当前 VMF 中天顶和底板都还是 2048 大小，且底板 id 多了一个引号。
本脚本只处理最后两块 skybox 大块：第一块为天顶，第二块为底板。
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "island_c2.vmf"
OUT = ROOT / "reports" / "r236_island_c2_skybox_roof.json"


def sha(data: bytes) -> str:
    """字节 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def find_world(data: bytes) -> tuple[int, int, bytes]:
    """取 worldspawn 范围。"""
    idx = data.find(b'"classname" "worldspawn"')
    start = data.rfind(b"world", 0, idx)
    brace = data.find(b"{", start)
    depth = 0
    for i in range(brace, len(data)):
        if data[i:i + 1] == b"{":
            depth += 1
        elif data[i:i + 1] == b"}":
            depth -= 1
            if depth == 0:
                return start, i + 1, data[start:i + 1]
    raise ValueError("world 不闭合")


def solid_ranges(block: bytes):
    """枚举 solid 范围。"""
    idx = 0
    while True:
        start = block.find(b"\r\n\tsolid\r\n\t{", idx)
        if start < 0:
            break
        brace = block.find(b"{", start)
        depth = 0
        for i in range(brace, len(block)):
            if block[i:i + 1] == b"{":
                depth += 1
            elif block[i:i + 1] == b"}":
                depth -= 1
                if depth == 0:
                    yield start, i + 1
                    idx = i + 1
                    break


def bounds(solid: bytes):
    """取 plane 包围盒。"""
    pts = re.findall(rb'"plane" "\(([^)]*)\) \(([^)]*)\) \(([^)]*)\)"', solid)
    coords = [[float(v) for v in p.split()] for tri in pts for p in tri]
    return (
        min(p[0] for p in coords), max(p[0] for p in coords),
        min(p[1] for p in coords), max(p[1] for p in coords),
        min(p[2] for p in coords), max(p[2] for p in coords),
    )


def main() -> None:
    """修复并输出结果。"""
    original = VMF.read_bytes()
    # 修正被 renumber 写坏的 id：`"id" ""910000"` -> `"id" "910000"`
    fixed = original.replace(b'"id" ""', b'"id" "')
    w_start, w_end, world = find_world(fixed)

    roof_ranges = []
    for start, end in solid_ranges(world):
        solid = world[start:end]
        if solid.count(b"Tools/toolsskybox") < 6:
            continue
        x0, x1, y0, y1, z0, z1 = bounds(solid)
        if abs((x1 - x0) - 2048) < 2 and abs((y1 - y0) - 2048) < 2:
            roof_ranges.append((start, end, solid))
    if len(roof_ranges) != 2:
        raise SystemExit(f"预期天顶+底板两块，实际 {len(roof_ranges)}")

    # 第一块天顶，第二块底板
    roof_start, roof_end, roof = roof_ranges[0]
    floor_start, floor_end, floor = roof_ranges[1]

    roof2 = roof.replace(b"-4586.71", b"-10064").replace(b"-2538.71", b"10064")
    floor2 = (
        floor.replace(b"-4586.71", b"-10064")
        .replace(b"-2538.71", b"10064")
        .replace(b"5356.77", b"-320")
        .replace(b"5388.77", b"-256")
    )

    # 按靠后的范围先替换，避免偏移
    edits = sorted(((roof_start, roof_end, roof2), (floor_start, floor_end, floor2)), reverse=True)
    world2 = world
    for start, end, block in edits:
        world2 = world2[:start] + block + world2[end:]
    result = fixed[:w_start] + world2 + fixed[w_end:]

    VMF.write_bytes(result)
    out = {
        "round": "R236",
        "map": "island_c2",
        "change": "天顶与底板扩到 ±10064；底板 z -320..-256；修复 id",
        "roof_xy": [-10064, 10064],
        "roof_z": [5356.77, 5388.77],
        "floor_xy": [-10064, 10064],
        "floor_z": [-320, -256],
        "vmf": {
            "bytes_before": len(original),
            "bytes_after": len(result),
            "sha256_before": sha(original),
            "sha256_after": sha(result),
        },
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
