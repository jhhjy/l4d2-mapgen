# -*- coding: utf-8 -*-
"""R255：只替换 maze_campaign.vpk 内的 maze_c2.nav，保留其余 190 条原样。"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
BACKUP = Path(r"D:\L4D2_Work\r255_maze_c2_nav_vpk_20261201-165945")
OLD_VPK = BACKUP / "maze_campaign_pre.vpk"
NEW_VPK = MAPS / "maze_campaign.vpk"
NEW_NAV = MAPS / "maze_c2.nav"
NEW_BSP = MAPS / "maze_c2.bsp"
STAGE_ROOT = Path(r"D:\L4D2_Work\r255_vpk_stage")
VPK_EXE = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vpk.exe")
OUT = ROOT / "reports" / "r255_maze_c2_vpk_audit.json"
REPLACE = ["maps/maze_c2.nav"]


def sha(data: bytes) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def pack_dir(work: Path) -> Path:
    """调用官方 vpk.exe 以目录名完整重建。"""
    subprocess.run([str(VPK_EXE), work.name], cwd=str(work.parent), check=True,
                   capture_output=True, text=True)
    packed = work.parent / (work.name + ".vpk")
    if not packed.exists():
        raise RuntimeError(f"vpk.exe 未生成 {packed}")
    return packed


def main() -> int:
    """先备份当前包，再解包、替换 c2 NAV、重建并逐条审计。"""
    if not NEW_NAV.exists() or not NEW_BSP.exists():
        raise SystemExit("缺少正式 maze_c2.nav/bsp")
    BACKUP.mkdir(parents=True, exist_ok=True)
    if not OLD_VPK.exists():
        shutil.copy2(NEW_VPK, OLD_VPK)

    old = VPK(str(OLD_VPK))
    names = sorted(old.filenames())
    old_digest = {n: sha(old[n].read()) for n in names}
    work = STAGE_ROOT / "maze_campaign"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    old.extract_all(str(work))
    shutil.copy2(NEW_NAV, work / "maps" / "maze_c2.nav")
    packed = pack_dir(work)

    new = VPK(str(packed))
    if sorted(new.filenames()) != names:
        raise RuntimeError("VPK 条目列表变化")
    changed = [n for n in names if sha(new[n].read()) != old_digest[n]]
    if changed != REPLACE:
        raise RuntimeError(f"变化条目异常: {changed}")
    if sha(new["maps", "maze_c2.nav"].read()) != sha(NEW_NAV.read_bytes()):
        raise RuntimeError("包内 c2 NAV 与正式文件不一致")
    if new["maps", "maze_c2.bsp"].read() != old["maps", "maze_c2.bsp"].read():
        raise RuntimeError("c2 BSP 被意外改动")
    if new["maps", "maze_c2.bsp"].read() != NEW_BSP.read_bytes():
        raise RuntimeError("包内 c2 BSP 与正式 BSP 不一致")

    shutil.copy2(packed, NEW_VPK)
    result = {
        "round": "R255",
        "map": "maze_c2",
        "old_vpk_bytes": OLD_VPK.stat().st_size,
        "old_vpk_sha256": sha(OLD_VPK.read_bytes()),
        "new_vpk_bytes": NEW_VPK.stat().st_size,
        "new_vpk_sha256": sha(NEW_VPK.read_bytes()),
        "entries": len(names),
        "changed": changed,
        "c2_nav_pack_bytes": new["maps", "maze_c2.nav"].size,
        "c2_nav_pack_sha256": sha(new["maps", "maze_c2.nav"].read()),
        "c2_nav_file_bytes": NEW_NAV.stat().st_size,
        "c2_nav_file_sha256": sha(NEW_NAV.read_bytes()),
        "c2_bsp_pack_bytes": new["maps", "maze_c2.bsp"].size,
        "c2_bsp_pack_sha256": sha(new["maps", "maze_c2.bsp"].read()),
        "c2_bsp_file_sha256": sha(NEW_BSP.read_bytes()),
        "c3_bsp_unchanged": sha(new["maps", "maze_c3.bsp"].read()) == old_digest[("maps", "maze_c3.bsp")],
        "maze_alone_bsp_unchanged": sha(new["maps", "maze_alone.bsp"].read()) == old_digest[("maps", "maze_alone.bsp")],
        "game_addons_has_vpk": Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\addons\maze_campaign.vpk").exists(),
        "pass": True,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
