# -*- coding: utf-8 -*-
"""R153 试拍：在已载入并已通过 console 检查的 maze_c2 窗口里水平转向，寻找门外手推车。"""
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
OUT = ROOT / "reports" / "r153_maze_c2_handtruck_trial2.png"
DX = int(sys.argv[1]) if len(sys.argv) > 1 else 900


def main() -> int:
    """读取 console 后水平转向并抓图。"""
    text = LOG.read_text(encoding="utf-8", errors="ignore") if LOG.exists() else ""
    bad = cap.console_errors(text)
    print(f"CONSOLE_BYTES={LOG.stat().st_size if LOG.exists() else 0} BAD={bad}")
    if bad:
        return 2
    hwnd = cap.find_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 3
    cap.focus(hwnd)
    rect = ctypes.wintypes.RECT()
    ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect))
    ctypes.windll.user32.SetCursorPos((rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2)
    cap.move_mouse(DX, 0)
    time.sleep(0.5)
    size = cap.screenshot(hwnd, OUT)
    print(json.dumps({"dx": DX, "out": str(OUT), "size": size}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
