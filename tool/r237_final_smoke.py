# -*- coding: utf-8 -*-
"""R237：最终包进图冒烟，确认无 extents/leak 并留存 console。"""
from __future__ import annotations

import shutil
import subprocess
import time
from pathlib import Path

import r144_launch_capture as cap
from r126_capture import screenshot

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAP = "island_c3"
cap.MAP = MAP
BAD = ["Host_EndGame", "Map coordinate extents", "leaked!", "FATAL ERROR", "No pure server whitelist"]


def main() -> int:
    """启动、检查、截图、关闭。"""
    subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
    time.sleep(2.0)
    shutil.copy2(ROOT / "maps" / "campaign" / "island_c3.bsp", cap.GAME_DIR / "left4dead2" / "maps" / "island_c3.bsp")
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
        return 2
    time.sleep(2.0)
    cap.focus(hwnd)
    if not cap.wait_map():
        print("MAP_LINE_WAIT_FAIL")
        return 3
    time.sleep(10.0)
    text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    shutil.copy2(cap.LOG, ROOT / "reports" / "r237_island_c3_console.log")
    bad = [line for line in text.splitlines() if any(token in line for token in BAD)]
    print("CONSOLE_BYTES", len(text), "MAP_LINE", text.count("Map: island_c3"), "BAD", len(bad))
    for line in bad[:10]:
        print("BADLINE", line)
    screenshot(hwnd, ROOT / "reports" / "r236_c2_final_spawn.png")
    print("SAVED", ROOT / "reports" / "r236_c2_final_spawn.png")
    subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

