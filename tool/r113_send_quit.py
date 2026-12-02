# -*- coding: utf-8 -*-
"""R113：向已运行的 L4D2 发送 quit，且不重复切换控制台。

背景：r100_console_cam.py 每次都会反引号开关控制台；连续调用两次时，
第二次可能把控制台关掉，导致 quit 没进入控制台。本脚本只按一次反引号
打开控制台，输入 quit 后回车，不自动关闭控制台。
"""
from __future__ import annotations

import ctypes
import time
from ctypes import wintypes

ULONG_PTR = ctypes.c_ulonglong
WORD = ctypes.c_ushort
DWORD = ctypes.c_ulong
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004

user32 = ctypes.windll.user32
send_input = user32.SendInput


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", WORD), ("wScan", WORD), ("dwFlags", DWORD),
                ("time", DWORD), ("dwExtraInfo", ULONG_PTR)]


class INPUTUNION(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", DWORD), ("u", INPUTUNION)]


send_input.argtypes = [ctypes.c_uint, ctypes.POINTER(INPUT), ctypes.c_int]
send_input.restype = ctypes.c_uint


def key_event(vk: int = 0, scan: int = 0, flags: int = 0) -> None:
    """发送一条键盘事件。"""
    inp = INPUT(type=1, u=INPUTUNION(ki=KEYBDINPUT(vk, scan, flags, 0, 0)))
    send_input(1, ctypes.byref(inp), ctypes.sizeof(inp))


def type_text(text: str) -> None:
    """按 Unicode 逐字符输入，控制台只接受 ASCII。"""
    for ch in text:
        key_event(scan=ord(ch), flags=KEYEVENTF_UNICODE)
        key_event(scan=ord(ch), flags=KEYEVENTF_UNICODE | KEYEVENTF_KEYUP)
        time.sleep(0.03)


def press_vk(vk: int) -> None:
    """按下并抬起一个虚拟键。"""
    key_event(vk=vk)
    key_event(vk=vk, flags=KEYEVENTF_KEYUP)


def find_window() -> int:
    """只找 D3D 游戏窗口。"""
    return user32.FindWindowW(None, "Left 4 Dead 2 - Direct3D 9")


def force_foreground(hwnd: int) -> bool:
    """把游戏窗口切到前台，绕过 Windows 前台锁。"""
    fg = user32.GetForegroundWindow()
    if fg == hwnd:
        return True
    target_thread = user32.GetWindowThreadProcessId(hwnd, None)
    fg_thread = user32.GetWindowThreadProcessId(fg, None)
    attached = False
    if target_thread and fg_thread and target_thread != fg_thread:
        attached = bool(user32.AttachThreadInput(fg_thread, target_thread, True))
    user32.ShowWindow(hwnd, 9)
    user32.BringWindowToTop(hwnd)
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.35)
    if attached:
        user32.AttachThreadInput(fg_thread, target_thread, False)
    return user32.GetForegroundWindow() == hwnd


def main() -> int:
    """打开控制台、输入 quit、回车。"""
    hwnd = find_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    if not force_foreground(hwnd):
        print("FOREGROUND_FAILED")
        return 3
    time.sleep(0.4)
    press_vk(0xC0)  # 反引号：打开控制台
    time.sleep(0.8)
    type_text("quit")
    time.sleep(0.3)
    press_vk(0x0D)
    print("SENT quit (console left open)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
