# -*- coding: utf-8 -*-
"""R104：向已运行的 L4D2 窗口发送控制台命令（不移动鼠标视角）。"""
from __future__ import annotations

import ctypes
import sys
import time
from ctypes import wintypes

user32 = ctypes.windll.user32


def find_window() -> int:
    """查找 L4D2 的 D3D 窗口。"""
    hwnd = user32.FindWindowW(None, "Left 4 Dead 2 - Direct3D 9")
    if hwnd:
        return hwnd
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def cb(h, _):
        title = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(h, title, 256)
        if "Left 4 Dead 2" in title.value:
            found.append(h)
        return True

    user32.EnumWindows(cb, 0)
    return found[0] if found else 0


def tap(vk: int) -> None:
    """按下并抬起一个虚拟键。"""
    user32.keybd_event(vk, 0, 0, 0)
    time.sleep(0.04)
    user32.keybd_event(vk, 0, 2, 0)
    time.sleep(0.04)


def type_text(text: str) -> None:
    """逐字符发送 ASCII 文本；控制台命令只需要 ASCII。"""
    for ch in text:
        vk = user32.VkKeyScanW(ord(ch)) & 0xFF
        shift = (user32.VkKeyScanW(ord(ch)) >> 8) & 0xFF
        if shift & 1:
            user32.keybd_event(0x10, 0, 0, 0)  # Shift
        tap(vk)
        if shift & 1:
            user32.keybd_event(0x10, 0, 2, 0)


def main() -> int:
    hwnd = find_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    user32.ShowWindow(hwnd, 9)  # SW_RESTORE
    user32.SetForegroundWindow(hwnd)
    time.sleep(1.0)
    tap(0xC0)  # `~` 打开控制台
    time.sleep(0.5)
    type_text("map metro_c1")
    tap(0x0D)  # Enter
    print("SENT map metro_c1")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
