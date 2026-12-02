# -*- coding: utf-8 -*-
"""R236：用物理扫描码向 Source 控制台输入，验证 echo。"""
from __future__ import annotations

import ctypes
import time
from ctypes import wintypes
from pathlib import Path

import r144_launch_capture as cap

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


def send_scan(vk: int, up: bool = False) -> None:
    """按扫描码发键。"""
    scan = ctypes.windll.user32.MapVirtualKeyW(vk, 0)
    flags = KEYEVENTF_SCANCODE | (KEYEVENTF_KEYUP if up else 0)
    inp = INPUT(type=1, u=_INPUTUNION(ki=KEYBDINPUT(0, scan, flags, 0, 0)))
    ctypes.windll.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
    time.sleep(0.02)


def tap(vk: int) -> None:
    """按一次。"""
    send_scan(vk)
    send_scan(vk, up=True)


def type_text(text: str) -> None:
    """用 VkKeyScan 转换成物理键，必要时按 Shift。"""
    for ch in text:
        vk_scan = ctypes.windll.user32.VkKeyScanW(ord(ch))
        vk = vk_scan & 0xFF
        shift = (vk_scan >> 8) & 0xFF
        if shift & 1:
            send_scan(0x10)
        send_scan(vk)
        send_scan(vk, up=True)
        if shift & 1:
            send_scan(0x10, up=True)
        time.sleep(0.02)


def main() -> None:
    """开控制台、发 echo、读回。"""
    hwnd = cap.find_window()
    print("HWND", hwnd)
    cap.focus(hwnd)
    time.sleep(0.3)
    tap(0xC0)
    time.sleep(0.8)
    type_text("echo R236_VK_OK")
    tap(0x0D)
    time.sleep(1.5)
    tap(0xC0)
    time.sleep(0.8)
    log = cap.LOG.read_text(encoding="utf-8", errors="ignore")
    print("HAS", "R236_VK_OK" in log)
    print(log[-900:])


if __name__ == "__main__":
    main()
