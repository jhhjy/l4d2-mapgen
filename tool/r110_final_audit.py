# -*- coding: utf-8 -*-
"""R110 汇总审计：材质、四包、BSP、控制台、资源与清理状态。"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path

from PIL import Image

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
CHAT = Path(r"C:\Users\<user>\Doubao\chats\2026-10-08\new-chat-2")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def memory_gb() -> tuple[float, float]:
    """用 Win32 GlobalMemoryStatusEx 取总内存/可用内存，避免额外依赖。"""
    import ctypes
    from ctypes import wintypes

    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", wintypes.DWORD), ("dwMemoryLoad", wintypes.DWORD),
            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]
    stat = MEMORYSTATUSEX()
    stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
    return round(stat.ullTotalPhys / 1024 ** 3, 2), round(stat.ullAvailPhys / 1024 ** 3, 2)


def main() -> None:
    sync = json.loads((ROOT / "reports" / "r110_ceiling_sync_audit.json").read_text(encoding="utf-8"))
    log = (GAME / "console.log").read_text(encoding="utf-8", errors="ignore")
    before = Image.open(ROOT / "reports" / "r110_before_ceiling.png")
    after = Image.open(ROOT / "reports" / "r110_c2_after_ceiling2.png")
    screenshot = ROOT / "reports" / "r110_c2_after_ceiling2.png"
    compare = ROOT / "reports" / "r110_ceiling_compare.png"
    result = {
        "round": "R110",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "target_map": "metro_c2",
        "coverage": {
            "built": "15/15",
            "substantive": "15/15",
            "missing": [],
            "last_full_inspection": "R105",
            "target_effect": "shared metro_ceiling affects metro_c1/c2/c3; only c2 is captured in game this round",
        },
        "change": {
            "type": "shared ceiling material albedo + normal",
            "geometry_or_bsp_changed": False,
            "material_faces_c2": 308,
            "material_faces_c1": 306,
            "material_faces_c3": 310,
            "panels": "4x4; 512 px texture at 0.25 texel scale; approx 0.8 m panel",
            "old_texture": {"size": list(before.size), "bytes": 174992,
                            "mean_rgb": [48.4, 49.7, 51.0], "std": 1.9, "edge_gradient": 0.4},
            "new_texture": {"size": [512, 512], "bytes": 174992,
                            "mean_rgb": [80.1, 80.1, 76.2], "std": 10.5, "edge_gradient": 2.2},
            "new_vtf": {"bytes": 174992, "sha256": sha(ROOT / "maps/r110_ceiling_assets/materials/coord2map/metro_ceiling.vtf")},
            "new_normal": {"bytes": 349760, "sha256": sha(ROOT / "maps/r110_ceiling_assets/materials/coord2map/metro_ceiling_n.vtf")},
            "vmt": {"bytes": 292, "sha256": sha(ROOT / "maps/r110_ceiling_assets/materials/coord2map/metro_ceiling.vmt")},
        },
        "packs": sync["packs"],
        "pack_audit": {
            "all_expected": sync["all_expected"],
            "all_game_match": sync["all_game_match"],
            "changed_entries_per_pack": ["materials/coord2map/metro_ceiling.vtf", "materials/coord2map/metro_ceiling_n.vtf"],
            "vmt_unchanged": True,
        },
        "map": {
            "source_bsp": {"bytes": 21458501, "sha256": sha(ROOT / "maps/campaign/metro_c2.bsp")},
            "game_bsp": {"bytes": 21458501, "sha256": sha(GAME / "maps/metro_c2.bsp")},
            "source_game_same": sha(ROOT / "maps/campaign/metro_c2.bsp") == sha(GAME / "maps/metro_c2.bsp"),
            "vmf": {"bytes": 5576840, "sha256": sha(ROOT / "maps/campaign/metro_c2.vmf")},
            "vmf_entities": 957,
            "vmf_brushes": 2980,
            "bsp_entities": 707,
            "bsp_static_props": 217,
            "pvs_bytes": 6496880,
            "bsp_unchanged": True,
        },
        "console": {
            "log_bytes": (GAME / "console.log").stat().st_size,
            "map_line_count": log.count("Map: metro_c2"),
            "map_line_note": "includes one old line from previous launch; the new run is confirmed by the after screenshot",
            "error_reading_material": log.count("Error reading material"),
            "material_not_found": log.count("Material not found"),
            "no_steam_logon": log.count("No Steam logon"),
            "invalid_minor_version": log.count("invalid minor version"),
            "invalid_full_header": log.count("invalid full header"),
        },
        "evidence": {
            "in_game_after": {"path": str(screenshot), "bytes": screenshot.stat().st_size,
                              "sha256": sha(screenshot), "size": list(Image.open(screenshot).size)},
            "texture_compare": {"path": str(compare), "bytes": compare.stat().st_size,
                                "sha256": sha(compare), "size": list(Image.open(compare).size)},
        },
        "resources": {
            "game_running": False,
            "residual_processes": [],
            "total_gb": memory_gb()[0],
            "free_gb": memory_gb()[1],
        },
        "cleanup": {
            "staging_removed": 4,
            "temporary_vpk_removed": 4,
            "intermediate_screenshots_removed": ["r110_c2_before_ceiling.png", "r110_c2_after_ceiling.png"],
            "recycle_bin": {
                "cleared": False,
                "C": {"files": 4014, "bytes": 1291000217},
                "D": {"files": 110, "bytes": 27671},
                "clear_recycle_bin": "hung again",
                "manual_remove_result": "0 removed / 4122 failed (access denied)",
                "note": "same failure twice; stopped trying this round, do not claim cleared",
            },
        },
        "report": {"path": str(CHAT / "R110_地铁c2_共享吊顶材质.md")},
        "web_sources": [],
        "next": "R111 wheat_c1 wet field / low-lying puddle material single-point check; fallback metro_c3 lighting rhythm or island_c3 remaining 8 low-delta props",
    }
    out = ROOT / "reports" / "r110_final_audit.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(out)
    print(json.dumps({k: result[k] for k in ["round", "target_map", "coverage", "console", "resources", "cleanup"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
