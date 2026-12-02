# -*- coding: utf-8 -*-
"""R142：用剪贴板粘贴向 L4D2 控制台发送单条命令，绕开键盘注入丢字。

调用方先用 PowerShell Set-Clipboard 写入命令，再运行本脚本；本脚本只负责
聚焦窗口、打开控制台、Ctrl+V、Enter、关闭控制台。
"""
from __future__ import annotations

import ctypes
import time

from r126_capture import find_window, focus

user32 = ctypes.windll.user32
VK_CTRL = 0x11
VK_V = 0x56
VK_RETURN = 0x0D
VK_OEM_3 = 0xC0


def tap(vk: int, scan: int = 0) -> None:
    """普通按键一次。"""
    user32.keybd_event(vk, scan, 0, 0)
    time.sleep(0.04)
    user32.keybd_event(vk, scan, 0x0002, 0)
    time.sleep(0.06)


def main() -> int:
    """粘贴剪贴板中的一条控制台命令。"""
    hwnd = find_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    focus(hwnd)
    time.sleep(0.5)
    tap(VK_OEM_3, 0x29)
    time.sleep(1.0)
    user32.keybd_event(VK_CTRL, 0x1D, 0, 0)
    tap(VK_V, 0x2F)
    user32.keybd_event(VK_CTRL, 0x1D, 0x0002, 0)
    time.sleep(0.5)
    tap(VK_RETURN, 0x1C)
    time.sleep(0.8)
    tap(VK_OEM_3, 0x29)
    time.sleep(0.8)
    print("PASTED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
