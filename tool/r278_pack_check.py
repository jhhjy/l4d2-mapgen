# -*- coding: utf-8 -*-
"""R278：只读检查 metro 打包 VPK 是否含 maps/metro_c1.bsp 或 .nav。

若 VPK 内没有地图 BSP/NAV，则本项目的地图以 loose 文件交付，
本轮补齐工程 NAV 不需要重打 VPK。
"""
from __future__ import annotations

import json
from pathlib import Path

from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
PACK = ROOT / "maps" / "_pack_metro.vpk"
OUT = ROOT / "reports" / "r278_metro_pack_check.json"


def main() -> int:
    """列出条目总数、地图 BSP/NAV 命中与按顶层目录统计。"""
    assert PACK.exists(), PACK
    pak = VPK(str(PACK))
    names = sorted(pak.filenames())
    maps = [n for n in names if n.lower().startswith("maps/")]
    hit_bsp = [n for n in names if n.lower().endswith(".bsp")]
    hit_nav = [n for n in names if n.lower().endswith(".nav")]
    top: dict[str, int] = {}
    for n in names:
        key = n.split("/")[0]
        top[key] = top.get(key, 0) + 1

    result = {
        "round": "R278",
        "pack": str(PACK),
        "bytes": PACK.stat().st_size,
        "entries": len(names),
        "maps_entries": maps[:50],
        "bsp_entries": hit_bsp,
        "nav_entries": hit_nav,
        "top_dirs": sorted(top.items(), key=lambda kv: -kv[1]),
        "contains_metro_c1_bsp": "maps/metro_c1.bsp" in [n.lower() for n in names],
        "contains_metro_c1_nav": "maps/metro_c1.nav" in [n.lower() for n in names],
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
