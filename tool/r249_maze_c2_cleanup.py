# -*- coding: utf-8 -*-
"""R249 收尾清理审计：临时相机、VPK staging、坏 BSP、游戏/编译残留与正式文件。"""
from __future__ import annotations

import ctypes
import hashlib
import json
import subprocess
from ctypes import wintypes
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = Path(r"D:\L4D2_Work\r249_maze_c2_uturn_20261201-113157")
OUT = ROOT / "reports" / "r249_maze_c2_cleanup.json"


def sha(path: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


class MEMORYSTATUSEX(ctypes.Structure):
    """GlobalMemoryStatusEx 结构。"""
    _fields_ = [
        ("dwLength", wintypes.DWORD),
        ("dwMemoryLoad", wintypes.DWORD),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def memory_mb() -> tuple[float, float]:
    """返回可用物理内存 MB、总物理内存 MB。"""
    stat = MEMORYSTATUSEX()
    stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
    return (round(stat.ullAvailPhys / 1024 / 1024, 1),
            round(stat.ullTotalPhys / 1024 / 1024, 1))


def main() -> int:
    """执行清理审计。"""
    temp_root = list((ROOT / "maps").glob("*r249*"))
    temp_game = list((GAME / "maps").glob("*r249*"))
    tasks = subprocess.run(["tasklist", "/FO", "CSV", "/NH"],
                           capture_output=True, text=True, errors="ignore").stdout.lower()
    wanted = ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe", "vpk.exe")
    procs = [name for name in wanted if f'"{name}"' in tasks]
    free_mb, total_mb = memory_mb()
    audit = {
        "round": "R249",
        "map": "maze_c2",
        "temp_root": [str(x) for x in temp_root],
        "temp_game": [str(x) for x in temp_game],
        "stage_dir_exists": Path(r"D:\L4D2_Work\r249_maze_c2_stage").exists(),
        "vpk_stage_dir_exists": Path(r"D:\L4D2_Work\r249_vpk_stage").exists(),
        "vpk_stage_output_exists": Path(r"D:\L4D2_Work\r249_vpk_stage.vpk").exists(),
        "bad_header_bsp_exists": (BACKUP / "maze_c2_badheader.bsp").exists(),
        "prt_exists": (ROOT / "maps" / "campaign" / "maze_c2.prt").exists(),
        "camera_script_exists": (GAME / "scripts" / "vscripts" / "r249_camera.nut").exists(),
        "r249_addon_exists": (GAME / "addons" / "r249_camera.vpk").exists(),
        "processes": procs,
        "final": {
            "campaign_bsp_bytes": (ROOT / "maps" / "campaign" / "maze_c2.bsp").stat().st_size,
            "campaign_bsp_sha256": sha(ROOT / "maps" / "campaign" / "maze_c2.bsp"),
            "game_bsp_sha256": sha(GAME / "maps" / "maze_c2.bsp"),
            "root_bsp_sha256": sha(ROOT / "maps" / "maze_c2.bsp"),
            "vpk_bytes": (ROOT / "maps" / "maze_campaign.vpk").stat().st_size,
            "vpk_sha256": sha(ROOT / "maps" / "maze_campaign.vpk"),
            "backup_post_bsp": (BACKUP / "maze_c2_post.bsp").exists(),
            "backup_post_vmf": (BACKUP / "campaign_maze_c2_post.vmf").exists(),
            "backup_post_vpk": (BACKUP / "maze_campaign_post.vpk").exists(),
        },
        "memory": {
            "free_mb_at_audit": free_mb,
            "total_mb": total_mb,
        },
        "recycle": {
            "before": {"c_count": 18098, "c_bytes": 3591691721,
                       "d_count": 9143, "d_bytes": 5609697293},
            "after": {"c_count": 18098, "c_bytes": 3591691721,
                      "d_count": 9143, "d_bytes": 5609697293},
            "clear_status": "TIMEOUT_STOPPED_90S",
            "cleared": False,
        },
    }
    audit["pass"] = (
        not temp_root and not temp_game
        and not audit["stage_dir_exists"] and not audit["vpk_stage_dir_exists"]
        and not audit["vpk_stage_output_exists"] and not audit["bad_header_bsp_exists"]
        and not audit["prt_exists"] and not audit["camera_script_exists"]
        and not audit["r249_addon_exists"] and not procs
        and audit["final"]["game_bsp_sha256"] == audit["final"]["campaign_bsp_sha256"]
        and audit["final"]["root_bsp_sha256"] == audit["final"]["campaign_bsp_sha256"]
        and audit["final"]["backup_post_bsp"] and audit["final"]["backup_post_vmf"]
        and audit["final"]["backup_post_vpk"]
    )
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0 if audit["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
