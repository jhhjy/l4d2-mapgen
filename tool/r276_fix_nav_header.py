# -*- coding: utf-8 -*-
"""R276：把正式 NAV 头里的 bsp_size 对齐到最终 BSP 大小，并打印头部字段。

背景：nav_generate 在游戏内写出 nav 时用的是“加载时”的 BSP 长度
14,653,404；随后引擎把 stringtable 字典写进 BSP，文件变成 16,145,280。
旧正式对（R269）里两者是相等的，所以这里按最终大小回填，避免引擎判定
“nav 与 BSP 不匹配”。

用法：python tool/r276_fix_nav_header.py
"""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
NAV = ROOT / "maps" / "maze_alone.nav"
BSP = ROOT / "maps" / "maze_alone.bsp"
OUT = ROOT / "reports" / "r276_nav_header.json"


def sha(p: Path) -> str:
    """大写 SHA256。"""
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


def main() -> int:
    """回填 header 并输出审计。"""
    raw = bytearray(NAV.read_bytes())
    bsp_size = BSP.stat().st_size
    magic, ver, old_bsp, area_count = struct.unpack_from("<IIII", raw, 0)
    if old_bsp != bsp_size:
        struct.pack_into("<I", raw, 12, bsp_size)
        NAV.write_bytes(raw)
    new_bsp = struct.unpack_from("<I", NAV.read_bytes(), 12)[0]
    result = {
        "round": "R276",
        "nav_bytes": NAV.stat().st_size,
        "nav_sha256_before": sha(NAV) if old_bsp == bsp_size else None,
        "nav_sha256": sha(NAV),
        "nav_magic": magic,
        "nav_version": ver,
        "nav_area_count": area_count,
        "bsp_bytes": bsp_size,
        "old_header_bsp_size": old_bsp,
        "new_header_bsp_size": new_bsp,
        "patched": old_bsp != bsp_size,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
