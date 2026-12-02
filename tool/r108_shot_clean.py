# -*- coding: utf-8 -*-
"""R108：截游戏前临时最小化豆包/Steam，截完恢复，避免前置窗口污染证据图。"""
from __future__ import annotations

import ctypes
import sys
import time
from ctypes import wintypes
from pathlib import Path

from PIL import ImageGrab

user32 = ctypes.windll.user32
HWND_TOPMOST = -1
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOACTIVATE = 0x0010


def windows():
    """枚举顶层窗口，返回句柄、标题、类名。"""
    rows = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def cb(h, _):
        if user32.IsWindowVisible(h):
            title = ctypes.create_unicode_buffer(300)
            cls = ctypes.create_unicode_buffer(200)
            user32.GetWindowTextW(h, title, 300)
            user32.GetClassNameW(h, cls, 200)
            rows.append((h, title.value, cls.value))
        return True

    user32.EnumWindows(cb, 0)
    return rows


def main() -> int:
    out = Path(sys.argv[1])
    game = next((h for h, t, _ in windows() if t == "Left 4 Dead 2 - Direct3D 9"), 0)
    if not game:
        print("NO_GAME_WINDOW")
        return 2
    stash = [h for h, t, c in windows()
             if t in ("Steam", "特惠") or (c == "Chrome_WidgetWin_1" and "豆包" in t)]
    for h in stash:
        user32.ShowWindow(h, 6)  # SW_MINIMIZE
    user32.ShowWindow(game, 9)  # SW_RESTORE
    user32.SetForegroundWindow(game)
    user32.SetWindowPos(game, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
    time.sleep(1.2)
    rect = wintypes.RECT()
    user32.GetWindowRect(game, ctypes.byref(rect))
    img = ImageGrab.grab(all_screens=True)
    crop = img.crop((rect.left, rect.top, rect.right, rect.bottom))
    crop.save(out)
    user32.SetWindowPos(game, 0, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
    for h in stash:
        user32.ShowWindow(h, 9)  # SW_RESTORE
    print(f"SAVED {out} {crop.size} rect=({rect.left},{rect.top},{rect.right},{rect.bottom})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
