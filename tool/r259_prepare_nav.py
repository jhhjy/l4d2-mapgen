# -*- coding: utf-8 -*-
"""R259：把旧正式 NAV 作为基底，头 offset 改成探针 BSP 长度。

R258 的手工 NAV 与正式实体几何不一致：正式北踏步是 z388，
主台是 z400，但 R258 建了 z384/z392 悬空面。R259 不再使用
R258 的 4 面 NAV，而是从旧正式 NAV（3378 面）重新导入 3 个
与实体 brush 对齐的面。
"""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OLD_NAV = Path(r"D:\L4D2_Work\r258_skyscraper_c2_nav_20261201-193859\skyscraper_c2.nav")
PROBE_BSP = ROOT / "maps" / "_r257_bot_probe.bsp"
OUT_NAV = ROOT / "reports" / "r259_base_on_probe.nav"
OUT_JSON = ROOT / "reports" / "r259_prepare_nav.json"


def sha(path: Path) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> int:
    """生成探针 BSP 头对齐的基底 NAV。"""
    if not OLD_NAV.exists() or not PROBE_BSP.exists():
        raise RuntimeError("缺少旧正式 NAV 或探针 BSP")

    old_bytes = OLD_NAV.stat().st_size
    old_hash = sha(OLD_NAV)
    if old_bytes != 3_604_582:
        raise RuntimeError(f"旧正式 NAV 大小异常：{old_bytes}")
    if old_hash != "8288302D31011EED6A2B3F517D9FBCFBC4C7BD347C7BE74B36D21DA6A17FBB11":
        raise RuntimeError(f"旧正式 NAV 哈希异常：{old_hash}")

    data = bytearray(OLD_NAV.read_bytes())
    old_header = struct.unpack_from("<I", data, 12)[0]
    probe_size = PROBE_BSP.stat().st_size
    struct.pack_into("<I", data, 12, probe_size)
    OUT_NAV.write_bytes(data)

    result = {
        "round": "R259-prepare-nav",
        "old_nav_bytes": old_bytes,
        "old_nav_sha256": old_hash,
        "old_header_bsp_size": old_header,
        "probe_bsp_bytes": probe_size,
        "probe_bsp_sha256": sha(PROBE_BSP),
        "base_nav_bytes": OUT_NAV.stat().st_size,
        "base_nav_sha256": sha(OUT_NAV),
        "new_header_bsp_size": struct.unpack_from("<I", OUT_NAV.read_bytes(), 12)[0],
    }
    OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
