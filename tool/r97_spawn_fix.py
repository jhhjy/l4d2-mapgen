# -*- coding: utf-8 -*-
"""R97：统一修正剩余 6 张图的近墙出生朝向。

目标图与新 yaw：
- island_c1 -75，island_c2 15
- wheat_c1 15
- skyscraper_c1/c2/c3 -75
只改 info_player_start 的 yaw，不移动出生坐标。
改完分别重打 island_campaign / wheat_campaign。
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
TARGETS = {
    "island_c1": -75.0,
    "island_c2": 15.0,
    "wheat_c1": 15.0,
    "skyscraper_c1": -75.0,
    "skyscraper_c2": -75.0,
    "skyscraper_c3": -75.0,
}
KEY_LUMPS = ("LEAFS", "FACES", "LIGHTING", "LIGHTING_HDR", "VISIBILITY", "PAKFILE")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def main() -> int:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = ROOT / "maps" / f"r97_spawn_{stamp}"
    backup.mkdir(parents=True)
    items = []
    for name, new_yaw in TARGETS.items():
        vmf_path = CAMPAIGN / f"{name}.vmf"
        bsp_path = CAMPAIGN / f"{name}.bsp"
        game_path = GAME / "maps" / f"{name}.bsp"
        for src in (vmf_path, bsp_path, game_path):
            shutil.copy2(src, backup / f"{name}_{src.name}")

        vmf = VMF.parse(vmf_path)
        start = next(e for e in vmf.entities if e["classname"] == "info_player_start")
        old_angles = start["angles"]
        old_yaw = float(old_angles.split()[1])
        start["angles"] = f"0 {new_yaw:.1f} 0"

        before_bsp = BSP(str(bsp_path))
        before_keys = {k: sha(before_bsp.lumps[getattr(BSP_LUMPS, k)].data) for k in KEY_LUMPS}
        bsp = BSP(str(bsp_path))
        ent = next(e for e in bsp.ents.entities if e["classname"] == "info_player_start")
        if ent["angles"] != old_angles:
            raise SystemExit(f"{name} BSP/VMF 角度不一致")
        ent["angles"] = f"0 {new_yaw:.1f} 0"

        temp_vmf = backup / f"{name}_after.vmf"
        temp_bsp = backup / f"{name}_after.bsp"
        with temp_vmf.open("w", encoding="cp1251", newline="\n") as f:
            vmf.export(f, inc_version=False)
        shutil.copy2(bsp_path, temp_bsp)
        bsp.filename = str(temp_bsp)
        bsp.save()

        after_bsp = BSP(str(temp_bsp))
        check = next(e for e in after_bsp.ents.entities if e["classname"] == "info_player_start")
        if check["angles"] != f"0 {new_yaw:.1f} 0":
            raise SystemExit(f"{name} 复验角度失败")
        after_keys = {k: sha(after_bsp.lumps[getattr(BSP_LUMPS, k)].data) for k in KEY_LUMPS}
        changed = [k for k in KEY_LUMPS if before_keys[k] != after_keys[k]]
        if changed:
            raise SystemExit(f"{name} 关键 lump 变了 {changed}")

        shutil.copy2(temp_vmf, vmf_path)
        shutil.copy2(temp_bsp, bsp_path)
        shutil.copy2(temp_bsp, game_path)
        items.append({
            "map": name,
            "old_angles": old_angles,
            "old_yaw": old_yaw,
            "new_angles": f"0 {new_yaw:.1f} 0",
            "size": temp_bsp.stat().st_size,
            "sha256": sha(temp_bsp.read_bytes()),
            "game_sha256": sha(game_path.read_bytes()),
            "key_lumps_unchanged": True,
        })

    result = {"round": "R97", "backup": str(backup), "changed": len(items), "items": items}
    (ROOT / "reports" / "r97_spawn_fix.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
