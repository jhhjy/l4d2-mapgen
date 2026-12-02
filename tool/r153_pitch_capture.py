# -*- coding: utf-8 -*-
"""R153：在 maze_c2 已载入后读取 console，快速抬视角抓图（适配 Steam 会话掉线前的短窗口）。"""
from __future__ import annotations

import ctypes
import json
import sys
import time
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
import r144_launch_capture as cap  # noqa: E402

LOG = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\console.log")
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "reports" / "r153_maze_c2_generator_trial3.png"


def main() -> int:
    """读 console、抬视角、抓图。"""
    text = LOG.read_text(encoding="utf-8", errors="ignore") if LOG.exists() else ""
    bad = cap.console_errors(text)
    print(f"CONSOLE_BYTES={LOG.stat().st_size if LOG.exists() else 0} BAD={bad}")
    if "Map: maze_c2" not in text:
        print("MAP_LINE_MISSING")
        return 3
    hwnd = cap.find_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    cap.focus(hwnd)
    rect = ctypes.wintypes.RECT()
    ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect))
    ctypes.windll.user32.SetCursorPos((rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2)
    for _ in range(3):
        cap.move_mouse(0, -110)
    time.sleep(0.5)
    size = cap.screenshot(hwnd, OUT)
    print(json.dumps({"out": str(OUT), "size": size}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
