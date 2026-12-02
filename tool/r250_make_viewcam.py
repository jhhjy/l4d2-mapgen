# -*- coding: utf-8 -*-
"""R250：给 maze_c3 新图注入 point_viewcontrol，做不改玩家位置的取证。

camera 脚本把玩家搬到 y=1180 后会触发本图的 credits 换关（原因未定），
改用 point_viewcontrol 在同样机位看低台：玩家留在出生点，不碰任何
trigger；只截图，不改正式 BSP/NAV。
"""
from __future__ import annotations

import json
import hashlib
import re
import shutil
import struct
from pathlib import Path

from srctools.bsp import BSP as BSPFile, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = Path(r"D:\L4D2_Work\r250_maze_c3_lowdeck_20261201-122323")
SRC = ROOT / "maps" / "campaign" / "maze_c3.bsp"
FORMAL_GAME = GAME / "maps" / "maze_c3.bsp"
FORMAL_NAV = GAME / "maps" / "maze_c3.nav"
KEEP_BSP = BACKUP / "game_maze_c3_view_post.bsp"
KEEP_NAV = BACKUP / "game_maze_c3_view_post.nav"
VIEW_BSP = ROOT / "maps" / "_r250_view_after.bsp"
VIEW_NAV = ROOT / "maps" / "_r250_view_after.nav"
OUT = ROOT / "reports" / "r250_maze_c3_viewcam_build.json"


def sha(p: Path) -> str:
    """SHA256 大写。"""
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


def main() -> int:
    """注入 point_viewcontrol 并安装临时 BSP/NAV。"""
    if not KEEP_BSP.exists():
        shutil.copy2(FORMAL_GAME, KEEP_BSP)
    if not KEEP_NAV.exists():
        shutil.copy2(FORMAL_NAV, KEEP_NAV)
    shutil.copy2(SRC, VIEW_BSP)
    b = BSPFile(VIEW_BSP)
    raw = b.get_lump(BSP_LUMPS.ENTITIES).decode("utf-8", errors="replace")
    if "r250_view" in raw:
        raise RuntimeError("BSP 已含 r250_view，拒绝重复注入")
    ids = [int(x) for x in re.findall(r'"hammerid"\s+"(\d+)"', raw)]
    new_id = (max(ids) + 1) if ids else 1
    ent = (
        "{\n"
        f'\t"hammerid" "{new_id}"\n'
        '\t"classname" "point_viewcontrol"\n'
        '\t"targetname" "r250_view"\n'
        '\t"origin" "1920 1180 164"\n'
        '\t"angles" "14 90 0"\n'
        '\t"spawnflags" "1"\n'
        "}\n"
        "{\n"
        f'\t"hammerid" "{new_id + 1}"\n'
        '\t"classname" "logic_auto"\n'
        '\t"targetname" "r250_view_auto"\n'
        '\t"origin" "-3000 -3000 200"\n'
        '\t"OnMapSpawn" "r250_view,Enable,,0,-1"\n'
        "}\n"
    )
    b.replace_lump("ENTITIES", BSP_LUMPS.ENTITIES, (raw.rstrip("\x00\r\n \t") + "\n" + ent).encode("utf-8"))
    b.save()

    b2 = BSPFile(VIEW_BSP)
    ents = list(b2.ents.entities)
    views = [e for e in ents if e.get("classname") == "point_viewcontrol" and e.get("targetname") == "r250_view"]
    autos = [e for e in ents if e.get("classname") == "logic_auto" and e.get("targetname") == "r250_view_auto"]
    if not views or not autos:
        raise RuntimeError(f"viewcontrol 注入失败: views={len(views)} autos={len(autos)}")

    nav = bytearray(KEEP_NAV.read_bytes())
    struct.pack_into("<I", nav, 12, VIEW_BSP.stat().st_size)
    VIEW_NAV.write_bytes(bytes(nav))
    shutil.copy2(VIEW_BSP, FORMAL_GAME)
    shutil.copy2(VIEW_NAV, FORMAL_NAV)

    audit = {
        "round": "R250",
        "tag": "after_view",
        "source": str(SRC),
        "source_bytes": SRC.stat().st_size,
        "source_sha256": sha(SRC),
        "view_bsp": str(VIEW_BSP),
        "view_bsp_bytes": VIEW_BSP.stat().st_size,
        "view_bsp_sha256": sha(VIEW_BSP),
        "entities": len(ents),
        "static_props": len(b2.props),
        "views": [{"targetname": e.get("targetname"), "origin": e.get("origin"), "angles": e.get("angles")} for e in views],
        "autos": [{"targetname": e.get("targetname")} for e in autos],
        "pak_entries": len(b2.pakfile.namelist()) if b2.pakfile else 0,
        "game_bsp_sha256": sha(FORMAL_GAME),
        "game_nav_sha256": sha(FORMAL_NAV),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
