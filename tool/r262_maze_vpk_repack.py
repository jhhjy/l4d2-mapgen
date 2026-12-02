# -*- coding: utf-8 -*-
"""R262：把 R261 正式 maze_alone BSP/NAV 同步进 maze_campaign.vpk。

背景：R262 全量巡检唯一核心失败是包内 maze_alone.bsp 仍是 R241 的
48D09FC4...；当前 loose/游戏 BSP 已是 R261 的 381C39B0...
如果该包以后被放进 addons，会静默覆盖 R261 钢坡。本脚本只替换包内
maze_alone 的 BSP/NAV，不重编译地图、不改 VMF。
"""
from __future__ import annotations

import hashlib
import io
import json
import shutil
import struct
import subprocess
import zipfile
from pathlib import Path

from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
BACKUP = Path(r"D:\L4D2_Work\r262_maze_vpk_20261201-2314")
SOURCE_VPK = BACKUP / "maze_campaign_pre.vpk"
NEW_VPK = MAPS / "maze_campaign.vpk"
NEW_BSP = MAPS / "maze_alone.bsp"
NEW_NAV = MAPS / "maze_alone.nav"
STAGE_ROOT = Path(r"D:\L4D2_Work\r262_maze_vpk_stage")
VPK_EXE = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vpk.exe")
OUT = ROOT / "reports" / "r262_maze_vpk_audit.json"
REPLACE = ["maps/maze_alone.bsp", "maps/maze_alone.nav"]


def sha(data: bytes) -> str:
    """内容 SHA256（大写）。"""
    return hashlib.sha256(data).hexdigest().upper()


def bsp_has_dct(bsp_bytes: bytes) -> bool:
    """检查 BSP 内部 PAK 是否带 stringtable_dictionary.dct。"""
    pak_off, pak_len, _, _ = struct.unpack_from("<iiii", bsp_bytes, 12 + 40 * 16)
    with zipfile.ZipFile(io.BytesIO(bsp_bytes[pak_off:pak_off + pak_len])) as pak_zip:
        return "stringtable_dictionary.dct" in pak_zip.namelist()


def pack_dir(work: Path) -> Path:
    """用 vpk.exe 以目录名打包，输出同目录同名 VPK。"""
    proc = subprocess.run(
        [str(VPK_EXE), work.name],
        cwd=str(work.parent),
        check=True,
        capture_output=True,
        text=True,
    )
    packed = work.parent / (work.name + ".vpk")
    if not packed.exists():
        raise RuntimeError(f"vpk.exe 未生成 {packed}: {proc.stdout[-500:]} {proc.stderr[-500:]}")
    return packed


def main() -> int:
    """解包、替换两个条目、重新打包并逐项审计。"""
    if not SOURCE_VPK.exists() or not NEW_BSP.exists() or not NEW_NAV.exists():
        raise SystemExit("缺少改前 VPK、loose BSP 或 loose NAV")

    old = VPK(str(SOURCE_VPK))
    names = sorted(old.filenames())
    old_digest = {name: sha(old[name].read()) for name in names}
    old_bsp = old["maps", "maze_alone.bsp"].read()
    old_nav = old["maps", "maze_alone.nav"].read()

    work = STAGE_ROOT / "maze_campaign"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    old.extract_all(str(work))
    shutil.copy2(NEW_BSP, work / "maps" / "maze_alone.bsp")
    shutil.copy2(NEW_NAV, work / "maps" / "maze_alone.nav")
    packed = pack_dir(work)

    new = VPK(str(packed))
    if sorted(new.filenames()) != names:
        raise RuntimeError("VPK 条目列表变化，拒绝安装")
    changed = [name for name in names if sha(new[name].read()) != old_digest[name]]
    if changed != REPLACE:
        raise RuntimeError(f"变化条目异常: {changed}")

    # 关键条目逐项核对，防止 c2/c3 被旧包或 staging 污染。
    c2_bsp_ok = new["maps", "maze_c2.bsp"].read() == (MAPS / "maze_c2.bsp").read_bytes()
    c3_bsp_ok = new["maps", "maze_c3.bsp"].read() == (MAPS / "maze_c3.bsp").read_bytes()
    alone_bsp_ok = new["maps", "maze_alone.bsp"].read() == NEW_BSP.read_bytes()
    alone_nav_ok = new["maps", "maze_alone.nav"].read() == NEW_NAV.read_bytes()
    alone_bsp_dct_ok = bsp_has_dct(new["maps", "maze_alone.bsp"].read())
    c2_bsp_dct_ok = bsp_has_dct(new["maps", "maze_c2.bsp"].read())
    c3_bsp_dct_ok = bsp_has_dct(new["maps", "maze_c3.bsp"].read())
    mission_ok = old["missions", "maze_campaign.txt"].read() == new["missions", "maze_campaign.txt"].read()

    result = {
        "round": "R262",
        "map": "maze_alone",
        "source_vpk": str(SOURCE_VPK),
        "old_vpk_bytes": SOURCE_VPK.stat().st_size,
        "old_vpk_sha256": sha(SOURCE_VPK.read_bytes()),
        "new_vpk_bytes": packed.stat().st_size,
        "new_vpk_sha256": sha(packed.read_bytes()),
        "entries": len(names),
        "changed": changed,
        "alone_bsp": {
            "old_pack_bytes": len(old_bsp),
            "old_pack_sha256": sha(old_bsp),
            "new_pack_bytes": new["maps", "maze_alone.bsp"].size,
            "new_pack_sha256": sha(new["maps", "maze_alone.bsp"].read()),
            "file_bytes": NEW_BSP.stat().st_size,
            "file_sha256": sha(NEW_BSP.read_bytes()),
            "matches_file": alone_bsp_ok,
        },
        "alone_nav": {
            "old_pack_bytes": len(old_nav),
            "old_pack_sha256": sha(old_nav),
            "new_pack_bytes": new["maps", "maze_alone.nav"].size,
            "new_pack_sha256": sha(new["maps", "maze_alone.nav"].read()),
            "file_bytes": NEW_NAV.stat().st_size,
            "file_sha256": sha(NEW_NAV.read_bytes()),
            "matches_file": alone_nav_ok,
        },
        "c2_bsp_unchanged_and_matches_file": c2_bsp_ok,
        "c3_bsp_unchanged_and_matches_file": c3_bsp_ok,
        "alone_bsp_has_dct": alone_bsp_dct_ok,
        "c2_bsp_has_dct": c2_bsp_dct_ok,
        "c3_bsp_has_dct": c3_bsp_dct_ok,
        "mission_unchanged": mission_ok,
        "game_addons_has_active_maze_vpk": (
            Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\addons\maze_campaign.vpk")
        ).exists(),
        "pass": (
            changed == REPLACE
            and len(names) == 191
            and alone_bsp_ok
            and alone_nav_ok
            and c2_bsp_ok
            and c3_bsp_ok
            and alone_bsp_dct_ok
            and c2_bsp_dct_ok
            and c3_bsp_dct_ok
            and mission_ok
        ),
    }

    if not result["pass"]:
        OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        raise RuntimeError(f"审计失败，未安装: {json.dumps(result, ensure_ascii=False)}")

    # 只有逐项审计通过后才覆盖正式包。
    shutil.copy2(packed, NEW_VPK)
    result["new_vpk_bytes"] = NEW_VPK.stat().st_size
    result["new_vpk_sha256"] = sha(NEW_VPK.read_bytes())
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "pass": result["pass"],
        "entries": result["entries"],
        "changed": result["changed"],
        "new_vpk_bytes": result["new_vpk_bytes"],
        "new_vpk_sha256": result["new_vpk_sha256"],
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
