# -*- coding: utf-8 -*-
"""R127：把 L4D2 窗口聚焦、光标归中，然后只做一次相对鼠标移动并截图。"""
import ctypes
import sys
import time
from ctypes import wintypes
from pathlib import Path

from r126_capture import find_window, focus, screenshot

user32 = ctypes.windll.user32
MOUSEEVENTF_MOVE = 0x0001


def main() -> int:
    out = Path(sys.argv[1])
    dy = int(sys.argv[2]) if len(sys.argv) > 2 else -80
    hwnd = 0
    for _ in range(60):
        hwnd = find_window()
        if hwnd:
            break
        time.sleep(0.2)
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    focus(hwnd)
    time.sleep(0.35)
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    cx = (rect.left + rect.right) // 2
    cy = (rect.top + rect.bottom) // 2
    user32.SetCursorPos(cx, cy)
    time.sleep(0.25)
    user32.mouse_event(MOUSEEVENTF_MOVE, 0, dy, 0, 0)
    time.sleep(0.6)
    size = screenshot(hwnd, out)
    print(f"SAVED {out} {size[0]}x{size[1]} dy={dy}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
