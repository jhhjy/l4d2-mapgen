# -*- coding: utf-8 -*-
"""R248：给正式 island_c1 BSP 临时追加 logic_script 取证相机。

仅生成 _r248_camera_final.bsp/.nav，正式源 BSP 不动；取证后恢复游戏目录。
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import struct
import subprocess
from pathlib import Path

from srctools.bsp import BSP as BSPFile, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = Path(r"D:\L4D2_Work\r248_island_c1_wetsand_20261201-104622")
FINAL = ROOT / "maps" / "campaign" / "island_c1.bsp"
CAM_BSP = ROOT / "maps" / "_r248_camera_final.bsp"
CAM_NAV = ROOT / "maps" / "_r248_camera_final.nav"
FORMAL_BSP_KEEP = BACKUP / "game_island_c1_post.bsp"
FORMAL_NAV_KEEP = BACKUP / "game_island_c1_post.nav"
CAM_STAGE = Path(r"D:\L4D2_Work\r248_camera_stage")
CAM_ADDON = GAME / "addons" / "zzzz_r248_camera.vpk"
OUT = ROOT / "reports" / "r248_island_c1_camera_build.json"
VPK_EXE = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vpk.exe")


def sha(path: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> int:
    """复制正式 BSP，追加 logic_script 并生成临时 NAV。"""
    shutil.copy2(FINAL, CAM_BSP)
    b = BSPFile(CAM_BSP)
    raw = b.get_lump(BSP_LUMPS.ENTITIES).decode("utf-8", errors="replace")
    ids = [int(x) for x in re.findall(r'"hammerid"\s+"(\d+)"', raw)]
    new_id = (max(ids) + 1) if ids else 1
    if "r248_camera" in raw:
        raise RuntimeError("BSP 已含 r248_camera，拒绝重复注入")
    ent = (
        "{\n"
        f'\t"hammerid" "{new_id}"\n'
        '\t"classname" "logic_script"\n'
        '\t"origin" "-3000 -3000 200"\n'
        '\t"vscripts" "r248_camera"\n'
        '\t"spawnflags" "0"\n'
        "}\n"
    )
    b.replace_lump("ENTITIES", BSP_LUMPS.ENTITIES, (raw.rstrip("\x00\r\n \t") + "\n" + ent).encode("utf-8"))
    b.save()

    b2 = BSPFile(CAM_BSP)
    ents = list(b2.ents.entities)
    scripts = [e.get("vscripts") for e in ents if e.get("classname") == "logic_script"]
    if "r248_camera" not in scripts:
        raise RuntimeError(f"相机脚本未注入：{scripts}")

    # 保存正式 BSP/NAV，随后生成相机 NAV 并安装到游戏目录。
    if not FORMAL_BSP_KEEP.exists():
        shutil.copy2(GAME / "maps" / "island_c1.bsp", FORMAL_BSP_KEEP)
    if not FORMAL_NAV_KEEP.exists():
        shutil.copy2(GAME / "maps" / "island_c1.nav", FORMAL_NAV_KEEP)
    nav = bytearray(FORMAL_NAV_KEEP.read_bytes())
    old_size = struct.unpack_from("<I", nav, 12)[0]
    struct.pack_into("<I", nav, 12, CAM_BSP.stat().st_size)
    CAM_NAV.write_bytes(bytes(nav))

    shutil.copy2(CAM_BSP, GAME / "maps" / "island_c1.bsp")
    shutil.copy2(CAM_NAV, GAME / "maps" / "island_c1.nav")
    (GAME / "scripts" / "vscripts").mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "tool" / "r248_camera.nut", GAME / "scripts" / "vscripts" / "r248_camera.nut")

    # 关键：island_campaign.vpk 内的正式 BSP 会压过游戏目录 loose BSP，
    # 因此额外做一个 zzzz_ 前缀的小 VPK，最后挂载并覆盖同名地图。
    if CAM_STAGE.exists():
        shutil.rmtree(CAM_STAGE)
    (CAM_STAGE / "maps").mkdir(parents=True)
    shutil.copy2(CAM_BSP, CAM_STAGE / "maps" / "island_c1.bsp")
    shutil.copy2(CAM_NAV, CAM_STAGE / "maps" / "island_c1.nav")
    subprocess.run([str(VPK_EXE), str(CAM_STAGE)], cwd=str(CAM_STAGE.parent),
                   check=True, capture_output=True, text=True)
    packed = CAM_STAGE.parent / f"{CAM_STAGE.name}.vpk"
    shutil.copy2(packed, CAM_ADDON)

    audit = {
        "round": "R248",
        "map": "island_c1",
        "formal_bsp_bytes": FINAL.stat().st_size,
        "formal_bsp_sha256": sha(FINAL),
        "camera_bsp_bytes": CAM_BSP.stat().st_size,
        "camera_bsp_sha256": sha(CAM_BSP),
        "entities": len(ents),
        "logic_scripts": scripts,
        "pak_entries": len(b2.pakfile.namelist()) if b2.pakfile else 0,
        "dct": [x for x in b2.pakfile.namelist() if x.endswith(".dct")] if b2.pakfile else [],
        "nav_old_bsp_size": old_size,
        "nav_camera_bsp_size": CAM_BSP.stat().st_size,
        "game_bsp_sha256": sha(GAME / "maps" / "island_c1.bsp"),
        "game_nav_sha256": sha(GAME / "maps" / "island_c1.nav"),
        "camera_script": str(GAME / "scripts" / "vscripts" / "r248_camera.nut"),
        "camera_addon": str(CAM_ADDON),
        "camera_addon_bytes": CAM_ADDON.stat().st_size,
        "camera_addon_sha256": sha(CAM_ADDON),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
