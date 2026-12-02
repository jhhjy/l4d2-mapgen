# -*- coding: utf-8 -*-
"""R135：wheat_c2 土路改为雨浸高光材质（等长材质名替换）。"""
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "wheat_c2.bsp"
GAME_BSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\wheat_c2.bsp")
OLD = b"coord2map/wheat_road"
NEW = b"coord2map/wheat_r0ad"
OUT = ROOT / "reports" / "r135_wheat_c2_road_audit.json"


def main():
    """在同一长度下替换材质名，保持所有 lump offset/length 不变。"""
    raw = BSP.read_bytes()
    assert len(raw) == 15_201_052, len(raw)
    assert raw.count(OLD) == 1, raw.count(OLD)
    assert len(OLD) == len(NEW)
    h = [struct.unpack_from("<iiii", raw, 12 + i * 16) for i in range(64)]
    assert h[43] == (12_600, 343, 0, 0), h[43]
    assert h[40] == (13_623_836, 1_577_214, 0, 0), h[40]
    idx = raw.index(OLD)
    assert h[43][0] <= idx < h[43][0] + h[43][1]
    final = raw.replace(OLD, NEW)
    tmp = BSP.with_suffix(".bsp.r135tmp")
    tmp.write_bytes(final)
    assert tmp.stat().st_size == len(raw)
    shutil.move(str(tmp), str(BSP))
    shutil.copyfile(BSP, GAME_BSP)
    result = {
        "round": "R135",
        "map": "wheat_c2",
        "change": "wet road material",
        "before_size": len(raw),
        "after_size": BSP.stat().st_size,
        "stringtable_offset": h[43][0],
        "stringtable_length": h[43][1],
        "material_old": OLD.decode(),
        "material_new": NEW.decode(),
        "material_occurrences": 1,
        "pak_offset": h[40][0],
        "pak_length": h[40][1],
        "status": "candidate",
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
