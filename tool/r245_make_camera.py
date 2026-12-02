# -*- coding: utf-8 -*-
"""R245：给正式 metro_c1 BSP 临时追加 logic_script 取证相机。

仅生成 _r245_camera_final.bsp/.nav，正式源 BSP 不动；取证后恢复游戏目录。
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import struct
from pathlib import Path

from srctools.bsp import BSP as BSPFile, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = Path(r"D:\L4D2_Work\r245_metro_c1_tactile_20261201-090651")
FINAL = ROOT / "maps" / "campaign" / "metro_c1.bsp"
CAM_BSP = ROOT / "maps" / "_r245_camera_final.bsp"
CAM_NAV = ROOT / "maps" / "_r245_camera_final.nav"
FORMAL_BSP_KEEP = BACKUP / "game_metro_c1_post.bsp"
FORMAL_NAV_KEEP = BACKUP / "game_metro_c1_post.nav"
OUT = ROOT / "reports" / "r245_camera_build.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> int:
    shutil.copy2(FINAL, CAM_BSP)
    b = BSPFile(CAM_BSP)
    raw = b.get_lump(BSP_LUMPS.ENTITIES).decode("utf-8", errors="replace")
    ids = [int(x) for x in re.findall(r'"hammerid"\s+"(\d+)"', raw)]
    new_id = (max(ids) + 1) if ids else 1
    if "r245_camera" in raw:
        raise RuntimeError("BSP 已含 r245_camera，拒绝重复注入")
    ent = (
        "{\n"
        f'\t"hammerid" "{new_id}"\n'
        '\t"classname" "logic_script"\n'
        '\t"origin" "-2100 -1487 -666"\n'
        '\t"vscripts" "r245_camera"\n'
        '\t"spawnflags" "0"\n'
        "}\n"
    )
    b.replace_lump("ENTITIES", BSP_LUMPS.ENTITIES, (raw.rstrip("\x00\r\n \t") + "\n" + ent).encode("utf-8"))
    b.save()

    b2 = BSPFile(CAM_BSP)
    ents = list(b2.ents.entities)
    scripts = [e.get("vscripts") for e in ents if e.get("classname") == "logic_script"]
    if "r245_camera" not in scripts:
        raise RuntimeError(f"相机脚本未注入：{scripts}")

    # 保存正式 BSP/NAV，随后生成相机 NAV 并安装到游戏目录。
    if not FORMAL_BSP_KEEP.exists():
        shutil.copy2(GAME / "maps" / "metro_c1.bsp", FORMAL_BSP_KEEP)
    if not FORMAL_NAV_KEEP.exists():
        shutil.copy2(GAME / "maps" / "metro_c1.nav", FORMAL_NAV_KEEP)
    nav = bytearray(FORMAL_NAV_KEEP.read_bytes())
    old_size = struct.unpack_from("<I", nav, 12)[0]
    struct.pack_into("<I", nav, 12, CAM_BSP.stat().st_size)
    CAM_NAV.write_bytes(bytes(nav))

    shutil.copy2(CAM_BSP, GAME / "maps" / "metro_c1.bsp")
    shutil.copy2(CAM_NAV, GAME / "maps" / "metro_c1.nav")
    (GAME / "scripts" / "vscripts").mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "tool" / "r245_camera.nut", GAME / "scripts" / "vscripts" / "r245_camera.nut")

    audit = {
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
        "game_bsp_sha256": sha(GAME / "maps" / "metro_c1.bsp"),
        "game_nav_sha256": sha(GAME / "maps" / "metro_c1.nav"),
        "camera_script": str(GAME / "scripts" / "vscripts" / "r245_camera.nut"),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
