# -*- coding: utf-8 -*-
"""R108：用 PostMessage 向 L4D2 窗口发送控制台命令，避开键盘注入失效。"""
from __future__ import annotations

import ctypes
import sys
import time
from ctypes import wintypes

user32 = ctypes.windll.user32
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_CHAR = 0x0102


def find_game_window() -> int:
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


def key(hwnd: int, vk: int) -> None:
    """发送按下/抬起键消息。"""
    user32.PostMessageW(hwnd, WM_KEYDOWN, vk, 0x00010001)
    time.sleep(0.03)
    user32.PostMessageW(hwnd, WM_KEYUP, vk, 0xC0010001)
    time.sleep(0.03)


def type_char(hwnd: int, ch: str) -> None:
    """直接发送 WM_CHAR，控制台只关心字符；放慢避免丢字。"""
    user32.PostMessageW(hwnd, WM_CHAR, ord(ch), 0)
    time.sleep(0.045)


def toggle(hwnd: int) -> None:
    """F10 只发 keydown；keyup 会把控制台再次开回来。"""
    user32.PostMessageW(hwnd, WM_KEYDOWN, 0x79, 0x00010001)
    time.sleep(0.4)


def main() -> int:
    """argv[1:] 每条命令用 F10 控制台发送一次。"""
    commands = sys.argv[1:]
    if not commands:
        print("NO_COMMAND")
        return 3
    hwnd = find_game_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    user32.ShowWindow(hwnd, 9)
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.5)
    toggle(hwnd)  # F10 打开控制台
    for command in commands:
        for ch in command:
            type_char(hwnd, ch)
        key(hwnd, 0x0D)  # Enter
        time.sleep(0.35)
    toggle(hwnd)  # F10 关闭控制台
    print("POSTED " + " | ".join(commands))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
