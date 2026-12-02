# -*- coding: utf-8 -*-
"""R100：用 SendInput 向 L4D2 控制台发送命令，执行固定机位配置。

不做地图修改，只用于把玩家 noclip 到灯杆上空，截图验收 R99 的 5 盏灯。
"""
from __future__ import annotations

import ctypes
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

ULONG_PTR = ctypes.c_ulonglong
WORD = ctypes.c_ushort
DWORD = ctypes.c_ulong
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", WORD), ("wScan", WORD), ("dwFlags", DWORD),
                ("time", DWORD), ("dwExtraInfo", ULONG_PTR)]


class INPUTUNION(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", DWORD), ("u", INPUTUNION)]


user32 = ctypes.windll.user32
send_input = user32.SendInput
send_input.argtypes = [ctypes.c_uint, ctypes.POINTER(INPUT), ctypes.c_int]
send_input.restype = ctypes.c_uint


def key_event(vk: int = 0, scan: int = 0, flags: int = 0) -> None:
    inp = INPUT(type=1, u=INPUTUNION(ki=KEYBDINPUT(vk, scan, flags, 0, 0)))
    send_input(1, ctypes.byref(inp), ctypes.sizeof(inp))


def type_text(text: str) -> None:
    for ch in text:
        key_event(scan=ord(ch), flags=KEYEVENTF_UNICODE)
        key_event(scan=ord(ch), flags=KEYEVENTF_UNICODE | KEYEVENTF_KEYUP)


def press_vk(vk: int) -> None:
    key_event(vk=vk)
    key_event(vk=vk, flags=KEYEVENTF_KEYUP)


def find_window(title_part: str = "Left 4 Dead 2") -> int:
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def cb(hwnd, _):
        if user32.IsWindowVisible(hwnd):
            n = user32.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(n + 2)
            user32.GetWindowTextW(hwnd, buf, n + 2)
            if title_part.lower() in buf.value.lower():
                found.append(hwnd)
        return True

    user32.EnumWindows(cb, 0)
    return found[0] if found else 0


def main() -> int:
    title = sys.argv[1] if len(sys.argv) > 1 else "Left 4 Dead 2"
    command = sys.argv[2] if len(sys.argv) > 2 else "exec r99_cam.cfg"
    hwnd = find_window(title)
    print("HWND", hwnd)
    if not hwnd:
        return 2
    user32.ShowWindow(hwnd, 9)  # SW_RESTORE
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.8)
    # 如果启动参数带 -console，控制台已经打开，不要先按反引号关掉它
    already_open = len(sys.argv) > 3 and sys.argv[3] == "already"
    if not already_open:
        press_vk(0xC0)  # VK_OEM_3 反引号，打开控制台
        time.sleep(0.8)
    type_text(command)
    time.sleep(0.3)
    press_vk(0x0D)  # Enter
    time.sleep(0.8)
    press_vk(0xC0)  # 关闭控制台
    time.sleep(2.0)
    print("SENT", command)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
