# -*- coding: utf-8 -*-
"""R248 诊断：把 c1 临时相机 BSP 的 island_damp 临时改为粉色 debug 材质。

目的：确认镜头里的米色台地到底是不是 island_damp 面。只改临时相机 BSP，
正式源 BSP/VMF/VPK 不动；诊断后立即恢复正式文件并删除诊断资源。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = Path(r"D:\L4D2_Work\r248_island_c1_wetsand_20261201-104622")
CAM_BSP = ROOT / "maps" / "_r248_camera_final.bsp"
CAM_NAV = ROOT / "maps" / "_r248_camera_final.nav"
DIAG_BSP = ROOT / "maps" / "_r248_diag_red.bsp"
DIAG_NAV = ROOT / "maps" / "_r248_diag_red.nav"
STAGE = Path(r"D:\L4D2_Work\r248_diag_stage")
VPK_EXE = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vpk.exe")
CAM_ADDON = GAME / "addons" / "zzzz_r248_camera.vpk"
DIAG_ADDON = GAME / "addons" / "zzzzz_r248_diag.vpk"
OUT = ROOT / "reports" / "r248_island_c1_diag_build.json"
OLD = b"coord2map/island_damp\x00"
NEW = b"coord2map/island_test\x00"


def sha(data: bytes) -> str:
    """字节 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def main() -> int:
    """复制临时相机 BSP，换粉色测试材质并打包。"""
    if not CAM_BSP.exists() or not CAM_NAV.exists():
        raise RuntimeError("临时相机 BSP/NAV 不存在，请先跑 r248_make_camera.py")
    raw = CAM_BSP.read_bytes()
    if OLD not in raw:
        raise RuntimeError("相机 BSP 没有 island_damp，无法诊断")
    if NEW in raw:
        raise RuntimeError("相机 BSP 已含 island_test，拒绝重复替换")
    if len(OLD) != len(NEW):
        raise RuntimeError("诊断材质名长度不一致")
    DIAG_BSP.write_bytes(raw.replace(OLD, NEW))
    shutil.copy2(CAM_NAV, DIAG_NAV)

    vmt = (
        '"UnlitGeneric"\n'
        '{\n'
        '\t"$basetexture" "debug/debugempty"\n'
        '\t"$color2" "[1 0 0]"\n'
        '\t"$vertexcolor" "1"\n'
        '\t"$vertexalpha" "1"\n'
        '}\n'
    )
    if STAGE.exists():
        shutil.rmtree(STAGE)
    (STAGE / "maps").mkdir(parents=True)
    (STAGE / "materials" / "coord2map").mkdir(parents=True)
    shutil.copy2(DIAG_BSP, STAGE / "maps" / "island_c1.bsp")
    shutil.copy2(DIAG_NAV, STAGE / "maps" / "island_c1.nav")
    (STAGE / "materials" / "coord2map" / "island_test.vmt").write_text(vmt, encoding="utf-8")
    subprocess.run([str(VPK_EXE), str(STAGE)], cwd=str(STAGE.parent),
                   check=True, capture_output=True, text=True)
    packed = STAGE.parent / f"{STAGE.name}.vpk"
    shutil.copy2(packed, DIAG_ADDON)
    CAM_ADDON.unlink(missing_ok=True)

    shutil.copy2(DIAG_BSP, GAME / "maps" / "island_c1.bsp")
    shutil.copy2(DIAG_NAV, GAME / "maps" / "island_c1.nav")
    audit = {
        "round": "R248",
        "map": "island_c1",
        "purpose": "verify island_damp face binding with pink debug material",
        "diag_bsp": {"bytes": DIAG_BSP.stat().st_size, "sha256": sha(DIAG_BSP.read_bytes())},
        "diag_addon": {"bytes": DIAG_ADDON.stat().st_size, "sha256": sha(DIAG_ADDON.read_bytes())},
        "game_bsp_sha256": sha((GAME / "maps" / "island_c1.bsp").read_bytes()),
        "formal_backup_bsp": sha((BACKUP / "game_island_c1_post.bsp").read_bytes()),
        "camera_addon_removed": not CAM_ADDON.exists(),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
