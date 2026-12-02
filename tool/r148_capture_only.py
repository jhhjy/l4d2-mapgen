# -*- coding: utf-8 -*-
"""R148：在已载入的 maze_c3 上只做 console 复核与抓图，不重新启动游戏。"""
from __future__ import annotations

import ctypes
import time
from pathlib import Path

import r144_launch_capture as cap

OUT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r148_maze_c3_floodlight.png")
LOG = cap.LOG


def main() -> int:
    """复核 console，再抬视角抓图。"""
    hwnd = cap.find_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    print("WINDOW_OK", hwnd)
    text = LOG.read_text(encoding="utf-8", errors="ignore") if LOG.exists() else ""
    bad = cap.console_errors(text)
    print(f"CONSOLE_BYTES={len(text.encode('utf-8'))} BAD={bad}")
    if "Map: maze_c3" not in text or bad:
        print("CONSOLE_ERROR_ABORT")
        return 4
    cap.focus(hwnd)
    rect = cap.wintypes.RECT()
    cap.user32.GetWindowRect(hwnd, ctypes.byref(rect))
    cap.user32.SetCursorPos((rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2)
    for _ in range(3):
        cap.move_mouse(0, -110)
    time.sleep(0.5)
    size = cap.screenshot(hwnd, OUT)
    print(f"SAVED {OUT} {size[0]}x{size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
