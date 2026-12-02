# -*- coding: utf-8 -*-
"""R241：把 staging camera 实体的 ENTITIES lump 注入最终 BSP，并生成取证用 BSP/NAV。

正式 maps/maze_alone.bsp 不动；只生成 _r241_camera_final.bsp，
取证后从正式文件重新覆盖游戏副本即可回滚。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
from pathlib import Path

from srctools.bsp import BSP as BSPFile, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
FINAL = ROOT / "maps" / "maze_alone.bsp"
FINAL_NAV = ROOT / "maps" / "maze_alone.nav"
CAM_STAGE = ROOT / "maps" / "_r241_camera.bsp"
CAM_BSP = ROOT / "maps" / "_r241_camera_final.bsp"
CAM_NAV = ROOT / "maps" / "_r241_camera_final.nav"
OUT = ROOT / "reports" / "r241_camera_build.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> int:
    cam_ents = BSPFile(CAM_STAGE).get_lump(BSP_LUMPS.ENTITIES)
    shutil.copy2(FINAL, CAM_BSP)
    b = BSPFile(CAM_BSP)
    b.replace_lump("ENTITIES", BSP_LUMPS.ENTITIES, cam_ents)
    b.save()
    b2 = BSPFile(CAM_BSP)
    ents = list(b2.ents.entities)
    scripts = [e.get("vscripts") for e in ents if e["classname"] == "logic_script"]
    if scripts != ["r241_camera"]:
        raise RuntimeError(f"camera logic_script 未注入：{scripts}")

    # 复制正式 NAV，并把 bsp_size 改成 camera BSP 大小；取证后换回正式 NAV。
    nav = bytearray(FINAL_NAV.read_bytes())
    old = struct.unpack_from("<I", nav, 12)[0]
    struct.pack_into("<I", nav, 12, CAM_BSP.stat().st_size)
    CAM_NAV.write_bytes(nav)

    shutil.copy2(CAM_BSP, GAME / "maps" / "maze_alone.bsp")
    shutil.copy2(CAM_NAV, GAME / "maps" / "maze_alone.nav")

    audit = {
        "final_bsp_bytes": FINAL.stat().st_size,
        "final_bsp_sha256": sha(FINAL),
        "camera_bsp_bytes": CAM_BSP.stat().st_size,
        "camera_bsp_sha256": sha(CAM_BSP),
        "entities": len(ents),
        "logic_scripts": scripts,
        "pak_entries": len(b2.pakfile.namelist()) if b2.pakfile else 0,
        "dct": [x for x in b2.pakfile.namelist() if x.endswith(".dct")] if b2.pakfile else [],
        "nav_old_bsp_size": old,
        "nav_camera_bsp_size": CAM_BSP.stat().st_size,
        "game_bsp_sha256": sha(GAME / "maps" / "maze_alone.bsp"),
        "game_nav_sha256": sha(GAME / "maps" / "maze_alone.nav"),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
