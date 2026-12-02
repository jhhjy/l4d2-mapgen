# -*- coding: utf-8 -*-
"""R249：给 maze_c2 新旧 BSP 临时注入同一个取证相机。

用法：python r249_make_camera.py before|after
- before：旧 BSP（U 台前），after：新 campaign BSP（U 台后）
仅生成 _r249_camera_<tag>.bsp/.nav 并安装到游戏目录，正式源 BSP 不动。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import struct
from pathlib import Path

from srctools.bsp import BSP as BSPFile, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = Path(r"D:\L4D2_Work\r249_maze_c2_uturn_20261201-113157")
FORMAL_ROOT = ROOT / "maps" / "maze_c2.bsp"
FORMAL_GAME = GAME / "maps" / "maze_c2.bsp"
FORMAL_NAV_GAME = GAME / "maps" / "maze_c2.nav"
FORMAL_GAME_KEEP = BACKUP / "game_maze_c2_post.bsp"
FORMAL_NAV_KEEP = BACKUP / "game_maze_c2_post.nav"


def sha(path: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> int:
    """注入相机并安装临时 BSP/NAV。"""
    ap = argparse.ArgumentParser()
    ap.add_argument("tag", choices=["before", "after"])
    args = ap.parse_args()
    tag = args.tag
    if tag == "before":
        src = BACKUP / "maze_c2_pre.bsp"
    else:
        src = ROOT / "maps" / "campaign" / "maze_c2.bsp"
    cam_bsp = ROOT / "maps" / f"_r249_camera_{tag}.bsp"
    cam_nav = ROOT / "maps" / f"_r249_camera_{tag}.nav"
    audit_path = ROOT / "reports" / f"r249_maze_c2_camera_build_{tag}.json"

    shutil.copy2(src, cam_bsp)
    b = BSPFile(cam_bsp)
    raw = b.get_lump(BSP_LUMPS.ENTITIES).decode("utf-8", errors="replace")
    if "r249_camera" in raw:
        raise RuntimeError("BSP 已含 r249_camera，拒绝重复注入")
    ids = [int(x) for x in re.findall(r'"hammerid"\s+"(\d+)"', raw)]
    new_id = (max(ids) + 1) if ids else 1
    ent = (
        "{\n"
        f'\t"hammerid" "{new_id}"\n'
        '\t"classname" "logic_script"\n'
        '\t"origin" "-3000 -3000 200"\n'
        '\t"vscripts" "r249_camera"\n'
        '\t"spawnflags" "0"\n'
        "}\n"
    )
    b.replace_lump("ENTITIES", BSP_LUMPS.ENTITIES, (raw.rstrip("\x00\r\n \t") + "\n" + ent).encode("utf-8"))
    b.save()

    b2 = BSPFile(cam_bsp)
    ents = list(b2.ents.entities)
    scripts = [e.get("vscripts") for e in ents if e.get("classname") == "logic_script"]
    if "r249_camera" not in scripts:
        raise RuntimeError(f"相机脚本未注入：{scripts}")

    # 保存正式游戏 BSP/NAV，随后把临时相机 BSP/NAV 放进 loose maps。
    if not FORMAL_GAME_KEEP.exists():
        shutil.copy2(FORMAL_GAME, FORMAL_GAME_KEEP)
    if not FORMAL_NAV_KEEP.exists():
        shutil.copy2(FORMAL_NAV_GAME, FORMAL_NAV_KEEP)
    nav = bytearray(FORMAL_NAV_KEEP.read_bytes())
    struct.pack_into("<I", nav, 12, cam_bsp.stat().st_size)
    cam_nav.write_bytes(bytes(nav))

    shutil.copy2(cam_bsp, FORMAL_GAME)
    shutil.copy2(cam_nav, FORMAL_NAV_GAME)
    (GAME / "scripts" / "vscripts").mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "tool" / "r249_camera.nut", GAME / "scripts" / "vscripts" / "r249_camera.nut")

    audit = {
        "round": "R249",
        "tag": tag,
        "source": str(src),
        "source_bytes": src.stat().st_size,
        "source_sha256": sha(src),
        "camera_bsp": str(cam_bsp),
        "camera_bsp_bytes": cam_bsp.stat().st_size,
        "camera_bsp_sha256": sha(cam_bsp),
        "entities": len(ents),
        "static_props": len(b2.props),
        "logic_scripts": scripts,
        "pak_entries": len(b2.pakfile.namelist()) if b2.pakfile else 0,
        "dct": [x for x in b2.pakfile.namelist() if x.endswith(".dct")] if b2.pakfile else [],
        "game_bsp_sha256": sha(FORMAL_GAME),
        "game_nav_sha256": sha(FORMAL_NAV_GAME),
        "camera_addon_present": (GAME / "addons" / "maze_campaign.vpk").exists(),
    }
    audit_path.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
