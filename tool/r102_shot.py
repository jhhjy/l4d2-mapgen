# -*- coding: utf-8 -*-
"""R102：截取 L4D2 游戏窗口，不移动鼠标。"""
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


def find_game_window():
    hwnd = user32.FindWindowW(None, "Left 4 Dead 2 - Direct3D 9")
    if hwnd:
        return hwnd
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def cb(h, _):
        title = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(h, title, 256)
        if "Left 4 Dead 2" in title.value:
            found.append((h, title.value))
        return True

    user32.EnumWindows(cb, 0)
    return found[0][0] if found else None


def steam_windows():
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def cb(h, _):
        title = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(h, title, 256)
        cls = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(h, cls, 256)
        if title.value in ("Steam", "特惠") and cls.value == "SDL_app":
            found.append(h)
        return True

    user32.EnumWindows(cb, 0)
    return found


def main() -> int:
    out = Path(sys.argv[1])
    hwnd = find_game_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    # Steam 商店与主窗口是 SDL_app，先最小化，再让游戏置顶。
    stash = steam_windows()
    for h in stash:
        user32.ShowWindow(h, 6)  # SW_MINIMIZE
    user32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
    time.sleep(1.2)
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    img = ImageGrab.grab(all_screens=True)
    box = (rect.left, rect.top, rect.right, rect.bottom)
    crop = img.crop(box)
    crop.save(out)
    for h in stash:
        user32.ShowWindow(h, 9)  # SW_RESTORE
    print(f"SAVED {out} {crop.size} rect={box}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
