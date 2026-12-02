# -*- coding: utf-8 -*-
"""R138：生成器工作区清理预演，只统计不移动。"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
DEST = Path(r"D:\L4D2_Archive\20261128_r138_cleanup")

# 明确保留：当前生成器、当前 15 图、最新成品与审计。
KEEP_NAMES = {
    "地图生成器-demo.exe",
    "地图生成器.bat",
    "生成地图.bat",
    "地图生成器-demo-20261122.zip",
    "迷宫生成器-主题细节版-20261124.zip",
    "迷宫生成器-主题系统说明.md",
    "README-凯凯V2-落地清单.md",
    "README-现实坐标建图.md",
    "AI-协作-STATUS.md",
    "r88_autopilot_plan.md",
    "r88_autopilot_state.md",
}

# 根目录旧副本/旧实验。
ROOT_EXACT = [
    "_cleanup_archive_20261112",
    "_mdl_probe",
    "_tmp_acorn",
    "_tmp_vpk",
    "_trash_20261117",
    "$rel",
    "temp_round18_vending",
    "地图生成器-demo-ascent.exe",
    "地图生成器-demo-theme-test.exe",
    "地图生成器-demo.before-ascent.exe",
    "地图生成器-demo.exe.bak-before-themes-20261124",
    "地图生成器.exe",
    "地图生成器.exe.bak-20261120",
    "地图生成器.exe.bak-maze-root",
    "迷宫生成器-主题版-20261124.zip",
    "11图第39轮-休息补给角-20261125.zip",
    "第40轮-10图BSP-20261125.zip",
    "第40轮-11图枯木替换与多模型-20261125.zip",
    "第41轮-海岛海面与树冠-20261125.zip",
    "第41轮补充-c3天空-20261125.zip",
    "第42轮-柏树清零与城市行道树-20261125.zip",
    "第43轮-城市天空与光照-20261125.zip",
    "第44轮-双战役三章改造-20261125.zip",
    "vpk_assert_20261126120058_1.mdmp",
    "vpk_assert_20261127201819_1.mdmp",
]

ROOT_PATTERNS = [
    r"^_\w+\.(log|py|mjs|ps1|vtf|vmt|mdl|tga|png)$",
    r"^_sky\.vtf$",
    r"^_t[0-9]?\.vtf$",
    r"^_f[0-9]?\.mdl$",
    r"^_tex_.*\.vtf$",
    r"^_f\.vtf$",
    r"^_s\.vtf$",
    r"^_sky\.vtf$",
    r"^_wheat.*\.log$",
    r"^_view_wheat.*\.log$",
    r"^_gen_.*\.log$",
    r"^_c3.*\.log$",
    r"^_band_.*\.log$",
    r"^_fin_.*\.log$",
    r"^_light_.*\.log$",
    r"^_pool_.*\.log$",
    r"^_skyscraper.*\.log$",
    r"^_*_bsp\.log$",
    r"^_*_vrad\.log$",
    r"^_*_nav\.log$",
    r"^sky_l4d_.*\.png$",
]

# 旧地图备份/阶段目录。
MAP_DIR_EXCLUDES = {
    "campaign",
    "r137_island_c1_wet_deck_baseline_20261128-2154",
    "r136_wheat_c3_radio_baseline_20261128-2142",
}
MAP_DIR_PATTERNS = [
    r"^_all_details",
    r"^_backup_",
    r"^_campaign_probe",
    r"^_pipeline_probe",
    r"^_generator_probe",
    r"^_demo_",
    r"^_dist_round",
    r"^_r13[1-5]_stage",
    r"^_test",
    r"^_theme",
    r"^_tmp_",
    r"^r80",
    r"^r81",
    r"^r109",
    r"^r110",
    r"^r111",
    r"^_visual_pass",
    r"^_vpk-backup",
    r"^_campaign_update_stage",
    r"^third-party",
]

# 当前保留的地图根文件。
MAP_FILE_KEEP = {
    "island_campaign.vpk",
    "wheat_campaign.vpk",
    "maze_campaign.vpk",
    "r137_island_c1_lantern_final.bsp",
    "r137_island_c1_lantern_final.vpk",
    "r136_wheat_c3_radio_final.bsp",
    "r136_wheat_c3_radio_final.vpk",
    "r137_island_c1_final_audit.json",
    "r137_island_c1_final_console.log",
    "r137_island_c1_before.png",
    "r137_island_c1_lantern_final2.png",
    "r137_island_c1_lantern_crop.png",
    "r137_island_c1_compare.png",
}
MAP_FILE_PATTERNS = [
    r"^_r\d+_stage.*\.(vpk|bsp|vmf)$",
    r"^r\d+_.*_stage.*\.(vpk|bsp|vmf)$",
    r"^r1[0-3][0-9]_.*\.(vpk|bsp|vmf)$",
    r"^r134_.*\.(vpk|bsp|vmf)$",
    r"^r135_.*\.(vpk|bsp|vmf)$",
    r"^wheat_campaign\.r.*\.vpk$",
    r"^island_campaign\.r.*\.vpk$",
    r"^maze_campaign\.r.*\.vpk$",
    r"^.*\.bak-.*$",
    r"^r132_.*\.(vpk|bsp|vmf)$",
    r"^r133_.*\.(vpk|bsp|vmf)$",
]

# 旧报告/测试素材目录。
REPORT_DIRS = [
    "probe_views",
    "compile_test",
    "thirdparty",
    "thirdparty_maps",
    "_deliver39_20261125",
    "probe_red",
    "decompiled",
    "diescraper",
    "r87_allmaps",
    "v13_shots",
    "ref_maps",
    "ref_buried",
    "walk_ascent_run",
    "debug_strip_run",
    "smart_run",
    "residual_backup",
    "r81_materials",
    "r83_materials",
    "_old_ascent_visual_512_20261124-120843",
]

# 旧工具缓存/构建产物目录。
TOOL_DIRS = [
    "city_metro_pack",
    "_sm3",
    "_theme_build",
    "generated",
    "_bspsrc-win",
    "_bin_onedir",
    "vmf_source_pack",
    "maze_vmf.onefile-bak-20261124",
    "_mm",
    "_bin",
    "overgrowth_vpk",
    "generated_wheat_r87",
    "vmf_compile_test",
    "_bspsrc",
    "_bspsrc.zip",
    "_sm3.zip",
    "_bspsrc-win.zip",
]

# 旧发布目录。
RELEASE_DIRS = ["发布/移动迷宫生成器", "发布/移动迷宫生成器-干净版", "发布/移动迷宫生成器-完整版", "发布/移动迷宫生成器-最终版"]
DIST_ITEMS = [
    "dist/地图生成器-20261021",
    "dist/地图生成器-20261021.zip",
    "发布/移动迷宫生成器-便携版.zip",
    "发布/移动迷宫生成器-完整版.zip",
    "发布/移动迷宫生成器-最终版.zip",
]


def size_of(path: Path) -> tuple[int, int]:
    """返回文件数与字节数。"""
    if path.is_file():
        return 1, path.stat().st_size
    files = 0
    total = 0
    for p in path.rglob("*"):
        if p.is_file():
            files += 1
            total += p.stat().st_size
    return files, total


def add(cands: dict[Path, str], path: Path, category: str) -> None:
    """加入候选，排除保留项和已存在项。"""
    if path.exists() and path.name not in KEEP_NAMES:
        cands.setdefault(path, category)


def main() -> None:
    cands: dict[Path, str] = {}
    for name in ROOT_EXACT:
        add(cands, ROOT / name, "root_exact")
    for p in ROOT.iterdir():
        if p.is_file() and p.name not in KEEP_NAMES:
            if any(re.match(pat, p.name, re.I) for pat in ROOT_PATTERNS):
                add(cands, p, "root_scratch")

    for p in (ROOT / "maps").iterdir():
        if p.is_dir() and p.name not in MAP_DIR_EXCLUDES:
            if any(re.match(pat, p.name, re.I) for pat in MAP_DIR_PATTERNS):
                add(cands, p, "map_old_dir")
        elif p.is_file() and p.name not in MAP_FILE_KEEP:
            if any(re.match(pat, p.name, re.I) for pat in MAP_FILE_PATTERNS):
                add(cands, p, "map_old_file")

    for name in REPORT_DIRS:
        add(cands, ROOT / "reports" / name, "report_old_dir")
    for name in TOOL_DIRS:
        add(cands, ROOT / "tool" / name, "tool_old_dir")
    for name in RELEASE_DIRS + DIST_ITEMS:
        add(cands, ROOT / name, "release_old")

    rows = []
    total_bytes = 0
    total_files = 0
    by_cat: dict[str, list[int]] = {}
    for p, cat in sorted(cands.items(), key=lambda kv: str(kv[0]).lower()):
        files, size = size_of(p)
        rows.append({"path": str(p), "category": cat, "files": files, "bytes": size})
        total_bytes += size
        total_files += files
        by_cat.setdefault(cat, [0, 0])
        by_cat[cat][0] += 1
        by_cat[cat][1] += size
    print(f"CANDIDATES={len(rows)} FILES={total_files} SIZE_GB={total_bytes/1024**3:.2f}")
    for cat, (count, size) in sorted(by_cat.items()):
        print(f"{cat}: {count} items / {size/1024**3:.2f} GB")
    manifest = {
        "generated_at": "2026-11-28T22:45:00+08:00",
        "mode": "preview",
        "destination": str(DEST),
        "candidate_count": len(rows),
        "total_files": total_files,
        "total_bytes": total_bytes,
        "categories": [
            {"category": cat, "count": c, "bytes": s} for cat, (c, s) in sorted(by_cat.items())
        ],
        "candidates": rows,
    }
    out = ROOT / "reports" / "r138_cleanup_preview.json"
    out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"WROTE {out}")


if __name__ == "__main__":
    main()
