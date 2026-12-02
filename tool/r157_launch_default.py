# -*- coding: utf-8 -*-
"""R149：启动 wheat_c3，先读 console 确认无错误，再抓默认出生视角。

与 R144 的差别：不抬视角，保留默认视线，确保拖拉机整车进画。
"""
from __future__ import annotations

import subprocess
import time
from pathlib import Path

import r144_launch_capture as cap

OUT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r157_wheat_c3_haybale_final.png")
MAP = "wheat_c3"


def main() -> int:
    """启动、复核 console、抓默认视角。"""
    if cap.LOG.exists():
        cap.LOG.unlink()
    if not cap.find_window():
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
    time.sleep(18.0)
    text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    bad = cap.console_errors(text)
    print(f"CONSOLE_BYTES={cap.LOG.stat().st_size if cap.LOG.exists() else 0} BAD={bad}")
    if bad:
        print("CONSOLE_ERROR_ABORT")
        return 4
    cap.focus(hwnd)
    size = cap.screenshot(hwnd, OUT)
    print(f"SAVED {OUT} {size[0]}x{size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

