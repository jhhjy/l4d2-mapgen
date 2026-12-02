# 说明：这是 Python 脚本，不是 VMF；R236 环岛海生成器。
# -*- coding: utf-8 -*-
"""R236：island_c2 环岛海。

- 水体顶面 z=-2 -> 8；
- 水体 x/y ±4554.71 -> 天空盒边界 ±4618.71；
- 删除 func_detail 7501 最外圈 192 个地形三角面，让海水直接接到天空盒；
- 内圈地形保持原样，自然形成海岸崖壁；不改水材质。
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "island_c2.vmf"
OUT = ROOT / "reports" / "r236_island_c2_coast.json"


def sha(data: bytes) -> str:
    """字节 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def entity_block(text: bytes, needle: bytes) -> tuple[int, int, bytes]:
    """返回 entity 块的 (start, end, block)。"""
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
    """枚举 func_detail 内的 solid 范围，含前导 CRLF。"""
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
    """取 solid 第一个 plane 的三个点；它对应地形顶面三角。"""
    m = re.search(rb'"plane" "\(([^)]*)\) \(([^)]*)\) \(([^)]*)\)"', solid)
    if not m:
        return None
    pts = []
    for group in m.groups():
        nums = re.findall(rb"-?\d+(?:\.\d+)?", group)
        pts.append(tuple(float(v) for v in nums))
    return pts


def main() -> None:
    """执行环岛海几何改动并写结果。"""
    original = VMF.read_bytes()
    w_start, w_end, water = entity_block(original, b'"targetname" "island_sea"')
    f_start, f_end, shelf = entity_block(original, b'"classname" "func_detail"')

    if water.count(b" -2)") != 3:
        raise SystemExit(f"水体顶面 -2 次数异常：{water.count(b' -2)')}")
    water2 = water.replace(b" -2)", b" 8)")
    if water2.count(b"4554.71") != 36:
        raise SystemExit(f"水体边界出现次数异常：{water2.count(b'4554.71')}")
    water2 = water2.replace(b"4554.71", b"4618.71")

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

    # 按位置倒序替换，避免前面块长度变化影响后面偏移。
    edits = sorted(((w_start, w_end, water2), (f_start, f_end, shelf2)), reverse=True)
    result = original
    for start, end, block in edits:
        result = result[:start] + block + result[end:]

    VMF.write_bytes(result)
    out = {
        "round": "R236",
        "map": "island_c2",
        "change": "外圈 192 个地形三角面移除，水体顶面 -2->8，边界 ±4554.71->±4618.71",
        "water": {
            "entity": "island_sea",
            "top_before": -2,
            "top_after": 8,
            "xy_before": 4554.71,
            "xy_after": 4618.71,
        },
        "terrain": {
            "func_detail_id": 7501,
            "solids_before": 1250,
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
