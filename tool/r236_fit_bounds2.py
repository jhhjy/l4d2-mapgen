# 说明：把 c2 世界范围进一步收到 ±8000，水体 ±7936。
# -*- coding: utf-8 -*-
"""R236：island_c2 世界范围最终收口。"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "island_c2.vmf"
OUT = ROOT / "reports" / "r236_island_c2_bounds.json"


def sha(data: bytes) -> str:
    """字节 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def find_block(text: bytes, needle: bytes, prefix: bytes) -> tuple[int, int, bytes]:
    """找块范围。"""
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
    raise ValueError("块不闭合")


def main() -> None:
    """替换 8190/8126 为 8000/7936。"""
    original = VMF.read_bytes()
    w_start, w_end, world = find_block(original, b'"classname" "worldspawn"', b"world")
    wa_start, wa_end, water = find_block(original, b'"targetname" "island_sea"', b"entity")
    world2 = world.replace(b"8190", b"8000").replace(b"8126", b"7936")
    water2 = water.replace(b"8126", b"7936")
    edits = sorted(((w_start, w_end, world2), (wa_start, wa_end, water2)), reverse=True)
    result = original
    for start, end, block in edits:
        result = result[:start] + block + result[end:]
    VMF.write_bytes(result)
    out = {
        "round": "R236",
        "map": "island_c2",
        "change": "世界范围 ±8000，水体 ±7936",
        "skybox_inner": 7936,
        "skybox_outer": 8000,
        "water_xy": 7936,
        "world_span": 16000,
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
