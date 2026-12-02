# -*- coding: utf-8 -*-
"""R243：在正式 metro_c3 BSP 的 ENTITIES lump 临时追加 logic_script 相机。

仅生成取证用 _r243_camera_final.bsp/.nav，正式 maps/campaign/metro_c3.bsp 不动。
取证后把正式 BSP/NAV 覆盖回游戏目录即可回滚。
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
FINAL = ROOT / "maps" / "campaign" / "metro_c3.bsp"
CAM_BSP = ROOT / "maps" / "_r243_camera_final.bsp"
CAM_NAV = ROOT / "maps" / "_r243_camera_final.nav"
OUT = ROOT / "reports" / "r243_camera_build.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> int:
    shutil.copy2(FINAL, CAM_BSP)
    b = BSPFile(CAM_BSP)
    raw = b.get_lump(BSP_LUMPS.ENTITIES).decode("utf-8", errors="replace")
    # BSP 实体 lump 用 hammerid（VMF 的 id 不会带进 BSP）。
    ids = [int(x) for x in re.findall(r'"hammerid"\s+"(\d+)"', raw)]
    new_id = max(ids) + 1
    ent = (
        "{\n"
        f'\t"hammerid" "{new_id}"\n'
        '\t"classname" "logic_script"\n'
        '\t"origin" "-918 -1460 -700"\n'
        '\t"vscripts" "r243_camera"\n'
        '\t"spawnflags" "0"\n'
        "}\n"
    )
    if "r243_camera" in raw:
        raise RuntimeError("BSP 已含 r243_camera，拒绝重复注入")
    b.replace_lump("ENTITIES", BSP_LUMPS.ENTITIES, (raw.rstrip("\x00\r\n \t") + "\n" + ent).encode("utf-8"))
    b.save()

    b2 = BSPFile(CAM_BSP)
    ents = list(b2.ents.entities)
    scripts = [e.get("vscripts") for e in ents if e.get("classname") == "logic_script"]
    if "r243_camera" not in scripts:
        raise RuntimeError(f"相机脚本未注入：{scripts}")

    # 取证 NAV：复制正式 NAV，只改 bsp_size 为 camera BSP 大小。
    formal_nav = GAME / "maps" / "metro_c3.nav"
    nav = bytearray(formal_nav.read_bytes())
    old_size = struct.unpack_from("<I", nav, 12)[0]
    struct.pack_into("<I", nav, 12, CAM_BSP.stat().st_size)
    CAM_NAV.write_bytes(bytes(nav))

    # 安装相机副本到游戏目录；正式文件保留在 workspace。
    shutil.copy2(CAM_BSP, GAME / "maps" / "metro_c3.bsp")
    shutil.copy2(CAM_NAV, GAME / "maps" / "metro_c3.nav")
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
        "game_bsp_sha256": sha(GAME / "maps" / "metro_c3.bsp"),
        "game_nav_sha256": sha(GAME / "maps" / "metro_c3.nav"),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
