# -*- coding: utf-8 -*-
"""R252：maze_alone 包内 BSP/NAV 与游戏载入 smoke 的最终对账。

只读 JSON/console/截图；不改地图、不改 VPK。用于证明包内
maze_alone.bsp/.nav 与 R241 后的 loose 文件一致，且临时测试包能载入。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VPK_PATH = ROOT / "maps" / "maze_campaign.vpk"
BSP = ROOT / "maps" / "maze_alone.bsp"
NAV = ROOT / "maps" / "maze_alone.nav"
CONSOLE = ROOT / "reports" / "r252_maze_alone_pack_console.log"
SHOT = ROOT / "reports" / "r252_maze_alone_pack_smoke.png"
OUT = ROOT / "reports" / "r252_maze_alone_pack_audit.json"
TEST_ADDON = GAME / "addons" / "zzzz_r252_maze_campaign_test.vpk"
BAD_PATTERNS = (
    "Error reading material",
    "Material not found",
    "not precached",
    "CModelLoader",
    "MapEntity",
    "Engine Error",
    "Leak",
    "classname missing",
    "missing stringtable dictionary",
    "This map is not final",
    "Unable to load",
    "Failed to load",
)


def sha(path: Path) -> str:
    """SHA256 大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> int:
    """输出包/游戏/截图三项对账。"""
    vpk = VPK(str(VPK_PATH))
    pack_bsp = vpk["maps", "maze_alone.bsp"].read()
    pack_nav = vpk["maps", "maze_alone.nav"].read()
    text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
    bad = [pattern for pattern in BAD_PATTERNS if pattern in text]
    with Image.open(SHOT) as image:
        size = list(image.size)

    audit = {
        "round": "R252",
        "map": "maze_alone",
        "vpk": {
            "path": str(VPK_PATH),
            "bytes": VPK_PATH.stat().st_size,
            "sha256": sha(VPK_PATH),
            "entries": len(vpk),
        },
        "pack_alone_bsp": {
            "bytes": len(pack_bsp),
            "sha256": hashlib.sha256(pack_bsp).hexdigest().upper(),
            "matches_loose": pack_bsp == BSP.read_bytes(),
        },
        "pack_alone_nav": {
            "bytes": len(pack_nav),
            "sha256": hashlib.sha256(pack_nav).hexdigest().upper(),
            "matches_loose": pack_nav == NAV.read_bytes(),
        },
        "loose_bsp": {
            "bytes": BSP.stat().st_size,
            "sha256": sha(BSP),
            "matches_game": BSP.read_bytes() == (GAME / "maps" / "maze_alone.bsp").read_bytes(),
        },
        "loose_nav": {
            "bytes": NAV.stat().st_size,
            "sha256": sha(NAV),
            "matches_game": NAV.read_bytes() == (GAME / "maps" / "maze_alone.nav").read_bytes(),
        },
        "console": {
            "path": str(CONSOLE),
            "bytes": CONSOLE.stat().st_size,
            "sha256": sha(CONSOLE),
            "map_lines": text.count("Map: maze_alone"),
            "fatal": text.count("FATAL ERROR"),
            "dct_warning": text.count("missing stringtable dictionary"),
            "console_bad": bad,
        },
        "screenshot": {
            "path": str(SHOT),
            "size": size,
            "sha256": sha(SHOT),
        },
        "test_addon_removed": not TEST_ADDON.exists(),
        "game_addons_has_active_maze_vpk": (GAME / "addons" / "maze_campaign.vpk").exists(),
        "targeted_r247": {
            "source_exists": BSP.exists() and NAV.exists(),
            "game_match": BSP.read_bytes() == (GAME / "maps" / "maze_alone.bsp").read_bytes(),
            "pack_bsp_match": pack_bsp == BSP.read_bytes(),
            "pack_nav_match": pack_nav == NAV.read_bytes(),
            "dct_present": b"stringtable_dictionary.dct" in pack_bsp,
        },
        "pass": (
            pack_bsp == BSP.read_bytes()
            and pack_nav == NAV.read_bytes()
            and BSP.read_bytes() == (GAME / "maps" / "maze_alone.bsp").read_bytes()
            and NAV.read_bytes() == (GAME / "maps" / "maze_alone.nav").read_bytes()
            and not bad
            and text.count("Map: maze_alone") == 1
            and text.count("FATAL ERROR") == 0
            and text.count("missing stringtable dictionary") == 0
            and size == [1280, 720]
            and not TEST_ADDON.exists()
        ),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0 if audit["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
