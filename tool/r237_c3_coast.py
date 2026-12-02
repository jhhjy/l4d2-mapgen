# -*- coding: utf-8 -*-
"""R237：island_c3 环岛海几何：删外圈三角面、抬水、扩边界。"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "island_c3.vmf"
OUT = ROOT / "reports" / "r237_island_c3_coast.json"


def sha(data: bytes) -> str:
    """字节 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def entity_block(text: bytes, needle: bytes) -> tuple[int, int, bytes]:
    """返回 entity 块起止与内容。"""
    idx = text.find(needle)
    if idx < 0:
        raise ValueError(f"找不到 {needle!r}")
    start = text.rfind(b"entity", 0, idx)
    depth = 0
    for i in range(start, len(text)):
        if text[i:i + 1] == b"{":
            depth += 1
        elif text[i:i + 1] == b"}":
            depth -= 1
            if depth == 0:
                return start, i + 1, text[start:i + 1]
    raise ValueError("实体花括号不闭合")


def solid_ranges(block: bytes):
    """枚举 solid 范围。"""
    idx = 0
    while True:
        start = block.find(b"\r\n\tsolid\r\n\t{", idx)
        if start < 0:
            break
        brace = block.find(b"{", start)
        depth = 0
        end = -1
        for i in range(brace, len(block)):
            if block[i:i + 1] == b"{":
                depth += 1
            elif block[i:i + 1] == b"}":
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
        if end < 0:
            raise ValueError("solid 花括号不闭合")
        yield start, end
        idx = end


def top_plane(solid: bytes):
    """取第一个平面三点。"""
    m = re.search(rb'"plane" "\(([^)]*)\) \(([^)]*)\) \(([^)]*)\)"', solid)
    if not m:
        return None
    pts = []
    for group in m.groups():
        nums = re.findall(rb"-?\d+(?:\.\d+)?", group)
        pts.append(tuple(float(v) for v in nums))
    return pts


def main() -> None:
    """执行改动并写 JSON。"""
    original = VMF.read_bytes()
    w_start, w_end, water = entity_block(original, b'"targetname" "island_sea"')
    f_start, f_end, shelf = entity_block(original, b'"classname" "func_detail"')

    if water.count(b" -2)") != 3:
        raise SystemExit(f"水体顶面 -2 次数异常：{water.count(b' -2)')}")
    water2 = water.replace(b" -2)", b" 8)")
    if water2.count(b"4554.71") != 36:
        raise SystemExit(f"水体边界次数异常：{water2.count(b'4554.71')}")
    water2 = water2.replace(b"4554.71", b"7936.00")

    ranges = list(solid_ranges(shelf))
    if len(ranges) != 1250:
        raise SystemExit(f"func_detail solid 数异常：{len(ranges)}")

    removed = 0
    kept = []
    last = 0
    for start, end in ranges:
        solid = shelf[start:end]
        pts = top_plane(solid)
        if pts and any(abs(p[0]) > 4554.5 or abs(p[1]) > 4554.5 for p in pts):
            kept.append(shelf[last:start])
            last = end
            removed += 1
    kept.append(shelf[last:])
    shelf2 = b"".join(kept)
    if removed != 192:
        raise SystemExit(f"外圈三角面数异常：{removed}")

    edits = sorted(((w_start, w_end, water2), (f_start, f_end, shelf2)), reverse=True)
    result = original
    for start, end, block in edits:
        result = result[:start] + block + result[end:]

    VMF.write_bytes(result)
    out = {
        "round": "R237",
        "map": "island_c3",
        "change": "外圈 192 个地形三角面移除，水体顶面 -2->8，边界 ±4554.71->±7936",
        "water": {
            "entity": "island_sea",
            "top_before": -2,
            "top_after": 8,
            "xy_before": 4554.71,
            "xy_after": 7936,
            "sides": water.count(b"side"),
        },
        "terrain": {
            "func_detail_id": 7501,
            "solids_before": len(ranges),
            "outer_triangles_removed": removed,
            "solids_after": len(ranges) - removed,
            "grass_faces_after": shelf2.count(b"coord2map/island_grass"),
            "sand_faces_after": shelf2.count(b"coord2map/island_sand"),
        },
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
