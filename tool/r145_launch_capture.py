# -*- coding: utf-8 -*-
"""R145：启动 island_c2，先读 console 无错误，再抬视角抓毛巾架实拍。

比 R144 脚本放宽窗口等待，避免 Steam 启动慢时误报 NO_GAME_WINDOW。
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import r144_launch_capture as cap

MAP = "island_c2"
OUT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r145_island_c2_towelrack.png")
LOG = cap.LOG


def wait_window(seconds: int = 180) -> int:
    """等待游戏 D3D 窗口出现。"""
    for _ in range(seconds):
        hwnd = cap.find_window()
        if hwnd:
            return hwnd
        time.sleep(1)
    return 0


def wait_map(seconds: int = 180) -> bool:
    """等待 console 出现本图 Map 行。"""
    for _ in range(seconds):
        if LOG.exists():
            text = LOG.read_text(encoding="utf-8", errors="ignore")
            if f"Map: {MAP}" in text:
                return True
        time.sleep(1)
    return False


def main() -> int:
    """启动、审计 console、抬视角、抓图。"""
    if LOG.exists():
        LOG.unlink()
    if not cap.find_window():
        subprocess.Popen([
            str(cap.EXE), "-novid", "-console", "-condebug", "-windowed", "-w", "1280", "-h", "720",
            "+map", MAP,
        ], cwd=str(cap.GAME_DIR))
    hwnd = wait_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    print("WINDOW_OK", hwnd)
    cap.focus(hwnd)
    if not wait_map():
        print("MAP_LINE_WAIT_FAIL")
        return 3
    # 等场景稳定后再读 console，确认无错误才键控。
    time.sleep(15.0)
    text = LOG.read_text(encoding="utf-8", errors="ignore") if LOG.exists() else ""
    bad = cap.console_errors(text)
    print(f"CONSOLE_BYTES={LOG.stat().st_size if LOG.exists() else 0} BAD={bad}")
    if bad:
        print("CONSOLE_ERROR_ABORT")
        return 4
    cap.focus(hwnd)
    rect = cap.wintypes.RECT()
    cap.user32.GetWindowRect(hwnd, __import__("ctypes").byref(rect))
    cap.user32.SetCursorPos((rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2)
    for _ in range(3):
        cap.move_mouse(0, -110)
    time.sleep(0.5)
    size = cap.screenshot(hwnd, OUT)
    print(f"SAVED {OUT} {size[0]}x{size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
