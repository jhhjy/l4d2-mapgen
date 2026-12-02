# -*- coding: utf-8 -*-
"""R250：只替换 maze_campaign.vpk 内的 maze_c3 BSP，保留其它条目原样。"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
BACKUP = Path(r"D:\L4D2_Work\r250_maze_c3_lowdeck_20261201-122323")
OLD_VPK = BACKUP / "maze_campaign_pre.vpk"
NEW_VPK = MAPS / "maze_campaign.vpk"
NEW_BSP = MAPS / "maze_c3.bsp"
NEW_NAV = MAPS / "maze_c3.nav"
STAGE_ROOT = Path(r"D:\L4D2_Work\r250_maze_c3_stage")
VPK_EXE = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vpk.exe")
OUT = ROOT / "reports" / "r250_maze_c3_vpk_audit.json"
REPLACE = ["maps/maze_c3.bsp"]


def sha(data: bytes) -> str:
    """返回内容 SHA256（大写）。"""
    return hashlib.sha256(data).hexdigest().upper()


def pack_dir(work: Path) -> Path:
    """vpk.exe 以目录名打包，输出同目录同名 VPK。"""
    subprocess.run([str(VPK_EXE), work.name], cwd=str(work.parent), check=True,
                   capture_output=True, text=True)
    packed = work.parent / (work.name + ".vpk")
    if not packed.exists():
        raise RuntimeError(f"vpk.exe 未生成 {packed}")
    return packed


def main() -> int:
    """解包、替换单条 BSP、逐条核对并安装到工程 maps。"""
    if not OLD_VPK.exists() or not NEW_BSP.exists():
        raise SystemExit("缺少旧 VPK 或新 BSP")
    old = VPK(str(OLD_VPK))
    names = sorted(old.filenames())
    old_digest = {n: sha(old[n].read()) for n in names}
    work = STAGE_ROOT / "maze_campaign"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    old.extract_all(str(work))
    shutil.copy2(NEW_BSP, work / "maps" / "maze_c3.bsp")
    if NEW_NAV.exists():
        shutil.copy2(NEW_NAV, work / "maps" / "maze_c3.nav")
    packed = pack_dir(work)
    new = VPK(str(packed))
    if sorted(new.filenames()) != names:
        raise RuntimeError("VPK 条目列表变化")
    changed = [n for n in names if sha(new[n].read()) != old_digest[n]]
    # 只允许 c3 BSP 变化；c3 NAV 若字节相同则不出现。
    if changed != REPLACE:
        raise RuntimeError(f"变化条目异常: {changed}")
    if sha(new["maps", "maze_c3.bsp"].read()) != sha(NEW_BSP.read_bytes()):
        raise RuntimeError("包内 c3 BSP 不一致")
    shutil.copy2(packed, NEW_VPK)
    result = {
        "round": "R250",
        "map": "maze_c3",
        "old_vpk_bytes": OLD_VPK.stat().st_size,
        "old_vpk_sha256": sha(OLD_VPK.read_bytes()),
        "new_vpk_bytes": NEW_VPK.stat().st_size,
        "new_vpk_sha256": sha(NEW_VPK.read_bytes()),
        "entries": len(names),
        "changed": changed,
        "c3_bsp_pack_bytes": new["maps", "maze_c3.bsp"].size,
        "c3_bsp_pack_sha256": sha(new["maps", "maze_c3.bsp"].read()),
        "c3_bsp_file_bytes": NEW_BSP.stat().st_size,
        "c3_bsp_file_sha256": sha(NEW_BSP.read_bytes()),
        "c3_nav_pack_bytes": new["maps", "maze_c3.nav"].size,
        "c3_nav_pack_sha256": sha(new["maps", "maze_c3.nav"].read()),
        "c2_bsp_unchanged": old["maps", "maze_c2.bsp"].read() == new["maps", "maze_c2.bsp"].read(),
        "maze_alone_bsp_unchanged": old["maps", "maze_alone.bsp"].read() == new["maps", "maze_alone.bsp"].read(),
        "game_addons_has_vpk": (Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\addons\maze_campaign.vpk")).exists(),
        "pass": True,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
