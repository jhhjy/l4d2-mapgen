# -*- coding: utf-8 -*-
"""R85：重打 zz_theme_sky.vpk，并把最新 60 个 coord2map 材质一起换进去。

背景：zz_theme_sky.vpk 按字母序最后加载，会覆盖三套战役包里的同名材质；
R84 虽然重打了战役包，天空包里仍是旧材质，导致城市白柱、门牌都看不到新版本。
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VPK_EXE = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vpk.exe")
MATERIALS = [
    "barn_door", "barn_metal", "barn_red", "barn_roof", "barn_weathered",
    "barn_wood", "city_asphalt_plain", "city_crosswalk", "city_facade_brick",
    "city_facade_concrete", "city_facade_glass", "city_facade_office",
    "city_glass", "city_lane_mark", "city_metal", "city_sidewalk",
    "city_wall_brick", "city_window_glass", "city_window_lit",
    "door_plate_01", "door_plate_02", "door_plate_03", "door_plate_04",
    "door_plate_05", "door_plate_06", "door_plate_07", "door_plate_08",
    "door_plate_09", "door_plate_10", "door_plate_11", "door_plate_12",
    "island_concrete", "island_grass", "island_metal", "island_plaster",
    "island_sand", "island_wood", "maze_ceiling", "maze_concrete",
    "maze_floor", "maze_hazard", "maze_rock", "maze_vent",
    "maze_wall_metal", "metro_ceiling", "metro_facade", "metro_floor",
    "metro_plaster", "metro_wall_tile", "roof_dark", "shopfront",
    "sidewalk_tile", "wheat_brick", "wheat_road", "wheat_roof",
    "wheat_rut", "wheat_soil", "wheat_stubble", "window_glass", "wheat_grass",
]


def main() -> None:
    """解包天空包、替换材质、再用 vpk.exe 重建。"""
    source = MAPS / "zz_theme_sky.vpk"
    work = MAPS / "_repack_zz_theme_sky"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    pack = VPK(source)
    old_entries = list(pack.filenames())
    pack.extract_all(str(work))

    # 天空包原有内容全部保留，只替换 60 个 coord2map 材质
    game_mat = GAME / "materials" / "coord2map"
    dst = work / "materials" / "coord2map"
    dst.mkdir(parents=True, exist_ok=True)
    copied = 0
    for name in MATERIALS:
        for suffix in (".vmt", ".vtf", "_n.vtf"):
            src = game_mat / f"{name}{suffix}"
            if src.exists():
                shutil.copy2(src, dst / src.name)
                copied += 1
    print(f"sky materials copied: {copied} files, old entries={len(old_entries)}")

    # R87：overgrowth_assets.vpk 里也有一份旧 wheatfield01.vmt，会跟小麦包抢同名材质。
    # 天空包按字母序最后加载，把压暗后的麦田材质也塞进来，确保一定生效。
    prop_dir = work / "materials" / "models" / "props_foliage"
    prop_dir.mkdir(parents=True, exist_ok=True)
    prop_src = GAME / "materials" / "models" / "props_foliage"
    for name in ("wheatfield01.vmt", "wheatfield01.vtf"):
        src = prop_src / name
        if src.exists():
            shutil.copy2(src, prop_dir / name)
            print(f"sky wheat prop: {name}")

    # vpk.exe 用当前目录名生成上层同名 VPK
    p = subprocess.run([str(VPK_EXE), "."], cwd=str(work), capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"vpk failed: {p.stdout[-800:]} {p.stderr[-800:]}")
    packed = work / "..vpk"
    if not packed.exists():
        packed = work.parent / f"{work.name}.vpk"
    if not packed.exists():
        raise RuntimeError(f"missing packed file in {work}")
    shutil.copy2(packed, source)
    print(f"sky vpk={source.stat().st_size} entries={len(old_entries)}")


if __name__ == "__main__":
    main()
