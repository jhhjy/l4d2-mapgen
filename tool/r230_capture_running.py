# -*- coding: utf-8 -*-
"""R230：对已运行的 metro_c1 窗口抬头抓图，并在抓图前后各读一次 console。"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r144_launch_capture as rc  # noqa: E402

LOG = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\console.log")
OUT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r230_metro_spawn_up_before.png")


def main() -> int:
    """确认无错误后抬头 50 度抓图。"""
    text = LOG.read_text(encoding="utf-8", errors="ignore") if LOG.exists() else ""
    bad = rc.console_errors(text)
    print(f"CONSOLE_BYTES={LOG.stat().st_size if LOG.exists() else 0} BAD={bad}")
    if bad:
        return 4
    hwnd = rc.find_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    rc.focus(hwnd)
    rect = rc.wintypes.RECT()
    rc.user32.GetWindowRect(hwnd, rc.ctypes.byref(rect))
    rc.user32.SetCursorPos((rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2)
    for _ in range(8):
        rc.move_mouse(0, -110)
    time.sleep(0.6)
    size = rc.screenshot(hwnd, OUT)
    print(f"SAVED {OUT} {size[0]}x{size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
