# -*- coding: utf-8 -*-
"""R241：maze_alone 钢走道实拍。

流程：单实例启动 -> 等 Map 行 -> 等 VScript 钉机位 -> 先读 console
确认无致命错误 -> PrintWindow 只抓游戏窗口 1280×720 -> 关闭游戏。
不使用键盘注入、不切菜单、不抓桌面。
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, r"C:\Users\<user>\Documents\agent-workspace\default-workspace\tool")
import r144_launch_capture as cap

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OUT = ROOT / "reports" / "r241_maze_alone_steel_walkway.png"
CONSOLE = ROOT / "reports" / "r241_maze_alone_camera_console.log"
AUDIT = ROOT / "reports" / "r241_maze_alone_camera_capture.json"
MAP = "maze_alone"
cap.MAP = MAP


def main() -> int:
    subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
    time.sleep(2.0)
    if cap.LOG.exists():
        cap.LOG.unlink()

    subprocess.Popen([
        str(cap.EXE), "-novid", "-condebug", "-windowed", "-w", "1280", "-h", "720",
        "-noborder", "-nopause", "-nocef", "-nogameoverlay", "+cl_showpos", "1", "+map", MAP,
    ], cwd=str(cap.GAME_DIR))

    hwnd = 0
    for _ in range(120):
        hwnd = cap.find_window()
        if hwnd:
            break
        time.sleep(0.6)
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    if not cap.wait_map():
        print("MAP_LINE_WAIT_FAIL")
        return 3

    # 等 VScript 首次钉机位，再等 2.5 秒让画面稳定；尽早截图避开 horde 堆积。
    ready = False
    for _ in range(60):
        if cap.LOG.exists():
            text = cap.LOG.read_text(encoding="utf-8", errors="ignore")
            if "R241_CAM_POS" in text:
                ready = True
                break
        time.sleep(0.5)
    if not ready:
        print("CAMERA_POS_NOT_PRINTED")
        return 6
    time.sleep(2.5)
    text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    known = [x for x in cap.console_errors(text) if "Invalid counterterrorist spawnpoint" in x]
    bad = [x for x in cap.console_errors(text) if x not in known]
    script_load = text.count("R241_CAM_SCRIPT_LOAD")
    script_think = text.count("R241_CAM_THINK_START")
    print("PRE_BAD", bad, "KNOWN", known, "CAM_LOAD", script_load, "CAM_THINK", script_think)
    if bad:
        print("CONSOLE_ERROR_ABORT")
        return 4
    if script_load == 0:
        print("CAMERA_SCRIPT_NOT_LOADED")
        return 5

    cap.focus(hwnd)
    time.sleep(1.0)
    size = cap.screenshot(hwnd, OUT)
    shutil.copy2(cap.LOG, CONSOLE)
    audit = {
        "map": MAP,
        "screenshot": str(OUT),
        "size": list(size),
        "console_bytes": cap.LOG.stat().st_size if cap.LOG.exists() else 0,
        "map_lines": text.count(f"Map: {MAP}"),
        "cam_script_load": script_load,
        "cam_script_think": script_think,
        "console_bad": bad,
        "console_known": known,
        "fatal": text.count("FATAL ERROR"),
    }
    AUDIT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
