# -*- coding: utf-8 -*-
"""R277：把 maze_c3 正式 NAV 头的 bsp_size 对齐到最终 BSP 大小（修正字段解析）。

L4D2 nav header 实际布局（小端 uint32）：
  +0  magic 0xFEEDFACE
  +4  version (16)
  +8  sub_version / 保留 (R277 读到 14)
  +12 bsp_size
  +16 area_count
R276 的工具把 +8 当成 bsp_size、+12 当成 area_count，标签是错的；
本轮按真实布局解析，只改 +12。
"""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
NAV = ROOT / "maps" / "maze_c3.nav"
BSP = ROOT / "maps" / "maze_c3.bsp"
OUT = ROOT / "reports" / "r277_nav_header.json"


def sha(p: Path) -> str:
    """大写 SHA256。"""
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


def main() -> int:
    """回填 header 并输出审计。"""
    raw = bytearray(NAV.read_bytes())
    bsp_size = BSP.stat().st_size
    magic, ver, sub, old_bsp = struct.unpack_from("<IIII", raw, 0)
    area_count = struct.unpack_from("<I", raw, 16)[0]
    patched = old_bsp != bsp_size
    if patched:
        struct.pack_into("<I", raw, 12, bsp_size)
        NAV.write_bytes(raw)
    magic2, ver2, sub2, new_bsp = struct.unpack_from("<IIII", NAV.read_bytes(), 0)
    result = {
        "round": "R277",
        "nav_bytes": NAV.stat().st_size,
        "nav_sha256": sha(NAV),
        "header": {
            "magic": magic2,
            "version": ver2,
            "sub_version": sub2,
            "bsp_size": new_bsp,
            "raw_u32_at_16": area_count,  # 真实含义未核实，不作为区域数引用,
        },
        "bsp_bytes": bsp_size,
        "old_header_bsp_size": old_bsp,
        "new_header_bsp_size": new_bsp,
        "patched": patched,
        "header_matches_bsp": new_bsp == bsp_size,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
