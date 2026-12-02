# -*- coding: utf-8 -*-
"""R232 预检：island_c2 当前 BSP/VMF/VPK 布局与哈希（只读）。"""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps/campaign/island_c2.bsp"
VMF = ROOT / "maps/campaign/island_c2.vmf"
PACK = ROOT / "maps/island_campaign.vpk"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
OUT = ROOT / "reports/r232_preflight.json"


def sha(path: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    """输出布局。"""
    raw = BSP.read_bytes()
    h = [struct.unpack_from("<iiii", raw, 12 + i * 16) for i in range(64)]
    ent = h[0]
    pak = h[40]
    result = {
        "bsp": {"bytes": len(raw), "sha256": sha(BSP), "ent": ent, "pak": pak},
        "vmf": {"bytes": VMF.stat().st_size},
        "pack": {"bytes": PACK.stat().st_size, "sha256": sha(PACK),
                 "entries": len(list(VPK(str(PACK)).filenames())),
                 "game_sha256": sha(GAME / "addons/island_campaign.vpk"),
                 "game_bytes": (GAME / "addons/island_campaign.vpk").stat().st_size},
        "game_loose": {"bytes": (GAME / "maps/island_c2.bsp").stat().st_size,
                       "sha256": sha(GAME / "maps/island_c2.bsp")},
        "contains_tire_flag": b"r232_island_c2_loose_tire" in raw[ent[0]:ent[0] + ent[1]],
    }
    result["pack_game_match"] = result["pack"]["sha256"] == result["pack"]["game_sha256"]
    result["loose_match"] = result["bsp"]["sha256"] == result["game_loose"]["sha256"]
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
