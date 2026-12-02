# -*- coding: utf-8 -*-
"""R236：切游戏桌面、点击激活、发控制台 echo，再切回原桌面。"""
from __future__ import annotations

import ctypes
import time
from ctypes import wintypes
from pathlib import Path

import r144_launch_capture as cap
from r236_vk_test import tap, type_text

user32 = ctypes.windll.user32
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
DESKTOP_SWITCHDESKTOP = 0x0100
DESKTOP_READOBJECTS = 0x0001


def main() -> int:
    """切桌面并点击激活。"""
    hwnd = cap.find_window()
    pid = wintypes.DWORD()
    tid = user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    gd = user32.GetThreadDesktop(tid)
    od = user32.OpenInputDesktop(0, False, DESKTOP_READOBJECTS | DESKTOP_SWITCHDESKTOP)
    print("switch", user32.SwitchDesktop(gd), "err", ctypes.get_last_error())
    time.sleep(1.0)
    print("focus_return", cap.focus(hwnd))
    time.sleep(0.5)
    print("fg", user32.GetForegroundWindow(), "game", hwnd)
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    cx, cy = (rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2
    print("rect", rect.left, rect.top, rect.right, rect.bottom, "click", cx, cy)
    user32.SetCursorPos(cx, cy)
    time.sleep(0.2)
    user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
    user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
    time.sleep(0.6)
    tap(0xC0)
    time.sleep(0.8)
    type_text("echo R236_CLICK_OK")
    tap(0x0D)
    time.sleep(1.5)
    tap(0xC0)
    time.sleep(0.8)
    text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    print("HAS", "R236_CLICK_OK" in text)
    print(text[-500:])
    if od:
        print("switch_back", user32.SwitchDesktop(od), "err", ctypes.get_last_error())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
