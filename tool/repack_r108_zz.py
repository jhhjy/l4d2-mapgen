# -*- coding: utf-8 -*-
"""R108：只替换 zz_theme_sky.vpk 里的 city_facade_office 材质，其余 229 条原样保留。"""
from __future__ import annotations

import hashlib
import shutil
import subprocess
from pathlib import Path

from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VPK_EXE = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vpk.exe")
SOURCE = MAPS / "zz_theme_sky.vpk"
STAGE = MAPS / "_r108_zz_stage"
NEW_MAT = ROOT / "reports" / "compile_test" / "r108_skyscraper_c3"


def digest(data: bytes) -> str:
    """计算短哈希，便于逐条比对。"""
    return hashlib.sha256(data).hexdigest()[:16]


def main() -> None:
    """解包、替换两个材质、重打并逐条校验。"""
    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir(parents=True)
    pack = VPK(SOURCE)
    old_names = sorted(pack.filenames())
    pack.extract_all(str(STAGE))
    print(f"old entries={len(old_names)}")

    dst = STAGE / "materials" / "coord2map"
    dst.mkdir(parents=True, exist_ok=True)
    shutil.copy2(NEW_MAT / "city_facade_office.vmt", dst / "city_facade_office.vmt")
    shutil.copy2(NEW_MAT / "city_facade_office_new.vtf", dst / "city_facade_office.vtf")
    print("replaced city_facade_office.vmt/.vtf")

    p = subprocess.run([str(VPK_EXE), "."], cwd=str(STAGE), capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"vpk failed: {p.stdout[-800:]} {p.stderr[-800:]}")
    packed = STAGE / "..vpk"
    if not packed.exists():
        packed = STAGE.parent / f"{STAGE.name}.vpk"
    if not packed.exists():
        raise RuntimeError("missing packed vpk")

    new_pack = VPK(packed)
    new_names = sorted(new_pack.filenames())
    if new_names != old_names:
        raise RuntimeError(f"entry list changed: {len(old_names)} -> {len(new_names)}")
    changed = []
    for name in old_names:
        old_hash = digest(pack[name].read())
        new_hash = digest(new_pack[name].read())
        if old_hash != new_hash:
            changed.append(name)
    print(f"new entries={len(new_names)} changed={changed}")
    # 第一次重打已换过 VMT，第二次只剩 VTF 变化，允许 1–2 条但不能有其他条目。
    expected = {"materials/coord2map/city_facade_office.vmt", "materials/coord2map/city_facade_office.vtf"}
    if not set(changed) <= expected or not changed:
        raise RuntimeError(f"unexpected changed entries: {changed}")

    shutil.copy2(packed, SOURCE)
    game_pack = GAME / "addons" / "zz_theme_sky.vpk"
    shutil.copy2(packed, game_pack)
    print(f"packed={SOURCE.stat().st_size} sha={hashlib.sha256(SOURCE.read_bytes()).hexdigest()}")
    print(f"game={game_pack.stat().st_size} sha={hashlib.sha256(game_pack.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()
