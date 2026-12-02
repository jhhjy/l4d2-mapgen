# 说明：R236 第二步，把 c2 天空盒与水体外扩到 ±10000。
# -*- coding: utf-8 -*-
"""R236：island_c2 环岛海外扩。

- 天空盒内壁 4554.71 -> 10000，外壁 4618.71 -> 10064；
- 水体 4618.71 -> 10000；
- 保持水体顶面 z=8、底面 z=-72。
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "island_c2.vmf"
OUT = ROOT / "reports" / "r236_island_c2_seax.json"


def sha(data: bytes) -> str:
    """字节 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def find_block(text: bytes, needle: bytes, prefix: bytes) -> tuple[int, int, bytes]:
    """按 needle 找前缀块（entity/world）的完整花括号范围。"""
    idx = text.find(needle)
    if idx < 0:
        raise ValueError(f"找不到 {needle!r}")
    start = text.rfind(prefix, 0, idx)
    brace = text.find(b"{", start)
    depth = 0
    for i in range(brace, len(text)):
        if text[i:i + 1] == b"{":
            depth += 1
        elif text[i:i + 1] == b"}":
            depth -= 1
            if depth == 0:
                return start, i + 1, text[start:i + 1]
    raise ValueError("块花括号不闭合")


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


def main() -> None:
    """执行天空盒/水体外扩并写结果。"""
    original = VMF.read_bytes()
    w_start, w_end, world = find_block(original, b'"classname" "worldspawn"', b"world")
    wa_start, wa_end, water = find_block(original, b'"targetname" "island_sea"', b"entity")

    ranges = list(solid_ranges(world))
    changed = 0
    kept = []
    last = 0
    for start, end in ranges:
        solid = world[start:end]
        if solid.count(b"Tools/toolsskybox") >= 6:
            solid2 = solid.replace(b"4554.71", b"10000").replace(b"4618.71", b"10064")
            kept.append(world[last:start] + solid2)
            last = end
            changed += 1
    kept.append(world[last:])
    world2 = b"".join(kept)
    if changed != 164:
        raise SystemExit(f"天空盒 solid 数异常：{changed}")

    if water.count(b"4618.71") != 36:
        raise SystemExit(f"水体边界次数异常：{water.count(b'4618.71')}")
    water2 = water.replace(b"4618.71", b"10000")

    edits = sorted(((w_start, w_end, world2), (wa_start, wa_end, water2)), reverse=True)
    result = original
    for start, end, block in edits:
        result = result[:start] + block + result[end:]

    VMF.write_bytes(result)
    out = {
        "round": "R236",
        "map": "island_c2",
        "change": "天空盒内壁/外壁与水体外扩到 ±10000/±10064",
        "skybox": {"solids_changed": changed, "inner": 10000, "outer": 10064},
        "water": {"xy_after": 10000, "top_z": 8, "bottom_z": -72},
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
