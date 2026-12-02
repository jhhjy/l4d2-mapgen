# -*- coding: utf-8 -*-
"""R238 终包 smoke：只用 wheat_campaign.vpk 载入，验证包内脚本也能生效。"""
from __future__ import annotations

import atexit
import shutil
import subprocess
import time
from pathlib import Path

import r144_launch_capture as cap
from r126_capture import screenshot

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAP = "wheat_c1"
cap.MAP = MAP
GAME = cap.GAME_DIR / "left4dead2"
BSP = GAME / "maps" / "wheat_c1.bsp"
BSP_TMP = BSP.with_suffix(".bsp.r238tmp")
SCRIPT = GAME / "scripts" / "vscripts" / "r88_weather_wheat_c1.nut"
SCRIPT_TMP = SCRIPT.with_suffix(".nut.r238tmp")
MOVED = []


def restore() -> None:
    """恢复 loose 文件和进程。"""
    subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
    for src, tmp in ((BSP, BSP_TMP), (SCRIPT, SCRIPT_TMP)):
        if tmp.exists():
            if src.exists():
                src.unlink()
            tmp.rename(src)


atexit.register(restore)


def main() -> int:
    """用 VPK 载入并读 console。"""
    if not (GAME / "addons" / "wheat_campaign.vpk").exists():
        print("NO_PACK")
        return 2
    if BSP.exists():
        if BSP_TMP.exists():
            BSP_TMP.unlink()
        BSP.rename(BSP_TMP)
    if SCRIPT.exists():
        if SCRIPT_TMP.exists():
            SCRIPT_TMP.unlink()
        SCRIPT.rename(SCRIPT_TMP)
    if cap.LOG.exists():
        cap.LOG.unlink()
    subprocess.Popen([
        str(cap.EXE), "-novid", "-console", "-condebug", "-windowed", "-w", "1280", "-h", "720",
        "+map", MAP,
    ], cwd=str(cap.GAME_DIR))
    hwnd = 0
    for _ in range(90):
        hwnd = cap.find_window()
        if hwnd:
            break
        time.sleep(0.6)
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 3
    time.sleep(2.0)
    cap.focus(hwnd)
    if not cap.wait_map():
        print("MAP_LINE_WAIT_FAIL")
        return 4
    time.sleep(8.0)
    text = cap.LOG.read_text(encoding="utf-8", errors="ignore")
    out = ROOT / "reports" / "r238_wheat_c1_final_spawn.png"
    screenshot(hwnd, out)
    shutil.copy2(cap.LOG, ROOT / "reports" / "r238_wheat_c1_final_console.log")
    print("CONSOLE_BYTES", len(text), "MAP", text.count("Map: wheat_c1"))
    print("EXTENTS", text.count("Map coordinate extents"), "FATAL", text.count("FATAL ERROR"),
          "HOST_END", text.count("Host_EndGame"))
    print("RAIN_MARK", text.count("[r88 wheat_c1]"), "LEGACY", text.count("[r88 weather]"))
    print("SAVED", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
