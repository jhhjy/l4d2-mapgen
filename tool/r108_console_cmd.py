# -*- coding: utf-8 -*-
"""R108：向已运行的 L4D2 窗口发送一条控制台命令（不移动鼠标视角）。"""
from __future__ import annotations

import ctypes
import sys
import time
from ctypes import wintypes

user32 = ctypes.windll.user32

HWND_TOPMOST = -1
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOACTIVATE = 0x0010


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


def steam_windows() -> list[int]:
    """找出 Steam 商店/主窗口，发送按键前先最小化，避免抢占前台。"""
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


def force_foreground(hwnd: int) -> bool:
    """绕过 Windows 前台锁，把目标窗口真正切到前台。"""
    fg = user32.GetForegroundWindow()
    if fg == hwnd:
        return True
    target_thread = user32.GetWindowThreadProcessId(hwnd, None)
    fg_thread = user32.GetWindowThreadProcessId(fg, None)
    attached = False
    if target_thread and fg_thread and target_thread != fg_thread:
        attached = bool(user32.AttachThreadInput(fg_thread, target_thread, True))
    user32.ShowWindow(hwnd, 9)  # SW_RESTORE
    user32.BringWindowToTop(hwnd)
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.35)
    if attached:
        user32.AttachThreadInput(fg_thread, target_thread, False)
    return user32.GetForegroundWindow() == hwnd


def main() -> int:
    """把 argv[1:] 依次当控制台命令发送，最后关闭控制台。"""
    commands = sys.argv[1:]
    if not commands:
        print("NO_COMMAND")
        return 3
    hwnd = find_game_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    for h in steam_windows():
        user32.ShowWindow(h, 6)  # SW_MINIMIZE
    user32.ShowWindow(hwnd, 9)  # SW_RESTORE
    user32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
    if not force_foreground(hwnd):
        print("FOREGROUND_FAILED")
        return 4
    fg = user32.GetForegroundWindow()
    buf = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(fg, buf, 256)
    print(f"FOREGROUND_OK {repr(buf.value)}")
    time.sleep(0.5)
    tap(0x79)  # F10：config.cfg 里 F10 也绑定 toggleconsole
    time.sleep(0.35)
    for command in commands:
        type_text(command)
        tap(0x0D)  # Enter
        time.sleep(0.25)
    tap(0x79)  # F10 关闭控制台，避免遮挡截图
    time.sleep(0.35)
    print("SENT " + " | ".join(commands))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
