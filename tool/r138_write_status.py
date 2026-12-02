# -*- coding: utf-8 -*-
"""R138：生成器当前资产快照 + 清理后状态索引。"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OUT = ROOT / "reports" / "r138_generator_status.json"
README = ROOT / "README-生成器-当前可用-20261128.md"


def meta(rel: str) -> dict:
    """返回大小、时间和 SHA256 前 16 位。"""
    p = ROOT / rel
    if not p.exists():
        return {"path": rel, "exists": False}
    return {
        "path": rel,
        "exists": True,
        "bytes": p.stat().st_size,
        "modified": p.stat().st_mtime_ns,
        "sha256_16": hashlib.sha256(p.read_bytes()).hexdigest().upper()[:16],
    }


def main() -> None:
    status = {
        "generated_at": "2026-11-28T23:05:00+08:00",
        "generator": {
            "working_exe": meta("地图生成器-demo.exe"),
            "portable_exe": meta("dist/地图生成器-demo-20261122/地图生成器-demo.exe"),
            "portable_zip": meta("dist/地图生成器-demo-20261122.zip"),
            "portable_dir_meta": {
                "dir": "dist/地图生成器-demo-20261122",
                "file_count": sum(1 for p in (ROOT / "dist/地图生成器-demo-20261122").rglob("*") if p.is_file()),
                "logical_bytes": sum(p.stat().st_size for p in (ROOT / "dist/地图生成器-demo-20261122").rglob("*") if p.is_file()),
            },
            "launchers": [meta("地图生成器.bat"), meta("生成地图.bat")],
            "gui_script": meta("tool/mapgen-gui.ps1"),
            "coord2map": meta("tool/coord2map.mjs"),
            "build_campaign": meta("tool/build_campaign.ps1"),
            "build_maze": meta("tool/build_maze_alone.ps1"),
            "maze_theme_doc": meta("迷宫生成器-主题系统说明.md"),
        },
        "verification": {
            "demo_version": "v3.1 Demo",
            "demo_package_bytes": 134093044,
            "demo_package_exe_sha": "D0DFA8390DFC294E",
            "demo_prop_audit": {
                "props": 163,
                "gap_gt_10": 0,
                "gap_gt_5": 88,
                "all_prop_static": True,
            },
            "wheat_full_compile": "vbsp exit0; vrad 43.3s exit0; BSP 15,167,468 B",
            "island_vmf_generation": "3/3 generated; full island BSP not run in v3.1 verification",
            "script_parse": {
                "mapgen-gui.ps1": "PARSE_OK",
                "build_campaign.ps1": "PARSE_OK",
                "build_maze_alone.ps1": "PARSE_OK",
                "coord2map.mjs": "node --check OK",
            },
        },
        "themes": {
            "count": 5,
            "names": ["夜城街区", "山洞坑道", "机关核心", "地下设施", "遗迹废墟"],
            "random_mix": True,
            "sizes": ["11x11", "15x15", "19x19"],
            "seed_default": "20261112",
            "detail_env": "MAZE_DETAIL=0 disables detail layer",
        },
        "maps": {
            "final_island_c1": meta("maps/campaign/island_c1.bsp"),
            "final_island_c2": meta("maps/campaign/island_c2.bsp"),
            "final_island_c3": meta("maps/campaign/island_c3.bsp"),
            "final_wheat_c1": meta("maps/campaign/wheat_c1.bsp"),
            "final_wheat_c2": meta("maps/campaign/wheat_c2.bsp"),
            "final_wheat_c3": meta("maps/campaign/wheat_c3.bsp"),
            "island_pack": meta("maps/island_campaign.vpk"),
            "wheat_pack": meta("maps/wheat_campaign.vpk"),
        },
        "cleanup": {
            "archive": r"D:\L4D2_Archive\20261128_r138_cleanup",
            "manifest": "reports/r138_cleanup_manifest.json",
            "moved_count": 898,
            "moved_files": 10116,
            "moved_bytes": 51527812664,
            "error_count": 0,
            "c_free_before_gib": 97.9,
            "c_free_after_gib": 100.53,
            "d_free_before_gib": 253.2,
            "d_free_after_gib": 205.2,
            "note": "逻辑迁移 47.99 GB；C 盘物理可用只增加约 2.6 GB，不能把 48 GB 当作已释放。",
        },
    }
    OUT.write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding="utf-8")
    README.write_text(
        "# 地图生成器当前可用入口（2026-11-28）\n\n"
        "- 工作版：`地图生成器-demo.exe`（2026-11-24 09:06，370,176 B，SHA256 前缀 `CA93AA15E0E90869`）。\n"
        "- 备用启动：`地图生成器.bat` / `生成地图.bat`，调用 `tool/mapgen-gui.ps1`。\n"
        "- 便携包：`dist/地图生成器-demo-20261122/`（v3.1 Demo，128 MB，含 Node runtime）。\n"
        "- 当前主题说明：`迷宫生成器-主题系统说明.md`；当前发布快照：`迷宫生成器-主题细节版-20261124.zip`。\n"
        "- 旧版/旧备份统一归档在 `D:\\L4D2_Archive\\20261128_r138_cleanup`，清单见 `reports/r138_cleanup_manifest.json`。\n"
        "- 当前 15 图战役包与 R136/R137 成品没变；下一轮建议做 `island_c2`。\n",
        encoding="utf-8",
    )
    print(f"WROTE {OUT}")
    print(f"WROTE {README}")


if __name__ == "__main__":
    main()
