# -*- coding: utf-8 -*-
"""
r437_fix_sources.py —— 把生成器脚本里的非法键 fadedist 批量改成 fademaxdist

依据（R436 通读结论）：
  - 引擎与 FGD 都没有 fadedist 这个键；prop_static/prop_dynamic 的淡出键是
    fademaxdist（配 fademindist），见 r436_fgd_catalog.json。
  - 源码全仓 grep "fadedist" 命中 0，说明它从来不是可解析的键。
  - func_lod 用的是 DisappearMaxDist/DisappearMinDist，工程里没有 func_lod
    （tool 目录 func_lod 命中 0）。

做法：
  1. 只改“真正生产 VMF 实体”的脚本（下面的 ALLOW 名单），不碰
     历史报告脚本/校验脚本，避免把它们文字里提到的旧键名也改错；
  2. 原文按 utf-8 读写，保留 BOM；
  3. 改前把每个文件备份到 D:\\L4D2_Work\\R437_src_backup\\；
  4. 逐文件打印替换次数，最后打印总计。
"""
import os
import shutil

TOOL = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\tool"
BACKUP = r"D:\L4D2_Work\R437_src_backup"

# 只允许改这些“会往 VMF 写 prop 实体”的脚本；
# 报告/校验/合并类脚本里出现 fadedist 是在描述历史问题，必须保持原样。
ALLOW = {
    "add_bsp_props.py", "add_ceiling_lights.py", "add_city_c1_cars_vmf.py",
    "add_edge_weeds.py", "add_overgrowth.py", "add_platform_bench.py",
    "add_r59_clutter_test.py", "add_station_prop.py",
    "apply_r59.py", "apply_r60.py", "apply_r62_wheat.py",
    "apply_r63_barn_wheat.py", "apply_r63b_outer.py", "apply_r63c_outer.py",
    "install_all_details.py", "install_round5.py", "make_r59_test.py",
    "r185_metro_c3_wall_bench.py", "r186_skyscraper_c2_bench_south.py",
    "r186_skyscraper_c2_roof_bench.py", "r187_metro_c3_bench_visible.py",
    "r189_metro_c3_bench001.py", "r220_island_ceiling_light.py",
    "r220_metro_ceiling_light.py", "r242_staticify_weeds.py",
    "r88_island_props.py", "r88_maze_pipes.py", "r88_maze_restore_static.py",
    "coord2map.mjs",
    # 这是“读取 VMF 键”的报表脚本：VMF 键改名后它也要跟着改，否则读不到值
    "map_props_report.py",
}


def main():
    os.makedirs(BACKUP, exist_ok=True)
    total_files = 0
    total_hits = 0
    for name in sorted(os.listdir(TOOL)):
        if not (name.endswith(".py") or name.endswith(".mjs")):
            continue
        if name not in ALLOW:
            continue
        path = os.path.join(TOOL, name)
        with open(path, "rb") as f:
            raw = f.read()
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            # 非 UTF-8 的脚本（极少）不处理，避免把编码搞坏
            print("跳过非 UTF-8：", name)
            continue
        hits = text.count("fadedist")
        if hits == 0:
            continue
        had_bom = raw.startswith(b"\xef\xbb\xbf")
        shutil.copy2(path, os.path.join(BACKUP, name))
        new = text.replace("fadedist", "fademaxdist")
        out = new.encode("utf-8")
        if had_bom:
            out = b"\xef\xbb\xbf" + out
        with open(path, "wb") as f:
            f.write(out)
        total_files += 1
        total_hits += hits
        print("%-42s %3d 处" % (name, hits))
    print("合计：%d 个文件，%d 处" % (total_files, total_hits))


if __name__ == "__main__":
    main()
