# -*- coding: utf-8 -*-
"""R236：用虚拟桌面热键切到游戏桌面并测试控制台输入。"""
from __future__ import annotations

import ctypes
import time
from ctypes import wintypes

import r144_launch_capture as cap
from r236_vk_test import tap, type_text

user32 = ctypes.windll.user32
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008


class KEYBDINPUT(ctypes.Structure):
    """SendInput 键盘结构。"""
    _fields_ = [
        ("wVk", wintypes.WORD), ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_ulonglong),
    ]


class _INPUTUNION(ctypes.Union):
    """键盘联合体。"""
    _fields_ = [("ki", KEYBDINPUT)]


class INPUT(ctypes.Structure):
    """SendInput 输入结构。"""
    _fields_ = [("type", wintypes.DWORD), ("u", _INPUTUNION)]


def scan(vk: int, up: bool = False) -> None:
    """按扫描码发键。"""
    code = user32.MapVirtualKeyW(vk, 0)
    flags = KEYEVENTF_SCANCODE | (KEYEVENTF_KEYUP if up else 0)
    inp = INPUT(type=1, u=_INPUTUNION(ki=KEYBDINPUT(0, code, flags, 0, 0)))
    user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
    time.sleep(0.03)


def vdesk_key(vk: int) -> None:
    """Ctrl+Win+方向。"""
    scan(0x11)
    scan(0x5B)
    scan(vk)
    scan(vk, True)
    scan(0x5B, True)
    scan(0x11, True)
    time.sleep(1.2)


def input_desk() -> int:
    """当前输入桌面句柄。"""
    return user32.OpenInputDesktop(0, False, 0x0100 | 0x0001)


def main() -> int:
    """最多右切 4 次，命中游戏桌面后测试 echo。"""
    hwnd = cap.find_window()
    pid = wintypes.DWORD()
    tid = user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    game_desk = user32.GetThreadDesktop(tid)
    print("game_desk", game_desk, "start_input", input_desk())
    for i in range(4):
        vdesk_key(0x27)
        print("right", i + 1, "input", input_desk(), "fg", user32.GetForegroundWindow())
        if input_desk() == game_desk:
            break
    print("before_type input", input_desk(), "game", game_desk)
    cap.focus(hwnd)
    time.sleep(0.4)
    tap(0xC0)
    time.sleep(0.8)
    type_text("echo R236_VDESK_OK")
    tap(0x0D)
    time.sleep(1.5)
    tap(0xC0)
    time.sleep(0.8)
    text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    print("HAS", "R236_VDESK_OK" in text)
    print(text[-400:])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
