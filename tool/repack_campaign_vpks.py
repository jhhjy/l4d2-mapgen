"""把三套战役 VPK 干净重打包：解包全部文件、替换成新版 BSP、再整包重建。

`vpk a` 是追加式写入，会把旧 BSP 数据留在包里，体积会膨胀近一倍；
这里改成完整解包重建，体积回到正常水平。
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
MAPS = ROOT / "maps"
CAMPAIGN = MAPS / "campaign"
MISSIONS = MAPS / "_story_missions"
VPK_EXE = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vpk.exe")

JOBS = {
    "island_campaign": ["island_c1", "island_c2", "island_c3"],
    "wheat_campaign": ["wheat_c1", "wheat_c2", "wheat_c3"],
    "maze_campaign": ["maze_alone", "maze_c2", "maze_c3"],
}

# R83 全材质库：15 图 BSP 里真正用到的 59 个 coord2map 材质，三套战役包都带上。
R83_MATERIALS = [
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


def run(args, cwd):
    p = subprocess.run([str(VPK_EXE), *args], cwd=str(cwd), capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"vpk {' '.join(args)} failed: {p.stdout[-1000:]} {p.stderr[-1000:]}")
    return p.stdout


def bsp_source(name):
    p = CAMPAIGN / f"{name}.bsp"
    if not p.exists():
        p = MAPS / f"{name}.bsp"
    return p


def main():
    jobs = JOBS
    if len(sys.argv) > 1:
        jobs = {k: v for k, v in JOBS.items() if k in sys.argv[1:]}
        if not jobs:
            raise SystemExit(f"未知包名：{sys.argv[1:]}")
    for vpk_name, maps in jobs.items():
        work = MAPS / f"_repack_{vpk_name}"
        if work.exists():
            shutil.rmtree(work)
        work.mkdir(parents=True)
        source = MAPS / f"{vpk_name}.vpk"
        # vpk.exe x 会把文件解到 VPK 同目录，而不是 cwd；改用 srctools 完整解包
        src_pack = VPK(source)
        entries = list(src_pack.filenames())
        src_pack.extract_all(str(work))
        # R91：把剧情章节名写回战役包内，避免只改游戏目录的 loose mission。
        mission_src = MISSIONS / f"{vpk_name}.txt"
        if mission_src.exists():
            mission_dst = work / "missions" / f"{vpk_name}.txt"
            mission_dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(mission_src, mission_dst)
            print(f"{vpk_name}: replaced missions/{vpk_name}.txt")
        for name in maps:
            # 音景脚本已确认会让 maze_c2 的屏幕雨幕不启动，正式版不再打脚本进包。
            # 地图本体照常进 VPK，保证战役加载路径统一。
            shutil.copy2(bsp_source(name), work / "maps" / f"{name}.bsp")
        # 第81轮：所有新材质随包走，不再只补 rain_*，避免材质紫色缺失。
        mat_root = GAME / "materials" / "coord2map"
        dst = work / "materials" / "coord2map"
        dst.mkdir(parents=True, exist_ok=True)
        for name in R83_MATERIALS:
            for suffix in (".vmt", ".vtf", "_n.vtf"):
                src = mat_root / f"{name}{suffix}"
                if src.exists():
                    shutil.copy2(src, dst / src.name)
        print(f"{vpk_name}: added R83 materials {len(R83_MATERIALS)}")
        # 麦田的小麦 prop VMT 单独覆盖了 color2，必须和 VTF 一起进包
        if vpk_name == "wheat_campaign":
            prop_root = GAME / "materials" / "models" / "props_foliage"
            prop_dst = work / "materials" / "models" / "props_foliage"
            prop_dst.mkdir(parents=True, exist_ok=True)
            for fname in ("wheatfield01.vmt", "wheatfield01.vtf"):
                src = prop_root / fname
                if src.exists():
                    shutil.copy2(src, prop_dst / fname)
            print(f"{vpk_name}: added wheat prop wheatfield01.vmt/.vtf")
        # 第80轮：麦田的屏幕雨材质必须随战役包一起走；迷宫 c2 的屏幕雨已在 R90 移除，
        # 不再把 rain_* 带进 maze 包，避免无效 9 MB 膨胀。
        if vpk_name == "wheat_campaign":
            mat_src = ROOT / "materials" / "coord2map"
            dst = work / "materials" / "coord2map"
            dst.mkdir(parents=True, exist_ok=True)
            added = []
            for item in sorted(mat_src.iterdir()):
                if item.is_file() and item.name.startswith("rain_") and item.suffix.lower() in {".vmt", ".vtf"}:
                    shutil.copy2(item, dst / item.name)
                    added.append(item.name)
            print(f"{vpk_name}: added rain materials {added}")
            mat_src = ROOT / "tool" / "generated" / "materials" / "wheat"
            if mat_src.exists():
                dst = work / "materials" / "wheat"
                dst.mkdir(parents=True, exist_ok=True)
                for item in mat_src.iterdir():
                    if item.is_file() and item.suffix.lower() in {".vmt", ".vtf"}:
                        shutil.copy2(item, dst / item.name)
                print(f"{vpk_name}: added materials {sorted(p.name for p in dst.iterdir())}")
        # 迷宫的音景脚本会按地图名自动加载，实测会让 maze_c2 的屏幕雨幕不启动；
        # 这里不再把音景脚本打进包。
        if vpk_name == "maze_campaign":
            (work / "scripts" / "soundscapes_maze_c2.txt").unlink(missing_ok=True)
            # 旧屏幕雨材质已无引用，移除，避免 9 MB 无效体积
            for item in (work / "materials" / "coord2map").glob("rain_*"):
                if item.is_file():
                    item.unlink()
            print(f"{vpk_name}: skipped soundscapes_maze_c2.txt (known screen-overlay conflict)")
        # vpk.exe 用目录名生成上层同名 VPK
        run(["."], work)
        # vpk.exe 对 "." 的输出名是当前目录里的 "..vpk"（历史坑，不是笔误）
        packed = work / "..vpk"
        if not packed.exists():
            packed = work.parent / f"{work.name}.vpk"
        if not packed.exists():
            raise RuntimeError(f"missing packed file in {work}")
        dest = MAPS / f"{vpk_name}.vpk"
        shutil.copy2(packed, dest)
        print(f"{vpk_name}: entries={len(entries)} vpk={dest.stat().st_size}")


if __name__ == "__main__":
    main()
