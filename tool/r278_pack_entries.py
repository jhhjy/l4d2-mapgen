# -*- coding: utf-8 -*-
"""R278：细查 _pack_metro.vpk 的条目的真实大小与 BSP 是否等于工程正式 BSP。

只读，不解包到磁盘。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
PACK = ROOT / "maps" / "_pack_metro.vpk"
OUT = ROOT / "reports" / "r278_metro_pack_entries.json"
PROJECT = {
    "maps/metro_c1.bsp": ROOT / "maps" / "campaign" / "metro_c1.bsp",
    "maps/metro_c2.bsp": ROOT / "maps" / "campaign" / "metro_c2.bsp",
    "maps/metro_c3.bsp": ROOT / "maps" / "campaign" / "metro_c3.bsp",
}


def main() -> int:
    """打印每个条目大小/哈希，并与工程 BSP 对比。"""
    pak = VPK(str(PACK))
    rows = []
    for name in sorted(pak.filenames()):
        data = pak[name].read()
        row = {
            "name": name,
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest().upper(),
        }
        if name in PROJECT and PROJECT[name].exists():
            disk = PROJECT[name].read_bytes()
            row["project_bytes"] = len(disk)
            row["project_sha256"] = hashlib.sha256(disk).hexdigest().upper()
            row["same_as_project"] = data == disk
        rows.append(row)
    result = {"round": "R278", "pack": str(PACK), "entries": rows}
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
