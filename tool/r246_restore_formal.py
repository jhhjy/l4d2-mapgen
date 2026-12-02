# -*- coding: utf-8 -*-
"""R246：恢复 island_c2 正式 BSP/NAV，删除临时相机资源。

只恢复游戏目录副本，不改源 VMF/BSP/NAV。
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = Path(r"D:\L4D2_Work\r246_island_c2_wetsand_20261201-100421")
FORMAL_BSP_KEEP = BACKUP / "game_island_c2_post.bsp"
FORMAL_NAV_KEEP = BACKUP / "game_island_c2_post.nav"
CAM_BSP = ROOT / "maps" / "_r246_camera_final.bsp"
CAM_NAV = ROOT / "maps" / "_r246_camera_final.nav"
GAME_BSP = GAME / "maps" / "island_c2.bsp"
GAME_NAV = GAME / "maps" / "island_c2.nav"
GAME_SCRIPT = GAME / "scripts" / "vscripts" / "r246_camera.nut"
CAM_ADDON = GAME / "addons" / "zzzz_r246_camera.vpk"
OUT = ROOT / "reports" / "r246_island_c2_camera_cleanup.json"


def sha(path: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> int:
    """恢复正式文件并写审计。"""
    if not FORMAL_BSP_KEEP.exists() or not FORMAL_NAV_KEEP.exists():
        raise RuntimeError("正式 BSP/NAV 备份缺失")
    shutil.copy2(FORMAL_BSP_KEEP, GAME_BSP)
    shutil.copy2(FORMAL_NAV_KEEP, GAME_NAV)
    GAME_SCRIPT.unlink(missing_ok=True)
    CAM_ADDON.unlink(missing_ok=True)
    CAM_BSP.unlink(missing_ok=True)
    CAM_NAV.unlink(missing_ok=True)

    audit = {
        "round": "R246",
        "map": "island_c2",
        "formal_bsp": {"bytes": GAME_BSP.stat().st_size, "sha256": sha(GAME_BSP)},
        "formal_nav": {"bytes": GAME_NAV.stat().st_size, "sha256": sha(GAME_NAV)},
        "camera_script_exists": GAME_SCRIPT.exists(),
        "camera_addon_exists": CAM_ADDON.exists(),
        "camera_bsp_exists": CAM_BSP.exists(),
        "camera_nav_exists": CAM_NAV.exists(),
        "source_bsp_matches_game": sha(ROOT / "maps" / "campaign" / "island_c2.bsp") == sha(GAME_BSP),
        "formal_nav_matches_backup": sha(GAME_NAV) == sha(FORMAL_NAV_KEEP),
    }
    audit["pass"] = (
        not audit["camera_script_exists"]
        and not audit["camera_addon_exists"]
        and not audit["camera_bsp_exists"]
        and not audit["camera_nav_exists"]
        and audit["source_bsp_matches_game"]
        and audit["formal_nav_matches_backup"]
    )
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0 if audit["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
