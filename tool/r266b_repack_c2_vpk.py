# -*- coding: utf-8 -*-
"""R266b：把正式 maze_c2 BSP/NAV 同步进 maze_campaign.vpk，其余条目保持原样。"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
VPK_CUR = MAPS / "maze_campaign.vpk"
NEW_BSP = MAPS / "maze_c2.bsp"
NEW_NAV = MAPS / "maze_c2.nav"
VPK_EXE = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vpk.exe")
STAGE = Path(r"D:\L4D2_Work\r266b_vpk_stage") / "maze_campaign"
BACKUP = Path(r"D:\L4D2_Work") / f"r266b_maze_c2_vpk_{datetime.now():%Y%m%d-%H%M%S}"
OUT = ROOT / "reports" / "r266b_maze_c2_vpk_audit.json"


def sha(data: bytes) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def key_str(name) -> str:
    """把 VPK 条目名统一成斜杠字符串，便于比较。"""
    return "/".join(name) if isinstance(name, tuple) else str(name).replace("\\", "/")


def main() -> int:
    if not NEW_BSP.exists() or not NEW_NAV.exists():
        raise SystemExit("缺少正式 maze_c2 BSP/NAV")
    if not VPK_EXE.exists():
        raise SystemExit(f"缺少 vpk.exe: {VPK_EXE}")
    BACKUP.mkdir(parents=True, exist_ok=True)
    shutil.copy2(VPK_CUR, BACKUP / "maze_campaign_pre.vpk")

    old = VPK(str(BACKUP / "maze_campaign_pre.vpk"))
    names = list(old.filenames())
    keys = [key_str(n) for n in names]
    old_digest = {key_str(n): sha(old[n].read()) for n in names}

    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir(parents=True)
    old.extract_all(str(STAGE))
    shutil.copy2(NEW_BSP, STAGE / "maps" / "maze_c2.bsp")
    shutil.copy2(NEW_NAV, STAGE / "maps" / "maze_c2.nav")

    subprocess.run([str(VPK_EXE), STAGE.name], cwd=str(STAGE.parent), check=True,
                   capture_output=True, text=True)
    packed = STAGE.parent / (STAGE.name + ".vpk")
    if not packed.exists():
        raise RuntimeError("vpk.exe 未生成新包")

    new = VPK(str(packed))
    new_names = list(new.filenames())
    if sorted(key_str(n) for n in new_names) != sorted(keys):
        raise RuntimeError("VPK 条目列表变化")
    new_digest = {key_str(n): sha(new[n].read()) for n in new_names}
    changed = sorted(k for k in keys if new_digest[k] != old_digest[k])
    expected = ["maps/maze_c2.bsp", "maps/maze_c2.nav"]
    if changed != expected:
        raise RuntimeError(f"变化条目异常: {changed}")
    if sha(new["maps", "maze_c2.bsp"].read()) != sha(NEW_BSP.read_bytes()):
        raise RuntimeError("包内 c2 BSP 与正式文件不一致")
    if sha(new["maps", "maze_c2.nav"].read()) != sha(NEW_NAV.read_bytes()):
        raise RuntimeError("包内 c2 NAV 与正式文件不一致")
    if sha(new["maps", "maze_c3.bsp"].read()) != old_digest["maps/maze_c3.bsp"]:
        raise RuntimeError("c3 BSP 被意外改动")

    shutil.copy2(packed, VPK_CUR)
    result = {
        "round": "R266b",
        "map": "maze_c2",
        "backup_pre_vpk": str(BACKUP / "maze_campaign_pre.vpk"),
        "old_vpk_bytes": (BACKUP / "maze_campaign_pre.vpk").stat().st_size,
        "old_vpk_sha256": sha((BACKUP / "maze_campaign_pre.vpk").read_bytes()),
        "new_vpk_bytes": VPK_CUR.stat().st_size,
        "new_vpk_sha256": sha(VPK_CUR.read_bytes()),
        "entries": len(keys),
        "changed": changed,
        "c2_bsp_pack_bytes": new["maps", "maze_c2.bsp"].size,
        "c2_bsp_pack_sha256": sha(new["maps", "maze_c2.bsp"].read()),
        "c2_bsp_file_sha256": sha(NEW_BSP.read_bytes()),
        "c2_nav_pack_bytes": new["maps", "maze_c2.nav"].size,
        "c2_nav_pack_sha256": sha(new["maps", "maze_c2.nav"].read()),
        "c2_nav_file_sha256": sha(NEW_NAV.read_bytes()),
        "c3_bsp_unchanged": new_digest["maps/maze_c3.bsp"] == old_digest["maps/maze_c3.bsp"],
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
