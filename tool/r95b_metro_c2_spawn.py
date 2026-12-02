# -*- coding: utf-8 -*-
"""R95b：修正 metro_c2 出生视角贴墙。

只改 info_player_start 的 yaw：
- 原 yaw=-4.6°，眼睛高度前方 192 单位是实体墙；
- 新 yaw=-90°，同一高度净空到 512 单位上限；
- 坐标、地图几何、光照、VIS 都不改。
"""
from __future__ import annotations

import hashlib
import json
import shutil
from datetime import datetime
from pathlib import Path

from srctools import VMF
from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAMPAIGN = ROOT / "maps" / "campaign"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
NAME = "metro_c2"
VMF_PATH = CAMPAIGN / f"{NAME}.vmf"
BSP_PATH = CAMPAIGN / f"{NAME}.bsp"
GAME_PATH = GAME / "maps" / f"{NAME}.bsp"
OLD_YAW = -4.6
NEW_YAW = -90.0
KEY_LUMPS = ("LEAFS", "FACES", "LIGHTING", "LIGHTING_HDR", "VISIBILITY", "PAKFILE")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def main() -> int:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = ROOT / "maps" / f"r95b_metro_c2_spawn_{stamp}"
    backup.mkdir(parents=True)
    for src in (VMF_PATH, BSP_PATH, GAME_PATH):
        shutil.copy2(src, backup / f"{NAME}_{src.name}")

    vmf = VMF.parse(VMF_PATH)
    start = next(e for e in vmf.entities if e["classname"] == "info_player_start")
    old_angles = start["angles"]
    start["angles"] = f"0 {NEW_YAW:.1f} 0"

    before_bsp = BSP(str(BSP_PATH))
    before_keys = {k: sha(before_bsp.lumps[getattr(BSP_LUMPS, k)].data) for k in KEY_LUMPS}

    bsp = BSP(str(BSP_PATH))
    ent = next(e for e in bsp.ents.entities if e["classname"] == "info_player_start")
    if ent["angles"] != old_angles:
        raise SystemExit(f"BSP 角度与 VMF 不一致：{ent['angles']} vs {old_angles}")
    ent["angles"] = f"0 {NEW_YAW:.1f} 0"

    temp_vmf = backup / f"{NAME}_after.vmf"
    temp_bsp = backup / f"{NAME}_after.bsp"
    with temp_vmf.open("w", encoding="cp1251", newline="\n") as f:
        vmf.export(f, inc_version=False)
    shutil.copy2(BSP_PATH, temp_bsp)
    bsp.filename = str(temp_bsp)
    bsp.save()

    after_bsp = BSP(str(temp_bsp))
    after_keys = {k: sha(after_bsp.lumps[getattr(BSP_LUMPS, k)].data) for k in KEY_LUMPS}
    changed = [k for k in KEY_LUMPS if before_keys[k] != after_keys[k]]
    if changed:
        raise SystemExit(f"关键 lump 改了：{changed}")
    check_ent = next(e for e in after_bsp.ents.entities if e["classname"] == "info_player_start")
    if check_ent["angles"] != f"0 {NEW_YAW:.1f} 0":
        raise SystemExit(f"复验角度失败：{check_ent['angles']}")

    shutil.copy2(temp_vmf, VMF_PATH)
    shutil.copy2(temp_bsp, BSP_PATH)
    shutil.copy2(temp_bsp, GAME_PATH)

    result = {
        "round": "R95b",
        "map": NAME,
        "backup": str(backup),
        "old_angles": old_angles,
        "new_angles": f"0 {NEW_YAW:.1f} 0",
        "size_before": BSP_PATH.stat().st_size,
        "size_after": temp_bsp.stat().st_size,
        "sha256_after": sha(temp_bsp.read_bytes()),
        "game_sha256": sha(GAME_PATH.read_bytes()),
        "key_lumps_unchanged": True,
        "ents": len(list(after_bsp.ents.entities)),
    }
    (ROOT / "reports" / "r95b_metro_c2_spawn.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
