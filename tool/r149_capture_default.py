# -*- coding: utf-8 -*-
"""R149：把抬高的视角降回默认，再抓 wheat_c3 出生点拖拉机。

不重新启动游戏；仍先读 console，确认无错误后才键控。
"""
from __future__ import annotations

import ctypes
import time
from pathlib import Path

import r144_launch_capture as cap

OUT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r149_wheat_c3_tractor_default.png")


def main() -> int:
    """复核 console，降回视角并抓图。"""
    hwnd = cap.find_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    bad = cap.console_errors(text)
    print(f"CONSOLE_BYTES={len(text.encode('utf-8'))} BAD={bad}")
    if "Map: wheat_c3" not in text or bad:
        print("CONSOLE_ERROR_ABORT")
        return 4
    cap.focus(hwnd)
    rect = cap.wintypes.RECT()
    cap.user32.GetWindowRect(hwnd, ctypes.byref(rect))
    cap.user32.SetCursorPos((rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2)
    for _ in range(3):
        cap.move_mouse(0, 110)
    time.sleep(0.6)
    size = cap.screenshot(hwnd, OUT)
    print(f"SAVED {OUT} {size[0]}x{size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
