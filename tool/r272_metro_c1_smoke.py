# -*- coding: utf-8 -*-
"""R272：metro_c1 正式 smoke（只加载，不编译、不改图）。

流程：
1. 启动前读取既有 console.log，阻断模式命中就不启动；
2. 单实例启动 1280×720 窗口，进入 metro_c1；
3. 等场景稳定后读 console，检查换关、credits、NAV/材质/模型错误；
4. 抓默认机位截图并关闭游戏。
"""
from __future__ import annotations

import json
import shutil
import subprocess
import time
from pathlib import Path

import r144_launch_capture as cap

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORTS = ROOT / "reports"
MAP = "metro_c1"
OUT_PNG = REPORTS / "r272_metro_c1_smoke.png"
OUT_LOG = REPORTS / "r272_metro_c1_console.log"
OUT_JSON = REPORTS / "r272_metro_c1_smoke.json"
PRE_LOG = REPORTS / "r272_pre_console.log"

BAD = (
    "STEAMAUTH", "No Steam logon", "Disconnect:", "Error reading material",
    "Material not found", "not precached", "CModelLoader", "MapEntity",
    "Engine Error", "Leak", "classname missing", "Unable to load", "Failed to load",
    "missing stringtable dictionary", "FATAL", "nav file is outdated",
    "Navigation file is missing", "Error loading nav", "CNavMesh::Load",
)


def bad_hits(text: str) -> list[str]:
    """返回命中阻断错误的模式，大小写不敏感。"""
    low = text.lower()
    return [p for p in BAD if p.lower() in low]


def main() -> int:
    # 启动前先审计旧 console，避免把上一轮错误带进本轮测试。
    pre_text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    pre_bad = bad_hits(pre_text)
    if pre_text:
        shutil.copyfile(cap.LOG, PRE_LOG)
    print(f"PRE_CONSOLE_BYTES={cap.LOG.stat().st_size if cap.LOG.exists() else 0} PRE_BAD={pre_bad}")
    if pre_bad:
        print("PRE_CONSOLE_ERROR_ABORT")
        return 2

    # 只允许一个游戏实例；已有窗口时不启动第二个。
    for _ in range(20):
        if not cap.find_window():
            break
        time.sleep(0.5)
    else:
        print("EXISTING_GAME_WINDOW")
        return 3

    if cap.LOG.exists():
        cap.LOG.unlink()

    proc = subprocess.Popen(
        [
            str(cap.EXE), "-novid", "-console", "-condebug", "-windowed",
            "-w", "1280", "-h", "720", "-nogameoverlay",
            "+cl_showpos", "1", "+map", MAP,
        ],
        cwd=str(cap.GAME_DIR),
    )
    result = {
        "round": "R272",
        "map": MAP,
        "pre_console_bytes": PRE_LOG.stat().st_size if PRE_LOG.exists() else 0,
        "pre_console_bad": pre_bad,
        "map_line": False,
        "loaded": False,
        "bad": [],
        "host_changelevel": 0,
        "credits": 0,
        "console_bytes": 0,
        "screenshot": None,
    }
    try:
        hwnd = 0
        for _ in range(120):
            hwnd = cap.find_window()
            if hwnd:
                break
            if proc.poll() is not None:
                print(f"GAME_EXITED_EARLY={proc.returncode}")
                result["exit_code"] = proc.returncode
                return 4
            time.sleep(0.6)
        if not hwnd:
            print("NO_GAME_WINDOW")
            return 5

        cap.focus(hwnd)
        # r144 的 wait_map 读取模块级 MAP，必须同步到本轮地图。
        cap.MAP = MAP
        result["map_line"] = cap.wait_map()
        # 等场景稳定，留出 NAV、导演和物理首轮 tick；不键控、不切菜单。
        time.sleep(24.0)
        if proc.poll() is not None:
            print(f"RUNTIME_EXIT={proc.returncode}")
            result["exit_code"] = proc.returncode
            return 6

        text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
        result["console_bytes"] = cap.LOG.stat().st_size if cap.LOG.exists() else 0
        result["bad"] = bad_hits(text)
        result["host_changelevel"] = text.count("Host_Changelevel")
        result["credits"] = text.count("credits")
        result["loaded"] = bool(result["map_line"]) and not result["bad"]

        cap.focus(hwnd)
        size = cap.screenshot(hwnd, OUT_PNG)
        result["screenshot"] = {
            "path": str(OUT_PNG),
            "width": size[0],
            "height": size[1],
            "bytes": OUT_PNG.stat().st_size,
        }
        if cap.LOG.exists():
            shutil.copyfile(cap.LOG, OUT_LOG)
        OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["loaded"] else 7
    finally:
        # 无论成功与否都关闭本轮启动的游戏实例，避免残留。
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)


if __name__ == "__main__":
    raise SystemExit(main())
