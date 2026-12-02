# -*- coding: utf-8 -*-
"""R241：把带旧 PAKFILE 的新 BSP 取证、同步 NAV 头并装机。

背景：VBSP 重编译会丢掉旧 BSP 的 PAKFILE（92 个 sp_hdr vhv、立方体图和
stringtable_dictionary.dct）。本轮已从 R241 改前备份把 PAKFILE 移植回新 BSP。
NAV 几何未变，只把 NAV v16 头 offset 12 的 bsp_size 同步到新 BSP 大小。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
from collections import Counter
from pathlib import Path

from srctools.bsp import BSP as BSPFile

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = Path(r"D:\L4D2_Work\r241_maze_alone_steel_20261201-052612")
BSP = ROOT / "maps" / "maze_alone.bsp"
NAV = ROOT / "maps" / "maze_alone.nav"
TMP = ROOT / "maps" / "_r241_test_pak.bsp"
OUT = ROOT / "reports" / "r241_maze_alone_final_audit.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> int:
    if not TMP.exists():
        raise RuntimeError("缺少带 PAKFILE 的新 BSP 临时副本")

    # 用临时副本覆盖工作区 BSP；临时副本已经验证 424 实体 / 92 道具 / 95 个包条目。
    shutil.copy2(TMP, BSP)

    old = BSPFile(BACKUP / "maze_alone_pre.bsp")
    new = BSPFile(BSP)
    ent_old = len(list(old.ents.entities))
    ent_new = len(list(new.ents.entities))
    prop_old = len(old.props)
    prop_new = len(new.props)
    if (ent_old, prop_old) != (ent_new, prop_new):
        raise RuntimeError(f"实体/道具数变化：{ent_old}/{prop_old} -> {ent_new}/{prop_new}")

    pak_names = new.pakfile.namelist() if new.pakfile else []
    dct = [x for x in pak_names if x.endswith(".dct")]
    vhv = [x for x in pak_names if x.endswith(".vhv")]
    if dct != ["stringtable_dictionary.dct"]:
        raise RuntimeError(f"DCT 未恢复：{dct}")
    if len(vhv) != 92:
        raise RuntimeError(f"静态道具 vhv 数量 {len(vhv)}，预期 92")

    # 同步 NAV 头 bsp_size；几何未变，保留原 NAV 节点/区域。
    nav_raw = bytearray(NAV.read_bytes())
    magic, version, subversion, reserved, old_nav_size = struct.unpack_from("<IHHII", nav_raw, 0)
    if magic != 0xFEEDFACE or version != 16 or subversion != 0:
        raise RuntimeError(f"NAV 头异常：{magic:#x} v{version}.{subversion}")
    new_bsp_size = BSP.stat().st_size
    struct.pack_into("<I", nav_raw, 12, new_bsp_size)
    NAV.write_bytes(nav_raw)
    nav2 = struct.unpack_from("<IHHII", nav_raw, 0)

    # 拷贝到游戏；loose 交付，不碰 maze_campaign.vpk。
    game_bsp = GAME / "maps" / "maze_alone.bsp"
    game_nav = GAME / "maps" / "maze_alone.nav"
    shutil.copy2(BSP, game_bsp)
    shutil.copy2(NAV, game_nav)

    # 只统计 texinfo 中出现的材质名，确认新材质确实进入 BSP。
    def mats(bsp: BSPFile) -> Counter:
        return Counter(ti.mat for ti in bsp.texinfo)

    old_m = mats(old)
    new_m = mats(new)
    audit = {
        "round": "R241",
        "map": "maze_alone",
        "change": "walkway/stair steel material layering",
        "backup": str(BACKUP),
        "bsp": {
            "bytes_before": (BACKUP / "maze_alone_pre.bsp").stat().st_size,
            "bytes_after": BSP.stat().st_size,
            "sha256_before": sha(BACKUP / "maze_alone_pre.bsp"),
            "sha256_after": sha(BSP),
            "entities": ent_new,
            "static_props": prop_new,
            "pak_entries": len(pak_names),
            "dct": dct,
            "vhv_count": len(vhv),
        },
        "nav": {
            "bytes": len(nav_raw),
            "sha256": sha(NAV),
            "old_bsp_size": old_nav_size,
            "new_bsp_size": new_bsp_size,
            "header": list(nav2),
        },
        "materials_in_texinfo": {
            "old_metalwall003a": old_m.get("metal/metalwall003a", 0),
            "new_metalwall003a": new_m.get("metal/metalwall003a", 0),
            "new_metalfloor001a": new_m.get("metal/metalfloor001a", 0),
            "new_stairrail01_clean": new_m.get("metal/stairrail01_clean", 0),
            "new_ironmetal01": new_m.get("metal/ironmetal01", 0),
        },
        "game_copies": {
            "bsp_bytes": game_bsp.stat().st_size,
            "bsp_sha256": sha(game_bsp),
            "nav_bytes": game_nav.stat().st_size,
            "nav_sha256": sha(game_nav),
        },
        "pass": True,
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    TMP.unlink()
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
