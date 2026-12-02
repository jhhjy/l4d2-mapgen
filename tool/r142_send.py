# -*- coding: utf-8 -*-
"""R142：用 VK 扫描码向 L4D2 控制台发送 ASCII 命令，避免 Unicode 注入造成丢字。

适用于 source 引擎控制台：只支持 ASCII，逐字符按实际键盘 VK/Shift 发送。
"""
from __future__ import annotations

import ctypes
import sys
import time
from ctypes import wintypes
from pathlib import Path

from r126_capture import find_window, focus

user32 = ctypes.windll.user32
VK_RETURN = 0x0D
VK_SHIFT = 0x10
VK_OEM_3 = 0xC0


def key(vk: int, down: bool) -> None:
    """按下一个/抬起一个虚拟键，scan 由系统映射。"""
    scan = user32.MapVirtualKeyW(vk, 0)
    user32.keybd_event(vk, scan, 0 if down else 0x0002, 0)
    time.sleep(0.02)


def type_ascii(text: str) -> None:
    """用 VkKeyScanW 映射 ASCII 字符，必要时按住 Shift。"""
    for ch in text:
        vk_scan = user32.VkKeyScanW(ord(ch))
        if vk_scan == -1:
            raise ValueError(f"无法映射字符: {ch!r}")
        vk = vk_scan & 0xFF
        shift = bool((vk_scan >> 8) & 0x01)
        if shift:
            key(VK_SHIFT, True)
        key(vk, True)
        key(vk, False)
        if shift:
            key(VK_SHIFT, False)
        time.sleep(0.04)


def main() -> int:
    """打开控制台，依次发送 argv 中的命令并关闭。"""
    cmds = sys.argv[1:]
    hwnd = find_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    focus(hwnd)
    time.sleep(0.4)
    key(VK_OEM_3, True)
    key(VK_OEM_3, False)
    time.sleep(0.8)
    for cmd in cmds:
        type_ascii(cmd)
        key(VK_RETURN, True)
        key(VK_RETURN, False)
        time.sleep(0.7)
    key(VK_OEM_3, True)
    key(VK_OEM_3, False)
    time.sleep(0.9)
    print("SENT", cmds)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
