# -*- coding: utf-8 -*-
"""R236：用 PostMessage 向游戏窗口发送控制台按键，验证无焦点输入。"""
from __future__ import annotations

import ctypes
import time
from pathlib import Path

from r126_capture import find_window

user32 = ctypes.windll.user32
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_CHAR = 0x0102
VK_OEM_3 = 0xC0
VK_RETURN = 0x0D
LOG = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\console.log")


def key(vk: int) -> None:
    """发送一次按键。"""
    user32.PostMessageW(find_window(), WM_KEYDOWN, vk, 0)
    time.sleep(0.03)
    user32.PostMessageW(find_window(), WM_KEYUP, vk, 0)
    time.sleep(0.1)


def text(s: str) -> None:
    """逐字符发送 WM_CHAR。"""
    for ch in s:
        user32.PostMessageW(find_window(), WM_CHAR, ord(ch), 0)
        time.sleep(0.04)


def main() -> None:
    """打开控制台，发送测试命令，读回 console。"""
    hwnd = find_window()
    print("HWND", hwnd)
    key(VK_OEM_3)
    time.sleep(0.8)
    text("echo R236_POSTKEY_OK")
    key(VK_RETURN)
    time.sleep(1.5)
    text("sv_cheats 1")
    key(VK_RETURN)
    time.sleep(1.0)
    key(VK_OEM_3)
    time.sleep(1.0)
    tail = LOG.read_text(encoding="utf-8", errors="ignore")[-1500:] if LOG.exists() else ""
    print("TAIL", tail)


if __name__ == "__main__":
    main()
