# -*- coding: utf-8 -*-
"""R277：把新的 maze_c3 BSP/NAV 同步进 maps\\maze_campaign.vpk。

只替换包内 maps/maze_c3.bsp 与 maps/maze_c3.nav；其它条目原样保留。
不重编译、不改 VMF；改前 VPK 备份到 D:\\L4D2_Work\\R277...\\vpk。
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
VPK_PATH = MAPS / "maze_campaign.vpk"
NEW_BSP = MAPS / "maze_c3.bsp"
NEW_NAV = MAPS / "maze_c3.nav"
STAGE_ROOT = Path(r"D:\L4D2_Work\r277_vpk_stage")
VPK_EXE = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vpk.exe")
BACKUP = Path(r"D:\L4D2_Work\R277_maze_c3_westdeck_ramp_20261202-131029\vpk\maze_campaign_pre.vpk")
OUT = ROOT / "reports" / "r277_maze_vpk_audit.json"
REPLACE = ["maps/maze_c3.bsp", "maps/maze_c3.nav"]


def sha_bytes(data: bytes) -> str:
    """字节内容 SHA256（大写）。"""
    return hashlib.sha256(data).hexdigest().upper()


def sha_file(p: Path) -> str:
    """文件 SHA256（大写）。"""
    return sha_bytes(p.read_bytes())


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
    if not VPK_PATH.exists() or not NEW_BSP.exists() or not NEW_NAV.exists():
        raise SystemExit("缺少现役 VPK、loose BSP 或 loose NAV")

    BACKUP.parent.mkdir(parents=True, exist_ok=True)
    if not BACKUP.exists():
        shutil.copy2(VPK_PATH, BACKUP)

    old = VPK(str(VPK_PATH))
    names = sorted(old.filenames())
    old_digest = {name: sha_bytes(old[name].read()) for name in names}
    if "maps/maze_c3.bsp" not in old_digest or "maps/maze_c3.nav" not in old_digest:
        raise SystemExit("现役 VPK 里没有 maze_c3 BSP/NAV")

    new_bsp = NEW_BSP.read_bytes()
    new_nav = NEW_NAV.read_bytes()
    if not bsp_has_dct(new_bsp):
        raise SystemExit("新 BSP 缺 stringtable_dictionary.dct，拒绝打包")

    work = STAGE_ROOT / "maze_campaign"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    old.extract_all(str(work))
    shutil.copy2(NEW_BSP, work / "maps" / "maze_c3.bsp")
    shutil.copy2(NEW_NAV, work / "maps" / "maze_c3.nav")
    packed = pack_dir(work)

    new = VPK(str(packed))
    new_names = sorted(new.filenames())
    if new_names != names:
        raise RuntimeError(f"条目列表变化：{len(names)} -> {len(new_names)}")
    changed = [n for n in names if sha_bytes(new[n].read()) != old_digest[n]]
    if sorted(changed) != sorted(REPLACE):
        raise RuntimeError(f"变化条目异常：{changed}")

    shutil.copy2(packed, VPK_PATH)

    result = {
        "round": "R277",
        "vpk": str(VPK_PATH),
        "backup": str(BACKUP),
        "entries": len(names),
        "old_bytes": BACKUP.stat().st_size,
        "old_sha256": sha_file(BACKUP),
        "new_bytes": VPK_PATH.stat().st_size,
        "new_sha256": sha_file(VPK_PATH),
        "changed_entries": changed,
        "unchanged_entries": len(names) - len(changed),
        "packed_bsp_bytes": new["maps", "maze_c3.bsp"].read().__len__(),
        "packed_bsp_sha256": sha_bytes(new["maps", "maze_c3.bsp"].read()),
        "packed_nav_bytes": new["maps", "maze_c3.nav"].read().__len__(),
        "packed_nav_sha256": sha_bytes(new["maps", "maze_c3.nav"].read()),
        "loose_bsp_sha256": sha_bytes(new_bsp),
        "loose_nav_sha256": sha_bytes(new_nav),
        "packed_matches_loose": (
            sha_bytes(new["maps", "maze_c3.bsp"].read()) == sha_bytes(new_bsp)
            and sha_bytes(new["maps", "maze_c3.nav"].read()) == sha_bytes(new_nav)
        ),
        "stage": str(work),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
