# -*- coding: utf-8 -*-
"""R239：向已运行的 L4D2 窗口发送控制台命令（只键控，不移动鼠标）。"""
from __future__ import annotations

import ctypes
import sys
import time
from ctypes import wintypes

user32 = ctypes.windll.user32


def find_window() -> int:
    """查找 D3D 游戏窗口。"""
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


def focus(hwnd: int) -> bool:
    """把游戏窗口切到前台。"""
    user32.ShowWindow(hwnd, 9)
    user32.BringWindowToTop(hwnd)
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.4)
    return user32.GetForegroundWindow() == hwnd


def tap(vk: int) -> None:
    """按下并抬起一个虚拟键。"""
    user32.keybd_event(vk, 0, 0, 0)
    time.sleep(0.04)
    user32.keybd_event(vk, 0, 2, 0)
    time.sleep(0.04)


def type_text(text: str) -> None:
    """逐字符发送 ASCII 文本；控制台命令只需要 ASCII。"""
    for ch in text:
        code = user32.VkKeyScanW(ord(ch))
        vk = code & 0xFF
        shift = (code >> 8) & 0xFF
        if shift & 1:
            user32.keybd_event(0x10, 0, 0, 0)
        tap(vk)
        if shift & 1:
            user32.keybd_event(0x10, 0, 2, 0)


def send(commands: list[str]) -> None:
    """打开控制台，逐条执行，再关闭控制台。"""
    hwnd = find_window()
    if not hwnd:
        raise RuntimeError("NO_GAME_WINDOW")
    if not focus(hwnd):
        raise RuntimeError("FOREGROUND_FAILED")
    tap(0xC0)  # 反引号打开控制台
    time.sleep(0.5)
    for cmd in commands:
        type_text(cmd)
        tap(0x0D)
        time.sleep(0.18)
    tap(0xC0)  # 关闭控制台
    time.sleep(0.4)


if __name__ == "__main__":
    send(sys.argv[1:])
    print("SENT", len(sys.argv) - 1)
