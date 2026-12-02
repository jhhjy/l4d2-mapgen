# -*- coding: utf-8 -*-
"""R255：只读审计已重打的 maze_campaign.vpk，确认只变 c2 NAV。"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OLD_VPK = Path(r"D:\L4D2_Work\r255_maze_c2_nav_vpk_20261201-165945\maze_campaign_pre.vpk")
NEW_VPK = ROOT / "maps" / "maze_campaign.vpk"
NEW_NAV = ROOT / "maps" / "maze_c2.nav"
NEW_BSP = ROOT / "maps" / "maze_c2.bsp"
OUT = ROOT / "reports" / "r255_maze_c2_vpk_audit.json"


def sha(data: bytes) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def main() -> int:
    """逐条对比新旧包，确保只替换了 c2 NAV。"""
    old = VPK(str(OLD_VPK))
    new = VPK(str(NEW_VPK))
    names = sorted(old.filenames())
    if sorted(new.filenames()) != names:
        raise SystemExit("条目列表变化")
    changed = [n for n in names if sha(old[n].read()) != sha(new[n].read())]
    result = {
        "round": "R255",
        "map": "maze_c2",
        "old_vpk_bytes": OLD_VPK.stat().st_size,
        "old_vpk_sha256": sha(OLD_VPK.read_bytes()),
        "new_vpk_bytes": NEW_VPK.stat().st_size,
        "new_vpk_sha256": sha(NEW_VPK.read_bytes()),
        "entries": len(names),
        "changed": changed,
        "changed_expected": ["maps/maze_c2.nav"],
        "c2_nav_pack_bytes": new["maps", "maze_c2.nav"].size,
        "c2_nav_pack_sha256": sha(new["maps", "maze_c2.nav"].read()),
        "c2_nav_file_bytes": NEW_NAV.stat().st_size,
        "c2_nav_file_sha256": sha(NEW_NAV.read_bytes()),
        "c2_nav_matches_file": new["maps", "maze_c2.nav"].read() == NEW_NAV.read_bytes(),
        "c2_bsp_pack_sha256": sha(new["maps", "maze_c2.bsp"].read()),
        "c2_bsp_file_sha256": sha(NEW_BSP.read_bytes()),
        "c2_bsp_matches_file": new["maps", "maze_c2.bsp"].read() == NEW_BSP.read_bytes(),
        "c2_bsp_unchanged": sha(old["maps", "maze_c2.bsp"].read()) == sha(new["maps", "maze_c2.bsp"].read()),
        "c3_bsp_unchanged": sha(old["maps", "maze_c3.bsp"].read()) == sha(new["maps", "maze_c3.bsp"].read()),
        "maze_alone_bsp_unchanged": sha(old["maps", "maze_alone.bsp"].read()) == sha(new["maps", "maze_alone.bsp"].read()),
        "game_addons_has_vpk": Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\addons\maze_campaign.vpk").exists(),
    }
    result["pass"] = (
        result["changed"] == result["changed_expected"]
        and result["c2_nav_matches_file"]
        and result["c2_bsp_matches_file"]
        and result["c2_bsp_unchanged"]
        and result["c3_bsp_unchanged"]
        and result["maze_alone_bsp_unchanged"]
    )
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
