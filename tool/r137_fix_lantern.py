# -*- coding: utf-8 -*-
"""R137 修正：把油灯移回托盘实体顶面内，避免悬空。

pallet 实际尺寸 68.1×78.8，y 半径 39.41；原 y=-382 已在托盘外，
所以 744.79 的灯底看起来悬空。修正为 x=2682、y=-365，仍在托盘顶面。
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "island_c1.bsp"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\island_c1.bsp")
OUT = ROOT / "reports" / "r137_island_c1_lantern_position_fix.json"
OLD = b'"origin" "2728.00 -382.00'
NEW = b'"origin" "2682.00 -365.00'


def sha(data: bytes) -> str:
    """SHA256 大写。"""
    return hashlib.sha256(data).hexdigest().upper()


def main() -> None:
    """对三个实体原点做等长修正，不移动任何 lump。"""
    raw = BSP.read_bytes()
    count = raw.count(OLD)
    assert count == 3, count
    assert len(OLD) == len(NEW)
    fixed = raw.replace(OLD, NEW)
    assert len(fixed) == len(raw)
    BSP.write_bytes(fixed)
    shutil.copyfile(BSP, GAME)
    result = {
        "round": "R137",
        "map": "island_c1",
        "change": "lantern origin y -382 -> -365, x 2728 -> 2682 (within pallet top)",
        "occurrences": count,
        "bytes_before": len(raw),
        "bytes_after": len(fixed),
        "sha_before": sha(raw),
        "sha_after": sha(fixed),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
